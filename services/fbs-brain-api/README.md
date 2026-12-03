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
Railway runtime variables. The service applies `0001_ledger.sql` at startup;
the same migration can be run explicitly with `python -m fbs_brain_api.migrate`.

## Required production variables

```text
BRAIN_ENVIRONMENT=production
BRAIN_DATABASE_URL=postgresql://...
MEMORY_PROVIDER=mem0
MEM0_API_KEY=<runtime secret>
```

Do not put transcript archives, evidence content, PLC connection data, or
credentials into checkpoint summaries or Mem0.
