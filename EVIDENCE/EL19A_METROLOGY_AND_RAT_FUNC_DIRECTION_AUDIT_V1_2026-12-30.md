# EL19A metrology register and A2L RAT_FUNC direction audit — V1

**Date:** 2026-12-30  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / 1 MiB  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Scope:** Reconcile selected EL19A calibration axes, scalar unit candidates and donor A2L conversions using the master xref pool. This is a read-only evidence supplement. It does not change ROM bytes, XML/XDF calibration definitions, target parser code or generated v1 pool outputs.

## Executive disposition

The xref pool adds practical value as a second-pass metrology aid:

1. It corroborates two existing target axes against multiple Nissan donor A2Ls: the AN27 ECT grid at `0x0EBC8` and the load grid at `0x0EBD8`.
2. It exposes useful candidate fixed-point factors for the three cold-enrichment curves: donor Z scaling is `1/128` for `mTKUBAS`, and `1/64` for `mTKUBIC2` and `mTKUBN2`. These are donor declarations, not permission to change target Z scaling.
3. It provides candidate physical units for `0x094AC`, `0x09657` and `0x09828`, but target-side arithmetic is not yet sufficient to promote those units.
4. A critical standards-direction defect was found in the current A2L indexer's interpretation of `RAT_FUNC`. Until corrected and rebuilt, its derived `linear_formula`, `linear_scale` and `linear_offset` fields must not be treated as raw/internal-to-physical conversions.

## 1. RAT_FUNC direction: correction required

ASAM MCD-2 MC defines the `RAT_FUNC` relationship as:

```
INT = (a*PHYS^2 + b*PHYS + c) / (d*PHYS^2 + e*PHYS + f)
```

Thus for the affine constant-denominator case (`a=d=e=0`, `b!=0`, `f!=0`):

```
INT = (b*PHYS+c)/f
PHYS = (f*INT-c)/b
raw-to-physical scale  = f/b
raw-to-physical offset = -c/b
```

The current `tools/romraider_ref_index.py` computes and labels `b/f` and `c/f` as forward raw-to-physical. Those are the coefficients in the opposite direction. For the selected examples:

| Method | A2L coefficients (a b c d e f) | Correct internal/raw → physical | Current indexer formula if used raw → physical |
|---|---|---|---|
| `COMP_0009` | `0 1 0 0 0 0.78125` | `0.78125 * raw %` | `1.28 * raw` |
| `COMP_0144` | `0 1 0 0 0 0.000488281` | `0.000488281 * raw ms` | `2048.001049 * raw` |
| `COMP_0278_S` | `0 1 40 0 0 20` | `20 * raw - 40` | `0.05 * raw + 2` |
| `COMP_0427_S` | `0 1 0 0 0 0.0298023` | `0.0298023 * raw 1/s²` | `33.554457 * raw` |
| `COMP_0442_S` | `0 1 0 0 0 0.00190735` | `0.00190735 * raw 1/s²` | `524.287624 * raw` |

This is a direction/semantics defect, not evidence that the six source coefficients are corrupt. The raw declarations remain authoritative. Non-affine `RAT_FUNC` forms still require explicit inversion analysis; they must not be force-labelled as affine.

**Repository impact:** `CONTROL/WO70118.md` and `EVIDENCE/COMPU_METHOD_TARGET_VERIFICATION_V2/` currently certify the `b/f,c/f` normal form as raw-to-physical. That conclusion is directionally wrong under the standard. V2's zero formula-disagreement count confirms internal consistency with the parser's chosen equation; it does not independently validate the physical conversion direction. The 109 verifier dispositions are not reclassified by this audit: V2 had 0 target arithmetic matches, 2 partial/missing-factor, 1 donor-only and 106 unavailable. Re-run the verifier only after a separately scoped parser correction and preserve the original V2 outputs as historical evidence.

The existing master pool v1 derived conversion columns inherit this risk wherever the source method is `RAT_FUNC`. Use original A2L `COEFFS`, symbol, unit, source path and hash as provenance; quarantine the generated forward-conversion fields pending corrected extraction/rebuild.

## 2. Target axis reconciliation

### `0x0EBC8` — AN27 ECT axis

EL19A's reader uses `U8[FFFF84B8]`, the filtered/rescaled AN27 ECT query. The target fixed breakpoints are raw `0,32,64,96,128,160,192,224`; the target transformation `C = raw*0.625 - 40` gives:

`-40, -20, 0, 20, 40, 60, 80, 100 °C`.

V6, Juke and 4Y713 A2Ls all identify the analogous `mTKUBAS` curve with an eight-point fixed axis from `-40` to `100`°C at 20°C spacing. Correctly inverting the A2L axis method yields `PHYS = 20*index - 40`, which produces the same physical knots. The target query-byte encoding and donor sample-index encoding differ, but the physical grid agrees.

