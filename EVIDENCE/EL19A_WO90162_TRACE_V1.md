# WO90162 — Trace 0x0E984 in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90162.

## Result

- Root 0x0E984: bytes at 0x0000E984: `A1 A1 A0 A0 9D 90 8A 99`.
- Caller: sub_28C36 at 0x00028C3A sets r4=0xE984, r5=extu.b of byte at FFFF84BB+4, jsr sub_22DF8 at 0x00028C40. Result stored to FFFF1000+0x1A (word) at 0x00028C4A.
- No catalog sink beyond that store.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of table.
- Full behavior of helper sub_22DF8 and downstream consumers.
