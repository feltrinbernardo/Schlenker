from __future__ import annotations

import os
import unittest
import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from pathlib import Path
from unittest.mock import patch

from fbs_brain_api.app import _create_ledger
from fbs_brain_api.ledger import SqliteLedger
from fbs_brain_api.agent_access import authenticate_agent_token, register_agent_credential


class PostgresContractTests(unittest.TestCase):
    def test_migration_declares_all_canonical_ledger_tables(self) -> None:
        migration = (
            Path(__file__).parents[1] / "src" / "fbs_brain_api" / "migrations" / "0001_ledger.sql"
        ).read_text(encoding="utf-8")

        for table_name in ("tasks", "work_items", "checkpoints", "memory_outbox", "audit_events"):
            self.assertIn(f"CREATE TABLE IF NOT EXISTS {table_name}", migration)

        access_migration = (
            Path(__file__).parents[1]
            / "src"
            / "fbs_brain_api"
            / "migrations"
            / "0003_agent_credentials.sql"
        ).read_text(encoding="utf-8")
        self.assertIn("CREATE TABLE IF NOT EXISTS agent_credentials", access_migration)
        self.assertIn("token_sha256 TEXT NOT NULL UNIQUE", access_migration)
        self.assertIn("project_id TEXT NOT NULL", access_migration)
        self.assertIn("revoked_at TIMESTAMPTZ", access_migration)

    def test_production_refuses_sqlite_fallback(self) -> None:
        with patch.dict(os.environ, {"BRAIN_ENVIRONMENT": "production"}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "BRAIN_DATABASE_URL"):
                _create_ledger()

    def test_development_uses_sqlite_when_no_cloud_url_is_configured(self) -> None:
        with patch.dict(os.environ, {"BRAIN_ENVIRONMENT": "development"}, clear=True):
            self.assertIsInstance(_create_ledger(), SqliteLedger)


@unittest.skipUnless(
    os.environ.get("BRAIN_TEST_POSTGRES_URL"), "isolated PostgreSQL test URL not supplied"
)
class PostgresUpgradeTests(unittest.TestCase):
    def setUp(self) -> None:
        import psycopg
        from psycopg import sql
        from psycopg.conninfo import make_conninfo

        self.psycopg = psycopg
        self.sql = sql
        self.url = os.environ["BRAIN_TEST_POSTGRES_URL"]
        self.schema = "credential_upgrade_" + uuid.uuid4().hex
        with psycopg.connect(self.url, autocommit=True) as connection:
            connection.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(self.schema)))
        self.addCleanup(self._drop_schema)
        self.scoped_url = make_conninfo(self.url, options=f"-c search_path={self.schema}")

    def _drop_schema(self) -> None:
        with self.psycopg.connect(self.url, autocommit=True) as connection:
            connection.execute(
                self.sql.SQL("DROP SCHEMA {} CASCADE").format(
                    self.sql.Identifier(self.schema)
                )
            )

    def test_upgrade_preserves_rows_and_supports_register_auth_revoke(self) -> None:
        from fbs_brain_api.postgres_ledger import PostgresLedger

        migrations = Path(__file__).parents[1] / "src" / "fbs_brain_api" / "migrations"
        with self.psycopg.connect(self.scoped_url, autocommit=True) as connection:
            connection.execute((migrations / "0001_ledger.sql").read_text(encoding="utf-8"))
            connection.execute((migrations / "0002_memory_delivery.sql").read_text(encoding="utf-8"))
            connection.execute(
                """INSERT INTO tasks
                   (id, project_id, title, objective, status, created_by, created_at, updated_at)
                   VALUES (%s, %s, %s, %s, %s, %s, NOW(), NOW())""",
                ("existing-task", "schlenker", "Existing task", "Survive upgrade", "planned", "test"),
            )
            connection.execute((migrations / "0003_agent_credentials.sql").read_text(encoding="utf-8"))
            self.assertEqual(
                "Existing task",
                connection.execute("SELECT title FROM tasks WHERE id = 'existing-task'").fetchone()[0],
            )

        ledger = PostgresLedger(self.scoped_url)
        credential_id = str(uuid.uuid4())
        token = f"{credential_id}.{secrets.token_urlsafe(32)}"
        register_agent_credential(
            ledger,
            credential_id=credential_id,
            token_sha256=hashlib.sha256(token.encode()).hexdigest(),
            project_id="schlenker",
            actor_id="postgres-test",
            label="PostgreSQL upgrade test",
            scopes=frozenset({"tasks:read"}),
            expires_at=(datetime.now(UTC) + timedelta(days=1)).isoformat(),
        )
        identity = authenticate_agent_token(ledger, token)
        self.assertEqual("schlenker", identity.project_id)
        ledger.revoke_agent_credential(credential_id, "postgres-test-admin")
        with self.assertRaises(PermissionError):
            authenticate_agent_token(ledger, token)


if __name__ == "__main__":
    unittest.main()
