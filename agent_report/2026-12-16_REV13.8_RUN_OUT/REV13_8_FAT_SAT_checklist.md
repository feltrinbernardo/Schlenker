# RUN OUT FAT/SAT Checklist

Do not execute this checklist without current authorization for the identified development/test target. No item below was claimed as physically tested in the offline session.

| Test | Expected result | Offline evidence | Field result |
|---|---|---|---|
| Enter RUN OUT by operator command | RUN OUT becomes active only after deliberate command | Implemented | Pending |
| PU22 command | Run request remains OFF | Implemented | Pending |
| Anybus speed reference | Numerical reference is zero | Implemented | Pending |
| 125Y6 | Closed throughout RUN OUT | Implemented | Pending |
| Delta-P control | Automatic control disabled | Implemented | Pending |
| Level min/max | No operational stop caused by those thresholds | Implemented | Pending |
| Bottle shortage | No operational stop; tracking sensor remains active | Implemented | Pending |
| 125Y9 default state | Gate opens in RUN OUT | Implemented | Pending |
| Manual gate close | Gate closes without stopping machine | Implemented | Pending |
| Manual gate reopen | Gate reopens on operator request | Implemented | Pending |
| Safety/protection stop | Gate closes and machine protection remains effective | Preserved statically | Pending |
| Bottle Tracking | Records bottles correctly through all stations | Logic present | Pending |
| Filler | 36 valves operate according to tracking | Requirement retained | Pending |
| Capper | 10 heads and tracking passage verified | Not fully evidenced | Pending |
| 125Y10 | Cap release follows tracking and approved HMI offset | Protected / blocked | Pending |
| M104 | Same behavior and protection as normal Production | Implemented | Pending |
| Normal Production regression | No loss of REV13.7 functions | Compile/static review | Pending |
| CIP regression | Existing CIP unaffected | Compile/static review | Pending |
| Manual/JOG/lift regression | Existing functions unaffected | Compile/static review | Pending |
| HMI RUN OUT controls | Start/stop and gate buttons operate and indicate correctly | Compile 0/0 | Pending |

Acceptance requires dated evidence, identified test target, operator/tester name, observed values and disposition for every failed test.

