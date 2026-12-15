# WO90129 — Audit voltage lookup pair 0x0FC40 and 0x110DA

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90129.

## Result

See WO108. Callsite at PC 0x91544: r4 = 0x110DA, r5 = 0x0FC40, jsr sub_22F54 at 0x9154A. Result extended and compared against r8 at 0x91556; branches set GBR bytes @(6/7/8). No additional callsites for 0x0FC40; only one for 0x110DA.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning of lookup tables at 0x110DA / 0x0FC40.
