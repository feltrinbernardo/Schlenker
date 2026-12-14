from __future__ import annotations

import importlib.util
import os
import socket
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).parents[2]
API_SRC = ROOT / "fbs-brain-api" / "src"
sys.path.insert(0, str(API_SRC))

import uvicorn  # noqa: E402
from fbs_brain_api.agent_access import issue_agent_credential  # noqa: E402
from fbs_brain_api.app import app  # noqa: E402

SERVER_PATH = Path(__file__).parents[1] / "server.py"
SPEC = importlib.util.spec_from_file_location("fbs_brain_mcp_local_cycle", SERVER_PATH)
assert SPEC and SPEC.loader
mcp = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mcp)


class SyntheticMemoryProvider:
    def __init__(self) -> None:
        self.payload: dict[str, object] | None = None

    def deliver(self, payload: dict[str, object]) -> str:
        self.payload = payload
        return "synthetic-memory-receipt"

    def search(self, project_id: str, query: str, limit: int) -> list[dict[str, object]]:
        if self.payload is None:
            return []
        return [
            {
                "id": "synthetic-memory-receipt",
                "user_id": f"fbs-project:{project_id}",
                "metadata": {
                    "project_id": project_id,
                    "task_id": self.payload["task_id"],
                    "canonical_checkpoint_id": self.payload["canonical_checkpoint_id"],
                    "source": "fbs-brain-curated-outbox",
                },
                "memory": "provider text must not be returned",
            }
        ][:limit]


class LocalEndToEndCycleTests(unittest.TestCase):
    def test_task_checkpoint_memory_and_second_client_resume(self) -> None:
        with tempfile.TemporaryDirectory() as directory, patch.dict(
            os.environ,
            {
                "BRAIN_ENVIRONMENT": "development",
                "BRAIN_DATABASE_URL": "",
                "BRAIN_SQLITE_PATH": directory + "/brain.db",
                "BRAIN_SERVICE_API_KEY": "service-test-key",
                "MEMORY_PROVIDER": "disabled",
            },
        ):
            listener = socket.socket()
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            port = listener.getsockname()[1]
            config = uvicorn.Config(app, log_level="critical")
            api_server = uvicorn.Server(config)
            thread = threading.Thread(
                target=api_server.run, kwargs={"sockets": [listener]}, daemon=True
            )
            thread.start()
            self.addCleanup(thread.join, 5)
            self.addCleanup(setattr, api_server, "should_exit", True)
            for _ in range(100):
                if api_server.started:
                    break
                time.sleep(0.02)
            self.assertTrue(api_server.started)

            _, token = issue_agent_credential(
                app.state.ledger,
                project_id="schlenker",
                actor_id="codex-laptop",
                label="Synthetic local client",
            )
            app.state.memory_provider = SyntheticMemoryProvider()
            with patch.dict(
                os.environ,
                {
                    "FBS_BRAIN_MCP_BASE_URL": f"http://127.0.0.1:{port}",
                    "FBS_BRAIN_MCP_ALLOW_ENV_TOKEN": "1",
                    "FBS_BRAIN_MCP_TOKEN": token,
                },
            ):
                task = mcp.call_tool(
                    "brain_create_task",
                    {
                        "title": "Synthetic cross-chat pilot",
                        "objective": "Prove ledger continuity with local data.",
                    },
                )
                subtask = mcp.call_tool(
                    "brain_create_subtask",
                    {"task_id": task["id"], "title": "Validate local handoff"},
                )
                checkpoint = mcp.call_tool(
                    "brain_record_checkpoint",
                    {
                        "task_id": task["id"],
                        "summary": "Synthetic implementation reached a resumable point.",
                        "next_action": "Resume from a fresh MCP client and inspect the task.",
                        "status": "in_progress",
                    },
                )
                queue = mcp.call_tool("brain_inspect_memory_queue", {})["items"]
                mcp.call_tool(
                    "brain_deliver_reviewed_memory",
                    {
                        "outbox_id": queue[0]["id"],
                        "review_digest": queue[0]["review_digest"],
                    },
                )
                found = mcp.call_tool(
                    "brain_search_context", {"query": "resumable point", "limit": 5}
                )

                second_client = mcp.BrainClient(f"http://127.0.0.1:{port}")
                resumed = second_client.request(
                    "GET", f"/mcp/v1/tasks/{task['id']}"
                )

            self.assertEqual(task["id"], subtask["task_id"])
            self.assertEqual(task["id"], checkpoint["task_id"])
            self.assertEqual(1, len(found["items"]))
            self.assertNotIn("provider text", str(found))
            self.assertEqual(
                "Resume from a fresh MCP client and inspect the task.",
                resumed["checkpoints"][0]["next_action"],
            )
            self.assertEqual(1, len(resumed["work_items"]))


if __name__ == "__main__":
    unittest.main()
