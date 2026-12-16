"""Narrow stdio MCP facade for the authenticated FBS Brain agent boundary."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parent))
from credential_store import DEFAULT_TARGET, read_token  # noqa: E402


SERVER_NAME = "fbs-brain-schlenker"
SERVER_VERSION = "0.1.0"


class BrainClientError(RuntimeError):
    pass


class BrainClient:
    def __init__(self, base_url: str, credential_target: str = DEFAULT_TARGET) -> None:
        self.base_url = self._validate_base_url(base_url)
        self.credential_target = credential_target

    @staticmethod
    def _validate_base_url(value: str) -> str:
        value = value.strip().rstrip("/")
        if not value:
            raise BrainClientError("FBS Brain MCP gateway URL is not configured")
        parsed = urlparse(value)
        loopback = parsed.hostname in {"127.0.0.1", "localhost", "::1"}
        if parsed.scheme != "https" and not (parsed.scheme == "http" and loopback):
            raise BrainClientError("FBS Brain MCP gateway must use HTTPS or loopback HTTP")
        if parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise BrainClientError("FBS Brain MCP gateway URL contains unsupported components")
        return value

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> Any:
        if not path.startswith("/mcp/v1/"):
            raise BrainClientError("Refused non-MCP Brain API path")
        token = read_token(self.credential_target)
        body = None if payload is None else json.dumps(payload, separators=(",", ":")).encode("utf-8")
        request = Request(
            urljoin(self.base_url + "/", path.lstrip("/")),
            data=body,
            method=method,
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/json",
                "Content-Type": "application/json",
                "User-Agent": f"{SERVER_NAME}/{SERVER_VERSION}",
            },
        )
        try:
            with urlopen(request, timeout=20) as response:
                raw = response.read(2_000_001)
                if len(raw) > 2_000_000:
                    raise BrainClientError("Brain response exceeded the local safety limit")
                return json.loads(raw.decode("utf-8"))
        except HTTPError as error:
            if error.code == 401:
                raise BrainClientError("Brain rejected the device credential") from None
            if error.code == 403:
                raise BrainClientError("Brain credential lacks the required scope") from None
            if error.code == 404:
                raise BrainClientError("Requested Brain record was not found in the authorized project") from None
            if error.code == 409:
                raise BrainClientError("Brain rejected a stale or uncertain operation; inspect current state") from None
            raise BrainClientError(f"Brain request failed with HTTP {error.code}") from None
        except (URLError, TimeoutError, OSError):
            raise BrainClientError("FBS Brain gateway is unavailable") from None
        except (UnicodeError, ValueError):
            raise BrainClientError("FBS Brain returned an invalid response") from None


TOOLS = [
    {
        "name": "brain_create_task",
        "description": "Create a task in the fixed authorized Schlenker project.",
        "inputSchema": {
            "type": "object",
            "properties": {"title": {"type": "string", "minLength": 3}, "objective": {"type": "string", "minLength": 3}},
            "required": ["title", "objective"],
            "additionalProperties": False,
        },
    },
    {
        "name": "brain_list_tasks",
        "description": "List tasks from the fixed authorized project ledger.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "brain_get_task",
        "description": "Read one canonical task with subtasks and checkpoints.",
        "inputSchema": {"type": "object", "properties": {"task_id": {"type": "string"}}, "required": ["task_id"], "additionalProperties": False},
    },
    {
        "name": "brain_create_subtask",
        "description": "Create a bounded work item under an existing task.",
        "inputSchema": {"type": "object", "properties": {"task_id": {"type": "string"}, "title": {"type": "string", "minLength": 3}}, "required": ["task_id", "title"], "additionalProperties": False},
    },
    {
        "name": "brain_record_checkpoint",
        "description": "Append facts, evidence references, blockers, status, and one explicit next action.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "summary": {"type": "string", "minLength": 3},
                "next_action": {"type": "string", "minLength": 3},
                "status": {"type": "string", "enum": ["planned", "in_progress", "blocked", "ready_for_review", "completed", "cancelled"]},
                "sensitivity": {"type": "string", "enum": ["internal", "restricted"], "default": "internal"},
                "blocker": {"type": ["string", "null"]},
                "evidence": {"type": "array", "maxItems": 32, "items": {"type": "object", "properties": {"uri": {"type": "string"}, "digest": {"type": ["string", "null"]}, "label": {"type": ["string", "null"]}}, "required": ["uri"], "additionalProperties": False}},
            },
            "required": ["task_id", "summary", "next_action", "status"],
            "additionalProperties": False,
        },
    },
    {
        "name": "brain_search_context",
        "description": "Search approved memory and return only ledger-reconciled canonical context.",
        "inputSchema": {"type": "object", "properties": {"query": {"type": "string", "minLength": 1}, "limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 10}}, "required": ["query"], "additionalProperties": False},
    },
    {
        "name": "brain_inspect_memory_queue",
        "description": "Inspect curated memory candidates and obtain the review digest required for explicit delivery.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "brain_deliver_reviewed_memory",
        "description": "Explicitly deliver one previously inspected memory item using its exact review digest. Never retries an uncertain delivery automatically.",
        "inputSchema": {"type": "object", "properties": {"outbox_id": {"type": "string"}, "review_digest": {"type": "string", "pattern": "^[0-9a-f]{64}$"}}, "required": ["outbox_id", "review_digest"], "additionalProperties": False},
    },
]


def _client() -> BrainClient:
    return BrainClient(
        os.environ.get("FBS_BRAIN_MCP_BASE_URL", ""),
        os.environ.get("FBS_BRAIN_MCP_CREDENTIAL_TARGET", DEFAULT_TARGET),
    )


def _record_id(value: object) -> str:
    try:
        parsed = UUID(str(value))
    except (ValueError, TypeError, AttributeError):
        raise BrainClientError("Brain record identifier must be a UUID") from None
    return str(parsed)


def call_tool(name: str, arguments: dict[str, Any]) -> Any:
    client = _client()
    if name == "brain_create_task":
        return client.request(
            "POST",
            "/mcp/v1/tasks",
            {"title": arguments["title"], "objective": arguments["objective"]},
        )
    if name == "brain_list_tasks":
        return client.request("GET", "/mcp/v1/tasks")
    if name == "brain_get_task":
        return client.request("GET", f"/mcp/v1/tasks/{_record_id(arguments['task_id'])}")
    if name == "brain_create_subtask":
        return client.request("POST", f"/mcp/v1/tasks/{_record_id(arguments['task_id'])}/work-items", {"title": arguments["title"]})
    if name == "brain_record_checkpoint":
        task_id = _record_id(arguments["task_id"])
        allowed = {
            "summary",
            "next_action",
            "status",
            "sensitivity",
            "blocker",
            "evidence",
        }
        payload = {key: value for key, value in arguments.items() if key in allowed}
        return client.request("POST", f"/mcp/v1/tasks/{task_id}/checkpoints", payload)
    if name == "brain_search_context":
        payload = {"query": arguments["query"]}
        if "limit" in arguments:
            payload["limit"] = arguments["limit"]
        return client.request("POST", "/mcp/v1/memory/search", payload)
    if name == "brain_inspect_memory_queue":
        return client.request("GET", "/mcp/v1/memory/outbox")
    if name == "brain_deliver_reviewed_memory":
        return client.request("POST", f"/mcp/v1/memory/outbox/{_record_id(arguments['outbox_id'])}/deliver", {"review_digest": arguments["review_digest"]})
    raise BrainClientError("Unknown Brain tool")


def _result(request_id: Any, value: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": request_id, "result": value}


def _error(request_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def handle(message: dict[str, Any]) -> dict[str, Any] | None:
    request_id = message.get("id")
    method = message.get("method")
    if method == "initialize":
        requested = message.get("params", {}).get("protocolVersion", "2025-06-18")
        return _result(request_id, {"protocolVersion": requested, "capabilities": {"tools": {"listChanged": False}}, "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION}})
    if method == "ping":
        return _result(request_id, {})
    if method == "tools/list":
        return _result(request_id, {"tools": TOOLS})
    if method == "tools/call":
        params = message.get("params", {})
        try:
            value = call_tool(str(params.get("name", "")), dict(params.get("arguments") or {}))
            text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
            return _result(request_id, {"content": [{"type": "text", "text": text}], "structuredContent": value, "isError": False})
        except (BrainClientError, KeyError, RuntimeError, TypeError, ValueError) as error:
            return _result(request_id, {"content": [{"type": "text", "text": str(error)}], "isError": True})
    if method and method.startswith("notifications/"):
        return None
    return _error(request_id, -32601, "Method not found")


def main() -> int:
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            message = json.loads(line)
            if not isinstance(message, dict):
                raise ValueError("Message must be an object")
            response = handle(message)
        except (ValueError, UnicodeError):
            response = _error(None, -32700, "Parse error")
        if response is not None:
            sys.stdout.write(json.dumps(response, ensure_ascii=False, separators=(",", ":")) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
