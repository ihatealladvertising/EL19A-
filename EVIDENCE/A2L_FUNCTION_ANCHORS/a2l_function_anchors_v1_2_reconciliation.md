# A2L native FUNCTION_LIST anchor reconciliation — v1.2

**Disposition:** exact donor-side structural association evidence; no EL19A semantic transfer.

## Source identity

- V6 A2L SHA-256: 6c1248fb0acf5e80a77ff470cf8e14cda97260b291a556f330967748a7b30a88
- Paired V6 ROM SHA-256: 8cf39f78efc67f6ae162386454c121fcc6be4771fd624150ca7c2b4102679c0a
- Processor: SH7058RFCC NO EXTERNAL ROM
- Pairing basis: USER_CONFIRMED_AND_ALL_4614_A2L_EXTENTS_VERIFIED

## Native FUNCTION_LIST relation

| Measure | Count |
|---|---:|
| Declared FUNCTION blocks | 366 |
| Functions with FUNCTION_LIST members | 318 |
| Functions without FUNCTION_LIST members | 48 |
| FUNCTION_LIST edges retained | 5143 |
| CHARACTERISTIC/AXIS_PTS records | 4614 |
| CHARACTERISTIC records | 4456 |
| AXIS_PTS records | 158 |
| MEASUREMENT records excluded from anchors | 17021 |
| Records with memberships | 3440 |
| Records with multiple memberships | 923 |
| Unresolved function names | 0 |

Every FUNCTION_LIST reference is retained as an individual row. Multiple memberships are not collapsed to one function. The JSONL anchor file contains one record per declared or referenced function and a unique-symbol projection; the TSV is the lossless edge-level representation.

## Address dispersion

Within-function adjacent member gaps are descriptive only: count 4825; min 0; p50 4; p75 208; p90 1260; p95 3929; p99 22386; max 31187 bytes.

These ranges are not used to infer function membership for unlinked symbols. No min/max interval interpolation is introduced by v1.2.

## Target/symbol crosswalk reconciliation

| Measure | Count |
|---|---:|
| De-duplicated (target_address, donor_symbol) pairs | 119 |
| Positive donor hypotheses | 89 |
| Explicit false-friend controls | 30 |
| Exact V6 A2L symbol/address matches | 48 |
| V6 matches with native FUNCTION_LIST membership | 45 |
| V6 matches without FUNCTION_LIST membership | 3 |
| V6 native membership edges for matched symbols | 162 |

Target-linked V6 rows are joined only by exact donor symbol name and donor ROM address after verifying the pinned V6 A2L hash, paired-ROM hash and processor identity. This is donor-side association context, not target-side proof. Juke, CF48D and cross-architecture M4R/Kangoo rows remain in the 119-pair candidate crosswalk with source-family provenance, but receive no fabricated V6 function membership.

## Legacy v1.1 crosswalk baseline (108 rows; separate population)

| Match basis | Rows |
|---|---:|
| EXACT_PAYLOAD_SAME_GEOMETRY_ROM_ONLY | 26 |
| EXACT_PAYLOAD_SAME_GEOMETRY_SYMBOL | 4 |
| EXACT_PAYLOAD_SAME_GEOMETRY_TYPED_DONOR_V6 | 48 |
| EXACT_CONSTANT_PAYLOAD_V6_FALSE_FRIEND | 6 |
| GEOMETRY_ONLY_CONSTANT_FALSE_FRIEND | 24 |

The 108-row baseline therefore contains 52 positive named symbol rows, 30 false-friend controls and 26 ROM-only rows without a symbol. Its exact source is pinned separately in the summary; it is not the 119-pair v1.2 candidate population.

## Held-out and target-linked precision are separate

- v1.1 held-out name-order mean: **0.893016**; insertion-consistency mean: **0.750243**. These are donor name-order diagnostics, not target-linked function precision.
- v1.1 nearest-group bracket accuracy: **0.105116** (263/2,502). This is retained as the only measured low-confidence local address-order prior; it is not a global group-to-symbol predictor.
- v1.2 held-out bracket precision: **NOT EVALUATED** because v1.2 does not create address-interval predictions.
- v1.2 target-linked function precision: **NOT ESTABLISHED**; zero unique EL19A/donor caller-function correspondences are promoted. The 48 exact V6 symbol/address joins and 45 donor FUNCTION_LIST associations are donor-side structural evidence, not target-side function matches.
- Native A2L function-anchor family: **V6 only**. Juke has no native FUNCTION/GROUP/FUNCTION_LIST membership; CF48D is XML/BIN rather than A2L; M4R/Kangoo are cross-architecture donors.


## Address-order bracket disposition

The v1.1 nearest-group bracket accuracy remains **0.105116** (263/2,502). v1.1 remains the only measured low-confidence local address-order prior; it is not a global group-to-symbol predictor. v1.2 does not publish new interval predictions because its native FUNCTION_LIST membership is non-contiguous and an address span would imply unsupported membership.

v1.2 held-out bracket precision is **NOT EVALUATED** because no new address-interval predictions are made. v1.2 target-linked caller-function precision is **NOT ESTABLISHED**: no unique EL19A/donor caller-function correspondence is promoted. The donor-side V6 symbol/address joins and FUNCTION_LIST memberships are reported separately above.

No donor name, unit, conversion, axis or physical description is assigned to an EL19A object. All output rows remain is_target_proof=false.

## Output hashes

- Anchors JSONL: 59abf5926db20589673982691952d0afb1187502243eb853146457e7622cfd6b
- Memberships TSV: 319be4e498661027b0495c0e74ce61280050d1c778128372fec159981d6fcc48
- Donor-target crosswalk TSV: 885e1e6b01f142f0b457570abce761b7408af3417b315d70fdcd66abc2c6ccb2

## Findings disposition

**RECORD_ONLY.** This package expands donor-side relation evidence and target-linked structural context. It changes no EL19A calibration identity, geometry, axis, unit, conversion, XML entry, Finding or calibration value.
