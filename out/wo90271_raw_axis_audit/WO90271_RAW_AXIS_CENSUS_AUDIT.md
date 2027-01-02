# WO90271 raw-axis census audit — independent reconstruction

**Disposition:** READ_ONLY / RECORD_ONLY. No ROM, LST, A2L, XML, calibration, work order or tool source was changed. Structural byte evidence only, no sensor name, unit, scaling or physical function is assigned.

## 1. Input identities

| Input | SHA-256 |
|---|---|
| V22 XML | `82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553` |
| V22 reader-source JSON | `3ec573104ee793c0a622af29ed9df29d0ee9ba6d1a183bb1f5747e9bb08fd0a9` |
| EL19A target ROM `VERSA f501.bin` | `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` |
| EL13A comparator `EVIDENCE/23710-EL13A-08-C11-MR18DE-CVT.bin` | `50acb08f0e913a048d96846b0a87da633e787627b33dfea29110bd8b5d1af54a` |

Container and decoded SHA-256 for every image are in `WO90271_RAW_AXIS_AUDIT_IMAGE_MANIFEST.tsv`. The two 14ME6B revisions are supplemental comparators and are excluded from every six-image denominator.

## 2. Selection rules (reconstructed from the V22 source, not from the old TSV)

A candidate axis is a `<table>` element that:

* is a child of a top-level table (depth > 0) and its `type` contains `Axis`;
* has a `scaling` containing the literal text `Raw`, or equal to `Axis_Raw`;
* has a stored extent `width x sizex x sizey` of at least 8 bytes;
* has a `storageaddress`, and is deduplicated by that address.

Every axis that passes is stored once. Shared axes keep every parent root in `parent_root_addresses`. This rule reproduces the old artifact's axis rows exactly (99 addresses, all payload hashes equal).

## 3. Reproduced and corrected counts

| Quantity | Claimed | Reproduced |
|---|---:|---:|
| V22 top-level table roots | 114 | **108** |
| Unique raw-scaled child axes >= 8 bytes | 99 | **99** |
| Match in at least one of six MR20 images | 84 | **84** |
| Match in all six MR20 images | 45 | **45** |
| EL19A/EL13A differing roots (108-root population) | 15 | **14** |
| Top-level table payloads >= 8 bytes with a match | 97 | **199** of **321** |

The 114-root claim is not reproducible. Under the stated rule the V22 XML has **108** top-level roots that own an eligible raw-scaled axis. The old artifact's 114 came from mixing two populations: 99 real child axes plus 15 top-level tables whose own scaling is raw. Those 15 are table payloads, not axes, and must not be added to an axis denominator.

The 97 top-level-table-payload claim is also not reproducible. No recorded rule yields 97. The full top-level population of 321 payloads >= 8 bytes gives:

* exact full match in at least one image: **199**
* exact full match in all six images: **130**
* exact match at the same address in at least one image: **36**
* distinct payload SHA-256 values: 211 (123 of them match)
* match by root type: {'2D': 175, '3D': 24}
* matching roots inside the 108-root raw-axis set: **73**

The table-payload population stays separate from every axis count. It is not a fourth match denominator and is not combined with the 99 axes.

## 4. Per-image results

| Image | Full-payload matches | Same-address matches |
|---|---:|---:|
| QASHQAI | 67 | 0 |
| BB13D | 67 | 3 |
| 9AH3E | 69 | 1 |
| 4ME6B | 71 | 1 |
| 9SA1A | 60 | 0 |
| 3HN8A | 63 | 0 |

A full match means the complete stored extent appears byte-for-byte somewhere in that image. All matching offsets are listed per image in the TSV. A same-address match is a stricter sub-case and is recorded separately. A match is structural evidence only. It does not prove the two axes are equivalent and does not complete a query-equivalence test.

Supplemental comparators, kept out of the six-image denominator: 14ME6B 2018-07-03 matches 71 axes; 14ME6B 2018-08-02 matches 71 axes. They stay separate because they are two revisions of one ROM code.

