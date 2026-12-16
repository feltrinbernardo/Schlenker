# REV13.7 – Production ON Conformity Matrix

Statuses: COMPLETE = implemented and statically verified; PARTIAL = implemented but incomplete or not fully evidenced; MISSING = absent; BLOCKED = requires missing data/approval or field test.

| Requirement | PLC/HMI evidence | Effective implementation | Status |
|---|---|---|---|
| Production preparation and start permits | `FB_ProductionRequirementsRev13_6`, `FB_Application` | Safety, critical alarm, CIP, product presence, level validity/range, Anybus path and tracking validity participate in the functional permit. | COMPLETE |
| Operator authorization before opening 125Y9 | `FB_ProductionRequirementsRev13_6`, `FB_OpenPointsSupervisor` | `GateOpenAllowed = RunPermitted AND OperatorGateConsent`; no invented position feedback. | COMPLETE |
| 125Y9 command-only, spring return | `FB_OpenPointsSupervisor` | ON opens, OFF releases for spring closing; position feedback is disabled. | COMPLETE |
| Bottle infeed sensing | `DB_Global`, AL101 X1 mapping, requirements block | Infeed/product presence is used by Production permits. Physical polarity requires SAT confirmation. | PARTIAL |
| Bottle Tracking – 36 filler pockets | `FB_BottleTracking`, `FB_FillerPocketPassage`, `DB_BottleTrackingParameters` | 36-pitch model exists and tracking validity is now required by PU22/Y6 logic. | COMPLETE |
| Capper – 10 heads | `FB_CapperHeadPassage` | Head index is calculated modulo 10 from the 36-pocket passage. | COMPLETE |
| Cap release 125Y10 and HMI offset | `FB_CapReleaseWindow`, HMI tags `Cap_Release_Open_Position_Pitch` / `...Close...` | Window calculation and tags exist, but physical 125Y10 actuation is intentionally held and the final HMI object binding/angles are not approved. | BLOCKED |
| 11 SMC electrovalves in Production | `FB_Application` | Base matrix Y1/Y2 open; Y3/Y4/Y5/Y7 closed; Y6/Y8/Y9/Y11 conditional; Y10 held pending approved release window. Output release flags remain protective. | PARTIAL |
| Delta-P level regulation | `FB_ProductionPU22Rev13_7`, `FB_ProductPump` | Setpoint 50%; limits 40/60%; restart 45%; no-bottle stop 54%; tracking and measurement validity enforced. | COMPLETE |
| PU22 speed reference through Anybus | `FB_ProductionPU22Rev13_7`, `FB_AMCPhysicalBindingRev0014`, `FB_AMCInterfaceRev0014` | 0–100% scaled to 0–10000; DINT 4 low word; run bit 16; restart interlock after stale/lost communication. | COMPLETE |
| Anybus cyclic map | `FB_AMCInterfaceRev0014` | Filler→AMC 5 DINT / 20 bytes; AMC→filler 4 DINT / 16 bytes; exact controller mapping preserved. | COMPLETE |
| Y6 product-feed release | `FB_ProductionPU22Rev13_7`, `FB_Application` | Y6 requires approved policy/release, Production, safe/no-fault state and a qualified Anybus/PU22 path. | COMPLETE |
| PU22 communication recovery | `FB_AMCPhysicalBindingRev0014`, `FB_ProductionPU22Rev13_7` | `ProcessRestartRequired` blocks automatic rearm after communication loss; fresh operator start is required. | COMPLETE |
| FDS 2 s start / 3 s stop timing | FDS Production Emissione 02, pages 15–16 | The timers are not applied to the customer PU22 command because the later customer mapping defines only speed/run and the user prohibited additional invented conditions. | BLOCKED |
| Vacuum circuit / M104 | `FB_ProductionVacuum`, `FB_Application` | Production command path and X3 vacuum supervision exist. Final vacuum thresholds and field reaction remain “to confirm” in the FDS. | PARTIAL |
| AMC Velcorin ready/enabled | `FB_AMCInterfaceRev0014`, `DB_AMCPreparation009` | Ready/enabled bits are decoded and production permissive data exists. | COMPLETE |
| AMC Velcorin operator ON/OFF | HMI screen `/production`; tags `Velcorin_Required`, `Velcorin_Ready`, `Velcorin_Enabled` | Existing OFF/ON controls now reset/set `DB_AMCPreparation009.Config.VelcorinRequired`; Ready/Enabled states are dynamically bound to `DB_AMCPhysicalBindingRev0014.Interface.VelcorinReady/Enabled`. Independent readback and HMI compile completed. | COMPLETE |
| Product presence mapping AL102 | Project hardware tree | AL102 X1 = CIP return/presence function and X8 = Product Presence per latest instruction; physical SAT still required. | PARTIAL |
| Stops/restarts | `FB_ProductionPU22Rev13_7`, requirements and alarm blocks | Loss of permit removes run/feed; communication recovery is latched for deliberate restart. Full machine dynamic sequence requires FAT/SAT. | PARTIAL |
| CIP preservation | Existing CIP blocks and successful regression compile | No new CIP implementation was introduced; AL104 was not removed in this phase. | COMPLETE |
| RUN OUT | Not in scope | No REV13.7 RUN OUT change was made. | BLOCKED (excluded) |
| Safety | Existing safety interfaces | No approved safety logic was modified. No safety validation was performed. | COMPLETE for preservation; BLOCKED for validation |

