# WO90130 — Audit voltage lookup pair 0x0FB32 and 0x10A74

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90130.

## Result

See WO109. Callsite at PC 0x911C4 and 0x91720: r4 = 0x10A74, r5 = 0x0FB32, jsr sub_22F54. Result extended and compared; branches set GBR bytes.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning of lookup tables at 0x10A74 / 0x0FB32.
