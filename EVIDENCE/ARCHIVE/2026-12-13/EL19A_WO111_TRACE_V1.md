# WO111 — 0x0C0D6 indirect entry and downstream consumer

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO111.

## Result

Single reference: sub_A95BA at PC 0xA95D0 loads r4 = 0xC0D6, then jsr sub_22D30. Result drives a store to FFFF2150 + 0x7E6 (FFFF2936) (0 or r0). Downstream consumer not identified beyond this store.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Downstream consumer of FFFF2936.
- Physical meaning of 0xC0D6 table.
