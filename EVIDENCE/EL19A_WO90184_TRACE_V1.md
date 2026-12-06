# WO90184 — Trace 0x0F4C2 in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90184.

## Result

- Root 0x0F4C2: bytes at 0x0000F4C2 (16 bytes): `50 50 50 50 50 50 6C 5C 19 1F 26 2D 3C 4C 60 78`.
- Caller: sub_464BE (0x000464BE), single callsite 0x00046538: r4=h'F4C2 (mov.l off_4666C), r6=extu.b of byte at FFFF859C+8 (query), jsr sub_22EFC (0x00046534/0x00046538). Helper result r0 stored byte at FFFF16F6 (r12=h'FFFF1054 + 0x6A2) at 0x00046540.
- Alias: query source FFFF85A4 <- FFFF85CC (per resolver); pre-read byte FFFF85A4.
- No other references to FFFF16F6 in LST besides RAM declaration (no consumers traced).

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of table.
- Downstream consumers of FFFF16F6.
- Full helper sub_22EFC behavior and branch conditions beyond the captured callsite.
" instructions">
WO90184 trace evidence