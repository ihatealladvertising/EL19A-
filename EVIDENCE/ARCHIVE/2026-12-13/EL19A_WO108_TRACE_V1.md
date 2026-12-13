# WO108 — Voltage-dependent lookup pair 0x0FC40 and 0x110DA

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO108.

## Result

Callsite at PC 0x91544: r4 = 0x110DA (pointer), r5 = 0x0FC40 (h'FC40), then jsr sub_22F54 at 0x9154A. Result (r0) extended and compared against r8 at 0x91556. Branches set GBR bytes @(6/7/8). No additional callsites found for 0x0FC40; only this one for 0x110DA.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning of the lookup tables at 0x110DA / 0x0FC40.
- Caller context of 0x91528 routine.
