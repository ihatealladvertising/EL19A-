# WO90125 — Map sub_2AA64 peripheral selectors

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90125.

## Result

sub_2AA64 (0x2AA64-0x2AB34) selects peripheral register blocks based on an index argument r4:
- index 0..0x0B → block at 0xFFF819/0xFFF818 (r12=0xFFF819, r14=0xFFF818, r10=0xFFF800).
- index 0x0C..0x17 → block at 0xFFF839/0xFFF838 (r12=0xFFF839, r14=0xFFF838, r10=0xFFF820) with index adjusted by -0x0C.
- index >=0x18 → (code continues beyond inspected range; full selector table not enumerated in this report).

It raises SR interrupt level to 0xF0 during selection and restores on return. Callers at 0x252A4, 0x252B6, 0x252CE, 0x252F0, 0x2530E, 0x2531E, 0x2532C, 0x2536C, 0x2537A, 0x2538A.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Complete selector table for index >=0x18.
- Physical meaning of selected peripheral registers.
