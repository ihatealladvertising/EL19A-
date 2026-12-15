# WO90186 — Trace 0x0F6D2 in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90186.

## Result

- Root 0x0F6D2: 32 bytes (16 uint16 entries), starts `1C AC 1C AC 1C AC 1C AC 1C AC 1C AC 1C AC 1C AC 1C 9D 1C 9D 1C 8E 1C 8E 1C 8E 1C 8E 1C 8E 1C 8E`.
- Caller sub_58F16 (0x00058F16); single callsite 0x00059008: r4=h'F6D2 (0x00059002), r6=r12 query (extu.b of caller arg r6 at 0x00058F36), r5=r8=h'1128A scale (0x00058F3C), jsr sub_22F80 (0x00059006/0x00059008).
- Query index r7 = extu.b of stack byte at +0x4F, shifted left once (0x00058FFA); if r7 > 4 the call is skipped to 0x00059036 (0x00058FFE-0x00059000). Effective index range is therefore 0..4 entries.
- Result r0 stored word at FFFF8D94 (gbr=FFFF8D90, 0x00059010).
- Conditional status path (only when FFFFB660+4 == 1 and FFFFB660+5 == 0): read long at FFFF2150+0x934 (0x00059022), set FFFFB665 byte to 1 (0x00059026), store long at FFFFB660 (0x00059028).
- No references to FFFF8D94 in LST besides the RAM declaration (no consumers traced).

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of the 16-entry uint16 table.
- Downstream consumers of FFFF8D94 and of the FFFFB660/FFFFB665 status pair.
- Full sub_22F80 behavior beyond this callsite.
" instructions">
WO90186 trace evidence