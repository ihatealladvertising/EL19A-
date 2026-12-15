# WO90183 — Trace 0x0F2A6 / 0x0F39E in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90183.

## Result

- Root 0x0F2A6: bytes at 0x0000F2A6 (16 bytes): `00 1A 2E 40 80 CD FF FF 1E 1E 1E 1E 40 40 40 40`.
- Root 0x0F39E: bytes at 0x0000F39E (16 bytes): `14 6C 88 A4 C1 DD FF FF 14 14 14 14 14 14 14 14`.
- Shared caller: sub_36A80 (0x00036A80). Both roots read via mov.l at 0x00036C7A (r4=h'F39E) and 0x00036CDE (r4=h'F2A6), jsr sub_22EFC (0x00036C84 / 0x00036CE8).
- 0x0F39E path: query byte r2 = extu.b of (FFFF2ED5 + FFFF2ECC-derived) sum path; result r0 stored byte at FFFF2EDB (0x00036C8A) unconditionally after helper call; also mov.b r0 @(8,gbr) at 0x00036C86.
- 0x0F2A6 path: only when r2 != 0 (0x00036CD8 tst/bt); query r6 = extu.b of (FFFF2ED8 high byte) >> 8 (0x00036CE4 shlr8, 0x00036CEA extu.b); helper result r0 stored byte at FFFF2EDA (0x00036CEC). Additional long store FFFF2EDC occurs at 0x00036CFE on the FFFF2ED5 bit2-clear path (mov.l r0,@(h'1C,gbr)), value derived from FFFF84A4 word/0x9898 and shifted.
- Secondary branch for 0x0F39E: if FFFF2ED5 bit3 (0x08) set, FFFF2ED5 bit6 (0x40) clear, and FFFF2ED5 bit0-related conditions met, blend/multiply path stores word at FFFF2ED8 (0x00036CD0) and sets FFFF35C8 bit1 (0x00036CD6).
- Callsites verified in LST: 0x00036C7A and 0x00036CDE. No other references to FFFF2EDA/FFFF2EDB/FFFF2EDC in LST besides RAM declarations.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of both tables.
- Full behavior of helper sub_22EFC and downstream consumers of FFFF2EDA/FFFF2EDB/FFFF2EDC.
- Whether the FFFF2EDC long store is a persistent result or intermediate.
" instructions">
WO90183 trace evidence