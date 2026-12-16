# FBS Brain governance audit — 2026-12-16

## Scope and constraints

This audit reviewed repository governance, specialist instructions, hooks,
Brain/API/MCP contracts, local Codex configuration, tests, and the Workbench
catalog. It did not use TIA Portal, PLC, HMI, VMware, or the Workbench for an
engineering operation. It did not modify Railway, PostgreSQL, Mem0, API
contracts, credentials, permissions, or global policy.

## Prior architecture

Verified repository facts before this change:

- The root `AGENTS.md` was the only applicable project `AGENTS.md` and contained
  safety, authorization, TIA V19, evidence, delegation, and change-log rules,
  but no mandatory Brain/Mem0 lifecycle.
- Specialist documents described persistent memory as a future local-database
  integration.
- The FBS Brain specification already defined PostgreSQL as canonical, Mem0 as
  non-authoritative, an explicit reviewed outbox, a restricted gateway, and
  eight MCP operations.
- The repository hooks maintained a local technical session ledger for changed
  files/tests/change-log state. That is not the FBS Brain PostgreSQL ledger.
- No hook enforced initial Brain retrieval, task creation/deduplication,
  checkpoints, memory review, or final state.
- The broader agent-foundation policy boundary remained explicitly proposed and
  gated. No governance proposal named REV2 was found in the applicable policy
  surfaces or history inspected; engineering files named REV2/REV2x are
  unrelated. No wholesale REV2 policy was installed.

Operator assertion: the Railway Brain infrastructure is operational and has one
synthetic task, subtask, checkpoint, and delivered memory. This audit could not
independently verify those database rows because authenticated access was
unavailable in the current session.

## MCP and runtime findings

- The local Codex user configuration declares `fbs-brain`, enabled, with an
  HTTPS gateway and a credential target. The repository `.codex/config.toml`
  does not install that server for a fresh clone.
- A real stdio handshake identified `fbs-brain-schlenker` version `0.1.0` and
  returned the eight typed tools documented in the repository.
- No Brain tool namespace was exposed to the original governance conversation.
  A later host-context check proved that the configured Windows credential
  target exists for `FBS\berna`; the earlier `missing` result came from the
  isolated `FBS\CodexSandboxOffline` command identity. The actual MCP startup
  failure occurred earlier: the launcher could not enumerate the protected
  WindowsApps package directory to discover its Python runtime. The launcher
  and configuration procedure now support an explicit validated runtime path.
- The facade previously allowed a missing credential `RuntimeError` to escape
  the tool handler. The handler now returns a typed MCP tool error, covered by a
  unit test. This improves failure reporting but does not create or authorize a
  credential.
- Workbench/TIA MCP tools are installed and expose read/UI contracts. Catalog
  availability is not proof of an open project, validated target, or authorized
  industrial capability. None was invoked during this governance work.
- The context-archive hook wiring covers manual and automatic compaction. Its
  verification passed in local mode; the local database did not yet exist and
  no remote backend was configured.
- The tracked pre-commit hook exists, but `core.hooksPath` was empty in this
  checkout, so it was not installed here.

## Installed changes

- Root policy now defines responsibilities, mandatory lifecycle, checkpoints,
  reviewed memory, closure, failure separation, and fail-closed behavior.
- A detailed operating procedure defines field mappings, contract limitations,
  local contingency, reconciliation, and proof classifications.
- Role prompt, task brief, run report, all six specialist instructions, and the
  agent architecture metadata now use the Brain lifecycle.
- Two ignored append-only contingency scripts create digest-deduplicated pending
  checkpoint records and post-success reconciliation receipts.
- Static governance checks validate the eight tools, policy surfaces,
  specialist coverage, contingency files, and the still-pending independent
  chat test.
- Repository CI is prepared to run the MCP facade and local continuity tests
  after installing the Brain API test dependencies.

## Contract limitations retained

- `brain_create_subtask` stores only a title. Responsible role, objective,
  scope, dependencies, and completion criterion are encoded by convention and
  repeated in checkpoints; they are not typed fields.
- No dedicated task-update tool exists. A checkpoint status updates the parent
  task.
- Decisions and pending items are structured inside the checkpoint summary;
  the API has no separate fields.
- All `internal` checkpoints become outbox candidates, so agents must review and
  select rather than auto-deliver.
- The runtime hooks still do not prove the remote sequence. The new check is a
  repository-presence/contract check, not remote-call telemetry.

## Validation performed

- Static governance validation: passed; eight tools and six specialist files.
- MCP facade unit tests: six passed, including missing-credential error handling.
- PowerShell and JSON syntax validation for new/changed governance files:
  passed.
- Stdio initialize and `tools/list`: passed.
- Authenticated live ledger/Mem0 cycle: blocked by missing local credential.
- Separate-conversation resumption: not run and not claimed.

Two local contingency records were created for later reconciliation. Their
digests are reported in the delivery for this change; they are deliberately
ignored and are not PostgreSQL checkpoint IDs.

## Rollback

Rollback is a repository-only operation: revert the governance additions in
`AGENTS.md`, agent templates and specialist documents; remove the lifecycle
procedure, audit, compliance/contingency scripts, and related CI invocation;
restore the prior architecture JSON and MCP exception handler. Do not remove or
alter the global MCP block, Windows credential, Railway services, PostgreSQL,
or Mem0 as part of that rollback. Pending local contingency files may be
retained as audit evidence or removed explicitly by the operator after review;
they are ignored by Git and contain no secret by design.
