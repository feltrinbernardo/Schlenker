# Task Brief

## FBS Brain continuity

- Relevant technical work: `<yes | no>`
- Canonical Brain task ID: `<UUID | pending because Brain unavailable | not applicable>`
- Task state and latest checkpoint ID: `<state / UUID | pending | not applicable>`
- Retrieved memory reconciled with current evidence: `<yes | no; explain | not applicable>`
- Local contingency digest: `<SHA-256 | none>`
- Parent task for all delegated work: `<UUID | not applicable>`

For each independent delegation, record the Brain subtask ID and the responsible
role, objective, scope, dependencies, and completion criterion. The current
typed subtask contract stores only its title; the full assignment belongs in a
checkpoint and this brief.

## Target

- Profile: `<profiles/example.yaml>`
- Approved project/workspace: `<relative disposable path>`
- Protected sources: `<paths that must remain unchanged>`
- Engineering platform/version: `<verify against profile>`
- Programming language: `<ST | Ladder | SFC>`

## Authority and capabilities

- Task class: `<repository-only | offline engineering UI | external read | hardware control>`
- Requested capabilities: `<exact capability names>`
- Prohibited capabilities: `<exact capability names>`
- Current operator confirmation required: `<yes | no; do not paste secrets>`
- Exact authorization required: `<target and operation, or none>`

## Requested change

Describe the required machine behaviour in plain language. Include operating
states, trigger conditions, transition conditions, expected outputs, timeouts,
reset behaviour, and alarms.

## Available signals

| Name | Direction | Address / Label | Meaning |
| --- | --- | --- | --- |
| | Input | | |
| | Output | | |

Unknown signals, meanings, units, addresses, feedback, interlocks, and target
identity must be recorded as `MISSING` or `AMBIGUOUS`; they must not be invented.

## Deliverables

- [ ] PLC logic / configuration change
- [ ] Labels and comments
- [ ] Compile result
- [ ] Run report
- [ ] Final Brain checkpoint or explicitly reported contingency record
- [ ] Memory queue inspected; reviewed delivery or pending disposition recorded

## Required evidence

- [ ] Applicable task/profile/policy snapshot
- [ ] Before/after protected-source integrity
- [ ] Validation or compile output
- [ ] Material/critical UI captures and manifests, if UI work is authorized
- [ ] Accessibility/action-batch and screenshot counts
- [ ] Changed-artifact inventory
- [ ] Brain task/checkpoint response IDs, or ledger-unavailable evidence
- [ ] Mem0 delivery receipt or explicit `not delivered/pending review` state

## Acceptance criteria

List observable outcomes that make this task pass. Example: "The automatic
sequence advances only after `ExtendedSensor` is true and faults after three
seconds without that signal."

## Stop conditions

List ambiguity, target mismatch, missing evidence, unsupported capability, or
unexpected state that must stop the task without a success claim.
