# Profiled donor vs VERSA — named-cohort QA correction v1

**Generated:** 2026-12-03  
**Disposition:** named-cohort aggregation PASS; shared_axes_only row-level reconstruction remains pending original compare/profile records.

## Inputs and reconciliation

- Source JSON Git blob: 2306f0b5f39fd707a5e424bb4db5d86b6fb2d13f.
- Source TSV Git blob: b80f7db40998699f0f8ac37b061f4acec978e55c.
- TSV rows: 2431; profiled donor identities in donor ranking: 36.
- Global category totals, donor leaderboard member counts and named-cohort aggregates reconcile.

## Corrected named-cohort aggregates

| Cohort | Donors | Rows | Exact + axes | Incomplete axes | Geometry conflict | Code-shape rows | Distinct targets |
|---|---:|---:|---:|---:|---:|---:|---:|
| 23710-EE310 / 4CMC2LPDA | 1 | 111 | 105 | 6 | 0 | 0 | 91 |
| EM62B / 1CMC7QPD401 | 1 | 47 | 41 | 6 | 0 | 0 | 37 |
| Qashqai / 1TRKH1HN6 | 1 | 88 | 74 | 10 | 4 | 0 | 67 |
| CF48D / 6ZV5UN11 | 1 | 40 | 37 | 3 | 0 | 0 | 32 |
| HR16DE 1EC87A | 1 | 47 | 40 | 4 | 3 | 0 | 35 |
| HR16DE 1EM63A | 1 | 47 | 40 | 6 | 1 | 0 | 34 |
| Juke / 0KHDCFDZ7 | 1 | 67 | 57 | 6 | 4 | 0 | 39 |
| 2JCSXKDF cohort (incl. 237101FB1D, 237101FB2D) | 2 | 168 | 156 | 10 | 2 | 12 | 65 |
| 3CMC cohort (3CMC13PD7) | 1 | 56 | 53 | 3 | 0 | 0 | 48 |
| Z3CM cohort (Z3CMCJSPD4) | 1 | 56 | 53 | 3 | 0 | 0 | 48 |
| Renault sample (low priority) | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| 1TKE8Z5N59 cohort (low priority/unresolved) | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Member-level detail

| Cohort | Donor SHA prefix | FID | CPU | Part number | Rows | Exact + axes | Incomplete | Geometry conflict | Code-shape rows | Targets |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|
| 23710-EE310 / 4CMC2LPDA | 680be19d3483c0d6 | — | — | 23710-EE310-07-C11-MR18DE-MT | 111 | 105 | 6 | 0 | 0 | 91 |
| EM62B / 1CMC7QPD401 | 67af622b358cbac2 | — | — | unknown_EM62B_SH7055 | 47 | 41 | 6 | 0 | 0 | 37 |
| Qashqai / 1TRKH1HN6 | 6c8073482993f55c | — | — | Nissan_Qashqai_2006_2.0i_140_hp_Hitachi_BEDxxx_MECxxx_OBD_NR | 88 | 74 | 10 | 4 | 0 | 67 |
| CF48D / 6ZV5UN11 | fceae3e61f6517b1 | — | — | CF48D | 40 | 37 | 3 | 0 | 0 | 32 |
| HR16DE 1EC87A | c3f2713fc45f1abf | — | — | HR16DE_1EC87A_SH7055 | 47 | 40 | 4 | 3 | 0 | 35 |
| HR16DE 1EM63A | 55dee0a1dcf70340 | — | — | HR16DE_1EM63A_SH7055 | 47 | 40 | 6 | 1 | 0 | 34 |
| Juke / 0KHDCFDZ7 | 4bcde3a7cab64691 | — | — | DKP_Nissan_Juke_Nissmo_RS_1.6_DIG-T__R4_1TV1B__Original | 67 | 57 | 6 | 4 | 0 | 39 |
| 2JCSXKDF cohort (incl. 237101FB1D, 237101FB2D) | 017ce6492800fa39 | 2JCSXKDF | SH705828N | 237101FB1D | 84 | 78 | 5 | 1 | 6 | 65 |
| 2JCSXKDF cohort (incl. 237101FB1D, 237101FB2D) | 6bba39f09de218e8 | 2JCSXKDF | SH705828N | 237101FB2D | 84 | 78 | 5 | 1 | 6 | 65 |
| 3CMC cohort (3CMC13PD7) | 831e4742bff06f66 | 3CMC13PD7 | SH705828N | 237104FW0B | 56 | 53 | 3 | 0 | 0 | 48 |
| Z3CM cohort (Z3CMCJSPD4) | 8e3603488f0faf92 | Z3CMCJSPD4 | SH705828N | 237103TC3B | 56 | 53 | 3 | 0 | 0 | 48 |
| Renault sample (low priority) | 0780477ec654a69c | — | — | Ori Renault Kangoo 1.6i 105cv    (CMD_obd_Ems3110) | 0 | 0 | 0 | 0 | 0 | 0 |

## Validation

- Each named member prefix resolves to exactly one donor-ranking SHA-256; the Renault zero-row donor remains explicit.
- Member category, code-shape and distinct-target counts match donor-ranking records.
- Multi-member distinct-target totals use a union, avoiding duplicate counts.
- Global category totals and the TSV denominator match the source JSON.
- The TSV row count is not conflated with donor_ranking.table_pairs_total; they are distinct metrics.
- Original WO90026 artifacts remain unchanged; this is an additive QA overlay.

## Remaining shared_axes_only defect

The published shared_axis_count_for_target is a target-level aggregate. It does not identify which donor ROM, donor axis or target axis formed each axis-only relationship.

No donor-specific axis-only rows have been fabricated. Reconstruction requires the original per-donor compare/profile outputs under E:\Nissan Consult\_staging_profiles.

## Scope boundary

No ROM scan, donor profiling, A2L parsing, calibration-semantic promotion or XML change was performed.
