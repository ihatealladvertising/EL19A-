# WO90124 — Trace FFFFB2E4 serial/pointer-mediated writer

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90124.

## Result

No direct code reference to FFFFB2E4 was found in the pinned listing. Only four data words hold the pointer value 0xFFFFB2E4 (at 0x150E4, 0x15124, 0x1702C, 0x17070) plus the RAM declaration. No `mov.l off_..., rX ; h'FFFFB2E4` instruction or dereference was identified.

## Disposition

RECORD_ONLY (bounded negative). No formal FND/REC. No XML changes.

## Unresolved

- Whether FFFFB2E4 is read/written at all, and by whom.
