# WO90216 — Trace 0x12D58 in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90216.

## Result

- Root 0x12D58: bytes at 0x00012D58 (16 bytes, 8x UWORD BE): `00 00 00 08 00 10 00 1C 00 20 00 28 00 30 00 38`.
- 0x12D58 is the paired table to 0x128FE in helper sub_2319C. Bounded LST search found seven jsr callsites where 0x12D58 is loaded as a table base:
  - 0x0006810A (r4=0x12D58, r5=0x128FE)
  - 0x00068188 (r4=0x12D58, r5=0x128FE)
  - 0x000681D4 (r4=0x12D58, r5=0x128FE)
  - 0x00068D58 (r4=0x128FE, r5=0x12D58)
  - 0x000694E2 (r4=0x128FE, r5=0x12D58)
  - 0x00069718 (r4=0x128FE, r5=0x12D58, via r14)
  - 0x0006FE70 (r4=0x128FE, r5=0x12D58)
- No resolver table-lookup row keyed to 0x12D58 (resolver_is_target_proof=false); bounded target-side reader search found the callsites above.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of 0x12D58 table.
- Distinctness of the seven callsites.
- Query producers for each callsite not fully traced.
- Downstream consumers beyond the immediate stores.
- Whether 0x12D58 is main or breakpoint table (signature ambiguous across callsites).
