# WO90212 — Trace 0x1100A in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90212.

## Result

- Root 0x1100A: bytes at 0x0001100A (16 bytes, 8x UWORD BE): `00 00 0C 00 18 00 24 00 30 00 3C 00 48 00 54 00`.
- 0x1100A is used as the main table (first arg r4) to helper sub_22FAC in three paths:
  - 0x00068AA8: r4=0x1100A (main), r5=breakpoint (loaded earlier), r6=query; jsr sub_22FAC.
  - 0x0006B19E: r4=0x1100A (main), r5=0x10EEA (breakpoint), r6=query; jsr sub_22FAC.
  - 0x0006FBBE: r4=0x1100A (main), r5=0x10EEA (breakpoint), r6=query; jsr sub_22FAC.
- Additional direct table-index reads at 0x00068F30, 0x00068FA4, 0x0006965A (UWORD at 0x1100A+0x3E).
- No resolver table-lookup row keyed to 0x1100A (resolver_is_target_proof=false); bounded target-side reader search found the callsites above.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of 0x1100A table.
- Distinctness of the three callsites.
- Query producers for each callsite not fully traced.
- Downstream consumers beyond the immediate stores.
