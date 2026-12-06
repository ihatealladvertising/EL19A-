# WO90185 — Trace 0x0F536 in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90185.

## Result

- Root 0x0F536: bytes at 0x0000F536 (16 bytes): `FF 37 2C 20 0C 0C 0C 0C 00 19 32 4B 64 7D 96 AF`.
- Adjacent root 0x0F52E: bytes at 0x0000F52E (16 bytes): `FF 37 2C 20 0C 0C 0C 0C FF 37 2C 20 0C 0C 0C 0C`. The two 8-byte rows at 0x0F52E and 0x0F536 are the two halves of one 16-byte table; only the low 8 bytes differ.
- Caller sub_973EC (0x000973EC), single callsite 0x00097436: r6=FFFF860B byte; guard requires bit5 set (0x000973F2), FFFF34C1+0x71 bit5 set (0x000973FC), FFFF34C1+0x49 bit3 set (0x00097404). Query value is extu.w of (byte at FFFF2150+0xA90)<<1, clamped to 0x00FF (0x00097408-0x0009741C); r5=r6.
- Base selection: r6 = byte at FFFF9860-0x70; r2 = byte at 0x8F08; if r6 >= r2 then r4=0xF52E else r4=0xF536 (0x0009741E-0x00097432).
- Helper sub_22DF8 result r2 stored byte at FFFF2150+0xAA5 = FFFF2BF5 (0x00097440).
- No other references to FFFF2BF5 in LST besides RAM declaration (no consumers traced).

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of the table and its two 8-byte rows.
- Downstream consumers of FFFF2BF5.
- Full sub_22DF8 geometry/branch behavior beyond the captured callsite.
" instructions">
WO90185 trace evidence