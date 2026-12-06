# WO90149 - 0x0AB22 unresolved dynamic surface trace (bounded)

**WO:** WO90149 (owner `aistudio-sh705x-worker2-wo90149-20261206`)
**Target:** VERSA f501.bin, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**Listing:** `C:\Users\Vivian\AppData\Local\Temp\opencode\wo90076\stage16.lst` (SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`)
**Manifest row:** `EVIDENCE/EL19A_84_SURFACE_ASSIGNMENT_MANIFEST_V1.tsv` (WO90149 / 0X0AB22).

## Target bytes / geometry (revalidated)
- ROM 0x0AB22 (32 bytes shown, 3D uint8 8x8 per manifest): `80 80 80 80 80 80 80 95 80 80 80 80 80 80 80 99 80 80 80 80 80 80 80 99 80 80 80 80 8A 99 99 99 ...`

## Actual lookup call (verified)
- `sub_4E24C` (0x0004E24C) sets up and calls 3D/axis helper `sub_22C38` at `0x0004E2B8` (`jsr @r2; delay-slot mov.w @(h'16,r11),r0 -> r7 extu.w`).
- Args at call site: `r4 = off_4E47C = 0x0000AB22` (table base), `r5 = off_4E480 = 0x0000E24D` (Y axis), `r6 = off_4E484 = 0x0000E022` (X axis), `r7 = extu.w(word @(r11+0x16))` where `r11=0xFFFF859C` (word_4E330) => query is `U16[FFFF85B2]`.
- Pointer literals: off_4E47C @ 0x4E47C => 0xAB22; off_4E480 => 0xE24D; off_4E484 => 0xE022. Literals are not data reads.

## Caller/query context (bounded, from local window)
- Preceding selects byte input (stored to stack `@(h'38+var_35,r15)`): if `U8[FFFF1D81]` (r13=FFFF1D80, `mov.b @(1,r13),r0`) bit5 set, uses `0xFF` (r2= -1) else uses `U8[FFFF849A]` (`mov.b @r2,r2`, r2 from word_4E336=0xFFFF849A). Also computes/conditions around `U8[FFFF85A9]` (r11+0xD) via sub_22E10 on 0xE810 and stores to `FFFF1054+0x1C2`.
- Post-lookup: result byte in r0/r14 (`extu.b`), `r14 = r14 + 0x80` signed adjust; calls `sub_22DF8` with r4=0xEBB0 and r5=query byte from `FFFF85A9`; multiplies adjusted value by returned factor (`mul.l r14,r2`), passes through `sub_223FC`, adds 0x80 and clamps to 0..255 into r5/r4 path; then gated by `U8[FFFF1D99+0x7F]` bit7 to adjust by `(U8[0x8D38]-U8[0x8D3C])`; stores/uses result into `FFFF1054+0x2AE` on selected path (see 0x4E2F0..0x4E33A).

## Resolver cross-check
- Resolver row (proof=false): call 0x4E2B8 caller 0x4E25A helper 0x22C38 kind 3D_AXIS; pre-reads FFFF85A9/FFFF1D81/FFFF849A/FFFF85B2; aliases noted. Consistent with verified call-site and local pre-read evidence.

## Classification / unresolved boundary
- **Bounded classification:** 3D uint8 8x8 table at 0x0AB22 read via sub_22C38 at 0x4E2B8 (sub_4E24C). Axes/queries: X axis 0xE022, Y axis 0xE24D, Z/query word FFFF85B2 (r11+0x16). Result is post-processed (signed offset, scaling via sub_22DF8/sub_223FC, clamp/offset) before RAM sink.
- **Unresolved:** physical meaning/units of table/axes/result unproven. Full downstream consumer closure beyond observed local stores (FFFF1054+0x1C2/0x2AE, FFFF1D81 bit manipulation) not exhaustively traced. No donor semantics. No XML/ROM/LST edits.
