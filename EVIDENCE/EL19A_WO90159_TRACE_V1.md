# WO90159 — Trace 0x0E828 in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90159.

## Result

- Root 0x0E828: bytes at 0x0000E828: `4B 4B 4B 58 5D 5D 5D 5D` (annotated "KKKX]]]]").
- Caller: sub_4B03E at 0x0004B168 sets r4=0xE828, r5=extu.b of computed r2 (FFFF849A byte clamped), jsr sub_22DF8 at 0x0004B16C. Result r6.
- Result used with FFFF1054+0x1DE (byte) at 0x0004B176.
- No sink recorded in catalog.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of table.
- Full behavior of helper sub_22DF8 and downstream consumers.
