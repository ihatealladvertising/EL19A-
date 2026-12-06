# WO90132 — Trace 0x0C0D6 indirect entry and downstream consumer

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90132.

## Result

0x0C0D6 is used as a lookup table base at PC 0xA95D0: r4 = 0xC0D6, jsr sub_22D30. Result stored to FFFF2150+0x7E6. Downstream consumer not further traced in this report.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Downstream consumer of FFFF2150+0x7E6.
- Physical meaning of 0xC0D6 table.
