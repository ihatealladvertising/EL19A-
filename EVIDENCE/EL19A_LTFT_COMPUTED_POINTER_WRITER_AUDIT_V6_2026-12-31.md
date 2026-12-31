# EL19A LTFT computed-pointer writer audit — V6

**Date:** 2026-12-31  
**Disposition:** Bounded direct-base/computed-offset store audit; RECORD_ONLY.  
**Target:** Stock VERSA f501.bin, FID 8CMCKRN5, SH7058/SH705822N, 1 MiB.  
**ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Pinned annotated LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

## Result

The pinned listing was searched for literal pointer loads resolving to FFFF1C78 and nearby writes using that pointer or derived addresses. The search identified 94 direct literal pointer-load sites. The observed stores target offsets other than +0x0A, or have a proven lower bound excluding +0x0A.

No additional direct-base/computed-offset store to FFFF1C82 = FFFF1C78+0x0A was identified. sub_51E48@0x51E84 remains the only resolved write to the typed LTFT word. This is not a global proof against callback or arbitrary-pointer writes.

## Computed-offset candidate: sub_506A0 / PC 0x5086A

- 0x506BA: r9 = U8(r4).
- 0x506CC: r10 = r9.
- 0x506D2: shll r10; therefore r10 = 2 × U8(r4), range 0..510.
- 0x50856: r2 = FFFF1C78.
- 0x50860: adds fixed offset 0x0E to r2.
- 0x50868: r0 = r10.
- 0x5086A: stores a word at [r2+r0].

Effective destination: FFFF1C78 + 0x0E + 2×U8(r4). Minimum offset +0x0E excludes +0x0A / FFFF1C82. This is a real computed-pointer store, excluded by arithmetic rather than symbol-only xref.

## Other stores in direct-base blocks

| PC | Effective destination | Relevance |
|---|---|---|
| 0x28D04 | FFFF1C78 + 0x1B, byte | Not +0x0A |
| 0x290F6 | FFFF1C78 + 0x1A, byte | Not +0x0A |
| 0x3D4C2 | FFFF1C78 + 0x1A, byte | Not +0x0A |
| 0x42B9A / 0x42F64 | FFFF1C78 + 0x12, byte | Not +0x0A |
| 0x44A3A | FFFF1C78 + 0, byte | Separate normalized-factor output |
| 0x4B208 | FFFF1C78 + 8, word | Not +0x0A |
| 0x4DC1E | FFFF1C78 + 0x14, word | Not +0x0A |
| 0x4E142 | FFFF1C78 + 0x24, word | Not +0x0A |
| 0x4F6C4 | FFFF1C78 + 0x24, word | Not +0x0A |
| 0x5AD08 | FFFF1C78 + 5, byte | Not +0x0A |

The direct-base blocks at 0x7C6BA and 0x7CD18 read the +0x0A region but write to other structures (FFFF1860 and FFFFB2E0 derived destinations). They are not LTFT commits.

The adjacent xref hit at 0x447CE writes FFFF1C7E (base +6), not FFFF1C82. The 0x44BB8 access reads FFFF1C7E. Neither is an LTFT-word write.

## Direct xref reconciliation and remaining boundary

The corrected RAM xref still reports one resolved exact-word writer: sub_51E48@0x51E84, the 0x6400 setup/reset neutral seed. FFFF1C84 remains undefined/untyped.

This 94-site direct literal-base audit does not exclude:
1. a store through a pointer derived from another RAM root or loaded from a descriptor;
2. callback code receiving a structure pointer and writing a destination not statically rooted at FFFF1C78;
3. external persistence/restore mechanisms.

The callback sweep and arbitrary-pointer graph are not claimed complete. The adaptive writer to FFFF1C82 remains unlocated. sub_915A4 remains withdrawn as an established persistent LTFT updater; its status/qualification caller context is documented in V5.

RECORD_ONLY. No ROM bytes, calibration values, XML/XDF, axes/scalings, LST, scanner/tooling, live ECU state or hardware were changed or tested. No physical AFR, lambda, fuel-mass, injector-time or electrical conversion is inferred.

Next bounded step: trace callback/descriptor paths that can write into the FFFF1C78 structure or receive a destination pointer that could alias FFFF1C82. Do not reopen the excluded direct-base offsets or PI arithmetic.
