# EMS3110 / M4R optimal-advance raw map and axis extract V1

**Work order:** WO90329 (remains IN_PROGRESS)  
**Extraction date:** 2026-12-16  
**Evidence class:** paired A2L declarations + exact S19 raw calibration bytes; no executable/runtime path claims.

## Purpose and source pins

This file extends the declaration-only V1 optimal-advance analysis with the actual map bytes and source-local common-axis vectors. It keeps M4R-712 ED_2 and M4R-746 DOSMOT separate; they are related application variants, not independent corroborating votes.

| Source | A2L path | A2L SHA-256 | Git blob | S19 path | S19 Git blob | Image coverage |
|---|---|---|---|---|---|---:|
| M4R-712 ED_2 | `EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L` | `46d3b72236c23df8b49da74d399d0c75e52abb7f9c4ae57e66d4073262dedb8c` | `320f1a81f4f18dbe93032cd5d085a783471fd8f9` | `EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_2.S19` | `7ec066fe4670b161f7bc79170386dc4d9543c817` | 123904 bytes |
| M4R-746 DOSMOT | `EVIDENCE/renault new/m4r/RD9A0200_INV.A2L` | `bc75cb58146b52508ddad08726b5007975713df193877a338553af391ce3833d` | `447b3b8725652fe30e028d97167a7738e257b850` | `EVIDENCE/renault new/m4r/D9A0201653_DOSMOT.S19` | `682c420bb87c3038799be2910cf43fdeeab957e7` | 123904 bytes |

Each S19 supplied 3,872 valid S3 records, zero checksum failures, zero conflicting overlaps and 123,904 unique addressed bytes. The map and AXIS_PTS ranges used below were fully covered. M4R-746 decoded-image SHA-256 already pinned in the parent acquisition record: `2283cc8efc3d290fdf85eca0f1b2c05ec7d5cd41cb5c4fe8bfc305f59a24fa22`. M4R-712 decoded-image SHA-256 was not independently recomputed in this bounded extraction, so the exact Git blob plus A2L pin are retained instead of inventing it.

## Conversion direction

The A2L files declare `BYTE_ORDER MSB_LAST`; in the ASAP2 representation this means the most-significant byte is stored last, i.e. little-endian UWORD data. This agrees with the repository's M4R extractor.

Important: ASAM MCD-2 MC defines `RAT_FUNC` `COEFFS` as **INT = f(PHYS)**, unlike most other conversion types. For affine coefficients `0 b c 0 0 f`, the display conversion is therefore:

`PHYS = (RAW*f - c) / b`

This inversion is used for the physical display values below; raw bytes remain authoritative. Source: ASAM MCD-2 MC wiki, COMPU_METHOD conversion direction (RAT_FUNC exception): https://www.asam.net/standards/detail/mcd-2-mc/wiki/ . The same semantics are documented in ASAM MCD-2 MC 1.7.1 §4.7.38.

## Axis vectors

Both sources declare `Ctb_n` as a 20-point UWORD RPM axis. Its raw vector is identical in both states:

`[1600, 2600, 3000, 3400, 4000, 5000, 6000, 7000, 8000, 9600, 11600, 13200, 15000, 16400, 18400, 20400, 21600, 23000, 24000, 25600]`

Both use the source-local conversion `_CNV_A_R_ENSD_LINEA_24_CM`, coefficients `0 4 0 0 0 1`, unit `rpm`. Inverting the RAT_FUNC yields raw/4. Physical RPM vector:

`[400, 650, 750, 850, 1000, 1250, 1500, 1750, 2000, 2400, 2900, 3300, 3750, 4100, 4600, 5100, 5400, 5750, 6000, 6400]`

The 16-point `Ctb_eal` axis differs materially by source:
- **M4R-712:** raw `[1024, 2048, 3072, 4096, 5120, 6144, 7168, 8192, 9216, 10240, 11264, 12288, 13312, 14336, 15360, 16384]`; physical dimensionless values `[0.0625, 0.125, 0.1875, 0.25, 0.3125, 0.375, 0.4375, 0.5, 0.5625, 0.625, 0.6875, 0.75, 0.8125, 0.875, 0.9375, 1]`.
- **M4R-746:** raw `[1638, 2540, 3277, 4915, 6554, 8192, 9830, 11469, 13107, 14746, 17203, 19661, 22118, 24576, 27034, 29491]`; physical dimensionless values `[0.099976, 0.155029, 0.200012, 0.299988, 0.400024, 0.5, 0.599976, 0.700012, 0.799988, 0.900024, 1.049988, 1.200012, 1.349976, 1.5, 1.650024, 1.799988]`.

