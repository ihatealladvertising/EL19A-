# WO90127 — Trace PID 0x44 FFFF1C7A and divisor

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90127.

## Result

No direct code reference to FFFF1C7A was found in the pinned listing. Only the RAM declaration at 0xFFFF1C7A exists. No instruction reads or writes this address.

## Disposition

RECORD_ONLY (bounded negative). No formal FND/REC. No XML changes.

## Unresolved

- Whether FFFF1C7A is accessed via pointer indirection.
