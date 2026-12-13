# WO109 — Voltage-dependent lookup pair 0x0FB32 and 0x10A74

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO109.

## Result

Two callsites, both jsr sub_22F54 with r4=0x10A74, r5=0x0FB32 (h'FB32):

- 0x911C4 (r6 from extu.b of FFFF84BB+3), result r7 = r0<<8 - r0.
- 0x91720 (r6 = extu.b r10), result r5 = r0<<8 - r0.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning of tables 0x10A74 / 0x0FB32.
