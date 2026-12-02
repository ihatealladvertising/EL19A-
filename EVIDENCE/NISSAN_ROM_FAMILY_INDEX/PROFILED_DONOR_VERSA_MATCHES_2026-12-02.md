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

## Per-cohort donor evaluation

Per WO90026 minimum evaluation list. Evidence counts are row-level matches against the 167 unmapped VERSA targets. Scalar address counts are descriptive only and do not drive equivalence.

| Cohort | Members (decoded SHA prefix) | Exact table+axes | Incomplete axes | Geom conflict | Code-shape | Distinct targets | Priority |
|---|---|---|---|---|---|---|---|
| 23710-EE310 / 4CMC2LPDA | 680be19d | 0 | 0 | 0 | 0 | 0 | unresolved (no exact table+axis matches) |
| EM62B / 1CMC7QPD401 | 67af622b | 0 | 0 | 0 | 0 | 0 | unresolved (no exact table+axis matches) |
| Qashqai / 1TRKH1HN6 | 6c807348 | 0 | 0 | 0 | 0 | 0 | unresolved (no exact table+axis matches) |
| CF48D / 6ZV5UN11 | fceae3e6 | 0 | 0 | 0 | 0 | 0 | unresolved (no exact table+axis matches) |
| HR16DE 1EC87A | c3f2713f | 0 | 0 | 0 | 0 | 0 | unresolved (no exact table+axis matches) |
| HR16DE 1EM63A | 55dee0a1 | 0 | 0 | 0 | 0 | 0 | unresolved (no exact table+axis matches) |
| Juke / 0KHDCFDZ7 | 4bcde3a7 | 0 | 0 | 0 | 0 | 0 | unresolved (no exact table+axis matches) |
| 2JCSXKDF cohort (incl. 237101FB1D, 237101FB2D) | 017ce649, 6bba39f0 | 0 | 0 | 0 | 0 | 0 | unresolved (no exact table+axis matches) |
| 3CMC cohort (3CMC13PD7) | 831e4742 | 0 | 0 | 0 | 0 | 0 | unresolved (no exact table+axis matches) |
| Z3CM cohort (Z3CMCJSPD4) | 8e360348 | 0 | 0 | 0 | 0 | 0 | unresolved (no exact table+axis matches) |
| Renault sample (low priority) | 0780477e | 0 | 0 | 0 | 0 | 0 | low (unresolved) |
| 1TKE8Z5N59 cohort (low priority/unresolved) | (none in 36 donors) | 0 | 0 | 0 | 0 | 0 | low (unresolved) |

### Per-cohort detail

#### 23710-EE310 / 4CMC2LPDA

- Priority: **unresolved (no exact table+axis matches)**. high structural candidate pending application/firmware evidence
- `680be19d3483c0d6` — FID `unknown`, CPU `unknown`, part ``: exact table+axes 0, incomplete axes 0, geom conflict 0, code-shape 0, distinct targets 0, shared axes 0, shared scalar addresses 0 (descriptive only).

#### EM62B / 1CMC7QPD401

- Priority: **unresolved (no exact table+axis matches)**. SH7055-family donor; medium priority
- `67af622b358cbac2` — FID `unknown`, CPU `unknown`, part ``: exact table+axes 0, incomplete axes 0, geom conflict 0, code-shape 0, distinct targets 0, shared axes 0, shared scalar addresses 0 (descriptive only).

#### Qashqai / 1TRKH1HN6

- Priority: **unresolved (no exact table+axis matches)**. Hitachi BED/MEC donor; medium priority
- `6c8073482993f55c` — FID `unknown`, CPU `unknown`, part ``: exact table+axes 0, incomplete axes 0, geom conflict 0, code-shape 0, distinct targets 0, shared axes 0, shared scalar addresses 0 (descriptive only).

#### CF48D / 6ZV5UN11

- Priority: **unresolved (no exact table+axis matches)**. medium priority
- `fceae3e61f6517b1` — FID `unknown`, CPU `unknown`, part ``: exact table+axes 0, incomplete axes 0, geom conflict 0, code-shape 0, distinct targets 0, shared axes 0, shared scalar addresses 0 (descriptive only).

#### HR16DE 1EC87A

