# WO90166 — Trace 0x0E9FC in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90166.

## Result

- Root 0x0E9FC: bytes at 0x0000E9FC: `5F 63 6A 6C 6D 75 73 71` (annotated "_cjlmusqwxtonlge").
- Caller: sub_76744 at 0x00076884 sets r4=0xE9FC, r5=FFFF859C+0x0D byte minus 0x10 (clamped), jsr sub_22E10 at 0x0007688A. Result r2.
- Store: FFFF1054+0x26C byte r2 at 0x00076894.
- Inline note: sub_22E10 16-point UBYTE lookup; query gate 0x00..0xEF.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of table.
- Full behavior of helper sub_22E10 and downstream consumers.
