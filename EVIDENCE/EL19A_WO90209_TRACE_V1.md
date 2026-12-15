# WO90209 — Trace 0x10EEA in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90209.

## Result

- Root 0x10EEA: bytes at 0x00010EEA (16 bytes, 8x UWORD BE): `00 00 01 F7 03 EF 05 E6 07 DE 09 D5 0B CC 0D C4`.
- 0x10EEA is used as a table (breakpoint/main) to helper sub_22FAC in multiple paths. Bounded LST search found four jsr callsites where 0x10EEA is loaded as a table base:
  - 0x00068F40 (in sub_68xxx): r4=0x10EEA (breakpoint), r5=main (r4 prior), r6=query; jsr sub_22FAC.
  - 0x00069046 (in sub_68xxx): r4=0x10EEA (main), r5=main (r7); jsr sub_22FAC.
  - 0x0006B19A (in sub_6Bxxx): r5=0x10EEA (breakpoint), r4=query base; jsr sub_22FAC.
  - 0x0006FBBE (in sub_6Fxxx): r4=0x1100A (main), r5=0x10EEA (breakpoint), r6=query; jsr sub_22FAC.
- Additional direct table-index reads at 0x00068A88 and 0x0006964C (UWORD at 0x10EEA+0x3E).
- No resolver table-lookup row keyed to 0x10EEA (resolver_is_target_proof=false); bounded target-side reader search found the callsites above.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of 0x10EEA table.
- Distinctness of the four callsites (operating paths vs. redundant evaluations).
- Query producers for each callsite not fully traced.
- Downstream consumers beyond the immediate stores.
