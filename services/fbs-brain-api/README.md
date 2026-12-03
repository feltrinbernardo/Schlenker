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
