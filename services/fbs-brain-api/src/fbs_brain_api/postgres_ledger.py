"""PostgreSQL implementation of the FBS Brain canonical ledger."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import psycopg
from psycopg.rows import dict_row

from .domain import CheckpointInput, TaskStatus
from .ledger import LedgerNotFound


def _utc_now() -> datetime:
    return datetime.now(UTC)


class PostgresLedger:
    """Canonical production ledger. Migrations are versioned alongside code."""

    def __init__(self, database_url: str) -> None:
        self._database_url = database_url

    def bootstrap(self) -> None:
        with self._connection() as connection:
            for migration_path in sorted((Path(__file__).parent / "migrations").glob("*.sql")):
                connection.execute(migration_path.read_text(encoding="utf-8"))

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
                """INSERT INTO tasks (id, project_id, title, objective, status, created_by,
                   created_at, updated_at) VALUES (%(id)s, %(project_id)s, %(title)s,
                   %(objective)s, %(status)s, %(created_by)s, %(created_at)s, %(updated_at)s)""",
                task,
            )
            self._audit(connection, project_id, actor_id, "task.created", task_id, task)
        return self._json_safe(task)

    def list_tasks(self, project_id: str) -> list[dict[str, object]]:
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT * FROM tasks WHERE project_id = %s ORDER BY updated_at DESC", (project_id,)
            ).fetchall()
        return [self._json_safe(row) for row in rows]

    def get_task(self, project_id: str, task_id: str) -> dict[str, object]:
        with self._connection() as connection:
            task = self._task_exists(connection, project_id, task_id)
            work_items = connection.execute(
                "SELECT * FROM work_items WHERE task_id = %s ORDER BY created_at", (task_id,)
            ).fetchall()
            checkpoints = connection.execute(
                "SELECT * FROM checkpoints WHERE task_id = %s ORDER BY created_at DESC", (task_id,)
            ).fetchall()
        result = self._json_safe(task)
        result["work_items"] = [self._json_safe(row) for row in work_items]
        result["checkpoints"] = [self._checkpoint_row(row) for row in checkpoints]
        return result

    def create_work_item(
        self, *, project_id: str, task_id: str, actor_id: str, title: str
    ) -> dict[str, object]:
        item = {
            "id": str(uuid4()),
            "task_id": task_id,
            "project_id": project_id,
            "title": title,
            "status": TaskStatus.PLANNED.value,
            "created_by": actor_id,
            "created_at": _utc_now(),
            "updated_at": _utc_now(),
        }
        with self._connection() as connection:
            self._task_exists(connection, project_id, task_id)
            connection.execute(
                """INSERT INTO work_items (id, task_id, project_id, title, status, created_by,
                   created_at, updated_at) VALUES (%(id)s, %(task_id)s, %(project_id)s,
                   %(title)s, %(status)s, %(created_by)s, %(created_at)s, %(updated_at)s)""",
                item,
            )
            self._audit(connection, project_id, actor_id, "work_item.created", str(item["id"]), item)
        return self._json_safe(item)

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
                """INSERT INTO checkpoints (id, task_id, project_id, actor_id, summary,
                   next_action, blocker, status, sensitivity, evidence_json, created_at)
                   VALUES (%(id)s, %(task_id)s, %(project_id)s, %(actor_id)s, %(summary)s,
                   %(next_action)s, %(blocker)s, %(status)s, %(sensitivity)s,
                   %(evidence_json)s::jsonb, %(created_at)s)""",
                record,
            )
            connection.execute(
                "UPDATE tasks SET status = %s, updated_at = %s WHERE id = %s",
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
                       payload_json, state, created_at, delivered_at)
                       VALUES (%s, %s, %s, %s, %s::jsonb, 'pending', %s, NULL)""",
                    (str(uuid4()), checkpoint_id, project_id, task_id, json.dumps(payload, sort_keys=True), now),
                )
        return self._checkpoint_row(record)

    def list_memory_outbox(self, project_id: str) -> list[dict[str, object]]:
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT * FROM memory_outbox WHERE project_id = %s ORDER BY created_at", (project_id,)
            ).fetchall()
        result: list[dict[str, object]] = []
        for row in rows:
            item = self._json_safe(row)
            item["payload"] = self._load_json(item.pop("payload_json"))
            result.append(item)
        return result

    def get_memory_outbox_item(
        self, project_id: str, outbox_id: str
    ) -> dict[str, object]:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM memory_outbox WHERE id = %s AND project_id = %s",
                (outbox_id, project_id),
            ).fetchone()
        if row is None:
            raise LedgerNotFound(outbox_id)
        item = self._json_safe(row)
        item["payload"] = self._load_json(item.pop("payload_json"))
        return item

    def claim_memory_outbox(self, project_id: str, outbox_id: str, actor_id: str) -> None:
        """Commit an exclusive claim before making an external request."""
        with self._connection() as connection:
            changed = connection.execute(
                "UPDATE memory_outbox SET state = 'delivering' "
                "WHERE id = %s AND project_id = %s AND state = 'pending'",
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
                "UPDATE memory_outbox SET state = %s "
                "WHERE id = %s AND project_id = %s AND state = 'delivering'",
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
                "SELECT * FROM memory_outbox WHERE id = %s AND project_id = %s",
                (outbox_id, project_id),
            ).fetchone()
            if row is None:
                raise LedgerNotFound(outbox_id)
            if row["state"] != "delivering":
                raise ValueError("Memory outbox item has no active delivery claim")
            connection.execute(
                """UPDATE memory_outbox SET state = 'delivered', delivered_at = %s,
                   delivered_reference = %s WHERE id = %s""",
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
                   VALUES (%(id)s, %(token_sha256)s, %(project_id)s, %(actor_id)s,
                    %(label)s, %(scopes_json)s::jsonb, %(created_at)s,
                    %(expires_at)s, %(revoked_at)s)""",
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
                "SELECT * FROM agent_credentials WHERE id = %s", (credential_id,)
            ).fetchone()
        if row is None:
            raise LedgerNotFound(credential_id)
        return self._credential_row(row)

    def revoke_agent_credential(self, credential_id: str, revoked_by: str) -> None:
        now = _utc_now()
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM agent_credentials WHERE id = %s", (credential_id,)
            ).fetchone()
            if row is None:
                raise LedgerNotFound(credential_id)
            connection.execute(
                "UPDATE agent_credentials SET revoked_at = %s WHERE id = %s AND revoked_at IS NULL",
                (now, credential_id),
            )
            self._audit(
                connection,
                str(row["project_id"]),
                revoked_by,
                "agent_credential.revoked",
                credential_id,
                {},
            )

    def _connection(self) -> psycopg.Connection:
        return psycopg.connect(self._database_url, row_factory=dict_row)

    @classmethod
    def _checkpoint_row(cls, row: dict[str, object]) -> dict[str, object]:
        record = cls._json_safe(row)
        record["evidence"] = cls._load_json(record.pop("evidence_json"))
        return record

    @classmethod
    def _credential_row(cls, row: dict[str, object]) -> dict[str, object]:
        record = cls._json_safe(row)
        record["scopes"] = cls._load_json(record.pop("scopes_json"))
        return record

    @staticmethod
    def _load_json(value: object) -> object:
        return json.loads(value) if isinstance(value, str) else value

    @staticmethod
    def _json_safe(record: dict[str, object]) -> dict[str, object]:
        return {
            key: value.isoformat() if isinstance(value, datetime) else value
            for key, value in dict(record).items()
        }

    @staticmethod
    def _audit(
        connection: psycopg.Connection,
        project_id: str,
        actor_id: str,
        event_type: str,
        entity_id: str,
        detail: dict[str, object],
    ) -> None:
        safe_detail = {
            key: value.isoformat() if isinstance(value, datetime) else value
            for key, value in detail.items()
        }
        connection.execute(
            """INSERT INTO audit_events (id, project_id, actor_id, event_type, entity_id,
               created_at, detail_json) VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb)""",
            (str(uuid4()), project_id, actor_id, event_type, entity_id, _utc_now(), json.dumps(safe_detail, sort_keys=True)),
        )

    @staticmethod
    def _task_exists(
        connection: psycopg.Connection, project_id: str, task_id: str
    ) -> dict[str, object]:
        task = connection.execute(
            "SELECT * FROM tasks WHERE id = %s AND project_id = %s", (task_id, project_id)
        ).fetchone()
        if task is None:
            raise LedgerNotFound(task_id)
        return task
