# WO90167 — Trace 0x0EA4C in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90167.

## Result

- Root 0x0EA4C: bytes at 0x0000EA4C (within dword_EA2C, offset 0x20): `57 62 6D 80 78 73 6E 69`.
- Caller: sub_9652C at 0x0009656C sets r4=0xEA4C, r5=extu.b of computed r2 (clamped), jsr sub_22DF8 at 0x00096570. Result r6.
- Store: FFFF2150+0x608 byte r6 at 0x0009657A.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of table.
- Full behavior of helper sub_22DF8 and downstream consumers.
