# WO90160 — Trace 0x0E848 in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90160.

## Result

- Root 0x0E848: bytes at 0x0000E848 (within dword_E840, offset 0x08): `7B 81 81 88 98 9E A1 A6`.
- Caller path at 0x00044244 sets r4=0xE848 (branch from FFFF1F9A+0x4C test); at 0x00044260 falls back to 0xE840; helper sub_22DF8 jsr at 0x00044268 with r5=extu.b of byte at FFFF859C+0x0C. Result r0.
- No catalog sink; downstream at 0x0004426E reads FFFF? (mov.b @(1,r14)).
- Resolver: no exact table lookup call keyed to this root.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of table.
- Full behavior of helper sub_22DF8 and downstream consumers.
