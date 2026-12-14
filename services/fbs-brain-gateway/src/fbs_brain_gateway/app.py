"""Explicit HTTPS ingress for the private Brain MCP boundary."""

from __future__ import annotations

import hashlib
import os
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Annotated, AsyncIterator, Callable
from urllib.parse import urlparse

import httpx
from fastapi import FastAPI, Header, HTTPException, Path, Request, Response
from pydantic import BaseModel, ConfigDict, Field


MAX_REQUEST_BYTES = 256_000
MAX_RESPONSE_BYTES = 2_000_000
IDENTIFIER = Annotated[
    str,
    Path(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9][A-Za-z0-9._:-]*$"),
]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TaskCreate(StrictModel):
    title: str = Field(min_length=3, max_length=200)
    objective: str = Field(min_length=3, max_length=4000)


class WorkItemCreate(StrictModel):
    title: str = Field(min_length=3, max_length=200)


class EvidenceReference(StrictModel):
    uri: str = Field(min_length=1, max_length=2048)
    digest: str | None = Field(default=None, max_length=256)
    label: str | None = Field(default=None, max_length=200)


class CheckpointCreate(StrictModel):
    summary: str = Field(min_length=3, max_length=8000)
    next_action: str = Field(min_length=3, max_length=4000)
    status: str = Field(
        pattern=r"^(planned|in_progress|blocked|ready_for_review|completed|cancelled)$"
    )
    sensitivity: str = Field(default="internal", pattern=r"^(internal|restricted)$")
    blocker: str | None = Field(default=None, max_length=4000)
    evidence: list[EvidenceReference] = Field(default_factory=list, max_length=32)


class MemorySearch(StrictModel):
    query: str = Field(min_length=1, max_length=2000)
    limit: int = Field(default=10, ge=1, le=50)


class MemoryDeliver(StrictModel):
    review_digest: str = Field(pattern=r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class GatewaySettings:
    internal_base_url: str
    rate_limit_requests: int = 60
    rate_limit_window_seconds: int = 60

    @classmethod
    def from_environment(cls) -> "GatewaySettings":
        raw_url = os.environ.get("BRAIN_INTERNAL_BASE_URL", "").strip()
        parsed = urlparse(raw_url)
        hostname = (parsed.hostname or "").lower()
        private_http = hostname in {"localhost", "127.0.0.1", "::1"} or hostname.endswith(
            ".railway.internal"
        )
        if (
            not raw_url
            or parsed.scheme not in {"http", "https"}
            or (parsed.scheme == "http" and not private_http)
            or not hostname
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
        ):
            raise RuntimeError(
                "BRAIN_INTERNAL_BASE_URL must be HTTPS or Railway-private/loopback HTTP without credentials"
            )
        try:
            limit = int(os.environ.get("BRAIN_GATEWAY_RATE_LIMIT", "60"))
            window = int(os.environ.get("BRAIN_GATEWAY_RATE_WINDOW_SECONDS", "60"))
        except ValueError as error:
            raise RuntimeError("Gateway rate-limit settings must be integers") from error
        if limit < 1 or limit > 10_000 or window < 1 or window > 3600:
            raise RuntimeError("Gateway rate-limit settings are outside the permitted range")
        return cls(raw_url.rstrip("/"), limit, window)


class FixedWindowLimiter:
    def __init__(self, limit: int, window_seconds: int, clock: Callable[[], float] = time.monotonic):
        self.limit = limit
        self.window_seconds = window_seconds
        self.clock = clock
        self._events: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str) -> None:
        now = self.clock()
        boundary = now - self.window_seconds
        if key not in self._events and len(self._events) >= 9000:
            for candidate in list(self._events)[:1000]:
                values = self._events[candidate]
                if not values or values[-1] <= boundary:
                    self._events.pop(candidate, None)
        if key not in self._events and len(self._events) >= 10_000:
            raise HTTPException(
                status_code=429,
                detail="Gateway rate limit capacity exceeded",
                headers={"Retry-After": str(self.window_seconds)},
            )
        events = self._events[key]
        while events and events[0] <= boundary:
            events.popleft()
        if len(events) >= self.limit:
            raise HTTPException(
                status_code=429,
                detail="Gateway rate limit exceeded",
                headers={"Retry-After": str(self.window_seconds)},
            )
        events.append(now)


def _bearer_token(authorization: str | None) -> str:
    if not authorization or len(authorization) > 1200:
        raise HTTPException(status_code=401, detail="Valid agent authentication is required")
    scheme, separator, token = authorization.partition(" ")
    if (
        not separator
        or scheme.lower() != "bearer"
        or not token
        or len(token) > 1024
        or any(character.isspace() for character in token)
    ):
        raise HTTPException(status_code=401, detail="Valid agent authentication is required")
    return token