**Disposition:** target ECT axis = HIGH confidence; `mTKUBAS` family/name = provisional donor corroboration; Z remains `Raw_UBYTE`.

### `0x0EBD8` — load axis

The EL19A reader uses `U8[FFFF849A]` against axis object `0x0E092`, whose raw knots are `0,16,32,48,64,80,96,112`. Target scaling `0.78125 %/count` gives `0,12.5,25,37.5,50,62.5,75,87.5 %`.

V6, Juke and 4Y713 A2Ls identify analogous `mTKUBIC2/mLKUBIC` using `COMP_0009`, whose correct raw-to-physical scale is also `0.78125 %/count`. This is direct independent corroboration of the existing target axis. It is also a concrete example of the current indexer returning the inverse value (1.28) when its output is misread as raw-to-physical.

**Disposition:** target load-axis unit/scale = HIGH confidence; donor name = provisional; Z remains `Raw_UBYTE`.

### `0x0EBE8` — do not import donor RPM

The EL19A reader uses `U8[FFFF85A9]` against axis object `0x0E09A`, raw points `0,32,...,224`. The donor `mTKUBN2/mLKUBN` declares `COMP_0000`, 25 rpm/count. That conversion is **not transferable**: the target query is derived timer/capture state, not a target-proven engine-speed signal. Keep the axis raw. This is a useful negative-control result from the xref pool.

## 3. Donor fixed-point Z factors for the cold-enrichment family

The A2L records consistently declare:
- `mTKUBAS` Z via `COMP_0044`: `1/128` per raw count.
- `mTKUBIC2` and `mTKUBN2` Z via `COMP_0066`: `1/64` per raw count.

EL19A's cold-enrichment consumer combines these lookup outputs with right-shift operations (`>>6`) on the active branch. The arithmetic is compatible with fixed-point factor handling, but does not alone prove that every donor Z conversion is identical in the target. Therefore this is recorded as a high-value **donor factor hypothesis**, not a target XML scaling promotion. Existing V23/V24 Z presentation stays raw.

## 4. Scalar unit candidates

| Target | Donor analogue | Correct donor raw-to-physical candidate | Target-side state | Disposition |
|---|---|---|---|---|
| `0x094AC`, raw 215 | `mINTEGLV` | `0.0298023 1/s²/count` | `sub_661D6` reads it via base `0x094A0` in a threshold-comparison path; exact gain equation not closed | Keep raw; candidate only |
| `0x09657`, raw 15221 | `mPROPGLV` | `0.00190735 1/s²/count` | No bounded target reader identified; odd-aligned address | Keep raw; candidate only |
| `0x09828`, raw 8192 (`0x2000`) | `mTPSLMT` exact U16_BE payload match | `0.000488281 ms/count`; candidate value `3.999997952 ms` (~4 ms) | `sub_816FE` uses it as a TPS-related deviation/event threshold; donor belongs to software-limp-home function group | Keep raw; do not turn into a performance tuning item or assume target comparator uses milliseconds |

The donor units are well established in their respective A2Ls. Transfer to EL19A remains provisional until target-side arithmetic, comparison domain and timebase match.

## 5. Injector correction and timer-unit boundary

The target-side path for `0x08578` and `0x08E64` is already instruction-traced. The bytes `0x5C` (92) and `0x4B` (75) feed:

`D = max(0, 0x4B + ASR7((0xAF - U8[FFFF852A]) * 0x5C))`

and write `U16[FFFF1D6E]`. Later timer shaping uses `floor(v*25/8)` DCNT counts, with DCNT clock `EXTAL/32`; nominal added time is `100*v/EXTAL seconds`. The actual board EXTAL frequency and pin-level injector-on time are not established. Therefore a millisecond, microsecond or battery-voltage conversion is not justified.

## 6. Source pins and reproducibility

The donor A2L source files used in this audit are pinned by Git blob SHA-1:

| Source | Path | Git blob SHA-1 |
|---|---|---|
| V6 | `EVIDENCE/64811000p2_m.a2l` | `017f82c337667ead4780eb24316eae5420d88d54` |
| Juke | `EVIDENCE/Nissan Juke 1.6-dig-T S19 (9APCTDEM06)/Nissan Juke 1.6-dig-T S19 (9APCTDEM06)/RFCC_2XHK19BDF1.a2l` | `b99e142f781c9e6d7982a439609172a069a9a2d8` |
| 4Y713 | `upload/4y713/64601000_m3.a2l` | `10c31082eb13e9582fd80f4a34f3ea39c6b49efb` |

