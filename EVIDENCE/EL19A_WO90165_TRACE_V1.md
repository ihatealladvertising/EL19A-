# WO90165 — Trace 0x0E9EC in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90165.

## Result

- Root 0x0E9EC: bytes at 0x0000E9EC: `80 80 80 80 81 89 91 9A`.
- Caller: sub_40F1A at 0x00040FCA sets r4=0xE9EC, r5=FFFF84D4+0x4A byte, jsr sub_22DF8 at 0x00040FD0 when GBR+0x56 bit0 set. Result r2.
- Store: FFFF2150+0x5F1 byte r2 at 0x00040FDC.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of table.
- Full behavior of helper sub_22DF8 and downstream consumers.
