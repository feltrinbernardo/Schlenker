# FBS Brain — Design

## Decision

FBS Brain is a small Python service with a PostgreSQL-backed operational ledger.
Agents use the Brain API (and later its narrow MCP facade), never direct SQL.
Mem0 is a replaceable semantic index fed by a transactional outbox; it is not a
source of truth.

```mermaid
flowchart LR
  A[Codex / specialist agent] --> G[Dedicated HTTPS MCP gateway]
  G --> B[Private Brain API]
  B --> L[(Private PostgreSQL task ledger)]
  B --> E[Evidence references]
  L --> O[Curated-memory outbox]
  O --> M[Mem0]
  H[Context Archive API] -. raw transcript only .-> X[Private archive storage]
```

## Data model

`tasks` is the canonical work request. `work_items` represents a bounded unit
of work under a task. `checkpoints` records a factual handoff point, including
the next action. `evidence_references` keeps provenance outside the memory
provider. `memory_outbox` tracks delivery of only approved checkpoint summaries
to Mem0. `audit_events` is append-only.

The first executable slice uses the following invariants:

- `project_id` is required on every domain record.
- Task and work-item status values are closed enums.
- A checkpoint is append-only and records an actor and timestamp.
- `restricted` checkpoints are never queued for semantic memory.
- A Mem0 record carries the canonical checkpoint identifier in metadata.

## API surface in the first slice

| Operation | Endpoint | Purpose |
| --- | --- | --- |
| Create task | `POST /v1/tasks` | Start a project-scoped TASK. |
| List tasks | `GET /v1/tasks` | Recover active work for a project. |
| Read task | `GET /v1/tasks/{task_id}` | Load canonical status and work items. |
| Create work item | `POST /v1/tasks/{task_id}/work-items` | Split work without losing parent context. |
| Append checkpoint | `POST /v1/tasks/{task_id}/checkpoints` | Record progress, evidence, blocker, and next step. |
| Inspect memory outbox | `GET /v1/memory/outbox` | Verify curated Mem0 candidates before delivery. |
| Deliver approved memory | `POST /v1/memory/outbox/{outbox_id}/deliver` | Send one reviewed, pending item to Mem0. |
| Search approved context | `POST /v1/memory/search` | Reconcile scoped Mem0 candidates against delivered receipts and canonical ledger records. |

The original operational endpoints use a service-held API key in the first private
deployment. The key is required in production and checked through the
`X-Brain-Service-Key` header; Railway's health endpoint remains outside that
boundary. The declared `actor_id` is an audit field, not authentication. The
restricted `/mcp/v1/` boundary instead accepts a revocable device credential,
stores only its hash, and resolves the authorized actor, project and scopes
server-side. The local stdio facade never receives the general service key.

Memory queue inspection derives a digest from the exact canonical outbox item.
Explicit delivery must present that digest; stale review is rejected before the
provider is called.

The public gateway is a separate service with eight explicit route handlers and
no catch-all proxy. It validates a fixed Railway-private upstream, strips
arbitrary headers, disables redirects and OpenAPI, applies body/response limits,
and rate-limits credential and source fingerprints. Authentication and project
authorization remain authoritative in the private API. The pilot uses one
gateway replica because its rate limiter is process-local.

## Mem0 boundary

The provider adapter is deliberately behind `MemoryProvider`. The Mem0
implementation calls the documented Platform API with a service-held key and a
project-scoped user identifier. The outbox pattern permits retries and keeps
the database transaction independent from an external API outage. Delivery is
explicit: checkpoints remain pending until an authenticated caller requests one
specific outbox item.

Only a curated title, checkpoint summary, blocker, and next action are eligible
for delivery. The provider receives project/task/checkpoint identifiers in
metadata so a search hit is reconciled against the ledger before use.

Curated text is imported verbatim using `infer=false`; only a synchronous
memory receipt confirms delivery. Atomic claims serialize delivery across API
processes. Ambiguous delivery is quarantined, not retried. Search verifies the
receipt and canonical identifiers, discards unverified candidates, and returns
ledger content with current task state rather than trusting provider text.

## Deployment progression

1. Validate the local SQLite implementation and HTTP contract.
2. Provision a private Railway PostgreSQL service in the dedicated FBS Digital
   Brain project and apply migrations. Enable backup/PITR only after its plan
   and cost have been explicitly approved.
3. Configure service secrets and the Mem0 key in Railway, never in Git.
4. Deploy the Brain API privately; expose only a health endpoint until
   authentication and MCP policy are verified.
5. Connect the implemented MCP facade through an explicitly approved private or
   authenticated ingress and run one coordinator-agent pilot. Roll out specialists
   only after audit and recovery evidence is reviewed.
