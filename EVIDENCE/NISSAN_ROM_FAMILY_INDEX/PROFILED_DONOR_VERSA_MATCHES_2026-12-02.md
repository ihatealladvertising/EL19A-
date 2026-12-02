# PROFILED DONOR vs VERSA MATCHES — WO90026

Date: 2026-12-02

## Scope

- VERSA target ROM: `VERSA f501.bin` (decoded SHA-256 `bfe037e8...`).
- 208 non-uniform tables total; 167 unresolved (SEMANTIC_UNRESOLVED); 41 resolved/qualified.
- 36 profiled donors (Batch 1: 16, Batch 2: 20), all distinct decoded SHAs.
- No new profiling performed.

## Match category counts (row-level)

- exact_table_and_axes: 2129
- exact_table_incomplete_axes: 197
- geometry_or_representation_conflict: 86
- no_match: 19
- total rows: 2431

## Donor priority shortlist (by exact table + axes, then code-shape, then distinct targets)

| Rank | Donor SHA (prefix) | FID | CPU | Part | Exact+axes | Incomplete | Geom conflict | Code-shape | Distinct targets |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 680be19d3483 |  |  | 23710-EE310-07-C11-MR18DE-MT | 105 | 6 | 0 | 0 | 91 |
| 2 | 73db7ca185c9 | 2JCS62D8 | SH705828N | 23710EY93A | 87 | 3 | 3 | 5 | 76 |
| 3 | f9e5f549bcef | D2JCSFEDA1 | SH705828N | 237101YB4B | 86 | 7 | 7 | 6 | 82 |
| 4 | a00a4ef7c1c2 | D2JCSFEDA1 | SH705828N | 237101YB5B | 86 | 7 | 7 | 6 | 82 |
| 5 | 32af15e522c2 | D2JCSFEDA1 | SH705828N | 237101YB6B | 86 | 7 | 7 | 6 | 82 |
| 6 | eff548893c02 | 2JCSFEDA | SH705828N | 237103ZB6B | 86 | 7 | 4 | 6 | 79 |
| 7 | 6f359c2b9824 | 2JCSFEDA | SH705828N | 237103ZB7B | 86 | 7 | 4 | 6 | 79 |
| 8 | b133638fa2d1 | 2JCS62D8 | SH705828N | 237103ZB4A | 86 | 7 | 3 | 5 | 80 |
| 9 | 2c92141733b1 | 2JCS62D8 | SH705828N | 237103ZB5A | 86 | 7 | 3 | 5 | 80 |
| 10 | 64f2e1ed264a | 2JCS62D8 | SH705828N | 237101FB3B | 79 | 5 | 3 | 5 | 68 |
| 11 | 017ce6492800 | 2JCSXKDF | SH705828N | 237101FB1D | 78 | 5 | 1 | 6 | 65 |
| 12 | 6bba39f09de2 | 2JCSXKDF | SH705828N | 237101FB2D | 78 | 5 | 1 | 6 | 65 |
| 13 | c7de4b59702c | 2JCS62D8 | SH705828N | 23710EY90C | 75 | 5 | 1 | 4 | 62 |
| 14 | 0846e0ca649e | 2JCS62D8 | SH705828N | 23710EY91C | 75 | 5 | 1 | 4 | 62 |
| 15 | 6c8073482993 |  |  | Nissan_Qashqai_2006_2.0i_140_hp_Hitachi_BEDxxx_MECxxx_OBD_NR | 74 | 10 | 4 | 0 | 67 |
| 16 | e37c0b09f005 | 2JCS3GDH | SH705828N | 237104AL0B | 72 | 10 | 6 | 5 | 68 |
| 17 | db869227724d | 2JCSSKDD | SH705828N | 237104AL0A | 72 | 10 | 1 | 5 | 64 |
| 18 | e6c17fee0693 | 2JCS62D8 | SH705828N | 237101J60C | 72 | 10 | 3 | 4 | 67 |
| 19 | 036f50c40112 | 2JCS62D8 | SH705828N | 237108Y50B | 72 | 10 | 3 | 4 | 67 |
| 20 | 07832a8231de | 6JCS7JD1 | SH705828N | 237105LJ0A | 72 | 5 | 7 | 0 | 65 |

## Notes

- Scalar shared addresses are descriptive only; cross-layout address collisions are weak evidence.
- Axis-only matches are supporting evidence, not table correspondences.
- Tiida/Juke/2JCSXKDF scalar overlap figures are not used as equivalence evidence.
- Renault sample and 1TKE8Z5N59 cohort: not present in the 36 profiled donors; not evaluated.
