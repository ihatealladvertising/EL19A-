# WO90208 — Trace 0x10ECA in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90208.

## Result

- Root 0x10ECA: bytes at 0x00010ECA (16 bytes, 8x UWORD BE): `81 B8 81 22 80 32 7F 06 7D E4 7D 6C 7D 6C 7D 6C`.
- Paired table 0x105DC: bytes at 0x000105DC (16 bytes, 8x UWORD BE): `00 00 00 1E 00 3C 00 64 00 96 00 C8 00 F0 01 18`.
- 0x10ECA is used as the main table (first arg r4) to helper sub_22F80, paired with breakpoint table 0x105DC (r5). Single helper family.
- Callsite 1 (only callsite found in bounded LST search): 0x0007006C (in sub_7004E) — r4=0x10ECA, r5=0x105DC, r6=extu.w(UWORD at r13+0x16 = 0xFFFF854A). jsr sub_22F80. Result r0 -> stored UWORD at @r15 (temp); second lookup uses 0x10EAA (different root) and result blended/clamped into FFFF2150+0x922/0x924.
- No resolver table-lookup row keyed to 0x10ECA (resolver_is_target_proof=false); bounded target-side reader search found the single callsite above.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of 0x10ECA/0x105DC tables.
- Query producer for the UWORD at 0xFFFF854A not fully traced.
- Downstream consumers beyond the immediate stores.
- Relationship between 0x10ECA and sibling root 0x10EAA (used in same function).