Additional target anchors:
- `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml`, blob `0b1d71772b3afe63f6e91035ee4206c828225538`.
- `CALIBRATIONS/EL19A_8CMCKRN5_curated_v24.preview.xml`, blob `82c2cbc94e63d36c581bd2e9d872c773144096b7`.
- `EVIDENCE/EL19A_FUEL_ENRICHMENT_LATENCY_TARGET_TRACE_V1.md`, blob `890dbce6a610be592163e0af199b02e5c8aab0ca`.
- `EVIDENCE/EL19A_NISSAN_SERVO_PI_FAMILY_LABEL_PROMOTION_V1_2026-12-29.md`, blob `6243144af93f6ab96420eddf8eec8ef8efc30e10`.
- `EVIDENCE/EL19A_0F0B2_APS_TPS_LIMP_HOME_CROSSWALK_AND_PATENT_CONTEXT_2026-12-27.md`, blob `2d601ba0d603f95fab8bc963ecfd26f81152720b`.

The standards basis is ASAM MCD-2 MC v1.6.1's `RAT_FUNC` definition (`INT=f(PHYS)`) and inverse conversion rule. The current indexer implementation is pinned at blob `310d6a711b7059ff42d97dd21450c3aff6856ef6`; `CONTROL/WO70118.md` is pinned at `594b989e2224d1df5d1a0a48536851387be70ca4`.

## 7. Scope boundary and next action

No parser, XML, XDF, ROM, LST or existing work-order file was edited for this audit. The target-side raw definitions remain unchanged. The necessary follow-up should be a bounded parser correction that:
1. preserves the six source coefficients;
2. emits explicitly named internal-to-physical and physical-to-internal conversions;
3. analytically inverts affine `RAT_FUNC` cases only when valid;
4. keeps nonlinear / non-invertible / zero-denominator methods unclassified instead of forcing linear formulas;
5. rebuilds the affected A2L index fields and adds regression tests for both directions;
6. re-runs the 109-record verifier without treating donor-only formula agreement as target proof.

Until that correction is complete, downstream pool consumers must read the original coefficients and this direction-audit table, not the old `linear_formula/linear_scale/linear_offset` fields.


## Parser correction completion — 2026-12-30

The parser-direction issue identified in this V1 audit has been corrected and verified. Canonical parser v1.3.0 now emits the standards-declared PHYS→INT RAT_FUNC equation separately from the analytic INT→PHYS inverse. The V3 verifier passed 37 focused tests, re-ran all 109 original records, found 71/71 affine methods agreeing in both directions, and recorded zero formula disagreements. The target disposition counts did not change; this is still donor-conversion conformance, not target physical-unit proof.

The master pool was rebuilt using parser v1.3.0. It contains 5,633 separate COMPU_METHOD rows, including original coefficients, source unit, declared conversion direction, and both affine directions where supported. See EVIDENCE/EL19A_RAT_FUNC_DIRECTION_CORRECTION_V2_2026-12-30.md, EVIDENCE/COMPU_METHOD_TARGET_VERIFICATION_V3/verification_summary.json and REFERENCE_POOL/README.md. V1's historical audit statements about the old active parser remain as-of-that-run evidence.


## Target metrology reassessment V2 — 2026-12-30

A follow-on inspection corrected one query-source statement that the V1 summary had inherited from older WO evidence. The 0x0EBE8 lookup at 0x4DB1A consumes U8[FFFF85A9], because 0x4DB1C is the JSR delay slot and transfers the 0x4DB16 R0 load into R6 before sub_22EFC begins. U8[FFFF849A] is the preceding 0x0EBD8 lookup query. The exact matching M4R TCO/Celsius vector remains a structural false friend.

With the corrected source, the donor mLKUBN 25 rpm/count conversion is a plausible numeric analogue for the FFFF85A9 capture-reciprocal-derived byte, not a rejected transfer; actual RPM remains unproven until the target capture timer/timebase is resolved.

The target cold enrichment product is now written explicitly as `((((C*L)>>6)*R)>>6)*U8[FFFF84ED]`. Its two target Q6 reductions are consistent with donor 1/64 factors for L and R, but do not identify the complete normalization or prove Z values; the C donor 1/128 factor is not separately demonstrated. All XML/Z displays remain Raw_UBYTE.

The corrected scalar candidates and full dispositions are in `REFERENCE_POOL/target_metrology_register_v2.tsv`; the Z/product comparison is in `REFERENCE_POOL/cold_enrichment_fixed_point_audit_v1.tsv`. Full report: `EVIDENCE/EL19A_TARGET_METROLOGY_REASSESSMENT_V2_2026-12-30.md`. No V23/V24 XML/XDF values or ROM bytes changed.
