# WO90206 — Trace 0x10BE8 in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90206.

## Result

- Root 0x10BE8: bytes at 0x00010BE8 (16 bytes, 8x UWORD BE): `00 00 00 1C 00 28 00 31 00 39 00 40 00 46 00 51` = 0, 28, 40, 49, 57, 64, 70, 81.
- 0x10BE8 is used as the breakpoint/axis table (second argument) to helper sub_22F80, paired with main table 0x10BC8? No — paired table base differs: callsite 1 uses r4=0x10BE8 directly as the table base passed to sub_22F80 (r4=0x10BE8, r5=0xFB68, r6=query). Callsite 2 likewise r4=0x10BE8.
- Callsite 1: 0x000A3E6C (in sub_A3CFE) — r4=0x10BE8, r5=0xFB68, r6=extu.w(UWORD at r10+0x32E = 0xFFFF247E). jsr sub_22F80. Result r0 -> extu.w r2; cmp/gt r14,r2; if greater store UWORD at r10+0x812 (0xFFFF2962).
- Callsite 2: 0x000A4944 (in sub_A4664) — r4=0x10BE8, r5=0xFB68, r6=extu.w(clamped computed UWORD from prior arithmetic, capped at 0xFFFF). jsr sub_22F80. Result stored UWORD at r14+0x814 (0xFFFF...); downstream bsr sub_A3CFE.
- No resolver table-lookup row keyed to 0x10BE8 (resolver_is_target_proof=false); target-side reader search found the two callsites above (bounded).

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of 0x10BE8 table.
- Query producer for callsite 2 (computed blend) not fully traced.
- Downstream consumers beyond immediate stores.
- Whether the two callsites represent distinct operating paths.
