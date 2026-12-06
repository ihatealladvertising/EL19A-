# WO90207 — Trace 0x10D6A in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90207.

## Result

- Root 0x10D6A: bytes at 0x00010D6A (16 bytes, 8x UWORD BE): `00 00 00 00 00 00 13 33 26 66 39 9A 4C CD 4C CD`.
- Paired table 0x10BB8: bytes at 0x00010BB8 (16 bytes, 8x UWORD BE): `00 00 00 92 01 24 01 48 01 6D 01 91 01 B6 FF FF`.
- 0x10D6A is used as the breakpoint table (first arg r4) to helper sub_22F54, paired with main table 0x10BB8 (r5). Single helper family.
- Callsite 1 (only callsite found in bounded LST search): 0x0006C24E (in sub_6Cxxx) — r4=0x10D6A, r5=0x10BB8, r6=extu.w(UWORD at r13+0x3F0 = 0xFFFF1444). jsr sub_22F54. Result r0 -> extu.w r2 -> stored UWORD at r13+0x46C (0xFFFF14C0); then mul.l with UWORD at r13+0x3F0, shlr16 -> stored UWORD at r13+0x452.
- No resolver table-lookup row keyed to 0x10D6A (resolver_is_target_proof=false); bounded target-side reader search found the single callsite above.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of 0x10D6A/0x10BB8 tables.
- Query producer for the UWORD at 0xFFFF1444 not fully traced.
- Downstream consumers beyond the immediate stores.
- Whether 0x10D6A represents a distinct operating path.
