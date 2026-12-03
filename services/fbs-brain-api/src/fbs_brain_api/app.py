"""FastAPI boundary for the FBS Brain local foundation."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, Request

from .domain import CheckpointInput
from .ledger import LedgerNotFound, SqliteLedger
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


@asynccontextmanager
async def lifespan(application: FastAPI):
    ledger = _create_ledger()
    ledger.bootstrap()
    application.state.ledger = ledger
    yield


app = FastAPI(
    title="FBS Brain API",
    version="0.1.0",
    docs_url=None,
    redoc_url=None,
    lifespan=lifespan,
)


def _ledger(request: Request) -> SqliteLedger | PostgresLedger:
    return request.app.state.ledger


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
