# WO114 — Validate M4R lead 0x12A0E against EL19A target

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO114.

## Result

M4R lead 0x12A0E IS present in the EL19A target. Callsite at PC 0x68080: r4 = 0x12A0E, jsr sub_23128. Paired with 0x12A2E (0x6809A). Results stored to FFFF1054+0x6D2/0x6D4.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning of 0x12A0E / 0x12A2E tables.
