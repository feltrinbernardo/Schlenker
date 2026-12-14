"""Small, dependency-free domain types used by the Brain ledger."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class TaskStatus(StrEnum):
    PLANNED = "planned"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    READY_FOR_REVIEW = "ready_for_review"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class Sensitivity(StrEnum):
    INTERNAL = "internal"
    RESTRICTED = "restricted"


@dataclass(frozen=True)
class EvidenceReference:
    uri: str
    digest: str | None = None
    label: str | None = None


@dataclass(frozen=True)
class CheckpointInput:
    summary: str
    next_action: str
    status: TaskStatus
    sensitivity: Sensitivity = Sensitivity.INTERNAL
    blocker: str | None = None
    evidence: tuple[EvidenceReference, ...] = ()

    def is_memory_eligible(self) -> bool:
        return self.sensitivity is Sensitivity.INTERNAL
