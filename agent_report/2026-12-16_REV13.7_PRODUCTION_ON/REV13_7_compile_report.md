# REV13.7 – Compile Report

Date: 2026-12-16 (Australia/Sydney)
Project: `C:\Tia Projects\Development\Schlenker_rev13.7\Schlenker_rev13.7.ap19`
Engineering tool: Siemens TIA Portal V19

## Final compile results

| Scope | Result | Errors | Warnings | Evidence |
|---|---:|---:|---:|---|
| PLC software, full scope | Success | 0 | 0 | Request `f0726d558d644c27bc6c0a8e2a9025d4`, 2026-12-16 03:14:42–03:14:45 UTC |
| PLC hardware/device | Success; configuration up to date | 0 | 0 | Request `77356487d39e477e9a31abf3b76f1e5f`, 2026-12-16 03:15:51 UTC |
| HMI Unified `HMI_RT_2` | Success | 0 | 0 | Request `194f9342d37f4ce086fc1da2865737ad`, 2026-12-16 03:16:02–03:16:03 UTC |

Post-change verification: after adding the Velcorin HMI bindings, `HMI_RT_2` was compiled again on 2026-12-16 at 07:46:51–07:47:12 Australia/Sydney. Result: **Success, 0 errors, 0 warnings**. The project was then saved explicitly.

Post-HMI PLC verification: full PLC software compile request `d3263b345fab43b2a14b84e2fcb21b38` completed at 2026-12-16 07:56:25 UTC with **Success, 0 errors, 0 warnings**; TIA reported all blocks up to date. Project save request `9e7af73e7f5e4a6083fa6827e830d9a9` then completed. Visual evidence: `REV13_7_PLC_compile_0E_0W_after_HMI.png` in the run deliverables.

The final PLC compile explicitly compiled `FB_Application`, `FB_AMCPhysicalBindingRev0014`, `FB_ProductionPU22Rev13_7`, `Main` and `DB_AMCPhysicalBindingRev0014` successfully.

## Save and deployment state

- Project save completed: request `081f987595ab4ebcaf1acb052a6044e5`.
- No PLC download, HMI transfer, online connection, PLC read, forcing, CPU state change or device-memory write was performed.
- Native `.zap19` archive creation was attempted once. The tool returned `OUTCOME_UNKNOWN`; direct filesystem inspection found neither target nor temporary archive. It was not retried, so the native backup remains BLOCKED.

## Baseline preservation

- Immutable REV13.6 project SHA-256 after the run: `6B83BC0456961BD770293CB018DD9A1D56761517C174FB8A883CD93CFA31F1B2`.
- This matches the recorded pre-run hash.

