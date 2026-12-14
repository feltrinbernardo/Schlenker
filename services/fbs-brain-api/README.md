# FBS Brain API

The Brain API is the operational continuity layer for FBS agents. It records
the current task state, work items, checkpoints, evidence references, and
curated memory candidates. It is intentionally separate from the Context
Archive API, which stores raw transcript history for recovery only.

## Local validation

```text
python -m pip install -r requirements-dev.txt
PYTHONPATH=src python -m unittest discover -s tests -v
```

The default local database is SQLite. It exists only to validate contracts.
Production refuses this fallback and requires the dedicated PostgreSQL URL from
Railway runtime variables. The service applies all numbered migrations at
startup; the same migrations can be run explicitly with
`python -m fbs_brain_api.migrate`.

The Railway service root uses `railway.toml` to run that migration command as a
pre-deploy gate before `/readyz` is checked. A failed migration prevents the new
deployment from replacing the running version. Deploy only after the isolated
PostgreSQL CI job succeeds and recovery coverage has been reviewed.

## Required production variables

```text
BRAIN_ENVIRONMENT=production
BRAIN_DATABASE_URL=postgresql://...
BRAIN_SERVICE_API_KEY=<runtime secret>
MEMORY_PROVIDER=mem0
MEM0_API_KEY=<runtime secret>
```

Do not put transcript archives, evidence content, PLC connection data, or
credentials into checkpoint summaries or Mem0.

All `/v1/` operational endpoints require the `X-Brain-Service-Key` header when
`BRAIN_SERVICE_API_KEY` is configured. Production refuses to start without it;
the health endpoint remains unauthenticated for Railway's service health check.

## Restricted MCP boundary

The `/mcp/v1/` endpoints use a separate revocable bearer credential. Each
credential fixes one `project_id`, one audit `actor_id`, an expiry/revocation
state, and explicit scopes. These values are resolved server-side and cannot be
chosen by an MCP tool call. Only the credential hash is stored in the ledger.

The service key remains available for trusted service-to-service callers but is
never copied to the Codex laptop. The Mem0 key remains exclusively in this API.
Administrative credential registration and revocation are available only
through `python -m fbs_brain_api.credentials` inside an authorized service
environment; they are not HTTP or MCP tools. The token is generated directly
into the laptop's Windows Credential Manager. The server registers only its
credential ID and SHA-256 digest, plus a mandatory future timezone-aware expiry,
so the bearer secret is never printed or transmitted during provisioning.

The MCP-facing operations cover task creation/list/read, work-item creation,
checkpoints, memory queue inspection, approved-context search, and explicit
reviewed delivery. Queue inspection returns a `review_digest`; delivery rejects
a stale or different digest.

The companion local stdio facade is documented in
`../fbs-brain-mcp/README.md`. A private API deployment is not reachable from a
laptop by default. Do not create a public domain, tunnel, or firewall rule
without a separately approved ingress design.

## Curated Mem0 delivery

`MEMORY_PROVIDER` defaults to `disabled`. With `MEMORY_PROVIDER=mem0`, a
memory is still never sent automatically: an authorized caller must explicitly
deliver one pending outbox item. The adapter sends only the task title,
checkpoint summary, blocker, and next action, then records the provider receipt
in the canonical ledger. It does not send evidence references or raw chat text.

Delivery uses Mem0 V3 direct import (`infer=false`) because the checkpoint is
already curated. A valid memory ID is required before marking it delivered;
an asynchronous acknowledgement is not proof of storage.

The ledger atomically claims a pending item before calling the provider. A
repeated request for a delivered item returns its receipt without another
provider call. A definite rejection leaves it pending for an explicit retry.
Timeouts, malformed receipts and uncertain responses leave `delivery_unknown`;
a crash may leave `delivering`. Neither state is replayed automatically. An
operator must reconcile the provider record and ledger before any recovery;
there is deliberately no blind reset/retry endpoint.

## Canonical memory search

`POST /v1/memory/search` accepts `project_id`, `query` and optional `limit`
(1–50, default 10), protected by the same service authentication. Queries are
sent to Mem0, so callers must not include secrets or restricted operational data.

Search is scoped to `fbs-project:<project_id>`. Every candidate must match a
delivered outbox receipt, project, task, checkpoint, source metadata and user
scope. Unmatched candidates are discarded. Responses contain canonical ledger
checkpoint content/evidence and **current task status**, never provider-written
memory text. A historical matched checkpoint is not the latest task checkpoint;
read the task before resuming work. Search failure returns 503 and does not
affect ledger CRUD. This is not per-agent authorization: the service key is
trusted across projects; the restricted MCP facade remains a separate task.

`MEM0_API_BASE_URL` retains its historical meaning of the complete add endpoint.
`MEM0_SEARCH_URL` optionally overrides the complete search endpoint. Defaults
are the Mem0 Platform V3 add/search endpoints; configure both together for a
test provider. Keep all provider credentials on the service, not agent laptops.

## PostgreSQL regression tests

Set `BRAIN_TEST_POSTGRES_URL` to an isolated test database when running the
test suite. The memory flow tests create unique schemas and remove only those
schemas afterward. Never point this test setting at the production database.
Repository CI provides an ephemeral PostgreSQL service and also validates the
0001/0002 to 0003 upgrade while preserving existing ledger rows.

Provider contract references:
- https://docs.mem0.ai/api-reference/memory/add-memories
- https://docs.mem0.ai/api-reference/memory/search-memories
