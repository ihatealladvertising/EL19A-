# WO90152 — Trace 0x0E4CC in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90152.

## Result

- Table root: bytes at 0x0000E4CC (within larger block at 0x0000E48C): `FE FE FE 66 4D 40 66 FE` (8 bytes).
- Caller: `sub_4F6DE` at 0x0004F6DE. GBR = FFFF1000.
- Query: byte at FFFF859C+0x0D, extu.b, passed as r5 to `sub_22DF8` at 0x0004F6F4.
- Table read: r4 = 0x0E4CC, jsr `sub_22DF8`. If r5 >= 0xE0, returns byte at r4+7 (`FE`); otherwise delegates to `loc_23508`.
- Result: stored to GBR+0x90 (FFFF1090) at 0x0004F6FE.
- Downstream: result compared/clamped against the helper return; if FFFF1D99+0x07 bit 0x80 is set, byte at 0x87A9 is added to query. Final OR/AND of bit 0x80 stored back to FFFF1D99+0x07 at 0x0004F722. Additional reads from FFFF849A+0x5D and FFFF1D99+0x59 follow.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of 0x0E4CC table and downstream FFFF1D99+0x07 bit.
