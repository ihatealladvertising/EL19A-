# WO90182 — Trace 0x0F256 in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90182.

## Result

- Root 0x0F256: bytes at 0x0000F256 (16 bytes): `80 80 80 80 80 80 7C 78 74 70 6C 68 65 61 5D 59`.
- Caller: sub_70620 at 0x000708C8 calls sub_A8736 (jsr @r2). Inside sub_A8736 at 0x000A8AC0 sets r4=0xF256 (mov.l off_A8BB4), r5=extu.b of computed query (shll2 of byte at FFFF84BA+6 scaled), jsr sub_22E10 at 0x000A8AC4. Result r0→r4.
- Store: FFFF2150+0x970 = 0xFFFF2AC0 byte r4 at 0x000A8ACE (mov.b r4, @(r0,r11), r0=0x970, r11=FFFF2150).
- Secondary store: FFFF2150+0x96C = 0xFFFF2ABC byte r5 at 0x000A8AE2 (0 if FFFF860B bit7 clear, else byte at 0x8D6F).
- Single callsite for 0x0F256 in LST (mov.l h'F256 at 0x000A8AC0); no other readers of FFFF2AC0 in LST.
- Resolver downstream: none listed; query join=no_exact_map_and_callsite_row (unverified).

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of table.
- Full behavior of helper sub_22E10 and downstream consumers of FFFF2AC0/FFFF2ABC.
