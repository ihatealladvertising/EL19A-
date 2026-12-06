# WO90163 — Trace 0x0E9C4 in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90163.

## Result

- Root 0x0E9C4: bytes at 0x0000E9C4 (within dword_E9BC, offset 0x08): `BD BD B3 A3 8F 84 80 80`.
- Caller: sub_40F1A at 0x00040F90 sets r4=0xE9C4, r5=0xE8DC, jsr sub_22EFC at 0x00040F96 when FFFF961A word < FFFF3517+0x14 word. Result r2.
- Downstream at 0x00040FA0 uses FFFF2150.
- Axis helper sub_22EFC.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of table.
- Full behavior of helper sub_22EFC and downstream consumers.
