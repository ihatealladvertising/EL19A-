# WO90119 — Trace 0x0B422 query source

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90119.

## Callsite / reader

- Function: sub_969C2 (GBR = FFFF9C10; secondary base r3/r11 = FFFF2150).
- Only caller: routine at ~0x707?? calling at PC 0x70880-0x70884 (`mov.l off_70A74, r2 ; h'969C2` / `jsr @r2`).
- Target surface pointer: off_96E3C = 0x0B422, loaded at 0x96C3E into r14.
- Actual data-read PC: 0x96C7A `mov.w @(r0,r14), r6` (UWORD read from 0x0B422 + index).
- Sink: 0x96C7E `mov.w r6, @(r0,r3)` with r3=FFFF2150, r0=0x748 → U16[FFFF2898].

The same routine also reads 0x0B5A2 (0x96C44, sink FFFF289E), 0x0B522 (0x96C58, sink FFFF289C), 0x0B4A2 (0x96C6E, sink FFFF289A).

## Query index arithmetic (0x0B422 read)

Index r0 at 0x96C78 = (r13_original << 4) + (r4_original << 1), where r13_original is a 0..7 index from a FFFF1D12-based lookup (0x96B00-0x96B48) and r4_original is a 0..7 index from a FFFFEB0-based lookup (0x96BEC-0x96C28). r13/r4 are axis indices; their exact physical producers remain unresolved.

## Query producer (unresolved)

r13 axis derived from FFFF9C10+0x24 / FFFF9C10+0x1C (RAM words) at 0x96AEA-0x96B1E; r4 axis derived from FFFFEB0 table lookup against r12 (FFFF859C-based). No physical unit assigned. Branch alternatives: index clamping/selection loops at 0x96B30-0x96C28 (8-entry tables).

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Exact physical producer of r13/r4 axis indices.
- Downstream consumer of FFFF2898.
