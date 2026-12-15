# WO90189 — Trace 0x0FEE0 in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90189.

## Result

- Root 0x0FEE0: 128 bytes / 64 big-endian uint16 entries. Values are monotonically increasing after the first entries: `0, 257, 257, 257, 257, 257, 257, 262, 281, 315, ... , 56002, 59039, 62195`.
- Caller sub_369D0 (0x000369D0); single callsite 0x000369EA: r4=h'FEE0 (0x000369DE), r2 = word at FFFF182C+0x20 = FFFF184C (0x000369E0), r5 = extu.w(r2) then two shll2 operations (0x000369E6/0x000369E8) giving a lookup byte offset of index×16; jsr sub_22E98 (0x000369E4/0x000369EA).
- Geometry note: the ×16 byte stride covers eight uint16 entries per index, i.e. the 64-entry contiguous table is accessed as 8 rows × 8 uint16. The resolver's `uint16 64x1` label is a flat count, not a proven 1-D geometry; the exact 2-D shape remains unresolved.
- Result r0 stored word at FFFF84A4+2 = FFFF84A6 (0x000369EE-0x000369F2).
- Downstream named in the attached catalog: sub_36A08 and sub_388B4. No other direct references to FFFF84A6 in LST besides the RAM declaration.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of the 64-entry uint16 table and its 8×8 access shape.
- Meaning of the FFFF184C query word.
- Full sub_22E98 behavior and the exact consumer semantics in sub_388B4.
" instructions">
WO90189 trace evidence