# V23 provisional label application — A2L KF7-312.3A[27] fuel-equivalence family

**Disposition:** APPLIED to the current curated V23 RomRaider XML and matching TunerPro XDF; donor-family semantics explicitly remain provisional where target evidence does not prove the exact Nissan symbol identity.  
**Date:** 2026-12-25  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB.

## Applied table labels

| Target address | Applied V23 title | Target-side basis | Retained calibration representation |
|---|---|---|---|
| `0x0DE5E` | `Nissan [P] mTMKTW — Minus KTW Basic Coolant Compensation` | `sub_22EB4` reader at `0x4B8E2`, query `U8[FFFF84B8]`; this is filtered/rescaled AN27 ECT. The signed result enters the warm-up fuel-blend arithmetic. A2L `mTMKTW` is the coolant-indexed 16-point Minus KTW Basic Value analogue. | Z remains `Raw_SBYTE`. The fixed helper breakpoints are `0,16,...,240`; target query conversion `x*0.625-40` supports the ECT axis `-40..+110°C) in 10°C increments. |
| `0x0ED44` | `Nissan [P] mTMKN — Minus KTW Rotation Compensation` | `sub_22DF8` reader at `0x4B88E), query `U8[FFFF85A8]`; A2L `mTMKN` is the 8-point Minus KTW rotation-compensation analogue. | Z remains `Raw_UBYTE`; raw sample-index axis retained. No donor RPM breakpoints or unit conversion imported. |
| `0x0EBC8` | `Nissan [P] mTKUBAS — Temperature Non-Balance Basic Table (AN27 ECT)` | Target query `U8[FFFF84B8]) (AN27 ECT); 8-point UBYTE result is stack-local. It is one multiplicand in the target cold-load enrichment calculation. | Z remains `Raw_UBYTE`; target ECT axis retained. |
| `0x0EBD8` | `Nissan [P] mTKUBIC2 — Temperature Non-Balance Load Table` | Target reader `sub_22EFC` at `0x4DB0C), query `U8[FFFF849A]), using axis object `0x0E092). It supplies the load term in the same cold-load enrichment calculation. | Z remains `Raw_UBYTE`; existing target-side load-axis definition retained. |
| `0x0EBE8` | `Nissan [P] mTKUBN2 — Temperature Non-Balance Rotation / Cold-Load Fuel Taper` | Target reader `sub_22EFC` at `0x4DB1A), query `U8[FFFF85A9]), using axis object `0x0E09A). It supplies the rotation-related term in the same calculation. | Z remains `Raw_UBYTE`; axis remains raw because the query's physical scale is not imported from the donor. |

The target consumer path combines the three `0x0EBC8/0x0EBD8/0x0EBE8` terms in `sub_4DAB0), stages the bounded cold-load enrichment in `FFFF1C8C), then carries it through `FFFF1C9E` / `FFFF1C9A` to the final fuel-pulse calculation at `sub_5425C`. This supports the target functional family while leaving the exact equivalence of the donor's three symbol names provisional.

## Explicit non-promotions

- `0x0ED4C` remains `[P] Engine Operating Correction Curve (0ED4C) [Legacy-v17]`. Its reader is known, but the current evidence does not establish a physical query or support assigning donor `mTMKTP). Do not label it `mTMKTP).
- `0x10FEA` already carries the provisional `mTTPINT` label and is unchanged. Its UWORD cells remain raw; the donor time conversion is not applied.
- `0x0A552` remains the target-confirmed multiplicative TP correction surface (neutral raw value 128), not a new A2L fuel-equivalence label.
- `0x0AF72` retains its raw/provisional fuel-charge-correction candidate title; its physical function and axes remain unresolved.
- No RPM conversion was added to `0x0ED44` or `0x0EBE8`; no donor Z conversions were imported for any of the five tables.

## Artifacts changed

- `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml`: applied the five titles and corresponding evidence descriptions; replaced the unresolved sample-index axis on `0x0DE5E` with the target-backed AN27 ECT breakpoint axis. The signed data scaling remains raw.
- `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xdf`: synchronized the five titles/descriptions and the `0x0DE5E` Celsius axis labels (`-40,-30,...,110)).
- No ROM, LST, A2L, calibration payload bytes, or unrelated XML/XDF table values were changed. No work-order lifecycle changes.

## Evidence references

- `CONTROL/WO65058.md): target query and consumer contexts, including `0x0DE5E`.
- `CONTROL/WO65239.md): reader-verified query inventory for `0x0ED44), `0x0ED4C), and the AN27-derived query family.
- `CONTROL/WO65181.md): bounded provenance of `FFFF85A9); its timer/capture-derived source must not be converted to RPM by donor analogy.
- Current curated V23 XML/XDF: target-side dimensions, storage types, axes and descriptions.

**Confidence:** target reader/query and consumer structure HIGH; donor A2L family-name assignment PROVISIONAL; physical Z units unproven except the explicitly signed storage interpretation on `0x0DE5E). Raw scaling retained throughout.
