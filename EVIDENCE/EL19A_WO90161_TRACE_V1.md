# WO90161 — Trace 0x0E858 in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90161.

## Result

- Root 0x0E858: bytes at 0x0000E858 (within dword_E850, offset 0x08): `40 40 40 40 40 40 40 40`.
- Caller path at 0x0004421E sets r4=0xE858 when FFFF1C78+0x20 >= 0x4000 and 0x87C7 bit0 set; then falls through to 0x00044262 with r6=FFFF859C+0x0C, helper sub_22DF8 jsr at 0x00044268.
- Resolver: no exact table lookup call keyed to this root.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of table.
- Full behavior of helper sub_22DF8 and downstream consumers.
