# Compile Report

## Target

- Engineering environment: Siemens TIA Portal V19.
- Candidate: `C:\Tia Projects\Development\Schlenker_rev13.8\Schlenker_rev13.8.ap19`.
- Mode: offline only; no PLC read, download, transfer, HMI transfer or controller state change.
- Final save completed at `2026-12-16T12:15:41Z`.

## Final compilation results

| Scope | Result | Errors | Warnings | Evidence request ID |
|---|---|---:|---:|---|
| PLC software | Success | 0 | 0 | `ccd3edfbfcd14059b5a4a9f4f934cf01` |
| HMI WinCC Unified | Success | 0 | 0 | `c0dc7285e3f34bba9a64e29ddd45c10c` |
| PLC station / hardware | Success / up to date | 0 | 0 | `374895d4880d400d969e857c5f17507e` |

PLC blocks explicitly rebuilt in the final compile included `FB_Application`, `FB_RunOutProduct`, `FB_OpenPointsSupervisor`, `Startup`, `Main` and `DB_Application`.

## Residual diagnostics

- No compiler error or warning remained in the final PLC, HMI or hardware compilation.
- The PLC compile reported that online state is not exposed for several devices. This is an offline observation, not a communication test and not a compiler warning.
- The HMI compile reported that hardware was not recompiled because it was already up to date.

## Source evidence

- Final TIA-generated source: `runs/REV13_8_RUNOUT_20261216/source_exports/REV13_8_RUNOUT_final_export_after_review.scl`.
- SHA-256: `C175CA297A748E4A57C22FA9C259A91C350742A060092EA6FDA847C35BAF5058`.
- Reviewed working source SHA-256: `875004E00351C2BB7C06192F03E1C3FB962AC30974C81437ADEF8C7E91422EB7`.

## Save and backup evidence

- Project save request: `2fd0bede429e48babe5ca945cd88b224`.
- TIA recovery backup: `C:\Tia Projects\Development\Schlenker_rev13.8.backup\2026-12-16.121622.550\2026-12-16.121622.550.zip`.
- Recovery backup size: `19,330,142` bytes.
- Recovery backup SHA-256: `CF9FB6B717B281464DCDEB01B83C324D2062775320A0926CE2A8B02EC2F588EF`.
- A `.zap19` archive attempt produced no verifiable target file and was not repeated automatically. Archive delivery therefore remains open.

