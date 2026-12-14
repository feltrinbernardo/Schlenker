"""Apply versioned FBS Brain database migrations to a configured PostgreSQL URL."""

from __future__ import annotations

import os

from .postgres_ledger import PostgresLedger


def main() -> None:
    database_url = os.environ.get("BRAIN_DATABASE_URL", "").strip()
    if not database_url.startswith(("postgres://", "postgresql://")):
        raise SystemExit("BRAIN_DATABASE_URL must be a PostgreSQL URL")
    PostgresLedger(database_url).bootstrap()
    print("All versioned FBS Brain migrations applied")


if __name__ == "__main__":
    main()
