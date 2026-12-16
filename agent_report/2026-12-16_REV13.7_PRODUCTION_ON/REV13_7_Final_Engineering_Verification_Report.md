# SCHLENKER REV13.7 – Final Engineering Verification Report

## Executive conclusion

The offline REV13.7 candidate compiles successfully in TIA Portal V19 for PLC, hardware and HMI with **0 errors and 0 warnings**. The Delta-P → PU22 → Anybus software chain is implemented with the customer’s 0–10000 scale, DINT 4 mapping and run bit, and now includes Bottle Tracking validity, communication-loss restart inhibition and qualified Y6 release.

REV13.7 is **not yet ready for commissioning approval**. The remaining blockers are the physical 125Y10 cap-release actuation and approved angles/HMI binding, PU22 transition-timing interpretation, M104 vacuum thresholds/reaction, native backup creation and all field FAT/SAT evidence. The Velcorin HMI ON/OFF selection and Ready/Enabled bindings are now complete offline.

## Scope and immutable baseline

- Candidate: `Schlenker_rev13.7`.
- Approved prior project: REV13.6, preserved with SHA-256 `6B83BC0456961BD770293CB018DD9A1D56761517C174FB8A883CD93CFA31F1B2` before and after this run.
- Functional scope: PRODUCTION ON only.
- RUN OUT: explicitly excluded.
- CIP: preserved; no new implementation.
- Safety: preserved; no approved safety logic changed.
- Online/deployment actions: none.

## Verified implementation

1. Production start permissions include safety, critical alarm, CIP, product, level, Anybus path and tracking validity.
2. 125Y9 is command-only with spring return and operator consent; no fictitious feedback was introduced.
3. The Production SMC matrix uses conditional Y6/Y8/Y9/Y11; Y10 remains protected.
4. Delta-P thresholds are 40% minimum, 45% restart, 50% nominal, 54% no-bottle stop and 60% maximum.
5. PU22 reference is generated from level regulation and transmitted through Anybus as unsigned 0–10000 in DINT 4 low word; run is DINT 4 bit 16.
6. Anybus communication loss/stale data removes the command path and latches a deliberate-restart requirement.
7. Bottle Tracking uses 36 filler pockets; capper passage uses 10 heads.
8. M104 Production command and vacuum monitoring paths exist, subject to approved field thresholds.
9. Existing Velcorin OFF/ON controls are connected to `DB_AMCPreparation009.Config.VelcorinRequired`; Ready/Enabled indications are connected to `DB_AMCPhysicalBindingRev0014.Interface` and compile cleanly.

## Compile and evidence summary

- PLC: Success, 0 errors, 0 warnings (`f0726d558d644c27bc6c0a8e2a9025d4`).
- Hardware: Success/up to date, 0 errors, 0 warnings (`77356487d39e477e9a31abf3b76f1e5f`).
- HMI Unified: Success, 0 errors, 0 warnings (`194f9342d37f4ce086fc1da2865737ad`).
- Project saved (`081f987595ab4ebcaf1acb052a6044e5`).
- Final modified PLC blocks were exported to `final_plc_export` with SHA-256 hashes listed in the change log.

## Offline completion indicators

These percentages measure documented offline implementation/evidence, not machine acceptance:

| Area | Offline verified completion | Qualification |
|---|---:|---|
| PLC | 88% | Compile clean; blocked by Y10, PU22 timing decision and field proofs. |
| HMI | 75% | Compile clean; Velcorin command and feedback bindings complete offline; cap offset object binding and field proofs remain. |
| Production ON | 78% | Core sequence/PU22/Anybus/gate/tracking present; field and cap-release gaps remain. |
| RUN OUT | 0% | Excluded by instruction. |
| CIP | 100% preservation / 0% new work | Existing logic preserved; no dynamic regression test. |
| Anybus | 90% software / 0% customer field test | Mapping and protection complete offline; real cyclic exchange not tested in this run. |
| Safety | 100% preservation / 0% validation | No change made; formal safety validation outside this run. |

## Independent review

An independent read-only source review was performed. Its valid findings—qualified Y6 release, no automatic rearm after communication recovery and Bottle Tracking validity—were integrated. A proposed gate-permit concern was rejected after checking the actual `FB_ProductionRequirementsRev13_6` source, which already includes the required Production permissions.

## Final status

**PARTIAL / NOT COMMISSIONING-READY.** The candidate is saved and cleanly compilable, but the blocking functional and physical points in `REV13_7_open_points.md` must be resolved and approved before download/commissioning.