def _fingerprint(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def create_app(
    settings: GatewaySettings | None = None,
    *,
    transport: httpx.AsyncBaseTransport | None = None,
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        effective = settings or GatewaySettings.from_environment()
        application.state.rate_limiter = FixedWindowLimiter(
            effective.rate_limit_requests, effective.rate_limit_window_seconds
        )
        application.state.global_rate_limiter = FixedWindowLimiter(
            min(effective.rate_limit_requests * 10, 50_000),
            effective.rate_limit_window_seconds,
        )
        application.state.upstream = httpx.AsyncClient(
            base_url=effective.internal_base_url,
            timeout=httpx.Timeout(20.0, connect=5.0),
            follow_redirects=False,
            transport=transport,
        )
        try:
            yield
        finally:
            await application.state.upstream.aclose()

    application = FastAPI(
        title="FBS Brain MCP Gateway",
        version="0.1.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )

    @application.middleware("http")
    async def reject_oversized_requests(request: Request, call_next):
        raw_length = request.headers.get("content-length")
        if raw_length:
            try:
                if int(raw_length) > MAX_REQUEST_BYTES:
                    return Response(status_code=413)
            except ValueError:
                return Response(status_code=400)
        if request.method in {"POST", "PUT", "PATCH"}:
            body = await request.body()
            if len(body) > MAX_REQUEST_BYTES:
                return Response(status_code=413)
        return await call_next(request)

    async def forward(
        request: Request,
        method: str,
        path: str,
        authorization: str | None,
        payload: StrictModel | None = None,
    ) -> Response:
        token = _bearer_token(authorization)
        limiter: FixedWindowLimiter = request.app.state.rate_limiter
        global_limiter: FixedWindowLimiter = request.app.state.global_rate_limiter
        source = request.client.host if request.client else "unknown"
        global_limiter.check("global")
        limiter.check(f"token:{_fingerprint(token)}")
        limiter.check(f"source:{_fingerprint(source)}")
        content = None if payload is None else payload.model_dump_json(exclude_none=True).encode()
        if content is not None and len(content) > MAX_REQUEST_BYTES:
            raise HTTPException(status_code=413, detail="Request is too large")
        try:
            upstream = await request.app.state.upstream.request(
                method,
                path,
                content=content,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                    "User-Agent": "fbs-brain-gateway/0.1.0",
                },
            )
        except httpx.RequestError:
            raise HTTPException(status_code=503, detail="Private Brain API is unavailable") from None
        if len(upstream.content) > MAX_RESPONSE_BYTES:
            raise HTTPException(status_code=502, detail="Private Brain API response exceeded safety limit")
        if upstream.status_code >= 500:
            raise HTTPException(status_code=502, detail="Private Brain API failed")
        media_type = upstream.headers.get("content-type", "application/json").split(";", 1)[0]
        if media_type != "application/json":
            raise HTTPException(status_code=502, detail="Private Brain API returned an invalid response")
        return Response(content=upstream.content, status_code=upstream.status_code, media_type=media_type)

    @application.get("/healthz", include_in_schema=False)
    async def healthz() -> dict[str, str]:
        return {"status": "ok", "service": "fbs-brain-gateway"}

    @application.post("/mcp/v1/tasks", include_in_schema=False)
    async def create_task(payload: TaskCreate, request: Request, authorization: Annotated[str | None, Header()] = None) -> Response:
        return await forward(request, "POST", "/mcp/v1/tasks", authorization, payload)

    @application.get("/mcp/v1/tasks", include_in_schema=False)
    async def list_tasks(request: Request, authorization: Annotated[str | None, Header()] = None) -> Response:
        return await forward(request, "GET", "/mcp/v1/tasks", authorization)

    @application.get("/mcp/v1/tasks/{task_id}", include_in_schema=False)
    async def get_task(task_id: IDENTIFIER, request: Request, authorization: Annotated[str | None, Header()] = None) -> Response:
        return await forward(request, "GET", f"/mcp/v1/tasks/{task_id}", authorization)

    @application.post("/mcp/v1/tasks/{task_id}/work-items", include_in_schema=False)
    async def create_work_item(task_id: IDENTIFIER, payload: WorkItemCreate, request: Request, authorization: Annotated[str | None, Header()] = None) -> Response:
        return await forward(request, "POST", f"/mcp/v1/tasks/{task_id}/work-items", authorization, payload)

    @application.post("/mcp/v1/tasks/{task_id}/checkpoints", include_in_schema=False)
    async def create_checkpoint(task_id: IDENTIFIER, payload: CheckpointCreate, request: Request, authorization: Annotated[str | None, Header()] = None) -> Response:
        return await forward(request, "POST", f"/mcp/v1/tasks/{task_id}/checkpoints", authorization, payload)

    @application.get("/mcp/v1/memory/outbox", include_in_schema=False)
    async def inspect_memory_queue(request: Request, authorization: Annotated[str | None, Header()] = None) -> Response:
        return await forward(request, "GET", "/mcp/v1/memory/outbox", authorization)

    @application.post("/mcp/v1/memory/outbox/{outbox_id}/deliver", include_in_schema=False)
    async def deliver_memory(outbox_id: IDENTIFIER, payload: MemoryDeliver, request: Request, authorization: Annotated[str | None, Header()] = None) -> Response:
        return await forward(request, "POST", f"/mcp/v1/memory/outbox/{outbox_id}/deliver", authorization, payload)

    @application.post("/mcp/v1/memory/search", include_in_schema=False)
    async def search_memory(payload: MemorySearch, request: Request, authorization: Annotated[str | None, Header()] = None) -> Response:
        return await forward(request, "POST", "/mcp/v1/memory/search", authorization, payload)

    return application


app = create_app()