The standalone Qashqai file `EVIDENCE/side project/Nissan_Qashqai_2006_2.0i_140_hp_Hitachi_BEDxxx_MECxxx_OBD_NR.bin` has SHA-256 `6c8073482993f55cb9821b94be08b95cd8d2a53243db79c018ced6b61f8448d2`. It is byte-identical to the decoded ZIP member.

Disposition counts across the 99 candidates:

* `FULL_MATCH_1_OF_6`: 5
* `FULL_MATCH_2_OF_6`: 12
* `FULL_MATCH_3_OF_6`: 3
* `FULL_MATCH_4_OF_6`: 6
* `FULL_MATCH_5_OF_6`: 13
* `FULL_MATCH_ALL_SIX`: 42
* `FULL_MATCH_ALL_SIX;ADDRESS_PRESERVED_IN_SOME_IMAGE`: 3
* `NO_PRIMARY_MATCH`: 15

## 5. EL19A versus EL13A

14 of the 108 eligible roots differ at the same address.

The claimed 15 is reproducible, but only over the old artifact's wider 15-row table population. All 15 of those top-level raw tables differ; 14 of them also own an eligible raw axis and are counted as roots here. The fifteenth, `0x0AFF2`, is a 3D raw table with no eligible child axis, so it is outside the 108-root population. The full list, with owned axis addresses, is in `WO90271_RAW_AXIS_AUDIT_EL13A_ROOT_DIFF.tsv`, and each affected axis row names its differing root in `el13a_diff_root_membership`.

