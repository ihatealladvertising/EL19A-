# WO90156 — Trace 0x0E748 in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90156.

## Result

- Root 0x0E748: bytes at 0x0000E748: `46 45 40 27 1E 35 46 46`.
- Caller: sub_5F478 at 0x0005F4C4 sets r4=0xE748, r5=extu.b of r2 (computed), jsr sub_22DF8 at 0x0005F4C8. Result stored at stack var_C+0x14 (mov.b r0).
- Resolver pre-reads: FFFF1E55 (b), FFFF8494 (w), FFFF8494 (w); aliases FFFF8496/8498.
- Sink per catalog: FFFF19C2:w at 0x5F508; downstream sub_5F518, sub_5F5A8.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of table.
- Full behavior of helper sub_22DF8 and downstream consumers.
