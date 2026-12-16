# FBS Brain operational lifecycle

## Status and authority

This procedure implements the FBS Brain lifecycle required by `AGENTS.md`.
It does not grant engineering, online, transfer, device-write, or controller
state-change authority. The Brain ledger records coordination; it does not
replace Git, evidence, current repository state, or current operator approval.

The installed architecture is:

- Codex: coordination, planning, specialist selection, delegation, and result
  verification.
- FBS Brain/PostgreSQL: canonical task, subtask, checkpoint, blocker, status,
  decision history, and next-action ledger.
- Mem0: reviewed long-term semantic memory. Search is advisory and reconciled
  to canonical ledger records.
- Automation Engineering Workbench: Siemens execution layer only, within the
  capabilities and safety gates actually validated for the active release.
- Git: version history for reviewable artifacts, documentation, and evidence.

## Start or resume

For relevant technical work:

1. Run `brain_list_tasks`.
2. Compare objective, current state, checkpoint evidence, and repository state;
   do not deduplicate by title alone.
3. Run `brain_get_task` for the matching task.
4. Run `brain_search_context` with a bounded query containing no secret or
   restricted operational data.
5. Reconcile returned context with the canonical task, Git/worktree state, and
   current evidence. Historical memory never proves current state.
6. Run `brain_create_task` only if no matching task exists.

Record the task ID in the task brief and run report. Questions with no relevant
technical work do not create ledger noise.

## Delegation

Create one `brain_create_subtask` for each independent delegated unit before it
starts. The current contract stores only `task_id` and `title`; use this title
format until a separately approved contract revision exists:

```text
<responsible role> | <bounded objective> | scope: <scope> | depends: <dependency or none> | done: <criterion>
```

Repeat the unabridged assignment in a parent-task checkpoint. All agents use
the same parent task. Only one agent controls a TIA session or native project at
a time, and agents must not write the same files concurrently.

## Checkpoints

Call `brain_record_checkpoint` for every trigger listed in `AGENTS.md`. Use the
contract fields as follows:

- `summary`: concise sections `Verified`, `Decisions`, and `Pending`; distinguish
  facts, operator assertions, and inferences when relevant.
- `next_action`: one executable action, not a vague intention.
- `status`: `planned`, `in_progress`, `blocked`, `ready_for_review`,
  `completed`, or `cancelled`. This also updates the parent task state.
- `sensitivity`: `internal` only if eligible for memory review; otherwise
  `restricted`.
- `blocker`: the specific unresolved condition or `null`.
- `evidence`: stable repository/run URI or path, optional digest, and label;
  never evidence content or credentials.

The current contract has no independent decision/pending fields and no
`brain_update_task`; the conventions above are interpreted behavior, not typed
enforcement.

## Memory review

After every relevant stage, call `brain_inspect_memory_queue`. Review the exact
candidate and `review_digest`. Deliver only durable, approved, reusable content
with `brain_deliver_reviewed_memory`. Do not deliver all internal checkpoints by
default. Never deliver secrets, raw conversations, unverified hypotheses,
restricted operations, or temporary authorization. Report delivered outbox and
memory receipt identifiers; otherwise report the item as pending review.

## Close and handoff

Before closing relevant work:

1. Record a final checkpoint with verified state, remaining work, and one next
   action.
2. Use its status to set the canonical task state.
3. Inspect the memory queue and deliver only explicitly reviewed candidates.
4. Re-read the task with `brain_get_task` and verify returned checkpoint/state.
5. Report task, checkpoint, and memory IDs plus anything not persisted.

An independent-chat resumption is proven only when a new conversation repeats
the start sequence and correctly reports the canonical state. A local unit test
or second client in the same process is useful contract evidence but is not that
proof.

## Ledger outage contingency

If the Brain ledger is unavailable, do not simulate a remote write. Do not start
critical work that needs unavailable ownership or safe-resumption state. For
non-critical work already in progress, write a sanitized append-only pending
record:

```powershell
.\scripts\write-brain-contingency-checkpoint.ps1 `
  -Summary 'Verified: ... Decisions: ... Pending: ...' `
  -NextAction 'One executable next step' `
  -Status blocked `
  -Sensitivity restricted `
  -FailureReason 'Brain credential unavailable'
```

Records are written under ignored `logs/brain-contingency/pending/` and are
deduplicated by a SHA-256 digest of their canonical content. They must not
contain secrets, raw conversation, production connection details, or evidence
payloads. The local record is not a canonical checkpoint.

When connectivity returns:

1. List pending files without a matching receipt.
2. Run the normal start sequence and resolve/create the canonical task.
3. Compare the pending content with current task and repository state.
4. Call `brain_record_checkpoint` once, preserving the local digest in the
   summary or evidence label.
5. Only after the Brain returns a checkpoint ID, run
   `write-brain-contingency-receipt.ps1` with the local digest, task ID, and
   checkpoint ID. The receipt is append-only; the pending file is retained.
6. Re-read the task and confirm the checkpoint. Do not deliver memory
   automatically during reconciliation.

A Mem0-only failure is different: keep using the ledger, leave the canonical
outbox item pending, and do not create a local imitation of a Mem0 delivery.

## What is and is not enforced

| Control | Current status |
| --- | --- |
| Root lifecycle policy and specialist instructions | Declarative, installed |
| Task/report fields and operating procedure | Declarative, installed |
| Tool schemas, fixed project/actor boundary, review digest | Implemented in MCP/API |
| Local contingency format and duplicate digest | Automated locally |
| Repository presence/contract checks | Automated locally and in CI when committed |
| Mandatory remote call sequence | Agent-interpreted; not fully hook-enforced |
| PostgreSQL persistence for a run | Proven only by authenticated returned record |
| Mem0 storage | Proven only by reviewed delivery receipt |
| Independent-chat recovery | Pending until executed in a separate conversation |

The older agent-foundation policy-boundary and REV2-style proposals remain
proposals unless their status explicitly says installed. This procedure does
not install the broader foundation roadmap or change API/infrastructure
contracts.
