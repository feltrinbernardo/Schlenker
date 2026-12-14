# FBS Brain — Requirements

## Status and purpose

- Status: draft implemented as a bounded foundation slice
- Scope: cross-chat and cross-agent operational continuity
- Safety boundary: this feature has no PLC, HMI, safety-controller, desktop, or
  hardware-control capability.

The existing context archive preserves the transcript exposed during a Codex
compaction. It is an audit/recovery record. FBS Brain is a separate service for
the small, structured facts needed to continue a project task without relying
on a growing chat window.

## Outcomes

1. A project has a shared, authoritative task ledger that survives a chat,
   tool, or agent change.
2. An agent can create and maintain a TASK, its work items, checkpoints,
   evidence links, blockers, and explicit next action through a typed API.
3. Curated checkpoint material can be made searchable through Mem0 without
   making Mem0 authoritative or uploading raw conversation transcripts.
4. Every record is scoped to an FBS project, attributed to an actor, and
   auditable.

## Requirements

### BRAIN-01 — Canonical task ledger

The service shall store TASKs, work items, checkpoints, evidence references,
and immutable audit events in a dedicated PostgreSQL database in production.
SQLite is permitted only for local development and automated tests.

### BRAIN-02 — Task lifecycle

The service shall support `planned`, `in_progress`, `blocked`,
`ready_for_review`, `completed`, and `cancelled` TASK states. A checkpoint
shall contain a factual summary, evidence references, blockers where relevant,
and one explicit next action.

### BRAIN-03 — Project and agent isolation

Every read and write shall carry a project scope and actor identity. The first
release uses an application-level project scope; the production database design
must preserve a future path to row-level security.

The MCP boundary shall authenticate a revocable client credential, resolve its
project and audit actor server-side, and enforce per-operation scopes. A model
must not supply `project_id`, `actor_id`, a service key, or a provider key.

### BRAIN-04 — Evidence, not narrative authority

The ledger shall reference evidence by stable URI/path and optional digest. It
shall not copy large artifacts or claim that an engineering change is complete
without a linked verification record.

### BRAIN-05 — Curated semantic memory

Eligible checkpoints shall be placed in a durable outbox for Mem0. The outbox
payload is derived from approved ledger fields only. Raw chat transcripts,
credentials, production connection information, PLC addresses, and evidence
files are excluded from automatic synchronization.

### BRAIN-06 — Search is advisory

Mem0 search results shall identify the canonical ledger record they relate to.
The Brain API remains authoritative for task status, work-item state, evidence,
and audit history. A retrieval failure must not prevent normal ledger CRUD.

### BRAIN-07 — Archive separation

The existing Context Archive API remains write-only raw-history retention. It
shall not be used as a source for automatic Brain ingestion, semantic search,
or task-state reconstruction.

### BRAIN-08 — Cloud operations

Production shall run as a dedicated private Railway project with a dedicated
PostgreSQL service. Backups/PITR, recovery testing, secrets, service health,
and a private evidence bucket are deployment gates, not afterthoughts.

### BRAIN-09 — Restricted MCP facade

The Codex facade shall expose only typed ledger and curated-memory operations.
It shall not expose SQL, shell, arbitrary URLs, direct Mem0 calls, credential
administration, or industrial capabilities. Memory delivery requires explicit
review bound to the exact outbox item version.

### BRAIN-10 — Restricted public gateway

The only public ingress shall be a dedicated HTTPS gateway with explicit typed
routes and methods for the MCP operations. It shall disable documentation and
OpenAPI, reject general `/v1/`, administrative, and arbitrary proxy paths,
forward no client headers except the bearer credential and JSON negotiation,
and enforce bounded request, response, and rate limits. The API and PostgreSQL
shall remain private.

## Explicit non-goals for this slice

- Replacing Git, engineering evidence, or the context archive.
- Executing or authorizing any industrial action.
- Automatically deciding what a person said is durable memory.
- A UI dashboard, workflow engine, or agent framework rewrite.
- Direct agent access to PostgreSQL or the Mem0 API.
