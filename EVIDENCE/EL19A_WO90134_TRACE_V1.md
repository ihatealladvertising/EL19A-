# WO90134 — Validate M4R lead 0x1109A against EL19A target

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90134.

## Result

M4R lead 0x1109A IS present in the EL19A target. Callsite at PC 0x6AF4A: r4 = 0x1109A, jsr sub_22E7C (lookup). Result stored to r14+0x5D0 (r14 from FFFF1054+0x3E4/0x3E6).

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning of 0x1109A table.
