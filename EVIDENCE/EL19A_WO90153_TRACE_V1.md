# WO90153 — Trace 0x0E520 / 0x0EEDE in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90153.

## Result

- Root 0x0E520: bytes at 0x0000E520 (within dword_E50C): `8C 88 84 81 80 7E 80 81`. Caller `sub_5FA70` at 0x0006136E sets r4=0xE520, r5=0xE032, jsr `sub_22EFC` at 0x0006137A. Result used for table lookup via `sub_21AC0` at 0x0006138E; downstream stores include FFFF903A/FFFF90B6.
- Root 0x0EEDE: bytes at 0x0000EEDE (within dword_EEDC): `06 10 1B 26 30 3C 50 50`. Caller path at 0x00062692 sets r4=0xEEDE, r5=0xE04A, jsr `sub_22EFC` at 0x000626A2. Result stored to FFFF2150+0x798 at 0x000626B0 and compared against FFFF9000+0x1AE; branch to 0x000626D0/0x000626CE. Additional store to FFFF9026 at 0x000626D0.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of both tables.
- Full behavior of helper `sub_22EFC` and downstream consumers.
