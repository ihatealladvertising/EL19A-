# JD80–JD87 MR20DE non-ASCD application-variant comparison (WO90313)

**Date:** 2026-12-15  
**Scope:** Read-only decode, identity verification, and full-image byte/factor comparison of all eight SH705520N images.  
**Cohort:** COHORT_A2_4CMCB1PDM1_JD80_JD87_NEXT_PRIORITY.  
**No ROM, A2L, XML, calibration, scanner, or semantic-definition changes were made.

## 1. Application matrix

Source: EVIDENCE/J10_MR20DE_EXPANDED_COHORT_V1.tsv and the ReproProgramming CSV row references recorded there. All eight are non-Russian J10 MR20DE applications, FID 4CMCB1PDM1, SH705520N / LOADER40, with 37 helpers and 253 table candidates. ASCD is absent from all eight.

| Image | Transmission | Drivetrain | VDC | ASCD |
|---|---|---|---|---|
| JD80D | MT | 2WD | Yes | No |
| JD81D | MT | 2WD | No | No |
| JD82D | CVT | 2WD | Yes | No |
| JD83D | CVT | 2WD | No | No |
| JD84D | MT | 4WD | Yes | No |
| JD85D | MT | 4WD | No | No |
| JD86D | CVT | 4WD | Yes | No |
| JD87D | CVT | 4WD | No | No |

## 2. Container and decoded-image identity

All eight files were retrieved from upload/E1JD80D.dat through upload/E1JD87D.dat. Decoding follows tools/sh705x_rom_loader.py, specifically _load_dat_percent6 and decrypt_consult_dat_word. The %6 frame sum-8 check was validated on every frame before decrypting the 32-bit words.

Each image has 16,562 valid %6 frames: 178 SBL frames and 16,384 application frames. Application payload totals exactly 524,288 bytes, with decoded coverage 0x00000..0x7FFFF.

| Image | Container bytes | Decoded SHA-256 |
|---|---:|---|
| JD80D | 645,965 | 8df9dcfa69f62ac1f82199881f2f1b97f35196f063653213a2b630aaf4eeb7c2 |
| JD81D | 645,965 | 0f590d12086a1885f06072c58da7bc3e87a5bb5ff8fbb690661f42d82c8b5b11 |
| JD82D | 645,955 | 75bace0ed2c8ac6a720ad0d9abb34f7ed754427ad416a96e178ef04ac8835e13 |
| JD83D | 645,955 | 830ba9f5af29e1199ee2eddcbdbe74fdae148513d923de5b848269ef2df40c5f |
| JD84D | 645,965 | c77c8fabcc8ffdb6eb3feaccc412e4ae19666cd666b0f00709ad7c19d164a023 |
| JD85D | 645,965 | 5cc99f31034d044717158121f65ec0a9f8c5a0c56374816b7682a25845a7367f |
| JD86D | 645,955 | c47defb4ce50fe6e0ea1f946f3b7aca0cdd2fba4d2889e3793639c6f7e27a969 |
| JD87D | 645,955 | 123211669353fcdf83491facdbf4f358d763dc4a43af02d0864bb68297af4240 |

All eight decoded SHA-256 values match the pinned decoded_rom_sha256 values in the expanded cohort manifest.

## 3. Cohort-wide result

- 521,193 / 524,288 bytes (99.410%) are identical across all eight images.
- 3,095 bytes (0.590%) differ across the cohort.
- All 3,095 differing bytes are confined to 0x0680C..0x0C22D (half-open range [0x0680C, 0x0C22E)).
- No byte outside that range differs.
- The differing positions form 727 contiguous runs when adjacent changed bytes are coalesced.

### Pairwise byte-difference matrix

Counts are differing byte positions across the full decoded 0x80000-byte images.

| | JD80 | JD81 | JD82 | JD83 | JD84 | JD85 | JD86 | JD87 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **JD80** | 0 | 18 | 3,076 | 3,083 | 49 | 56 | 3,088 | 3,095 |
| **JD81** | 18 | 0 | 3,083 | 3,076 | 56 | 49 | 3,095 | 3,088 |
| **JD82** | 3,076 | 3,083 | 0 | 18 | 3,069 | 3,077 | 22 | 30 |
| **JD83** | 3,083 | 3,076 | 18 | 0 | 3,077 | 3,069 | 30 | 22 |
| **JD84** | 49 | 56 | 3,069 | 3,077 | 0 | 18 | 3,058 | 3,066 |
| **JD85** | 56 | 49 | 3,077 | 3,069 | 18 | 0 | 3,066 | 3,058 |
| **JD86** | 3,088 | 3,095 | 22 | 30 | 3,058 | 3,066 | 0 | 18 |
| **JD87** | 3,095 | 3,088 | 30 | 22 | 3,066 | 3,058 | 18 | 0 |

