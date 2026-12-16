# FBS Brain — Implementation Plan

## Phase 1 — Foundation (in progress)

- [x] Create the dedicated private Railway project.
- [x] Specify the canonical ledger, archive separation, and Mem0 boundary.
- [x] Implement a local SQLite ledger for contract tests.
- [x] Implement typed HTTP CRUD for TASKs, work items, checkpoints, and the
  curated-memory outbox.
- [x] Add private API service-key authentication.
- [x] Add revocable per-agent identity, fixed project membership and scoped MCP authorization.
- [x] Add PostgreSQL repository implementation and migration runner.

## Phase 2 — Cloud readiness

- [ ] Provision the dedicated PostgreSQL service after agreeing backup/PITR
  coverage and expected cost.
- [ ] Configure private evidence storage and secrets in Railway.
- [ ] Deploy the API with `/healthz` and `/readyz` checks.
- [x] Implement a dedicated explicit-route HTTPS gateway with rate limiting.
- [ ] Deploy the gateway as the only service with a Railway public domain.
- [ ] Exercise a backup restore into an isolated service.

## Phase 3 — Agent integration

- [x] Implement synchronous curated Mem0 delivery, receipt validation and atomic claims.
- [x] Implement project-scoped search with canonical receipt/checkpoint reconciliation.
- [ ] Validate the full delivery/search round trip against the live Mem0 provider and deployed API.
- [x] Implement the restricted local stdio facade and authenticated Brain MCP endpoints.
- [x] Authorize the dedicated authenticated gateway architecture.
- [ ] Configure and validate the live gateway path from this laptop.
- [ ] Add a coordinator-only pilot: create task, append checkpoint, search
  approved context, and hand off to a new chat.
- [ ] Enable Mem0 delivery from the reviewed outbox and verify that every
  search result reconciles with a canonical record.
- [ ] Measure reduced repeated work and false-retrieval rate before expanding
  to specialist agents.

## Deferred

- Durable workflow orchestration (for example Temporal) is considered only
  after the pilot proves that a ledger alone cannot manage the actual task
  dependencies and approvals.
