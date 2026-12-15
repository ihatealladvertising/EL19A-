# WO90211 — Trace 0x10FFA in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90211.

## Result

- Root 0x10FFA: bytes at 0x00010FFA (16 bytes, 8x UWORD BE): `FF FF 71 02 71 02 71 02 71 02 71 02 71 02 71 02`.
- 0x10FFA is used as the table (first arg r4) to helper sub_22E60, not sub_22F54/sub_22F80/sub_22FAC. Single helper family.
- Callsite 1 (only callsite found in bounded LST search): 0x000A8A36 (in sub_A8A26) — r4=0x10FFA, r5=extu.w(shll8 of byte), jsr sub_22E60. Result r0 -> UWORD stored at FFFF2150+0x9FC (0xFFFF2B4C); compared against UWORD at FFFF1054+0x44C, branch to loc_A8D90 if less.
- No resolver table-lookup row keyed to 0x10FFA (resolver_is_target_proof=false); bounded target-side reader search found the single callsite above.

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of 0x10FFA table (appears as a 1-entry repeated constant 0x7102 with leading 0xFFFF).
- Query producer (byte -> shll8) not fully traced.
- Downstream consumers beyond the immediate store/comparison.
