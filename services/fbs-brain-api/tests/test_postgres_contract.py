from __future__ import annotations

import os
import unittest

from pathlib import Path
from unittest.mock import patch

from fbs_brain_api.app import _create_ledger
from fbs_brain_api.ledger import SqliteLedger


class PostgresContractTests(unittest.TestCase):
    def test_migration_declares_all_canonical_ledger_tables(self) -> None:
        migration = (
            Path(__file__).parents[1] / "src" / "fbs_brain_api" / "migrations" / "0001_ledger.sql"
        ).read_text(encoding="utf-8")

        for table_name in ("tasks", "work_items", "checkpoints", "memory_outbox", "audit_events"):
            self.assertIn(f"CREATE TABLE IF NOT EXISTS {table_name}", migration)

    def test_production_refuses_sqlite_fallback(self) -> None:
        with patch.dict(os.environ, {"BRAIN_ENVIRONMENT": "production"}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "BRAIN_DATABASE_URL"):
                _create_ledger()

    def test_development_uses_sqlite_when_no_cloud_url_is_configured(self) -> None:
        with patch.dict(os.environ, {"BRAIN_ENVIRONMENT": "development"}, clear=True):
            self.assertIsInstance(_create_ledger(), SqliteLedger)


if __name__ == "__main__":
    unittest.main()
