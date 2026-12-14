from __future__ import annotations

import importlib.util
import json
import os
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch


SERVER_PATH = Path(__file__).parents[1] / "server.py"
SPEC = importlib.util.spec_from_file_location("fbs_brain_mcp_server", SERVER_PATH)
assert SPEC and SPEC.loader
server = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(server)


class Handler(BaseHTTPRequestHandler):
    requests: list[dict[str, object]] = []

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
        payload = json.dumps({"ok": True, "path": self.path}).encode()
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


if __name__ == "__main__":
    unittest.main()
