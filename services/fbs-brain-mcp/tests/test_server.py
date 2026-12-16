from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import threading
import tomllib
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch


SERVER_PATH = Path(__file__).parents[1] / "server.py"
CONFIGURATOR = SERVER_PATH.parents[2] / "scripts" / "configure-fbs-brain-mcp.ps1"
SPEC = importlib.util.spec_from_file_location("fbs_brain_mcp_server", SERVER_PATH)
assert SPEC and SPEC.loader
server = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(server)


def installer_environment() -> dict[str, str]:
    # Extract the static environment table and simulate the first optional
    # assignment. PowerShell excludes the newline before the closing "@.
    script = CONFIGURATOR.read_text(encoding="utf-8")
    _, table = script.split("[mcp_servers.fbs-brain.env]")
    static = table.split('\n"@', 1)[0]
    return tomllib.loads(static + 'FBS_BRAIN_MCP_BASE_URL = "http://127.0.0.1"\n')


class WindowsInstallerTests(unittest.TestCase):
    def test_unicode_setting_and_optional_gateway_are_separate_toml_keys(self) -> None:
        env = installer_environment()
        self.assertEqual("utf-8", env["PYTHONIOENCODING"])
        self.assertEqual("http://127.0.0.1", env["FBS_BRAIN_MCP_BASE_URL"])
        self.assertIn("FBS_BRAIN_MCP_CREDENTIAL_TARGET", env)