| Root | Type | Byte extent | Owned raw axes |
|---|---|---:|---|
| `0x0B012` Knock Slice Map 1 (16x16) [SH7058-TARGET] (0B012) | 3D | 256 | 0x0E0E2 |
| `0x0B112` Knock Slice Map 2 (16x16) [SH7058-TARGET] (0B112) | 3D | 256 | 0x0E0E2 |
| `0x0B212` Knock Slice Map 3 (16x16) [SH7058-TARGET] (0B212) | 3D | 256 | 0x0E0E2 |
| `0x0B756` Accumulator Correction Surface [SH7058-CONSENSUS]  | 3D | 128 | 0x0FD3C |
| `0x0C0D6` RAW_0x0C0D6_3D_AXIS_uint16_16x16 [EL13A-DIFF] | 3D | 512 | 0x0FB02, 0x0FBF0 |
| `0x0D456` Weighted Correction Surface A [SH7058-CONSENSUS] ( | 3D | 512 | 0x1133A |
| `0x0F0C2` RAW_0x0F0C2_2D_AXIS_uint8_8x1 [EL13A-DIFF] | 2D | 8 | 0x0E3B3 |
| `0x0F276` RAW_0x0F276_2D_AXIS_uint8_8x1 [EL13A-DIFF] | 2D | 8 | 0x0E2C1 |
| `0x0F326` RAW_0x0F326_2D_AXIS_uint8_8x1 [EL13A-DIFF] | 2D | 8 | 0x0E2C1 |
| `0x10286` Q0.16 Blend Weight (Unitless; SH7058 Target) (0x10 | 2D | 32 | 0x1072C |
| `0x10BC8` RAW_0x10BC8_2D_DATA_UWORD_8x1 [SH7058-TARGET; EFFE | 2D | 16 | 0x10BD8 |
| `0x121C4` Weighted Correction Surface A Mirror [SH7058-CONSE | 3D | 512 | 0x12E18 |
| `0x0D656` Weighted Correction Surface B [SH7058-CONSENSUS] ( | 3D | 512 | 0x1133A |
| `0x123C4` Weighted Correction Surface B Mirror [SH7058-CONSE | 3D | 512 | 0x12E18 |

## 6. Reconciliation against the old 114-row TSV

* Rows in the old TSV: 114
* Rows that are real child axes: 99
* Rows that are not child axes: 15
* Axes missing from the old TSV: 0
* Payload-hash mismatches: 0
* EL13A flag mismatches: 0
* Per-image hit-count mismatches: 0

Four axes differ at the same address against EL13A: `0x1072C` (32 bytes, root `0x10286`), `0x10BD8` (16 bytes, root `0x10BC8`), `0x1133A` (32 bytes, shared by `0x0D456` and `0x0D656`) and `0x12E18` (32 bytes, shared by `0x121C4` and `0x123C4`).

The 99 axis rows in the old TSV are correct: payload hash, EL13A flag and six-image hit count all agree. The 15 non-axis rows add four more six-image hits and 15 more EL13A differences, which explains the old totals of 49 and 19 and keeps the axis totals at 45 and 4.

Non-axis rows in the old TSV:

| Address | Bytes | Kind | Label |
|---|---:|---|---|
| `0x0AFF2` | 16 | 3D | RAW_0x0AFF2_3D_AXIS_uint8_4x4 [EL13A-DIFF] |
| `0x0B012` | 256 | 3D | Knock Slice Map 1 (16x16) [SH7058-TARGET] (0B012) |
| `0x0B112` | 256 | 3D | Knock Slice Map 2 (16x16) [SH7058-TARGET] (0B112) |
| `0x0B212` | 256 | 3D | Knock Slice Map 3 (16x16) [SH7058-TARGET] (0B212) |
| `0x0B756` | 128 | 3D | Accumulator Correction Surface [SH7058-CONSENSUS] (0x0B756) |
| `0x0C0D6` | 512 | 3D | RAW_0x0C0D6_3D_AXIS_uint16_16x16 [EL13A-DIFF] |
| `0x0D456` | 512 | 3D | Weighted Correction Surface A [SH7058-CONSENSUS] (0x0D456) |
| `0x0D656` | 512 | 3D | Weighted Correction Surface B [SH7058-CONSENSUS] (0x0D656) |
| `0x0F0C2` | 8 | 2D | RAW_0x0F0C2_2D_AXIS_uint8_8x1 [EL13A-DIFF] |
| `0x0F276` | 8 | 2D | RAW_0x0F276_2D_AXIS_uint8_8x1 [EL13A-DIFF] |
| `0x0F326` | 8 | 2D | RAW_0x0F326_2D_AXIS_uint8_8x1 [EL13A-DIFF] |
| `0x10286` | 32 | 2D | Q0.16 Blend Weight (Unitless; SH7058 Target) (0x10286) |
| `0x10BC8` | 16 | 2D | RAW_0x10BC8_2D_DATA_UWORD_8x1 [SH7058-TARGET; EFFECTIVE-ZERO; RAW-ONLY |
| `0x121C4` | 512 | 3D | Weighted Correction Surface A Mirror [SH7058-CONSENSUS] (0x121C4) |
| `0x123C4` | 512 | 3D | Weighted Correction Surface B Mirror [SH7058-CONSENSUS] (0x123C4) |

## 7. Limitations

* The six images are application transfers. Their `0x00000-0x081FF` prefix is an FF analysis placeholder, so a match there is not firmware evidence.
* The Qashqai image is 2 MiB; the five DAT images are 1 MiB. Match offsets are image-relative and are not comparable across different image sizes.
* Repeated short axes can match at many offsets by coincidence. The main TSV shows the first 8 offsets per image and the exact total. The full offset list is in `WO90271_RAW_AXIS_AUDIT_MATCH_OFFSETS.tsv`. For axes with more than 64 offsets (0x0DF21, 0x0DF2D, 0x0DF39, 0x0DFB0, 0x0E27D, 0x0E285, 0x0EEAE) that file lists the first 64 offsets and one `DEGENERATE_REPEATED_PATTERN` row with the exact occurrence count. These payloads are constant or repeated bytes, so their offsets are not evidence of a shared object.
* Partial/prefix matches are recorded for each missed image; no partial match is promoted to a full match.
* No executable/data boundary, reader, query transform or consumer is traced here. Payload equality nominates a later query-equivalence test only.

## 8. Reproduction

```
python wo90271_raw_axis_census_audit.py --repo-root <repo> --out-dir <scratch>
```

The script reads the inputs listed in section 1 and writes this report, the two required TSVs, the uncapped match-offset TSV, the supplementary root-diff TSV and a JSON summary. It is deterministic and needs no network access.

