# WO90213 — Trace 0x128FE in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90213.

## Result

- Root 0x128FE: bytes at 0x000128FE (16 bytes, 8x UWORD BE): `00 30 00 3B 00 47 00 5A 00 61 00 6E 00 7C 00 8B`.
- 0x128FE is used as a table base (breakpoint/main) to helper sub_2319C across multiple paths. Bounded LST search found seven jsr callsites where 0x128FE is loaded as a table base:
  - 0x0006810A (sub_2319C)
  - 0x00068188 (sub_2319C)
  - 0x000681D4 (sub_2319C)
  - 0x00068D56 (sub_2319C)
  - 0x000694E2 (sub_2319C)
  - 0x00069718 (sub_2319C, via r14)
  - 0x0006FE70 (sub_2319C)
- Additional direct table-index read at 0x0006A388 (UWORD at 0x128FE).
- No resolver table-lookup row keyed to 0x128FE (resolver_is_target_proof=false); bounded target-side reader search found the callsites above.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of 0x128FE table.
- Distinctness of the seven callsites.
- Query producers for each callsite not fully traced.
- Downstream consumers beyond the immediate stores.
- Helper sub_2319C semantics vs. sub_22F54/22F80/22FAC/22E60 family.
