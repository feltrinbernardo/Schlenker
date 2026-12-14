from __future__ import annotations

import os
import tempfile
import unittest
import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from fbs_brain_api.agent_access import issue_agent_credential, register_agent_credential
from fbs_brain_api.app import app


class McpAccessTests(unittest.TestCase):
    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        environment = patch.dict(
            os.environ,
            {
                "BRAIN_ENVIRONMENT": "development",
                "BRAIN_DATABASE_URL": "",
                "BRAIN_SQLITE_PATH": self.directory.name + "/brain.db",
                "BRAIN_SERVICE_API_KEY": "service-test-key",
                "MEMORY_PROVIDER": "disabled",
            },
        )
        environment.start()
        self.addCleanup(environment.stop)
        self.client = self.enterContext(TestClient(app))
        _, self.token = issue_agent_credential(
            app.state.ledger,
            project_id="schlenker",
            actor_id="codex-laptop",
            label="Synthetic Codex laptop",
        )
        self.headers = {"Authorization": f"Bearer {self.token}"}

    def test_authentication_project_binding_and_revocation(self) -> None:
        body = {"title": "Synthetic task", "objective": "Verify restricted MCP access."}
        self.assertEqual(401, self.client.post("/mcp/v1/tasks", json=body).status_code)
        self.assertEqual(
            401,
            self.client.post(
                "/mcp/v1/tasks", json=body, headers={"Authorization": "Bearer invalid"}
            ).status_code,
        )
        created = self.client.post("/mcp/v1/tasks", json=body, headers=self.headers)
        self.assertEqual(201, created.status_code)
        self.assertEqual("schlenker", created.json()["project_id"])
        self.assertEqual("codex-laptop", created.json()["created_by"])
        attempted_override = self.client.post(
            "/mcp/v1/tasks",
            headers=self.headers,
            json={**body, "project_id": "foreign-project", "actor_id": "forged"},
        )
        self.assertEqual(422, attempted_override.status_code)

        self.client.post(
            "/v1/tasks",
            headers={"X-Brain-Service-Key": "service-test-key"},
            json={
                "project_id": "foreign-project",
                "actor_id": "service",
                "title": "Foreign task",
                "objective": "Must remain outside the device scope.",
            },
        )
        listed = self.client.get("/mcp/v1/tasks", headers=self.headers).json()["items"]
        self.assertEqual(["schlenker"], sorted({item["project_id"] for item in listed}))

        credential_id = self.token.split(".", 1)[0]
        app.state.ledger.revoke_agent_credential(credential_id, "test-admin")
        self.assertEqual(401, self.client.get("/mcp/v1/tasks", headers=self.headers).status_code)

    def test_scope_is_enforced_server_side(self) -> None:
        _, read_token = issue_agent_credential(
            app.state.ledger,
            project_id="schlenker",
            actor_id="read-only",
            label="Read only",
            scopes=frozenset({"tasks:read"}),
        )
        headers = {"Authorization": f"Bearer {read_token}"}
        self.assertEqual(200, self.client.get("/mcp/v1/tasks", headers=headers).status_code)
        self.assertEqual(
            403,
            self.client.post(
                "/mcp/v1/tasks",
                headers=headers,
                json={"title": "Denied task", "objective": "Must not be created."},
            ).status_code,
        )

    def test_locally_generated_credential_is_registered_by_hash_with_expiry(self) -> None:
        credential_id = str(uuid4())
        token = f"{credential_id}.{secrets.token_urlsafe(32)}"
        expiry = (datetime.now(UTC) + timedelta(days=30)).isoformat()
        record = register_agent_credential(
            app.state.ledger,
            credential_id=credential_id,
            token_sha256=hashlib.sha256(token.encode()).hexdigest(),
            project_id="schlenker",
            actor_id="codex-laptop-expiring",
            label="Expiring synthetic client",
            scopes=frozenset({"tasks:read"}),
            expires_at=expiry,
        )
        self.assertNotIn(token, str(record))
        self.assertEqual(
            200,
            self.client.get(
                "/mcp/v1/tasks", headers={"Authorization": f"Bearer {token}"}
            ).status_code,
        )
        for invalid_expiry in (
            "not-a-timestamp",
            datetime.now().isoformat(),
            (datetime.now(UTC) - timedelta(seconds=1)).isoformat(),
        ):
            with self.subTest(invalid_expiry=invalid_expiry), self.assertRaises(ValueError):
                register_agent_credential(
                    app.state.ledger,
                    credential_id=str(uuid4()),
                    token_sha256="a" * 64,
                    project_id="schlenker",
                    actor_id="invalid-expiry",
                    label="Invalid expiry",
                    scopes=frozenset({"tasks:read"}),
                    expires_at=invalid_expiry,
                )

    def test_checkpoint_review_digest_and_explicit_delivery(self) -> None:
        task = self.client.post(
            "/mcp/v1/tasks",
            headers=self.headers,
            json={"title": "Memory review", "objective": "Verify explicit delivery."},
        ).json()
        checkpoint = self.client.post(
            f"/mcp/v1/tasks/{task['id']}/checkpoints",
            headers=self.headers,
            json={
                "summary": "Synthetic checkpoint is ready.",
                "next_action": "Review and deliver the curated item.",
                "status": "in_progress",
            },
        )
        self.assertEqual(201, checkpoint.status_code)
        item = self.client.get("/mcp/v1/memory/outbox", headers=self.headers).json()["items"][0]
        self.assertNotIn("evidence", item["payload"])
        self.assertEqual(64, len(item["review_digest"]))

        provider = MagicMock()
        provider.deliver.return_value = "memory-receipt"
        app.state.memory_provider = provider
        stale = self.client.post(
            f"/mcp/v1/memory/outbox/{item['id']}/deliver",
            headers=self.headers,
            json={"review_digest": "0" * 64},
        )
        self.assertEqual(409, stale.status_code)
        provider.deliver.assert_not_called()

        delivered = self.client.post(
            f"/mcp/v1/memory/outbox/{item['id']}/deliver",
            headers=self.headers,
            json={"review_digest": item["review_digest"]},
        )
        self.assertEqual(200, delivered.status_code)
        self.assertEqual("delivered", delivered.json()["state"])
        provider.deliver.assert_called_once()


if __name__ == "__main__":
    unittest.main()
