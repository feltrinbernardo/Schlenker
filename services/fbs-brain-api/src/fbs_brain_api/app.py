"""FastAPI boundary for the FBS Brain local foundation."""

from __future__ import annotations

import os
from hmac import compare_digest
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, Request

from .domain import CheckpointInput
from .ledger import LedgerNotFound, SqliteLedger
from .memory import DisabledMemoryProvider, Mem0Provider, MemoryDeliveryError, MemoryProvider
from .postgres_ledger import PostgresLedger
from .schemas import CheckpointCreateRequest, TaskCreateRequest, WorkItemCreateRequest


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


@app.get("/healthz")
async def healthz():
    return {"status": "ok", "service": "fbs-brain-api"}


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
    checkpoint = CheckpointInput(
        summary=payload.summary,
        next_action=payload.next_action,
        status=payload.status,
        sensitivity=payload.sensitivity,
        blocker=payload.blocker,
        evidence=tuple(item.to_domain() for item in payload.evidence),
    )
    try:
        return _ledger(request).append_checkpoint(
            project_id=payload.project_id,
            task_id=task_id,
            actor_id=payload.actor_id,
            checkpoint=checkpoint,
        )
    except LedgerNotFound:
        raise HTTPException(status_code=404, detail="Task does not exist in this project") from None


@app.get("/v1/memory/outbox")
async def list_memory_outbox(request: Request, project_id: str = Query(min_length=1)):
    return {"items": _ledger(request).list_memory_outbox(project_id)}


@app.post("/v1/memory/outbox/{outbox_id}/deliver")
async def deliver_memory_outbox_item(
    outbox_id: str,
    request: Request,
    project_id: str = Query(min_length=1),
    actor_id: str = Query(min_length=1),
):
    try:
        item = _ledger(request).get_memory_outbox_item(project_id, outbox_id)
        provider_reference = _memory_provider(request).deliver(item["payload"])
        return _ledger(request).mark_memory_outbox_delivered(
            project_id=project_id,
            outbox_id=outbox_id,
            actor_id=actor_id,
            provider_reference=provider_reference,
        )
    except LedgerNotFound:
        raise HTTPException(status_code=404, detail="Memory outbox item does not exist") from None
    except MemoryDeliveryError as error:
        raise HTTPException(status_code=503, detail=str(error)) from None
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from None
