# WO90155 — Trace 0x0E700 in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90155.

## Result

- Root 0x0E700: bytes at 0x0000E700 (within dword_E6EC, offset 0x14): `01 3B 60 7C 96 A4 B4 C4`.
- Caller: sub_45160 at 0x000452CE sets r4=0xE700, r5=extu.b of byte at GBR+0x164, jsr sub_22DF8 at 0x000452DA. Result stored at GBR+0x4A2 (mov.b).
- Second lookup at 0x000452E2 uses r4=0xE708 (root+8), r5=byte at GBR+0x168, jsr sub_22DF8 at 0x000452EE; result stored at GBR+0x165 (mov.b), then GBR+0x169.
- No additional callsites found for 0x0E700 in this resolver scope.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of table.
- Full behavior of helper sub_22DF8 and downstream consumers.
