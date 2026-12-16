# REV13.7 – Engineering Change Log

## TIA Portal candidate changes

| Object | Change | Reason |
|---|---|---|
| `FB_ProductionPU22Rev13_7` | Added tracking-valid input, communication-restart interlock, qualified Y6/feed release and protection hold conditions. | Prevent stale bottle data, automatic restart after link recovery, and product-feed opening without a qualified Anybus/PU22 path. |
| `DB_ProductionPU22Rev13_7` | Regenerated from the revised FB source. | Keep the offline candidate consistent with the FB interface and defaults. |
| `FB_AMCPhysicalBindingRev0014` | Bound `DB_Global.Machine.TrackingValid` and `DB_AMCPreparation009.Status.ProcessRestartRequired` into the Production PU22 FB. | Integrate tracking and communication recovery protection. |
| `FB_Application` | Production SMC base mask uses Y6 as conditional rather than permanently open. | Match the approved Production matrix and Delta-P/PU22 feed request. |
| HMI `/REV12` tags `Velcorin_Required`, `Velcorin_Ready`, `Velcorin_Enabled` | Added verified symbolic PLC bindings through `HMI_Connection_2`. | Connect the existing Production Velcorin controls and indications to the approved AMC data path. |
| HMI `/production` buttons `VEL27_Production_Required_Off/On` | Added `Tapped` reset-bit/set-bit actions for `Velcorin_Required`. | Make the existing OFF/ON controls functional without creating duplicate objects. |
| HMI `/production` states `VEL27_Production_Ready_State` and `...Enabled_State` | Added Bool tag dynamization on `Text`. | Replace static `MISSING CONFIG` runtime content with the actual AMC Ready/Enabled states. |

## Preserved items

- Existing CIP logic and AL104 path were not removed or reimplemented.
- RUN OUT logic was not developed in this phase.
- Safety logic was not modified.
- No hardware download or online write was performed.

## Exported final PLC evidence

| File | SHA-256 |
|---|---|
| `FB_ProductionPU22Rev13_7.xml` | `4A644E41708D3BDB1F1EB37ACA15B8E6CA4F81D3BEF5D921B9D66E8BF88EB1F6` |
| `DB_ProductionPU22Rev13_7.xml` | `7B83D6B627A38C34AA1D038FA4139D5557853708FA849E0AC3F2F013972CB18D` |
| `FB_AMCPhysicalBindingRev0014.xml` | `EC004FA0239367D7C36D11FA9CE29B00B4B919185571C4E91B2AC7F4E392E5BA` |
| `FB_Application.xml` | `B2307C2D54DA887F9EC27E845B9DE94891E73026FECDDE7FD9A3923B9AD32B8E` |

