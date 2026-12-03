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

## v1.1 bracket baseline and v1.2 disposition

The v1.1 nearest-group accuracy remains **0.105116**. v1.2 does not claim a bracket-accuracy improvement: it adds exact native A2L FUNCTION_LIST relations and does not infer group membership for unlinked symbols. The v1.1 address-order result remains historical context, not an accepted global prior. There is no interpolation through unsupported gaps.

No donor name, unit, conversion, axis or physical description is assigned to an EL19A object. All output rows remain is_target_proof=false.

## Output hashes

- Anchors JSONL: 59abf5926db20589673982691952d0afb1187502243eb853146457e7622cfd6b
- Memberships TSV: 319be4e498661027b0495c0e74ce61280050d1c778128372fec159981d6fcc48
- Donor-target crosswalk TSV: 885e1e6b01f142f0b457570abce761b7408af3417b315d70fdcd66abc2c6ccb2

## Findings disposition

**RECORD_ONLY.** This package expands donor-side relation evidence and target-linked structural context. It changes no EL19A calibration identity, geometry, axis, unit, conversion, XML entry, Finding or calibration value.
