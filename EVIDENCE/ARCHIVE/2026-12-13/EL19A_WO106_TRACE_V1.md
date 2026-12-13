# WO106 — OBD PID 0x44 FFFF1C7A and divisor

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO106.

## Result

FFFF1C7A appears only as a RAM declaration (.res.b 1) in the pinned listing; no code reference (read or write) was found. The divisor feeding OBD Mode 01 PID 0x44 cannot be identified from this surface. FFFF1C9A has 5 references (writer sub_4E0E4 at 0x4E1F8 per WO90094).

## Disposition

RECORD_ONLY (bounded negative). No XML changes.

## Unresolved

- Writer/consumer of FFFF1C7A.
- Divisor for OBD PID 0x44.
