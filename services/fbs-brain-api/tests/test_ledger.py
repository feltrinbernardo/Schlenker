from __future__ import annotations

import tempfile
import unittest

from pathlib import Path

from fbs_brain_api.domain import CheckpointInput, EvidenceReference, Sensitivity, TaskStatus
from fbs_brain_api.ledger import SqliteLedger


class SqliteLedgerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_directory = tempfile.TemporaryDirectory()
        self.ledger = SqliteLedger(str(Path(self.temp_directory.name) / "brain.db"))
        self.ledger.bootstrap()
        self.project_id = "fbs-schlenker"

    def tearDown(self) -> None:
        self.temp_directory.cleanup()

    def test_checkpoint_updates_task_and_queues_curated_memory(self) -> None:
        task = self.ledger.create_task(
            project_id=self.project_id,
            actor_id="coordinator",
            title="Implement safety blocks",
            objective="Deliver reviewable offline changes.",
        )
        checkpoint = self.ledger.append_checkpoint(
            project_id=self.project_id,
            task_id=str(task["id"]),
            actor_id="coordinator",
            checkpoint=CheckpointInput(
                summary="Four work items are verified offline.",
                next_action="Review the fifth work item.",
                status=TaskStatus.IN_PROGRESS,
                evidence=(EvidenceReference(uri="runs/demo/report.md", digest="abc"),),
            ),
        )

        task_after = self.ledger.get_task(self.project_id, str(task["id"]))
        outbox = self.ledger.list_memory_outbox(self.project_id)

        self.assertEqual("in_progress", task_after["status"])
        self.assertEqual("runs/demo/report.md", checkpoint["evidence"][0]["uri"])
        self.assertEqual(1, len(outbox))
        self.assertEqual(str(checkpoint["id"]), outbox[0]["checkpoint_id"])
        self.assertNotIn("evidence", outbox[0]["payload"])

    def test_restricted_checkpoint_is_not_queued_for_memory(self) -> None:
        task = self.ledger.create_task(
            project_id=self.project_id,
            actor_id="coordinator",
            title="Investigate issue",
            objective="Produce a safe handoff.",
        )
        self.ledger.append_checkpoint(
            project_id=self.project_id,
            task_id=str(task["id"]),
            actor_id="coordinator",
            checkpoint=CheckpointInput(
                summary="Restricted operational detail recorded in the ledger.",
                next_action="Obtain a redacted summary.",
                status=TaskStatus.BLOCKED,
                sensitivity=Sensitivity.RESTRICTED,
            ),
        )

        self.assertEqual([], self.ledger.list_memory_outbox(self.project_id))

    def test_project_scope_hides_foreign_task(self) -> None:
        task = self.ledger.create_task(
            project_id=self.project_id,
            actor_id="coordinator",
            title="Scoped task",
            objective="Keep projects isolated.",
        )

        self.assertEqual([], self.ledger.list_tasks("other-project"))
        with self.assertRaises(LookupError):
            self.ledger.get_task("other-project", str(task["id"]))


if __name__ == "__main__":
    unittest.main()
