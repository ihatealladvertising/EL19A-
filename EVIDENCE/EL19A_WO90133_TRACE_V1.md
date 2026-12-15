# WO90133 — Validate M4R lead 0x10EAA against EL19A target

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90133.

## Result

M4R lead 0x10EAA IS present in the EL19A target (see also WO112). Callsite at PC 0x70076: r4 = 0x10EAA, jsr sub_22F80 (lookup). Used in a paired lookup (twice, with r6 from extu.w r0). Result stored to FFFF2150+0x924 area.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning of 0x10EAA table.
