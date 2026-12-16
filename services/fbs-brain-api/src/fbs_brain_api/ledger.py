"""Transactional local ledger used for development and contract verification."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from .domain import CheckpointInput, TaskStatus


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


class LedgerNotFound(LookupError):
    """Raised when a requested ledger record does not exist in its project."""


class SqliteLedger:
    """SQLite-backed development ledger; production must use PostgreSQL."""

    def __init__(self, database_path: str) -> None:
        self._path = database_path

    def bootstrap(self) -> None:
        if self._path != ":memory:":
            Path(self._path).parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as connection:
            connection.executescript(
                """
                PRAGMA foreign_keys = ON;
                CREATE TABLE IF NOT EXISTS tasks (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    objective TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_by TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS work_items (
                    id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL REFERENCES tasks(id),
                    project_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_by TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS checkpoints (
                    id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL REFERENCES tasks(id),
                    project_id TEXT NOT NULL,
                    actor_id TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    next_action TEXT NOT NULL,
                    blocker TEXT,
                    status TEXT NOT NULL,
                    sensitivity TEXT NOT NULL,
                    evidence_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS memory_outbox (
                    id TEXT PRIMARY KEY,
                    checkpoint_id TEXT NOT NULL UNIQUE REFERENCES checkpoints(id),
                    project_id TEXT NOT NULL,
                    task_id TEXT NOT NULL REFERENCES tasks(id),
                    payload_json TEXT NOT NULL,
                    state TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    delivered_at TEXT,
                    delivered_reference TEXT
                );
                CREATE TABLE IF NOT EXISTS audit_events (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    actor_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    entity_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    detail_json TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS agent_credentials (
                    id TEXT PRIMARY KEY,
                    token_sha256 TEXT NOT NULL UNIQUE,
                    project_id TEXT NOT NULL,
                    actor_id TEXT NOT NULL,
                    label TEXT NOT NULL,
                    scopes_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    expires_at TEXT,
                    revoked_at TEXT
                );
                CREATE INDEX IF NOT EXISTS tasks_project_updated
                    ON tasks(project_id, updated_at DESC);
                CREATE INDEX IF NOT EXISTS outbox_project_state
                    ON memory_outbox(project_id, state, created_at);
                CREATE INDEX IF NOT EXISTS agent_credentials_project
                    ON agent_credentials(project_id, revoked_at, created_at);
                """
            )

    def create_task(
        self, *, project_id: str, actor_id: str, title: str, objective: str
    ) -> dict[str, object]:
        task_id = str(uuid4())
        now = _utc_now()
        task = {
            "id": task_id,
            "project_id": project_id,
            "title": title,
            "objective": objective,
            "status": TaskStatus.PLANNED.value,
            "created_by": actor_id,
            "created_at": now,
            "updated_at": now,
        }
        with self._connection() as connection:
            connection.execute(
                """INSERT INTO tasks VALUES (:id, :project_id, :title, :objective,
                   :status, :created_by, :created_at, :updated_at)""",
                task,
            )
            self._audit(connection, project_id, actor_id, "task.created", task_id, task)
        return task

    def list_tasks(self, project_id: str) -> list[dict[str, object]]:
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT * FROM tasks WHERE project_id = ? ORDER BY updated_at DESC", (project_id,)
            ).fetchall()
        return [dict(row) for row in rows]

    def get_task(self, project_id: str, task_id: str) -> dict[str, object]:
        with self._connection() as connection:
            task = connection.execute(
                "SELECT * FROM tasks WHERE id = ? AND project_id = ?", (task_id, project_id)
            ).fetchone()
            if task is None:
                raise LedgerNotFound(task_id)
            work_items = connection.execute(
                "SELECT * FROM work_items WHERE task_id = ? ORDER BY created_at", (task_id,)
            ).fetchall()
            checkpoints = connection.execute(
                "SELECT * FROM checkpoints WHERE task_id = ? ORDER BY created_at DESC", (task_id,)
            ).fetchall()
        result = dict(task)
        result["work_items"] = [dict(row) for row in work_items]
        result["checkpoints"] = [self._checkpoint_row(row) for row in checkpoints]
        return result

    def create_work_item(
        self, *, project_id: str, task_id: str, actor_id: str, title: str
    ) -> dict[str, object]:
        work_item_id = str(uuid4())
        now = _utc_now()
        item = {
            "id": work_item_id,
            "task_id": task_id,
            "project_id": project_id,
            "title": title,
            "status": TaskStatus.PLANNED.value,
            "created_by": actor_id,
            "created_at": now,
            "updated_at": now,
        }
        with self._connection() as connection:
            self._task_exists(connection, project_id, task_id)
            connection.execute(
                """INSERT INTO work_items VALUES (:id, :task_id, :project_id, :title,
                   :status, :created_by, :created_at, :updated_at)""",
                item,
            )
            self._audit(connection, project_id, actor_id, "work_item.created", work_item_id, item)
        return item

    def append_checkpoint(
        self,
        *,
        project_id: str,
        task_id: str,
        actor_id: str,
        checkpoint: CheckpointInput,
    ) -> dict[str, object]:
        checkpoint_id = str(uuid4())
        now = _utc_now()
        evidence = [reference.__dict__ for reference in checkpoint.evidence]
        record = {
            "id": checkpoint_id,
            "task_id": task_id,
            "project_id": project_id,
            "actor_id": actor_id,
            "summary": checkpoint.summary,
            "next_action": checkpoint.next_action,
            "blocker": checkpoint.blocker,
            "status": checkpoint.status.value,
            "sensitivity": checkpoint.sensitivity.value,
            "evidence_json": json.dumps(evidence, sort_keys=True),
            "created_at": now,
        }
        with self._connection() as connection:
            task = self._task_exists(connection, project_id, task_id)
            connection.execute(
                """INSERT INTO checkpoints VALUES (:id, :task_id, :project_id, :actor_id,
                   :summary, :next_action, :blocker, :status, :sensitivity, :evidence_json,
                   :created_at)""",
                record,
            )
            connection.execute(
                "UPDATE tasks SET status = ?, updated_at = ? WHERE id = ?",
                (checkpoint.status.value, now, task_id),
            )
            self._audit(connection, project_id, actor_id, "checkpoint.appended", checkpoint_id, record)
            if checkpoint.is_memory_eligible():
                payload = {
                    "canonical_checkpoint_id": checkpoint_id,
                    "project_id": project_id,
                    "task_id": task_id,
                    "task_title": task["title"],
                    "summary": checkpoint.summary,
                    "blocker": checkpoint.blocker,
                    "next_action": checkpoint.next_action,
                }
                connection.execute(
                    """INSERT INTO memory_outbox (id, checkpoint_id, project_id, task_id,
                       payload_json, state, created_at, delivered_at, delivered_reference)
                       VALUES (?, ?, ?, ?, ?, 'pending', ?, NULL, NULL)""",
                    (
                        str(uuid4()),
                        checkpoint_id,
                        project_id,
                        task_id,
                        json.dumps(payload, sort_keys=True),
                        now,
                    ),
                )
        return self._checkpoint_row(record)

    def list_memory_outbox(self, project_id: str) -> list[dict[str, object]]:
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT * FROM memory_outbox WHERE project_id = ? ORDER BY created_at", (project_id,)
            ).fetchall()
        result: list[dict[str, object]] = []
        for row in rows:
            item = dict(row)
            item["payload"] = json.loads(item.pop("payload_json"))
            result.append(item)
        return result

    def get_memory_outbox_item(
        self, project_id: str, outbox_id: str
    ) -> dict[str, object]:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM memory_outbox WHERE id = ? AND project_id = ?",
                (outbox_id, project_id),
            ).fetchone()
        if row is None:
            raise LedgerNotFound(outbox_id)
        item = dict(row)
        item["payload"] = json.loads(item.pop("payload_json"))
        return item

    def claim_memory_outbox(self, project_id: str, outbox_id: str, actor_id: str) -> None:
        """Commit an exclusive claim before making an external request."""
        with self._connection() as connection:
            changed = connection.execute(
                "UPDATE memory_outbox SET state = 'delivering' "
                "WHERE id = ? AND project_id = ? AND state = 'pending'",
                (outbox_id, project_id),
            ).rowcount
            if changed != 1:
                raise ValueError("Memory outbox item is not pending; do not replay delivery")
            self._audit(connection, project_id, actor_id, "memory.delivery_started", outbox_id, {})

    def record_memory_delivery_failure(
        self, project_id: str, outbox_id: str, actor_id: str, *, retry_safe: bool
    ) -> None:
        state = "pending" if retry_safe else "delivery_unknown"
        with self._connection() as connection:
            connection.execute(
                "UPDATE memory_outbox SET state = ? "
                "WHERE id = ? AND project_id = ? AND state = 'delivering'",
                (state, outbox_id, project_id),
            )
            self._audit(connection, project_id, actor_id, "memory.delivery_failed", outbox_id,
                        {"state": state, "retry_safe": retry_safe})

    def mark_memory_outbox_delivered(
        self,
        *,
        project_id: str,
        outbox_id: str,
        actor_id: str,
        provider_reference: str | None,
    ) -> dict[str, object]:
        now = _utc_now()
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM memory_outbox WHERE id = ? AND project_id = ?",
                (outbox_id, project_id),
            ).fetchone()
            if row is None:
                raise LedgerNotFound(outbox_id)
            if row["state"] != "delivering":
                raise ValueError("Memory outbox item has no active delivery claim")
            connection.execute(
                """UPDATE memory_outbox SET state = 'delivered', delivered_at = ?,
                   delivered_reference = ? WHERE id = ?""",
                (now, provider_reference, outbox_id),
            )
            self._audit(
                connection,
                project_id,
                actor_id,
                "memory.delivered",
                outbox_id,
                {"provider_reference": provider_reference, "delivered_at": now},
            )
        return self.get_memory_outbox_item(project_id, outbox_id)

    def create_agent_credential(
        self,
        *,
        credential_id: str,
        token_sha256: str,
        project_id: str,
        actor_id: str,
        label: str,
        scopes: list[str],
        expires_at: str | None,
    ) -> dict[str, object]:
        record = {
            "id": credential_id,
            "token_sha256": token_sha256,
            "project_id": project_id,
            "actor_id": actor_id,
            "label": label,
            "scopes_json": json.dumps(scopes, separators=(",", ":"), sort_keys=True),
            "created_at": _utc_now(),
            "expires_at": expires_at,
            "revoked_at": None,
        }
        with self._connection() as connection:
            connection.execute(
                """INSERT INTO agent_credentials
                   (id, token_sha256, project_id, actor_id, label, scopes_json,
                    created_at, expires_at, revoked_at)
                   VALUES (:id, :token_sha256, :project_id, :actor_id, :label,
                    :scopes_json, :created_at, :expires_at, :revoked_at)""",
                record,
            )
            self._audit(
                connection,
                project_id,
                actor_id,
                "agent_credential.created",
                credential_id,
                {"label": label, "scopes": scopes, "expires_at": expires_at},
            )
        return self._credential_row(record)

    def get_agent_credential(self, credential_id: str) -> dict[str, object]:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM agent_credentials WHERE id = ?", (credential_id,)
            ).fetchone()
        if row is None:
            raise LedgerNotFound(credential_id)
        return self._credential_row(row)

    def revoke_agent_credential(self, credential_id: str, revoked_by: str) -> None:
        now = _utc_now()
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM agent_credentials WHERE id = ?", (credential_id,)
            ).fetchone()
            if row is None:
                raise LedgerNotFound(credential_id)
            connection.execute(
                "UPDATE agent_credentials SET revoked_at = ? WHERE id = ? AND revoked_at IS NULL",
                (now, credential_id),
            )
            self._audit(
                connection,
                row["project_id"],
                revoked_by,
                "agent_credential.revoked",
                credential_id,
                {},
            )

    @contextmanager
    def _connection(self):
        connection = sqlite3.connect(self._path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def _checkpoint_row(row: sqlite3.Row | dict[str, object]) -> dict[str, object]:
        record = dict(row)
        record["evidence"] = json.loads(record.pop("evidence_json"))
        return record

    @staticmethod
    def _credential_row(row: sqlite3.Row | dict[str, object]) -> dict[str, object]:
        record = dict(row)
        record["scopes"] = json.loads(record.pop("scopes_json"))
        return record

    @staticmethod
    def _audit(
        connection: sqlite3.Connection,
        project_id: str,
        actor_id: str,
        event_type: str,
        entity_id: str,
        detail: dict[str, object],
    ) -> None:
        connection.execute(
            "INSERT INTO audit_events VALUES (?, ?, ?, ?, ?, ?, ?)",
            (str(uuid4()), project_id, actor_id, event_type, entity_id, _utc_now(), json.dumps(detail, sort_keys=True)),
        )

    @staticmethod
    def _task_exists(
        connection: sqlite3.Connection, project_id: str, task_id: str
    ) -> sqlite3.Row:
        task = connection.execute(
            "SELECT * FROM tasks WHERE id = ? AND project_id = ?", (task_id, project_id)
        ).fetchone()
        if task is None:
            raise LedgerNotFound(task_id)
        return task
