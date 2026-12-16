# REV13.7 – HMI Velcorin Binding Report

Date: 2026-12-16 (Australia/Sydney)
Project: `C:\Tia Projects\Development\Schlenker_rev13.7\Schlenker_rev13.7.ap19`
Scope: offline HMI change only; no PLC/HMI download or online operation.

## Result

The existing Production Velcorin controls were retained and connected. Three verified symbolic HMI tags were added for Required, Ready and Enabled. OFF resets the Required bit, ON sets it, and the two status objects display the actual AMC Ready/Enabled Bool states.

WinCC Unified compilation completed successfully with **0 errors and 0 warnings**, followed by an explicit project save. Physical AMC/HMI operation remains a FAT/SAT item.

Visual compiler evidence is retained in the run deliverables as `REV13_7_HMI_Velcorin_compile_0E_0W.png`.
