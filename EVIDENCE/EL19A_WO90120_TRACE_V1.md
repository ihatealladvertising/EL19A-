# WO90120 — Trace 0x0B4A2 query source

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90120.

## Callsite / reader

- Function: sub_969C2 (GBR = FFFF9C10; secondary base r3/r11 = FFFF2150).
- Only caller: routine at ~0x707?? calling at PC 0x70880-0x70884.
- Target surface pointer: off_96E44 = 0x0B4A2, loaded at 0x96C60 into r12.
- Actual data-read PC: 0x96C6E `mov.w @(r0,r12), r8` (UWORD read from 0x0B4A2 + index).
- Sink: 0x96C76 `mov.w r8, @(r0,r3)` with r3=FFFF2150, r0=0x74A → U16[FFFF289A].

## Query index arithmetic

Index r0 at 0x96C6A = (r13_original << 4) + (r4_original << 1), same axis indices as the family (r13 from FFFF1D12 lookup, r4 from FFFFEB0 lookup).

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Exact physical producer of r13/r4 axis indices.
- Downstream consumer of FFFF289A.
