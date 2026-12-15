# WO90164 — Trace 0x0E9DC in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90164.

## Result

- Root 0x0E9DC: bytes at 0x0000E9DC: `7D 64 19 00 00 0C 0F 0F`.
- Caller: sub_401F6 at 0x000402EA sets r4=0xE9DC, r5=extu.b of byte at FFFF84B4+5, jsr sub_22DF8 at 0x000402F2. Result r2.
- Stores: FFFF?+0x260 byte r2 at 0x000402FA; +0x262 word r6 at 0x000402EC; +0x265 byte r2 at 0x000402E4.
- Resolver pre-reads: FFFF117A (w), FFFF84B9 (b) twice.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of table.
- Full behavior of helper sub_22DF8 and downstream consumers.
