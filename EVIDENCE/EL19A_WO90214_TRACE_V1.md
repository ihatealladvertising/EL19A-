# WO90214 — Trace 0x12A2E in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90214.

## Result

- Root 0x12A2E: bytes at 0x00012A2E (16 bytes, 8x UWORD BE): `00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00` (all zero).
- 0x12A2E is used as the table (first arg r4) to helper sub_23128. Sibling root 0x12A0E used in the same function.
- Callsite 1 (only callsite found in bounded LST search): 0x000680A2 (in sub_68074) — r4=0x12A2E, r5=extu.b(shll8 of byte), jsr sub_23128. Result r0 -> UWORD stored at FFFF1054+0x6D4 (0xFFFF1728).
- No resolver table-lookup row keyed to 0x12A2E (resolver_is_target_proof=false); bounded target-side reader search found the single callsite above.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- 0x12A2E table is all zero — likely a null/placeholder table or a degenerate axis; physical meaning unassigned.
- Query producer (byte at 0xFFFF859C+0xD) not fully traced.
- Downstream consumers beyond the immediate store.
- Relationship between 0x12A2E and sibling 0x12A0E.
- Helper sub_23128 semantics vs. other helper family.
