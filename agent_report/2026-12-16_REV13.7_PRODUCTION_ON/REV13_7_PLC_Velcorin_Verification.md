# REV13.7 – PLC Velcorin Verification

The existing PLC path for Velcorin was verified offline and required no logic change. `DB_AMCPreparation009.Config.VelcorinRequired` is passed through `FB_AMCPhysicalBindingRev0014` to the AMC interface, while Ready/Enabled are exposed by the physical-binding interface instance for HMI use.

The full PLC software compiled with **0 errors and 0 warnings** and the project was saved. Protective feature, contract and mapping flags were preserved. Physical cyclic verification remains a FAT/SAT activity.