The matrix is exactly the same as the previously completed JD60D–JD67D ASCD cohort (WO90290). This strongly indicates that the same application-factor byte layout is retained in the non-ASCD cohort. It does not establish that the actual table payloads are identical between ASCD and non-ASCD software.

## 4. Byte-factor decomposition

Each changed byte was classified by the smallest application-factor subset that explains its value across all eight images. The exact per-byte values and class are preserved in EVIDENCE/JD80_JD87_VARIANT_BYTE_DIFF_V1.tsv.

| Factor class | Bytes | Interpretation |
|---|---:|---|
| PURE_MT_VS_CVT | 3,039 | Transmission-only covariance |
| MULTI_FACTOR_MT+WD | 27 | MT/CVT × 2WD/4WD interaction |
| PURE_2WD_VS_4WD | 11 | Drivetrain-only covariance |
| PURE_VDC | 7 | VDC-only covariance |
| MULTI_FACTOR_MT+WD+VDC | 1 | Three-factor interaction at 0x06D74 |
| ALL_8_DISTINCT_OR_PER_IMAGE | 10 | Eight distinct values at 0x06D77, eight per-image checksum bytes, and embedded image-ID digit at 0x098A6 |
| **Total differing** | **3,095** | |

Specific anchors:
- Pure VDC bytes: 0x06A84, 0x073AA..0x073AD, 0x0BDA4, 0x0BDA7.
- Pure drivetrain bytes: 0x06F6E..0x06F6F, 0x07205, 0x07376..0x07379, 0x0A90A..0x0A90D.
- MT/WD interaction runs: 0x06F72..0x06F73, 0x0710E..0x0710F, 0x07139, 0x071B0..0x071B1, 0x07207, 0x0AA1A..0x0AA29, 0x0B117, 0x0B11C..0x0B11D.
- Three-factor interaction byte: 0x06D74; observed values by JD80..JD87 are E0 C0 60 40 60 40 60 40.
- Multi-flag byte: 0x06D77; observed values by JD80..JD87 are 22 00 32 10 62 40 72 50.
- Per-image checksum bytes: 0x072E4..0x072E7 and 0x072EC..0x072EF.
- Embedded image identifier digit: 0x098A6 ('0'..'7').

The dominant MT/CVT class accounts for 3,039 of 3,095 differing bytes (98.19%). This is byte covariance only; no physical table names, units, or tuning semantics are inferred.

## 5. Interpretation and limits

1. The eight decoded images share the same byte envelope outside the bounded variant window: 0x00000..0x0680B and 0x0C22E..0x7FFFF are cohort-wide identical.
2. The changed-byte pattern, pairwise matrix, and factor counts reproduce the JD60–JD67 ASCD cohort's result exactly. This supports a shared structural comparison model across the ASCD and non-ASCD subcohorts.
3. The 253 table-candidate count is inherited from the existing detailed scan index/manifest. This work did not rerun the table scanner, table crosswalk, or 1,011-function extractor for JD80–JD87. The JD60–JD67 scanner/function reports are supporting precedent, not a substitute for a fresh JD80–JD87 table/function deliverable.
4. No calibration semantics, physical labels, axes, scalings, or XML promotions are authorized or claimed.

## 6. Recommended next operation

Run matched A1/A2 cross-cohort comparisons (JD60↔JD80, JD61↔JD81, ... JD67↔JD87) to isolate the ASCD-present versus ASCD-absent delta while holding MT/CVT, drivetrain, and VDC constant. First compare full images and verify exact decoded hashes; then classify differences into data, identifiers, checksums, and any code changes. This is the highest-value follow-on because the two cohorts have the same FID/CPU and exactly matching within-cohort factor-difference matrices.

## Sources and artifacts

- CONTROL/WO90292.md — cohort classification and recommendation.
- EVIDENCE/J10_MR20DE_EXPANDED_COHORT_V1.tsv — exact source pins and application strings.
- tools/sh705x_rom_loader.py — authoritative %6 DAT decoder.
- EVIDENCE/JD60_JD67_VARIANT_BYTE_DIFF_V1.md — completed ASCD-cohort comparison.
- EVIDENCE/JD80_JD87_VARIANT_BYTE_DIFF_V1.tsv — exact 3,095-byte factor-classified difference set.
