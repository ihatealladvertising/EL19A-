# WO90126 — Trace paired peripheral sample scheduling/freshness

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90126.

## Result

sub_209A6 (0x209A6, INT_ATU31_IMI3A) is the paired peripheral sample scheduler. It repeatedly examines status byte 0xFFFF8641 and dispatches callback groups from tables 0x216EC (8), 0x2170C (14), 0x21744 (7), 0x21858 (6), 0x21760 (62), 0x21870 (3). Bit 0x02 at 0xFFFF8641 controls loop termination. It measures differences between readings of peripheral register 0xFFFFF430 around callback processing, stores measurements and updates max/threshold values. Timer units, callback purposes and physical meaning of status bits not established.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning of status bits and callback groups.