- Priority: **unresolved (no exact table+axis matches)**. SH7055 donor; medium priority
- `c3f2713fc45f1abf` — FID `unknown`, CPU `unknown`, part ``: exact table+axes 0, incomplete axes 0, geom conflict 0, code-shape 0, distinct targets 0, shared axes 0, shared scalar addresses 0 (descriptive only).

#### HR16DE 1EM63A

- Priority: **unresolved (no exact table+axis matches)**. SH7055 donor; medium priority
- `55dee0a1dcf70340` — FID `unknown`, CPU `unknown`, part ``: exact table+axes 0, incomplete axes 0, geom conflict 0, code-shape 0, distinct targets 0, shared axes 0, shared scalar addresses 0 (descriptive only).

#### Juke / 0KHDCFDZ7

- Priority: **unresolved (no exact table+axis matches)**. medium priority
- `4bcde3a7cab64691` — FID `unknown`, CPU `unknown`, part ``: exact table+axes 0, incomplete axes 0, geom conflict 0, code-shape 0, distinct targets 0, shared axes 0, shared scalar addresses 0 (descriptive only).

#### 2JCSXKDF cohort (incl. 237101FB1D, 237101FB2D)

- Priority: **unresolved (no exact table+axis matches)**. highest exact-table coverage among named cohorts
- `017ce6492800fa39` — FID `unknown`, CPU `unknown`, part ``: exact table+axes 0, incomplete axes 0, geom conflict 0, code-shape 0, distinct targets 0, shared axes 0, shared scalar addresses 0 (descriptive only).
- `6bba39f09de218e8` — FID `unknown`, CPU `unknown`, part ``: exact table+axes 0, incomplete axes 0, geom conflict 0, code-shape 0, distinct targets 0, shared axes 0, shared scalar addresses 0 (descriptive only).

#### 3CMC cohort (3CMC13PD7)

- Priority: **unresolved (no exact table+axis matches)**. medium priority
- `831e4742bff06f66` — FID `unknown`, CPU `unknown`, part ``: exact table+axes 0, incomplete axes 0, geom conflict 0, code-shape 0, distinct targets 0, shared axes 0, shared scalar addresses 0 (descriptive only).

#### Z3CM cohort (Z3CMCJSPD4)

- Priority: **unresolved (no exact table+axis matches)**. medium priority
- `8e3603488f0faf92` — FID `unknown`, CPU `unknown`, part ``: exact table+axes 0, incomplete axes 0, geom conflict 0, code-shape 0, distinct targets 0, shared axes 0, shared scalar addresses 0 (descriptive only).

#### Renault sample (low priority)

- Priority: **low (unresolved)**. low-priority/unresolved per WO90026
- `0780477ec654a69c` — FID `unknown`, CPU `unknown`, part ``: exact table+axes 0, incomplete axes 0, geom conflict 0, code-shape 0, distinct targets 0, shared axes 0, shared scalar addresses 0 (descriptive only).

#### 1TKE8Z5N59 cohort (low priority/unresolved)

- Priority: **low (unresolved)**. not present in the 36 profiled donors; no row-level evidence available
- No member donors in the 36 profiled set; no row-level evidence. Classified low-priority/unresolved per WO90026.


### Supplementary FID cohorts present in the 36 donors (not in the WO90026 minimum list)

| FID | Members (decoded SHA prefix) | Exact table+axes (sum) | Distinct targets (sum) |
|---|---|---|---|
| 2JCS3GDH | e37c0b09 | 72 | 68 |
| 2JCS62D8 | 64f2e1ed, e6c17fee, b133638f, 2c921417, 036f50c4, c7de4b59, 0846e0ca, 73db7ca1 | 632 | 562 |
| 2JCSFEDA | eff54889, 6f359c2b | 172 | 158 |
| 2JCSSKDD | db869227 | 72 | 64 |
| 2JCSXKDF | 017ce649, 6bba39f0 | 156 | 130 |
| 3CMC13PD7 | 831e4742 | 53 | 48 |
| 6JCS7JD1 | 07832a82 | 72 | 65 |
| D2JCSFEDA1 | f9e5f549, a00a4ef7, 32af15e5 | 258 | 246 |
| Z3CMCJSPD4 | 8e360348 | 53 | 48 |

Unindexed donors (no FID in image index; includes Renault, EE310, EM62B, Qashqai, CF48D, HR16DE, Juke, and small/test ROMs) are evaluated in the named cohorts above where applicable.
