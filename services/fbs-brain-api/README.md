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

Provider contract references:
- https://docs.mem0.ai/api-reference/memory/add-memories
- https://docs.mem0.ai/api-reference/memory/search-memories
