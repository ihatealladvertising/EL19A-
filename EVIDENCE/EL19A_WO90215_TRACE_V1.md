# WO90215 — Trace 0x12B5E in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90215.

## Result

- Root 0x12B5E: bytes at 0x00012B5E (16 bytes, 8x UWORD BE): `81 B8 81 22 80 32 7F 06 7D E4 7D 6C 7D 6C 7D 6C` (byte-identical to root 0x10ECA).
- Paired table 0x12B7E: bytes at 0x00012B7E (16 bytes, 8x UWORD BE): `00 00 00 1E 00 3C 00 64 00 96 00 C8 00 F0 01 18` (byte-identical to 0x105DC).
- Sibling root 0x12B3E: bytes at 0x00012B3E (16 bytes): `C0 24 BC F0 BA 98 B5 8E B0 3E AB 52 A8 1E A5 C6`.
- 0x12B5E is used as the main table (first arg r4) to helper sub_23170, paired with breakpoint table 0x12B7E (r5). Single helper family.
- Callsite 1 (only callsite found in bounded LST search): 0x000701AC (in sub_70172) — r4=0x12B5E, r5=0x12B7E, r6=extu.w(UWORD at FFFF84D4+0x16). jsr sub_23170. Result r0 -> extu.w r13; sibling lookup uses 0x12B3E with same helper; results blended into FFFF2150+0x922/0x924 area.
- No resolver table-lookup row keyed to 0x12B5E (resolver_is_target_proof=false); bounded target-side reader search found the single callsite above.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- 0x12B5E is byte-identical to 0x10ECA — likely an alias/duplicate of the same table; physical meaning unassigned.
- Query producer (UWORD at FFFF84D4+0x16) not fully traced.
- Downstream consumers beyond the immediate stores.
- Whether 0x12B5E and 0x10ECA are the same logical table or distinct copies.
- Helper sub_23170 semantics vs. other helper family.
