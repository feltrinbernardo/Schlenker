# REV13.7 – Open Points

## Blocking functional points

1. **125Y10 physical cap release** – final actuation remains disabled. Confirm the approved open/close pitch angles and prove the HMI offset controls before enabling the physical output.
2. **PU22 timing interpretation** – confirm whether the FDS 2 s start and 3 s stop timing, originally described around local M102/Y6 behaviour, must also gate the customer PU22 Anybus run bit. No extra timer was invented.
3. **M104 vacuum thresholds/reaction** – approve thresholds and exact reaction to loss of vacuum; the FDS still marks these as to be confirmed.

## Physical commissioning checks

- Confirm AL101/AL102 sensor polarity and actual field mapping, especially bottle infeed, AL102 X1 and X8.
- Prove Anybus cyclic exchange with the customer CompactLogix: heartbeat/stale detection, byte order, 4/5 DINT sizes, run bit and 0/5000/10000 speed references.
- Prove Y6 cannot open without the qualified product path and closes on all relevant losses.
- Prove 125Y9 command-only behaviour and spring return; do not add position feedback.
- Prove all 11 SMC valve commands and feedbacks against the pneumatic manifold.
- Prove 36-pocket tracking, 10-head passage and cap release alignment with bottles/caps.
- Prove M104 vacuum circuit and alarms under controlled fault conditions.
- Prove the HMI Velcorin OFF/ON commands and Ready/Enabled indications against the real AMC cyclic exchange.
- Execute full stop/restart tests after safety, critical alarm, Anybus stale/loss, tracking invalid and product-presence loss.

## Delivery/tooling blockers

- Native `.zap19` backup was not produced: the archive call returned an unknown outcome and no artifact existed on inspection. Do not claim a backup until a new archive is created and retrieval-tested.
- Repository checkpoint is blocked because the working branch is `codex/initial-agent-scaffold`, while the checkpoint skill authorizes routine push only on `codex/revised-open-points`; the worktree also contains extensive unrelated changes. No commit or push was made.

