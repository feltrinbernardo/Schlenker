# Run Report

## Identification

- Run ID: `<YYYYMMDD-HHMMSS-profile-task>`
- Timestamp and timezone: `<ISO 8601>`
- Profile: `<profile path and id>`
- Task brief: `<task brief path>`
- Operator / agent: `<name>`

## FBS Brain continuity

- Canonical task ID: `<UUID | unavailable | not applicable>`
- Subtask IDs and responsible roles: `<list | none>`
- Retrieved checkpoint / next action: `<ID and action | unavailable>`
- Checkpoints recorded: `<IDs and verified summaries | none>`
- Final canonical task state: `<state | unavailable>`
- Memory queue inspected: `<yes/no and time>`
- Mem0 delivered receipts: `<outbox/memory IDs | none>`
- Memory candidates pending review: `<IDs | none | unavailable>`
- Local contingency digests: `<SHA-256 values | none>`
- Independent-chat resumption: `<proven with reference | not tested>`

## Safety gate

- Required current operator confirmation: `<not required | person/time/scope>`
- Exact authorization grants used: `<grant reference, target, operation, or none>`
- Original project path: `<path>`
- Working-copy path: `<path>`
- Original pre-run SHA-256: `<hash>`
- Original pre-run modification time: `<timestamp>`

## Verified project metadata

- GX Works product and version: `<value>`
- PLC family and CPU: `<value>`
- Project type: `<simple | structured | other>`
- Program languages: `<value>`

## Actions and changed artefacts

List material UI actions and every changed program, label, parameter, or other
project artefact. State `none` for a baseline-only run.

## Computer Use and hook telemetry

- Accessibility observations: `<count | not applicable>`
- Routine action batches / primitives: `<count / count | not applicable>`
- Model-consumed screenshots: `<count | not applicable>`
- Evidence-only screenshots: `<count | not applicable>`
- Material/critical checkpoints: `<summary | not applicable>`
- Pre-tool denials / permission decisions: `<summary | none>`
- Post-tool integrity or output findings: `<summary | none>`
- Hook overhead and UI-loop duration: `<values when available>`

## Build result

- Result: `<pass | fail | not run>`
- Errors: `<count and summary>`
- Warnings: `<count and summary>`
- Compiler evidence: `<relative evidence path>`

## Original-project integrity

- Original post-run SHA-256: `<hash>`
- Original post-run modification time: `<timestamp>`
- Matches pre-run values: `<yes | no>`

## Assumptions and open items

Record unresolved engineering questions, missing signals, and any reason the run
could not be completed.

State ledger failure separately from Mem0 failure. Do not describe a local
contingency record as a PostgreSQL checkpoint or a queued candidate as delivered
memory.

## Claim classification

- Verified facts: `<evidence-backed statements>`
- Operator assertions: `<statements supplied by the operator>`
- Inferences: `<derived statements and supporting evidence>`
- Skipped or unsupported steps: `<items and reasons>`
