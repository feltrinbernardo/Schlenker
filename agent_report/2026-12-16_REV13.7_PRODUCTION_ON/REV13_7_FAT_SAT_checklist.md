# REV13.7 – Production ON FAT/SAT Checklist

Use this checklist on the development/test machine only after a separate, current authorization for online access and download.

## Pre-test

- [ ] Confirm every reachable PLC is development/test and no route reaches production.
- [ ] Verify project identity, PLC identity and approved REV13.7 package hashes.
- [ ] Confirm all safety circuits independently functional.
- [ ] Confirm 125Y10 remains inhibited until angles and HMI binding are approved.
- [ ] Confirm protective release flags remain FALSE until the specific subsystem test is authorized.

## Production preparation and start

- [ ] Production mode does not start automatically after power-up or communication recovery.
- [ ] Missing safety, critical alarm, CIP active, product absent, level invalid or tracking invalid blocks start.
- [ ] Operator consent is required before 125Y9 opens.
- [ ] 125Y9 ON opens; OFF closes by spring; no position feedback is simulated.

## Product/level/PU22

- [ ] Delta-P 40/45/50/54/60% thresholds behave as documented.
- [ ] Anybus speed tests: 0%, 50%, 100% produce 0, 5000, 10000.
- [ ] PU22 run bit is DINT 4 bit 16 and speed is DINT 4 bits 0–15.
- [ ] Communication stale/loss removes run/feed and requires a fresh deliberate restart.
- [ ] Y6 opens only with the approved Production and qualified PU22/Anybus conditions.
- [ ] Confirm customer interpretation of any 2 s/3 s transition timing before enabling it.

## Bottle and cap handling

- [ ] Bottle sensor at screw/star input is correctly polarized.
- [ ] 36 filler pockets track one full revolution without index drift.
- [ ] 10 capper heads sequence correctly.
- [ ] HMI open/close pitch offsets are visible, bounded and connected.
- [ ] 125Y10 opens only in the approved window and only after explicit release.
- [ ] No bottle/no cap and tracking-invalid cases are safe.

## SMC and vacuum

- [ ] Test 125Y1–125Y11 individually against the approved Production matrix.
- [ ] Verify Y1/Y2 open; Y3/Y4/Y5/Y7 closed in base Production state.
- [ ] Verify Y6/Y8/Y9/Y11 conditional behaviour.
- [ ] Verify M104 command, X3 vacuum feedback and approved alarm thresholds.

## Velcorin and alarms

- [x] HMI Velcorin ON/OFF selection and PLC tag bindings added, read back, compiled and saved offline.
- [ ] Prove Velcorin Ready and Enabled feedbacks.
- [ ] Prove all relevant alarms, interlocks, stops and deliberate restarts.

## Close-out

- [ ] Recompile PLC/hardware/HMI after any approved test correction.
- [ ] Save a new candidate; do not overwrite the approved baseline.
- [ ] Create and retrieval-test a native backup.
- [ ] Record test evidence, operator, timestamp and result for every checked item.

