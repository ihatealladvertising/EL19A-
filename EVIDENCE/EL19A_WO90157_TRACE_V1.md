# WO90157 — Trace 0x0E7D8 in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90157.

## Result

- Root 0x0E7D8: bytes at 0x0000E7D8 (within dword_E7C0, offset 0x18): `68 6C 71 75 79 7C 80 80`.
- Caller: sub_43E48 at 0x00043E62 sets r4=0xE7D8, r5=extu.b of byte at FFFF84B8+4, jsr sub_22DF8 at 0x00043E6A. Result at r2.
- Sink per catalog: FFFF1208:b at 0x43E74; downstream sub_43E48.
- Alias: FFFF84BF -> FFFF84B8.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of table.
- Full behavior of helper sub_22DF8 and downstream consumers.