class Handler(BaseHTTPRequestHandler):
    requests: list[dict[str, object]] = []
    responses: dict[str, object] = {}

    def _respond(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length)) if length else None
        self.requests.append(
            {
                "method": self.command,
                "path": self.path,
                "authorization": self.headers.get("Authorization"),
                "body": body,
            }
        )
        result = self.responses.get(self.path, {"ok": True, "path": self.path})
        payload = json.dumps(result, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    do_GET = _respond
    do_POST = _respond

    def log_message(self, format: str, *args: object) -> None:
        return


class McpServerTests(unittest.TestCase):
    def setUp(self) -> None:
        Handler.requests = []
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.httpd.server_close)
        self.addCleanup(self.httpd.shutdown)
        self.base_url = f"http://127.0.0.1:{self.httpd.server_port}"
        environment = patch.dict(
            os.environ,
            {
                "FBS_BRAIN_MCP_BASE_URL": self.base_url,
                "FBS_BRAIN_MCP_ALLOW_ENV_TOKEN": "1",
                "FBS_BRAIN_MCP_TOKEN": "synthetic-device-token",
            },
        )
        environment.start()
        self.addCleanup(environment.stop)

    def test_tools_are_typed_and_do_not_expose_identity_or_url(self) -> None:
        listed = server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        tools = listed["result"]["tools"]
        self.assertEqual(8, len(tools))
        serialized = json.dumps(tools)
        self.assertNotIn("project_id", serialized)
        self.assertNotIn("actor_id", serialized)
        self.assertNotIn("base_url", serialized)
        self.assertNotIn("sql", serialized.lower())
        self.assertNotIn("shell", serialized.lower())

    def test_windows_stdio_preserves_unicode_queries_tasks_and_checkpoints(self) -> None:
        query = "Integração e ação — Prüfung für Größe – 漢字 🔧 e\u0301"
        task_id = "00000000-0000-4000-8000-000000000001"
        tasks = [
            {"id": task_id, "title": "Revisão de programação — Straße"},
            {"id": "00000000-0000-4000-8000-000000000002", "title": "München – 検査 🔧"},
        ]
        checkpoints = [
            {"summary": "Verificação concluída — Öltemperatur", "next_action": "Änderung"},
            {"summary": "測定結果 – Δ", "next_action": "Revisar\n" + query},
        ]
        responses = {
            "/mcp/v1/tasks": {"items": tasks},
            f"/mcp/v1/tasks/{task_id}": {**tasks[0], "checkpoints": checkpoints},
            "/mcp/v1/memory/search": {"items": [{"context": query}]},
            "/mcp/v1/memory/outbox": {"items": checkpoints},
        }
        calls = [
            ("brain_list_tasks", {}),
            ("brain_get_task", {"task_id": task_id}),
            ("brain_search_context", {"query": query}),
            ("brain_inspect_memory_queue", {}),
        ]
        messages = [
            {"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
        ]
        for index, (name, arguments) in enumerate(calls, start=1):
            messages.append({
                "jsonrpc": "2.0", "id": index, "method": "tools/call",
                "params": {"name": name, "arguments": arguments},
            })
        wire = b"".join(
            (json.dumps(msg, ensure_ascii=False) + "\n").encode("utf-8") for msg in messages
        )
        with patch.object(Handler, "responses", responses):
            child = subprocess.run(
                [sys.executable, "-B", str(SERVER_PATH)],
                input=wire,
                capture_output=True,
                timeout=15,
                env={
                    **os.environ,
                    "PYTHONUTF8": "0",
                    "PYTHONIOENCODING": installer_environment()["PYTHONIOENCODING"],
                    "NO_PROXY": "127.0.0.1",
                },
            )
        self.assertEqual(0, child.returncode, child.stderr)
        replies = [json.loads(line.decode("utf-8")) for line in child.stdout.splitlines()]
        self.assertEqual(list(range(5)), [reply["id"] for reply in replies])
        self.assertEqual(list(responses), [req["path"] for req in Handler.requests])
        self.assertEqual({"query": query}, Handler.requests[2]["body"])
        for reply, expected in zip(replies[1:], responses.values(), strict=True):
            result = reply["result"]
            self.assertFalse(result["isError"])
            self.assertEqual(expected, result["structuredContent"])
            self.assertEqual(expected, json.loads(result["content"][0]["text"]))

    def test_tool_routes_are_fixed_and_authentication_is_injected(self) -> None:
        response = server.call_tool(
            "brain_create_task",
            {
                "title": "Synthetic task",
                "objective": "Validate the MCP client.",
                "project_id": "attempted-override",
                "actor_id": "attempted-override",
            },
        )
        self.assertTrue(response["ok"])
        request = Handler.requests[-1]
        self.assertEqual("/mcp/v1/tasks", request["path"])
        self.assertEqual("Bearer synthetic-device-token", request["authorization"])
        self.assertNotIn("project_id", request["body"])
        self.assertNotIn("actor_id", request["body"])

    def test_memory_delivery_requires_review_digest(self) -> None:
        outbox_id = "00000000-0000-4000-8000-000000000001"
        with self.assertRaises(KeyError):
            server.call_tool("brain_deliver_reviewed_memory", {"outbox_id": outbox_id})
        server.call_tool(
            "brain_deliver_reviewed_memory",
            {"outbox_id": outbox_id, "review_digest": "a" * 64},
        )
        self.assertEqual(
            {"review_digest": "a" * 64}, Handler.requests[-1]["body"]
        )

    def test_record_identifier_cannot_inject_a_path_or_query(self) -> None:
        with self.assertRaises(server.BrainClientError):
            server.call_tool("brain_get_task", {"task_id": "../v1/tasks?project=other"})
        self.assertEqual([], Handler.requests)

    def test_non_https_non_loopback_gateway_is_rejected(self) -> None:
        with self.assertRaises(server.BrainClientError):
            server.BrainClient("http://example.test")

    def test_missing_local_credential_is_returned_as_tool_error(self) -> None:
        with patch.object(server, "read_token", side_effect=RuntimeError("credential missing")):
            response = server.handle(
                {
                    "jsonrpc": "2.0",
                    "id": 9,
                    "method": "tools/call",
                    "params": {"name": "brain_list_tasks", "arguments": {}},
                }
            )
        self.assertTrue(response["result"]["isError"])
        self.assertEqual("credential missing", response["result"]["content"][0]["text"])

if __name__ == "__main__":
    unittest.main()
