# WO90151 — Trace 0x0E434 in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90151.

## Result

- Table root: `dword_E434` at 0x0000E434; bytes `00 04 0F 09 01 00 00 00 00 00 00 00` (12 bytes).
- Caller: `sub_449C2` at 0x000449C2. GBR = FFFF1054.
- Query: reads word at FFFF8494, shifts right by 7 (`shlr2` x3 + `shlr`), saturates to 0xFF, stored/used as r5. Aliases noted in WO: FFFF8494 <- FFFF8496, FFFF8494 -> FFFF8498.
- First table read: r4 = 0x0E434, r5 = saturated query, jsr `sub_22DF8` at 0x000449F2. `sub_22DF8` returns byte at r4+7 if r5 >= 0xE0, otherwise delegates to `loc_23508`. Result stored to GBR+0x0A (FFFF105E).
- Second table read: r4 = 0x0E43C (r14 after +8), r5 from byte at FFFF859C+0x0D, jsr `sub_22E10` at 0x00044A0E. Result stored to GBR+0x0B (FFFF105F).
- Downstream: results at FFFF105E/FFFF105F are extended and multiplied with values from FFFF1D99+0x0A/+0x09/+0x08; final byte stored to FFFF1C78. Branch at 0x00044A40 sets/clears bit 0x40 in FFFF1D99+0x06 depending on whether the product is nonzero.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of 0x0E434 and 0x0E43C tables.
- Full behavior of `loc_23508`/`loc_2350C` delegation.
