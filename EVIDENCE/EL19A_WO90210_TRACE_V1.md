# WO90210 — Trace 0x10F6A in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90210.

## Result

- Root 0x10F6A: bytes at 0x00010F6A (16 bytes, 8x UWORD BE): `08 00 08 00 09 9A 18 00 28 00 29 9A 2C CD 30 00`.
- Paired table 0x112EA: bytes at 0x000112EA (16 bytes, 8x UWORD BE): `00 00 00 7B 00 9B 01 36 01 B3 02 26 03 A7 04 4C`.
- 0x10F6A is used as the main table (first arg r4) to helper sub_22F54, paired with breakpoint table 0x112EA (r5). Single helper family.
- Callsite 1 (only callsite found in bounded LST search): 0x000591E4 (in sub_591AC) — r4=0x10F6A, r5=0x112EA, r6=computed (shlr of mul result). jsr sub_22F54. Result r0 -> stored UWORD at gbr+0x7A. Sibling lookup uses 0x10F7A with same helper.
- No resolver table-lookup row keyed to 0x10F6A (resolver_is_target_proof=false); bounded target-side reader search found the single callsite above.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of 0x10F6A/0x112EA tables.
- Query producer (computed mul/shlr) not fully traced.
- Downstream consumers beyond the immediate store.
- Relationship between 0x10F6A and sibling 0x10F7A (used in same function).
