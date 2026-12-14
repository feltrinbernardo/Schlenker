"""FastAPI boundary for the FBS Brain local foundation."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from hmac import compare_digest

from fastapi import FastAPI, HTTPException, Query, Request

from .agent_access import (
    AgentAccessError,
    AgentIdentity,
    authenticate_agent_token,
    outbox_review_digest,
    require_scope,
)
from .domain import CheckpointInput
from .ledger import LedgerNotFound, SqliteLedger
from .memory import DisabledMemoryProvider, Mem0Provider, MemoryDeliveryError, MemoryProvider
from .postgres_ledger import PostgresLedger
from .schemas import (
    CheckpointCreateRequest,
    McpCheckpointCreateRequest,
    McpMemoryDeliverRequest,
    McpMemorySearchRequest,
    McpTaskCreateRequest,
    McpWorkItemCreateRequest,
    MemorySearchRequest,
    TaskCreateRequest,
    WorkItemCreateRequest,
)


def _database_path() -> str:
    return os.environ.get("BRAIN_SQLITE_PATH", "/tmp/fbs-brain.db")


def _create_ledger() -> SqliteLedger | PostgresLedger:
    database_url = os.environ.get("BRAIN_DATABASE_URL", "").strip()
    if database_url.startswith(("postgres://", "postgresql://")):
        return PostgresLedger(database_url)
    if os.environ.get("BRAIN_ENVIRONMENT", "development") == "production":
        raise RuntimeError("BRAIN_DATABASE_URL is required in production")
    return SqliteLedger(_database_path())


def _create_memory_provider() -> MemoryProvider:
    provider = os.environ.get("MEMORY_PROVIDER", "disabled").strip().lower()
    if provider == "disabled":
        return DisabledMemoryProvider()
    if provider == "mem0":
        api_key = os.environ.get("MEM0_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError("MEM0_API_KEY is required when MEMORY_PROVIDER=mem0")
        return Mem0Provider(
            api_key=api_key,
            endpoint=os.environ.get(
                "MEM0_API_BASE_URL", "https://api.mem0.ai/v3/memories/add/"
            ).strip(),
            search_endpoint=os.environ.get(
                "MEM0_SEARCH_URL", "https://api.mem0.ai/v3/memories/search/"
            ).strip(),
        )
    raise RuntimeError("MEMORY_PROVIDER must be 'disabled' or 'mem0'")


def _service_api_key() -> str | None:
    key = os.environ.get("BRAIN_SERVICE_API_KEY", "").strip()
    if key:
        return key
    if os.environ.get("BRAIN_ENVIRONMENT", "").strip().lower() == "production":
        raise RuntimeError("BRAIN_SERVICE_API_KEY is required in production")
    return None


@asynccontextmanager
async def lifespan(application: FastAPI):
    ledger = _create_ledger()
    ledger.bootstrap()
    application.state.ledger = ledger
    application.state.memory_provider = _create_memory_provider()
    application.state.service_api_key = _service_api_key()
    yield


app = FastAPI(
    title="FBS Brain API",
    version="0.1.0",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
    lifespan=lifespan,
)


def _ledger(request: Request) -> SqliteLedger | PostgresLedger:
    expected_key = request.app.state.service_api_key
    if expected_key and not compare_digest(
        request.headers.get("X-Brain-Service-Key", ""), expected_key
    ):
        raise HTTPException(status_code=401, detail="Valid service authentication is required")
    return request.app.state.ledger


def _memory_provider(request: Request) -> MemoryProvider:
    return request.app.state.memory_provider


def _agent_ledger(
    request: Request, required_scope: str
) -> tuple[SqliteLedger | PostgresLedger, AgentIdentity]:
    authorization = request.headers.get("Authorization", "")
    scheme, separator, token = authorization.partition(" ")
    if not separator or scheme.lower() != "bearer" or not token:
        raise HTTPException(status_code=401, detail="Valid agent authentication is required")
    ledger = request.app.state.ledger
    try:
        identity = authenticate_agent_token(ledger, token)
    except AgentAccessError as error:
        raise HTTPException(status_code=401, detail=str(error)) from None
    try:
        require_scope(identity, required_scope)
    except AgentAccessError as error:
        raise HTTPException(status_code=403, detail=str(error)) from None
    return ledger, identity


def _checkpoint(payload: CheckpointCreateRequest | McpCheckpointCreateRequest) -> CheckpointInput:
    return CheckpointInput(
        summary=payload.summary,
        next_action=payload.next_action,
        status=payload.status,
        sensitivity=payload.sensitivity,
        blocker=payload.blocker,
        evidence=tuple(item.to_domain() for item in payload.evidence),
    )


def _deliver_memory(
    request: Request,
    ledger: SqliteLedger | PostgresLedger,
    *,
    project_id: str,
    actor_id: str,
    outbox_id: str,
) -> dict[str, object]:
    item = ledger.get_memory_outbox_item(project_id, outbox_id)
    if item["state"] == "delivered":
        return item
    ledger.claim_memory_outbox(project_id, outbox_id, actor_id)
    try:
        provider_reference = _memory_provider(request).deliver(item["payload"])
        if not provider_reference:
            raise MemoryDeliveryError("Provider did not confirm memory storage")
    except MemoryDeliveryError as error:
        ledger.record_memory_delivery_failure(
            project_id, outbox_id, actor_id, retry_safe=error.retry_safe
        )
        raise
    return ledger.mark_memory_outbox_delivered(
        project_id=project_id,
        outbox_id=outbox_id,
        actor_id=actor_id,
        provider_reference=provider_reference,
    )


def _search_memory(
    request: Request,
    ledger: SqliteLedger | PostgresLedger,
    *,
    project_id: str,
    query: str,
    limit: int,
) -> dict[str, object]:
    try:
        candidates = _memory_provider(request).search(project_id, query, limit)
    except MemoryDeliveryError:
        raise HTTPException(
            status_code=503, detail="Semantic-memory search is unavailable"
        ) from None

    delivered = {
        item["checkpoint_id"]: item
        for item in ledger.list_memory_outbox(project_id)
        if item["state"] == "delivered" and item["delivered_reference"]
    }
    items = []
    seen = set()
    for candidate in candidates:
        metadata = candidate.get("metadata")
        if not isinstance(metadata, dict):
            continue
        checkpoint_id = metadata.get("canonical_checkpoint_id")
        if not isinstance(checkpoint_id, str) or checkpoint_id in seen:
            continue
        delivery = delivered.get(checkpoint_id)
        if (
            delivery is None
            or metadata.get("project_id") != project_id
            or metadata.get("task_id") != delivery["task_id"]
            or metadata.get("source") != "fbs-brain-curated-outbox"
            or candidate.get("user_id") != f"fbs-project:{project_id}"
            or candidate.get("id") != delivery["delivered_reference"]
        ):
            continue
        try:
            task = ledger.get_task(project_id, delivery["task_id"])
        except LedgerNotFound:
            continue
        checkpoint = next(
            (cp for cp in task["checkpoints"] if cp["id"] == checkpoint_id), None
        )
        if checkpoint is None or checkpoint["sensitivity"] != "internal":
            continue
        seen.add(checkpoint_id)
        items.append(
            {
                "task_id": task["id"],
                "task_title": task["title"],
                "current_task_status": task["status"],
                "task_updated_at": task["updated_at"],
                "checkpoint": checkpoint,
            }
        )
    return {
        "items": items,
        "source": "canonical_ledger",
        "retrieval": "mem0",
        "discarded_candidates": len(candidates) - len(items),
    }


@app.get("/healthz")
async def healthz():
    return {"status": "ok", "service": "fbs-brain-api"}


@app.get("/readyz")
async def readyz(request: Request):
    request.app.state.ledger.list_tasks("__readiness_probe__")
    return {"status": "ready", "service": "fbs-brain-api"}


@app.post("/v1/tasks", status_code=201)
async def create_task(payload: TaskCreateRequest, request: Request):
    return _ledger(request).create_task(**payload.model_dump())


@app.get("/v1/tasks")
async def list_tasks(request: Request, project_id: str = Query(min_length=1)):
    return {"items": _ledger(request).list_tasks(project_id)}


@app.get("/v1/tasks/{task_id}")
async def get_task(task_id: str, request: Request, project_id: str = Query(min_length=1)):
    try:
        return _ledger(request).get_task(project_id, task_id)
    except LedgerNotFound:
        raise HTTPException(status_code=404, detail="Task does not exist in this project") from None


@app.post("/v1/tasks/{task_id}/work-items", status_code=201)
async def create_work_item(task_id: str, payload: WorkItemCreateRequest, request: Request):
    try:
        return _ledger(request).create_work_item(task_id=task_id, **payload.model_dump())
    except LedgerNotFound:
        raise HTTPException(status_code=404, detail="Task does not exist in this project") from None


@app.post("/v1/tasks/{task_id}/checkpoints", status_code=201)
async def append_checkpoint(task_id: str, payload: CheckpointCreateRequest, request: Request):
    try:
        return _ledger(request).append_checkpoint(
            project_id=payload.project_id,
            task_id=task_id,
            actor_id=payload.actor_id,
            checkpoint=_checkpoint(payload),
        )
    except LedgerNotFound:
        raise HTTPException(status_code=404, detail="Task does not exist in this project") from None


@app.get("/v1/memory/outbox")
async def list_memory_outbox(request: Request, project_id: str = Query(min_length=1)):
    return {"items": _ledger(request).list_memory_outbox(project_id)}


@app.post("/v1/memory/outbox/{outbox_id}/deliver")
def deliver_memory_outbox_item(
    outbox_id: str,
    request: Request,
    project_id: str = Query(min_length=1),
    actor_id: str = Query(min_length=1),
):
    try:
        ledger = _ledger(request)
        return _deliver_memory(
            request,
            ledger,
            project_id=project_id,
            actor_id=actor_id,
            outbox_id=outbox_id,
        )
    except LedgerNotFound:
        raise HTTPException(status_code=404, detail="Memory outbox item does not exist") from None
    except MemoryDeliveryError as error:
        raise HTTPException(status_code=503, detail=str(error)) from None
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from None


@app.post("/v1/memory/search")
def search_memory(payload: MemorySearchRequest, request: Request):
    ledger = _ledger(request)
    return _search_memory(
        request,
        ledger,
        project_id=payload.project_id,
        query=payload.query,
        limit=payload.limit,
    )


@app.post("/mcp/v1/tasks", status_code=201)
async def mcp_create_task(payload: McpTaskCreateRequest, request: Request):
    ledger, identity = _agent_ledger(request, "tasks:write")
    return ledger.create_task(
        project_id=identity.project_id,
        actor_id=identity.actor_id,
        **payload.model_dump(),
    )


@app.get("/mcp/v1/tasks")
async def mcp_list_tasks(request: Request):
    ledger, identity = _agent_ledger(request, "tasks:read")
    return {"items": ledger.list_tasks(identity.project_id)}


@app.get("/mcp/v1/tasks/{task_id}")
async def mcp_get_task(task_id: str, request: Request):
    ledger, identity = _agent_ledger(request, "tasks:read")
    try:
        return ledger.get_task(identity.project_id, task_id)
    except LedgerNotFound:
        raise HTTPException(status_code=404, detail="Task does not exist in this project") from None


@app.post("/mcp/v1/tasks/{task_id}/work-items", status_code=201)
async def mcp_create_work_item(
    task_id: str, payload: McpWorkItemCreateRequest, request: Request
):
    ledger, identity = _agent_ledger(request, "tasks:write")
    try:
        return ledger.create_work_item(
            project_id=identity.project_id,
            actor_id=identity.actor_id,
            task_id=task_id,
            **payload.model_dump(),
        )
    except LedgerNotFound:
        raise HTTPException(status_code=404, detail="Task does not exist in this project") from None


@app.post("/mcp/v1/tasks/{task_id}/checkpoints", status_code=201)
async def mcp_append_checkpoint(
    task_id: str, payload: McpCheckpointCreateRequest, request: Request
):
    ledger, identity = _agent_ledger(request, "checkpoints:write")
    try:
        return ledger.append_checkpoint(
            project_id=identity.project_id,
            actor_id=identity.actor_id,
            task_id=task_id,
            checkpoint=_checkpoint(payload),
        )
    except LedgerNotFound:
        raise HTTPException(status_code=404, detail="Task does not exist in this project") from None


@app.get("/mcp/v1/memory/outbox")
async def mcp_list_memory_outbox(request: Request):
    ledger, identity = _agent_ledger(request, "memory:read")
    items = ledger.list_memory_outbox(identity.project_id)
    return {
        "items": [
            {**item, "review_digest": outbox_review_digest(item)} for item in items
        ]
    }


@app.post("/mcp/v1/memory/outbox/{outbox_id}/deliver")
def mcp_deliver_memory_outbox_item(
    outbox_id: str, payload: McpMemoryDeliverRequest, request: Request
):
    ledger, identity = _agent_ledger(request, "memory:deliver")
    try:
        item = ledger.get_memory_outbox_item(identity.project_id, outbox_id)
        if not compare_digest(outbox_review_digest(item), payload.review_digest):
            raise HTTPException(
                status_code=409,
                detail="Memory item changed after review; inspect it again before delivery",
            )
        return _deliver_memory(
            request,
            ledger,
            project_id=identity.project_id,
            actor_id=identity.actor_id,
            outbox_id=outbox_id,
        )
    except LedgerNotFound:
        raise HTTPException(status_code=404, detail="Memory outbox item does not exist") from None
    except MemoryDeliveryError as error:
        raise HTTPException(status_code=503, detail=str(error)) from None
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from None


@app.post("/mcp/v1/memory/search")
def mcp_search_memory(payload: McpMemorySearchRequest, request: Request):
    ledger, identity = _agent_ledger(request, "memory:read")
    return _search_memory(
        request,
        ledger,
        project_id=identity.project_id,
        query=payload.query,
        limit=payload.limit,
    )
