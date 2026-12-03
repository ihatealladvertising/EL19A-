# WO70136 - Corrected Named-Cohort Aggregates (2026-12-03)

This is an additive correction of the all-zero `cohort_evaluation` block in
`EVIDENCE/NISSAN_ROM_FAMILY_INDEX/PROFILED_DONOR_VERSA_MATCHES_2026-12-02.json`.
The WO90026 historical file is preserved unchanged.

- Source TSV: `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/PROFILED_DONOR_VERSA_MATCHES_2026-12-02.tsv` (SHA-256 `bd7dd23c357f5f83034e632935ed522440a3dbfab5ed870e76a6b66bab7f2d91`)
- Target ROM: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
- Unmapped target population: 167

## Checkpoint reconciliation

| Cohort | Exact table+axes | Incomplete axes | Distinct targets | Status |
|---|---:|---:|---:|---|
| EE310 | 105 | 6 | 91 | REPRODUCED |
| EM62B | 41 | 6 | 37 | REPRODUCED |
| Qashqai | 74 | 10 | 67 | REPRODUCED |
| CF48D | 37 | 3 | 32 | REPRODUCED |
| Juke | 57 | 6 | 39 | REPRODUCED |
| 2JCSXKDF | 156 | 10 | 65 | REPRODUCED |

## Count semantics

- `exact_table_and_axes`, `exact_table_incomplete_axes`, `geometry_or_representation_conflict`
  and `no_match` are row counts over donor/target table rows.
- `distinct_unmapped_targets` is the union of `target_address_hex` across all member rows.
- The columns are not additive across categories or across members.
- `2JCSXKDF` is computed from its defined two-member set; it is not produced by
  summing unrelated cohort rows.

## Per-cohort detail

### EE310 - 23710-EE310 / 4CMC2LPDA

- Member set: single full-SHA member 680be19d... (TSV donor_part_number 23710-EE310-07-C11-MR18DE-MT)
- Aggregate: exact 105, incomplete 6, geometry conflict 0, distinct targets 91, target rows 111.

| Donor SHA-256 (12) | Part | FID | CPU | Exact | Incomplete | Geom | Distinct targets | Rows |
|---|---|---|---|---:|---:|---:|---:|---:|
| `680be19d3483` | `23710-EE310-07-C11-MR18DE-MT` | `` | `` | 105 | 6 | 0 | 91 | 111 |

### EM62B - EM62B / 1CMC7QPD401

- Member set: single full-SHA member 67af622b... (TSV donor_part_number unknown_EM62B_SH7055)
- Aggregate: exact 41, incomplete 6, geometry conflict 0, distinct targets 37, target rows 47.

| Donor SHA-256 (12) | Part | FID | CPU | Exact | Incomplete | Geom | Distinct targets | Rows |
|---|---|---|---|---:|---:|---:|---:|---:|
| `67af622b358c` | `unknown_EM62B_SH7055` | `` | `` | 41 | 6 | 0 | 37 | 47 |

### Qashqai - Qashqai / 1TRKH1HN6

- Member set: single full-SHA member 6c807348... (TSV donor_part_number Nissan_Qashqai_2006_2.0i_140_hp_Hitachi_BEDxxx_MECxxx_OBD_NR)
- Aggregate: exact 74, incomplete 10, geometry conflict 4, distinct targets 67, target rows 88.

| Donor SHA-256 (12) | Part | FID | CPU | Exact | Incomplete | Geom | Distinct targets | Rows |
|---|---|---|---|---:|---:|---:|---:|---:|
| `6c8073482993` | `Nissan_Qashqai_2006_2.0i_140_hp_Hitachi_BEDxxx_MECxxx_OBD_NR` | `` | `` | 74 | 10 | 4 | 67 | 88 |

### CF48D - CF48D / 6ZV5UN11

- Member set: single full-SHA member fceae3e6... (TSV donor_part_number CF48D)
- Aggregate: exact 37, incomplete 3, geometry conflict 0, distinct targets 32, target rows 40.

| Donor SHA-256 (12) | Part | FID | CPU | Exact | Incomplete | Geom | Distinct targets | Rows |
|---|---|---|---|---:|---:|---:|---:|---:|
| `fceae3e61f65` | `CF48D` | `` | `` | 37 | 3 | 0 | 32 | 40 |

### Juke - Juke / 0KHDCFDZ7

- Member set: single full-SHA member 4bcde3a7... (TSV donor_part_number DKP_Nissan_Juke_Nissmo_RS_1.6_DIG-T__R4_1TV1B__Original)
- Aggregate: exact 57, incomplete 6, geometry conflict 4, distinct targets 39, target rows 67.

| Donor SHA-256 (12) | Part | FID | CPU | Exact | Incomplete | Geom | Distinct targets | Rows |
|---|---|---|---|---:|---:|---:|---:|---:|
| `4bcde3a7cab6` | `DKP_Nissan_Juke_Nissmo_RS_1.6_DIG-T__R4_1TV1B__Original` | `` | `` | 57 | 6 | 4 | 39 | 67 |

### 2JCSXKDF - 2JCSXKDF combined (237101FB1D, 237101FB2D)

- Member set: combined defined member set = the two 2JCSXKDF FID donors 237101FB1D + 237101FB2D; computed from the member set, not by summing unrelated cohort rows
- Aggregate: exact 156, incomplete 10, geometry conflict 2, distinct targets 65, target rows 168.

| Donor SHA-256 (12) | Part | FID | CPU | Exact | Incomplete | Geom | Distinct targets | Rows |
|---|---|---|---|---:|---:|---:|---:|---:|
| `017ce6492800` | `237101FB1D` | `2JCSXKDF` | `SH705828N` | 78 | 5 | 1 | 65 | 84 |
| `6bba39f09de2` | `237101FB2D` | `2JCSXKDF` | `SH705828N` | 78 | 5 | 1 | 65 | 84 |

