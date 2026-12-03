from __future__ import annotations

import os
import tempfile
import unittest

from fastapi.testclient import TestClient

from fbs_brain_api.app import app


class ApiContractTests(unittest.TestCase):
    def test_task_checkpoint_and_memory_outbox_flow(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            previous_database_path = os.environ.get("BRAIN_SQLITE_PATH")
            os.environ["BRAIN_SQLITE_PATH"] = f"{directory}/brain.db"
            try:
                with TestClient(app) as client:
                    created = client.post(
                        "/v1/tasks",
                        json={
                            "project_id": "fbs-schlenker",
                            "actor_id": "coordinator",
                            "title": "Ledger pilot",
                            "objective": "Validate the durable task record.",
                        },
                    )
                    self.assertEqual(201, created.status_code)
                    task_id = created.json()["id"]

                    checkpoint = client.post(
                        f"/v1/tasks/{task_id}/checkpoints",
                        json={
                            "project_id": "fbs-schlenker",
                            "actor_id": "coordinator",
                            "summary": "Foundation is verified locally.",
                            "next_action": "Provision PostgreSQL.",
                            "status": "in_progress",
                        },
                    )
                    self.assertEqual(201, checkpoint.status_code)

                    outbox = client.get(
                        "/v1/memory/outbox", params={"project_id": "fbs-schlenker"}
                    )
                    self.assertEqual(200, outbox.status_code)
                    self.assertEqual(1, len(outbox.json()["items"]))
            finally:
                if previous_database_path is None:
                    os.environ.pop("BRAIN_SQLITE_PATH", None)
                else:
                    os.environ["BRAIN_SQLITE_PATH"] = previous_database_path


if __name__ == "__main__":
    unittest.main()