Both use `_CNV_A_R_LINEAR_____53_CM`, coefficients `0 16384 0 0 0 1`, unit `-`; physical coordinate is raw/16384. Do not merge these distinct engine-air-load grids.

## Map payloads

Each of the eight maps is a 20×16 MAP, 320 UBYTE cells, with `_REC_A1MAP_20_u1_u2_u2` and `FNC_VALUES 1 UBYTE COLUMN_DIR DIRECT`. The TSV stores each payload byte in original sequential storage order and includes the inverted physical display value. It intentionally does not assign a 20×16 row/column cell coordinate: the flat storage index preserves the source payload without assuming a display orientation beyond the declared record layout.

| Source | Map | Address | Raw min…max | Unique raw bytes | Display range (°CRK) |
|---|---|---:|---:|---:|---:|
| M4R-712 ED_2 | `Cmp_eal_n_vvtc_off_otl_iga` | `0xA002264C` | 80…175 | 77 | 6.375…42 |
| M4R-712 ED_2 | `Cmp_eal_n_vvtc_on_otl_iga` | `0xA002278C` | 87…191 | 82 | 9…48 |
| M4R-712 ED_2 | `Cmp_eal_n_vvtc_otl_iga` | `0xA00228CC` | 87…175 | 75 | 9…42 |
| M4R-712 ED_2 | `Cmp_eal_n_vvtc_otl_iga_alco` | `0xA002E44C` | 128…128 | 1 | 0…0 |
| M4R-746 DOSMOT | `Cmp_eal_n_vvtc_off_otl_iga` | `0xA0027504` | 88…175 | 76 | 9.375…42 |
| M4R-746 DOSMOT | `Cmp_eal_n_vvtc_on_otl_iga` | `0xA0027644` | 88…191 | 79 | 9.375…48 |
| M4R-746 DOSMOT | `Cmp_eal_n_vvtc_otl_iga` | `0xA0027784` | 88…175 | 76 | 9.375…42 |
| M4R-746 DOSMOT | `Cmp_eal_n_vvtc_otl_iga_alco` | `0xA00273C4` | 87…134 | 38 | -15.375…2.25 |

The three normal optimal-advance maps use `_CNV_A_R_IGRE_LINEA_48_CM` (M4R-712) or `_CNV_A_R_IGRE_LINEA_47_CM` (M4R-746), both coefficients `0 2.666666666666667 63 0 0 1`, unit `°CRK`. Physical value is `(raw − 63)/2.666666666666667`.

The flex-fuel warm-angle correction uses `_CNV_A_R_LINEAR_____30_CM` (M4R-712) or `_CNV_A_R_LINEAR_____28_CM` (M4R-746), coefficients `0 2.666666666666667 128 0 0 1`, unit `°CRK`. Physical correction is `(raw − 128)/2.666666666666667`. The entire M4R-712 correction payload is neutral raw 128 (zero after conversion); M4R-746 contains non-neutral corrections. Preserve this variant difference.

## Cross-variant byte comparison

| Corresponding map | Equal bytes / 320 | Different bytes | Raw Pearson r | Mean absolute display delta (°CRK) |
|---|---:|---:|---:|---:|
| `Cmp_eal_n_vvtc_off_otl_iga` | 41 | 279 | 0.942583 | 2.196094 |
| `Cmp_eal_n_vvtc_on_otl_iga` | 88 | 232 | 0.951883 | 2.066016 |
| `Cmp_eal_n_vvtc_otl_iga` | 74 | 246 | 0.949816 | 1.845703 |
| `Cmp_eal_n_vvtc_otl_iga_alco` | 6 | 314 | N/A (constant M4R-712 vector) | 4.116797 |

M4R-712/M4R-746 are correlated source variants, and calibration states differ. The comparison demonstrates the degree of payload divergence; it is not independent corroboration or evidence of a particular runtime selection/blending formula.

## Boundaries

- Directly supported: A2L map names/descriptions, dimensions, map addresses, source-local axis refs, storage type/layout, conversion methods, exact S19 bytes and source-local axes.
- Not established: which of the three maps is selected or blended at runtime, which VVT angle measurement drives any interpolation, interpolation law/validity/fallback, map reader code, hand-off to `Vxx_nom_iga`, knock-corrected `Vxx_iga_appl` / next-TDC output, or final coil/timer/peripheral event.
- The torque/efficiency parabola `Cmp_iga_efv_degr_a` remains a separate A2L branch; it is not merged into these three maps.
- No M4R label, unit, axis, scaling or value is promoted into EL19A production/tunable XML. All donor rows remain `is_target_proof=false` and `semantic_equivalence_asserted=false`.

**Disposition:** Raw map/axis extraction complete for the two pinned calibration states. WO90329 remains IN_PROGRESS for runtime map selection, timing hand-off, limit arbitration and output scheduling.
