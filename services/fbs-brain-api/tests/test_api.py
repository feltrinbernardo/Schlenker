from __future__ import annotations

import os
import tempfile
import unittest

from fastapi.testclient import TestClient

from fbs_brain_api.app import app


class FakeMemoryProvider:
    def __init__(self) -> None:
        self.payload: dict[str, object] | None = None

    def deliver(self, payload: dict[str, object]) -> str:
        self.payload = payload
        return "provider-memory-123"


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

    def test_memory_delivery_is_explicit_and_excludes_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            previous_database_path = os.environ.get("BRAIN_SQLITE_PATH")
            os.environ["BRAIN_SQLITE_PATH"] = f"{directory}/brain.db"
            try:
                with TestClient(app) as client:
                    task = client.post(
                        "/v1/tasks",
                        json={
                            "project_id": "fbs-schlenker",
                            "actor_id": "coordinator",
                            "title": "Curated memory pilot",
                            "objective": "Validate the provider boundary.",
                        },
                    ).json()
                    checkpoint = client.post(
                        f"/v1/tasks/{task['id']}/checkpoints",
                        json={
                            "project_id": "fbs-schlenker",
                            "actor_id": "coordinator",
                            "summary": "A safe checkpoint is ready for review.",
                            "next_action": "Deliver only the curated checkpoint.",
                            "status": "in_progress",
                            "evidence": [{"uri": "private/report.md", "digest": "redacted"}],
                        },
                    )
                    self.assertEqual(201, checkpoint.status_code)
                    outbox_item = client.get(
                        "/v1/memory/outbox", params={"project_id": "fbs-schlenker"}
                    ).json()["items"][0]

                    provider = FakeMemoryProvider()
                    app.state.memory_provider = provider
                    delivered = client.post(
                        f"/v1/memory/outbox/{outbox_item['id']}/deliver",
                        params={"project_id": "fbs-schlenker", "actor_id": "coordinator"},
                    )

                    self.assertEqual(200, delivered.status_code)
                    self.assertEqual("delivered", delivered.json()["state"])
                    self.assertEqual("provider-memory-123", delivered.json()["delivered_reference"])
                    self.assertIsNotNone(provider.payload)
                    self.assertNotIn("evidence", provider.payload)
            finally:
                if previous_database_path is None:
                    os.environ.pop("BRAIN_SQLITE_PATH", None)
                else:
                    os.environ["BRAIN_SQLITE_PATH"] = previous_database_path

    def test_service_key_protects_operational_routes_when_configured(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            previous_database_path = os.environ.get("BRAIN_SQLITE_PATH")
            previous_service_key = os.environ.get("BRAIN_SERVICE_API_KEY")
            os.environ["BRAIN_SQLITE_PATH"] = f"{directory}/brain.db"
            os.environ["BRAIN_SERVICE_API_KEY"] = "local-test-service-key"
            try:
                with TestClient(app) as client:
                    body = {
                        "project_id": "fbs-schlenker",
                        "actor_id": "coordinator",
                        "title": "Protected route",
                        "objective": "Require service authentication.",
                    }
                    denied = client.post("/v1/tasks", json=body)
                    accepted = client.post(
                        "/v1/tasks",
                        json=body,
                        headers={"X-Brain-Service-Key": "local-test-service-key"},
                    )

                    self.assertEqual(401, denied.status_code)
                    self.assertEqual(201, accepted.status_code)
            finally:
                if previous_database_path is None:
                    os.environ.pop("BRAIN_SQLITE_PATH", None)
                else:
                    os.environ["BRAIN_SQLITE_PATH"] = previous_database_path
                if previous_service_key is None:
                    os.environ.pop("BRAIN_SERVICE_API_KEY", None)
                else:
                    os.environ["BRAIN_SERVICE_API_KEY"] = previous_service_key


if __name__ == "__main__":
    unittest.main()
