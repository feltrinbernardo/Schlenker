# RUN OUT Conformity Matrix

Status meanings: COMPLETE = implemented and verified offline; PARTIAL = implemented but not fully evidenced or field-tested; BLOCKED = required data/configuration/physical proof is missing; MISSING = not implemented.

| Requirement | PLC/HMI element | Implemented behavior | Status | Evidence |
|---|---|---|---|---|
| Operator-controlled RUN OUT | `FB_RunOutProduct`, existing HMI `Run_Out_Product_Start` | Starts/stops deliberately; no automatic last-bottle completion invented | COMPLETE | Final source and PLC compile 0/0 |
| PU22 OFF | `FB_AMCPhysicalBindingRev0014` | Pump demand masked while RUN OUT is active | COMPLETE | Final export |
| Anybus speed reference zero | `FB_AMCPhysicalBindingRev0014` | PU22 speed demand forced to zero in RUN OUT | COMPLETE | Final export |
| 125Y6 closed | `FB_Application` phase routing | Product-feed valve command inhibited in RUN OUT | COMPLETE | Final export |
| Delta-P automatic regulation disabled | `FB_Application` / Production PU22 path | Production-only regulation excluded from RUN OUT | COMPLETE | Final export |
| No stop for operational min/max level | RUN OUT permissive/alarm routing | Operational level-stop path not used for RUN OUT | COMPLETE | Independent source review + final compile |
| No stop for missing inlet bottles | Alarm call in `FB_Application` | Bottle-shortage alarms explicitly excluded when mode 2 RUN OUT is selected; raw sensors remain available | COMPLETE | Final export lines 2279–2286 |
| Bottle sensor remains active for tracking | `FB_BottleTracking` input path | Sensor is not bypassed or simulated | COMPLETE | Source review |
| 125Y9 default open in RUN OUT | `FB_RunOutProduct` | Gate open latch during RUN OUT; safety/stop closes | COMPLETE | Final export |
| Manual gate close without stopping | HMI tags/buttons + `FB_RunOutProduct` | Momentary OPEN/CLOSE requests; close request does not stop RUN OUT | COMPLETE offline | HMI readback and compile 0/0 |
| Bottle Tracking maintained | `FB_BottleTracking`, `DB_BottleTrackingParameters` | FIFO tracking remains active in RUN OUT | PARTIAL | Logic present; machine validation pending |
| 36 filling valves | Tracking/filler configuration | Requirement preserved; exported tracking DB shows 36 pitches/revolution | PARTIAL | DB export; physical 36-valve proof pending |
| 10 capping heads | Capper passage path | Requirement preserved, but current exported evidence does not prove the final 10-head hardware/configuration | BLOCKED | Commissioning/configuration evidence required |
| 125Y10 cap release with HMI offset | Cap release window / SMC routing | Tracking chain remains present; physical output mapping and approved final offset/angles remain protected | BLOCKED | `MISSING CONFIG` protection retained |
| M104 vacuum same as Production | `FB_ProductionVacuum` call | Active for Production or RUN OUT | COMPLETE offline | Final export line 1584; compile 0/0 |
| Cap-channel recovery in RUN OUT | `FB_CapChannelRecovery` call | Production-active condition extended to RUN OUT | COMPLETE offline | Final export |
| Safety and machine protection preserved | Existing protection paths | No safety logic edited or bypassed | PARTIAL | Static review only; physical safety validation not performed |
| AL102 map X1/X8 | `FB_Application` | CIP Return Presence uses approved X1-derived signal; stale X7 reference removed | COMPLETE offline | No `AL102_X7_CIPPresence_Input` in reviewed source |
| Normal Production regression | Shared `FB_Application` paths | Production logic preserved while RUN OUT deltas are mode-qualified | PARTIAL | Clean compile and source review; machine regression pending |
| CIP preservation | Existing CIP blocks | No new CIP implementation; existing logic retained | PARTIAL | Static/compile evidence only |
| AMC Velcorin during RUN OUT | AMC interface | No unauthorized bypass or invented behavior added | BLOCKED | Required operating decision remains open |

