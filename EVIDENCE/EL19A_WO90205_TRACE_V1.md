# WO90205 — Trace 0x10BD8 in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90205.

## Result

- Root 0x10BD8: bytes at 0x00010BD8 (16 bytes, 8x UWORD BE): `00 64 01 2C 02 58 03 20 03 E8 04 B0 05 78 06 40` = 100, 300, 600, 800, 1000, 1200, 1400, 1600.
- Paired root 0x10BC8: bytes at 0x00010BC8 (16 bytes, 8x UWORD BE): `81 53 81 68 81 C6 82 2E 82 B6 83 60 84 2B 85 16` = 33107, 33128, 33222, 33326, 33462, 33632, 33835, 34070.
- 0x10BD8 is used as the breakpoint/axis table (second argument) to helper sub_22F54, paired with main table 0x10BC8. Single helper family; no direct read of 0x10BD8 outside sub_22F54.
- Callsite 1: 0x0006C050 (in sub_6BFxx) — r4=0x10BC8, r5=0x10BD8, r6=extu.w(UWORD at 0xFFFF855E). jsr sub_22F54. Result r0 -> extu.w -> r2 -> exts.w -> r11, blended with r13, stored UWORD at r8+0x402.
- Callsite 2: 0x000C07C4 — r4=0x10BC8, r5=0x10BD8, r6=extu.w(clamped computed UWORD from prior arithmetic). jsr sub_22F54. Result r0 -> extu.w r2, +0x8000 clamp to 0x7FFF, stored UWORD at 0xFFFF2150+0x928 (0xFFFF2A78) and 0xFFFF2150+0x926 (0xFFFF2A76); downstream added to FFFF2150+0x924 and stored at 0xFFFF2A76.
- No resolver table-lookup row keyed to 0x10BD8 (resolver_is_target_proof=false); target-side reader search found the two callsites above (bounded).

## Disposition

RECORD_ONLY. No XML changes.

## Unresolved

- Physical meaning/units of 0x10BC8/0x10BD8 tables.
- Query producer for callsite 2 (computed blend) not fully traced.
- Downstream consumers of FFFF2A76/FFFF2A78 beyond the immediate store.
- Whether the two callsites represent distinct operating paths or redundant evaluations.
