# SCHLENKER REV13.8 – Final Engineering Verification Report

## Executive conclusion

The offline REV13.8 RUN OUT candidate is saved and compiles successfully in Siemens TIA Portal V19: PLC, HMI and PLC-station/hardware compilation each finished with **0 errors and 0 warnings**. The approved RUN OUT deltas are integrated without online access or deployment.

REV13.8 is **not yet ready for commissioning approval**. The physical 125Y10 cap-release path, final capping parameters, proof of the ten capping heads, AMC Velcorin RUN OUT behavior, native `.zap19` delivery and all field FAT/SAT evidence remain open. No missing value or hardware mapping was invented.

## Scope and immutable baseline

- Candidate: `Schlenker_rev13.8`.
- Parent candidate: REV13.7; not overwritten.
- Functional scope: RUN OUT PRODUCTION only.
- Normal Production: preserved and regression-reviewed statically.
- CIP: preserved; no new CIP implementation.
- Safety: preserved; no safety logic modified.
- Online/deployment actions: none.

## Verified RUN OUT implementation

1. RUN OUT is operator-controlled; no automatic last-bottle completion was introduced.
2. PU22 run demand is OFF and the Anybus speed reference is zero.
3. 125Y6 is closed and Delta-P automatic regulation is disabled.
4. Operational minimum/maximum level and inlet bottle-shortage alarms do not stop RUN OUT.
5. The bottle-presence signal remains available to Bottle Tracking.
6. Gate 125Y9 defaults open in RUN OUT. Momentary HMI OPEN/CLOSE commands were added; manual close does not stop RUN OUT, while stop/protection closes the gate.
7. M104 vacuum and cap-channel recovery are active under the same Production-or-RUN-OUT qualification.
8. Drive/capper readiness protections include RUN OUT.
9. The retired AL102 X7 CIP-presence dependency is removed; the approved X1-derived `CIPReturnPresence` path is used.
10. Existing Normal Production, CIP and protection structures were retained.

## HMI verification

- Existing RUN OUT command and `Run_Out_Product_Start` tag retained.
- `RunOut_Gate_Open_Request` and `RunOut_Gate_Close_Request` created as symbolic Bool tags.
- OPEN and CLOSE buttons use set-on-press/reset-on-release momentary behavior.
- HMI WinCC Unified final compile: Success, 0 errors, 0 warnings.
- Runtime transfer and physical test were not performed.

## Compilation and save evidence

| Scope | Result | Errors | Warnings | Request ID |
|---|---|---:|---:|---|
| PLC | Success | 0 | 0 | `ccd3edfbfcd14059b5a4a9f4f934cf01` |
| HMI | Success | 0 | 0 | `c0dc7285e3f34bba9a64e29ddd45c10c` |
| Hardware/station | Success / up to date | 0 | 0 | `374895d4880d400d969e857c5f17507e` |

- Project save: `2fd0bede429e48babe5ca945cd88b224`.
- Final source export SHA-256: `C175CA297A748E4A57C22FA9C259A91C350742A060092EA6FDA847C35BAF5058`.
- TIA recovery backup SHA-256: `CF9FB6B717B281464DCDEB01B83C324D2062775320A0926CE2A8B02EC2F588EF`.

## Independent review and regression assessment

An independent read-only source review identified four material gaps in the first candidate: bottle-shortage stop qualification, M104 RUN OUT qualification, cap-channel RUN OUT qualification and obsolete AL102 X7 use. These findings were corrected, regenerated in TIA and recompiled successfully. The review also confirmed that 125Y10, final capper parameters, ten-head proof and physical safety validation cannot be closed from current offline evidence.

Clean compilation proves type and toolchain consistency, not complete functional or safety acceptance. Production, CIP, manual, JOG, lift and safety regressions therefore remain subject to FAT/SAT.

## Offline completion indicators

Percentages describe verified offline implementation/evidence, not machine acceptance.

| Area | Verified completion | Qualification |
|---|---:|---|
| PLC | 90% | Core RUN OUT behavior integrated and compile clean; cap-release/AMC decisions and field proof remain. |
| HMI | 85% | RUN OUT and gate controls compile clean; runtime/field proof and final cap-offset proof remain. |
| Production ON | 85% preservation | No functional expansion; static regression only. |
| RUN OUT | 82% | Approved core deltas complete offline; 125Y10, 10-head evidence, AMC decision and field tests block closure. |
| CIP | 100% preservation / 0% new work | Existing logic preserved; dynamic regression pending. |
| Anybus | 95% software / 0% customer field test | RUN OUT command masking and zero reference complete; real cyclic exchange pending. |
| Safety | 100% preservation / 0% validation | No safety change; formal validation not performed. |

## Delivery inventory

- Saved REV13.8 native project.
- TIA recovery backup ZIP with hash.
- TIA-generated final PLC source export.
- Compile report.
- Conformity matrix.
- Engineering change log.
- Open-points list.
- FAT/SAT checklist.
- This final verification report.

The requested native `.zap19` archive is not included because the archive operation produced no verifiable file. This gap is recorded instead of being reported as successful.

## Final status

**PARTIAL / NOT COMMISSIONING-READY.** The offline candidate is saved and cleanly compilable. Resolve the blocking items in `REV13_8_open_points.md`, create and retrieval-test the native archive, then execute the approved development-target FAT/SAT before promotion or download.

