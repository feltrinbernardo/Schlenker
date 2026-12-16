"""HTTP input contracts for the service-authenticated Brain API."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from .domain import EvidenceReference, Sensitivity, TaskStatus


class TaskCreateRequest(BaseModel):
    project_id: str = Field(min_length=1, max_length=128)
    actor_id: str = Field(min_length=1, max_length=128)
    title: str = Field(min_length=3, max_length=240)
    objective: str = Field(min_length=3, max_length=4000)


class MemorySearchRequest(BaseModel):
    project_id: str = Field(min_length=1, max_length=128, pattern=r".*\S.*")
    query: str = Field(min_length=1, max_length=2000, pattern=r".*\S.*")
    limit: int = Field(default=10, ge=1, le=50)


class McpTaskCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=3, max_length=240)
    objective: str = Field(min_length=3, max_length=4000)


class McpWorkItemCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=3, max_length=240)


class McpMemorySearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1, max_length=2000, pattern=r".*\S.*")
    limit: int = Field(default=10, ge=1, le=50)


class McpMemoryDeliverRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    review_digest: str = Field(min_length=64, max_length=64, pattern=r"^[0-9a-f]{64}$")


class WorkItemCreateRequest(BaseModel):
    project_id: str = Field(min_length=1, max_length=128)
    actor_id: str = Field(min_length=1, max_length=128)
    title: str = Field(min_length=3, max_length=240)


class EvidenceReferenceRequest(BaseModel):
    uri: str = Field(min_length=1, max_length=2048)
    digest: str | None = Field(default=None, max_length=128)
    label: str | None = Field(default=None, max_length=240)

    def to_domain(self) -> EvidenceReference:
        return EvidenceReference(uri=self.uri, digest=self.digest, label=self.label)


class CheckpointCreateRequest(BaseModel):
    project_id: str = Field(min_length=1, max_length=128)
    actor_id: str = Field(min_length=1, max_length=128)
    summary: str = Field(min_length=3, max_length=4000)
    next_action: str = Field(min_length=3, max_length=1200)
    status: TaskStatus
    sensitivity: Sensitivity = Sensitivity.INTERNAL
    blocker: str | None = Field(default=None, max_length=1200)
    evidence: list[EvidenceReferenceRequest] = Field(default_factory=list, max_length=32)


class McpCheckpointCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str = Field(min_length=3, max_length=4000)
    next_action: str = Field(min_length=3, max_length=1200)
    status: TaskStatus
    sensitivity: Sensitivity = Sensitivity.INTERNAL
    blocker: str | None = Field(default=None, max_length=1200)
    evidence: list[EvidenceReferenceRequest] = Field(default_factory=list, max_length=32)
