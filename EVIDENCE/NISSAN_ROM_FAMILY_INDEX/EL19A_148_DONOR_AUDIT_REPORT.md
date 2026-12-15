# WO70131 — Audit of 148 Unmapped EL19A Tables Against MR18DE/Tiida Donors

**Generated:** 2026-12-03
**Work order:** WO70131 (Worker 1)
**Target ROM:** EL19A F501 (8CMCKRN5), SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**Method:** Read-only join of retained donor crosswalk (WO90026), STAGE3 target leads, reader-trace index joins, and direct ROM byte verification. No ROM modification, no new profiling/scanning.

## 1. Executive summary

- Total targets audited: **148** (all 148 unmapped EL19A tables with at least one non-no-match donor candidate from `PROFILED_DONOR_VERSA_MATCHES_2026-12-02.tsv`).

- Targets with usable donor candidates: **148** (19 additional targets in the 167 population had no donor match and are excluded by WO scope).

- Exact structural matches (exact table + axes): **141**.

- Strong structural matches (exact payload, incomplete axes): **4**.

- Payload-only matches: **0**.

- Geometry/representation conflicts: **3**.

- Concordant CFG cases: **0** (all retained cfg_tracking alternatives are single-path; no multi-path concordance exists in this evidence set).

- Single-path-proven cases: **100**.

- Partial CFG cases: **47**.

- Conflicting CFG cases: **1**.

- Unresolved CFG cases: **0**.

- Proven GBR/index/PID joins (MATCHED catalog row): **100**.

- High-confidence intersection (all five criteria): **95**.

- Distinct donor decoded ROM identities represented: **35**.

- Crosswalk rows (target-donor pairs): **2412**.


## 2. Complete coverage reconciliation

- 167 unmapped VERSA targets in `PROFILED_DONOR_VERSA_MATCHES_2026-12-02.tsv` (2431 donor-target rows).

- 148 have at least one non-`no_match` donor row → in scope for WO70131.

- 19 are `no_match` only → out of scope (no donor candidate).

- All 148 in scope are present in `STAGE3_EL19A_UNIFIED_LEADS.tsv` and `index_joins.tsv`.

- All 148 target payload SHA-256 values verified against direct ROM bytes (`VERSA f501.bin`, SHA-256 `bfe037...`); 0 mismatches.

- All 148 have at least one cfg_tracking alternative (single path, high confidence, in-bounds R4 pointer resolution).


## 3. Highest-confidence intersections

The following 95 targets satisfy all five criteria (exact structural donor match + single-path-proven CFG + proven GBR resolution + proven index/PID join + consistent retained raw data):

- `0xa342` — donor `680be19d3483…` (), helper `0x22C38`, conf score 35.0.
- `0x108b4` — donor `017ce6492800…` (2JCSXKDF), helper `0x22E7C`, conf score 25.0.
- `0x10be8` — donor `017ce6492800…` (2JCSXKDF), helper `0x22F80`, conf score 25.0.
- `0x10d12` — donor `017ce6492800…` (2JCSXKDF), helper `0x22E44`, conf score 25.0.
- `0x10d6a` — donor `017ce6492800…` (2JCSXKDF), helper `0x22F54`, conf score 25.0.
- `0xe4d4` — donor `f9e5f549bcef…` (D2JCSFEDA1), helper `0x22DE0`, conf score 25.0.
- `0xe700` — donor `017ce6492800…` (2JCSXKDF), helper `0x22DF8`, conf score 25.0.
- `0xe708` — donor `017ce6492800…` (2JCSXKDF), helper `0x22DF8`, conf score 25.0.
- `0xe7d0` — donor `017ce6492800…` (2JCSXKDF), helper `0x22DF8`, conf score 25.0.
- `0xe7e0` — donor `017ce6492800…` (2JCSXKDF), helper `0x22DF8`, conf score 25.0.
- `0xe924` — donor `017ce6492800…` (2JCSXKDF), helper `0x22E10`, conf score 25.0.
- `0xe954` — donor `017ce6492800…` (2JCSXKDF), helper `0x22E10`, conf score 25.0.
- `0xe9bc` — donor `017ce6492800…` (2JCSXKDF), helper `0x22DF8`, conf score 25.0.
- `0xe9ec` — donor `64f2e1ed264a…` (2JCS62D8), helper `0x22DF8`, conf score 25.0.
- `0xea90` — donor `017ce6492800…` (2JCSXKDF), helper `0x22DF8`, conf score 25.0.
- `0xee96` — donor `017ce6492800…` (2JCSXKDF), helper `0x22DF8`, conf score 25.0.
- `0xeede` — donor `017ce6492800…` (2JCSXKDF), helper `0x22EFC`, conf score 25.0.
- `0xf12e` — donor `017ce6492800…` (2JCSXKDF), helper `0x22DF8`, conf score 25.0.
- `0xf256` — donor `017ce6492800…` (2JCSXKDF), helper `0x22E10`, conf score 25.0.
- `0xf2a6` — donor `017ce6492800…` (2JCSXKDF), helper `0x22EFC`, conf score 25.0.
- `0xf39e` — donor `017ce6492800…` (2JCSXKDF), helper `0x22EFC`, conf score 25.0.
- `0x1003e` — donor `017ce6492800…` (2JCSXKDF), helper `0x22F54`, conf score 17.0.
- `0x10984` — donor `017ce6492800…` (2JCSXKDF), helper `0x22F54`, conf score 17.0.
- `0x10f2a` — donor `017ce6492800…` (2JCSXKDF), helper `0x22FAC`, conf score 17.0.
- `0x1100a` — donor `0370a1952d9a…` (), helper `0x22FAC`, conf score 17.0.

(Full ranked list in `EL19A_148_UNMAPPED_DONOR_AUDIT.tsv`, sorted by confidence then ev_integrated_confidence_score.)


## 4. Ranked targets for follow-up (top 20 by confidence score)

| Rank | Target | Best donor (FID) | Donor match | CFG | Index join | Conf score | Disposition |
|---|---|---|---|---|---|---|---|
| 1 | `0xa342` |  | exact_table_and_axes | SINGLE_PATH_PROVEN | MATCHED | 35.0 | PROMOTE_AS_PROVISIONAL_DONOR_BACKED_CANDIDATE |
| 2 | `0x108b4` | 2JCSXKDF | exact_table_and_axes | SINGLE_PATH_PROVEN | MATCHED | 25.0 | PROMOTE_AS_PROVISIONAL_DONOR_BACKED_CANDIDATE |
| 3 | `0x10be8` | 2JCSXKDF | exact_table_and_axes | SINGLE_PATH_PROVEN | MATCHED | 25.0 | PROMOTE_AS_PROVISIONAL_DONOR_BACKED_CANDIDATE |
| 4 | `0x10d12` | 2JCSXKDF | exact_table_and_axes | SINGLE_PATH_PROVEN | MATCHED | 25.0 | PROMOTE_AS_PROVISIONAL_DONOR_BACKED_CANDIDATE |
| 5 | `0x10d6a` | 2JCSXKDF | exact_table_and_axes | SINGLE_PATH_PROVEN | MATCHED | 25.0 | PROMOTE_AS_PROVISIONAL_DONOR_BACKED_CANDIDATE |
| 6 | `0xe4d4` | D2JCSFEDA1 | exact_table_and_axes | SINGLE_PATH_PROVEN | MATCHED | 25.0 | PROMOTE_AS_PROVISIONAL_DONOR_BACKED_CANDIDATE |
| 7 | `0xe700` | 2JCSXKDF | exact_table_and_axes | SINGLE_PATH_PROVEN | MATCHED | 25.0 | PROMOTE_AS_PROVISIONAL_DONOR_BACKED_CANDIDATE |
| 8 | `0xe708` | 2JCSXKDF | exact_table_and_axes | SINGLE_PATH_PROVEN | MATCHED | 25.0 | PROMOTE_AS_PROVISIONAL_DONOR_BACKED_CANDIDATE |
| 9 | `0xe7d0` | 2JCSXKDF | exact_table_and_axes | SINGLE_PATH_PROVEN | MATCHED | 25.0 | PROMOTE_AS_PROVISIONAL_DONOR_BACKED_CANDIDATE |
| 10 | `0xe7e0` | 2JCSXKDF | exact_table_and_axes | SINGLE_PATH_PROVEN | MATCHED | 25.0 | PROMOTE_AS_PROVISIONAL_DONOR_BACKED_CANDIDATE |
| 11 | `0xe924` | 2JCSXKDF | exact_table_and_axes | SINGLE_PATH_PROVEN | MATCHED | 25.0 | PROMOTE_AS_PROVISIONAL_DONOR_BACKED_CANDIDATE |
| 12 | `0xe954` | 2JCSXKDF | exact_table_and_axes | SINGLE_PATH_PROVEN | MATCHED | 25.0 | PROMOTE_AS_PROVISIONAL_DONOR_BACKED_CANDIDATE |
| 13 | `0xe9bc` | 2JCSXKDF | exact_table_and_axes | SINGLE_PATH_PROVEN | MATCHED | 25.0 | PROMOTE_AS_PROVISIONAL_DONOR_BACKED_CANDIDATE |
| 14 | `0xe9ec` | 2JCS62D8 | exact_table_and_axes | SINGLE_PATH_PROVEN | MATCHED | 25.0 | PROMOTE_AS_PROVISIONAL_DONOR_BACKED_CANDIDATE |
| 15 | `0xea90` | 2JCSXKDF | exact_table_and_axes | SINGLE_PATH_PROVEN | MATCHED | 25.0 | PROMOTE_AS_PROVISIONAL_DONOR_BACKED_CANDIDATE |
| 16 | `0xee96` | 2JCSXKDF | exact_table_and_axes | SINGLE_PATH_PROVEN | MATCHED | 25.0 | PROMOTE_AS_PROVISIONAL_DONOR_BACKED_CANDIDATE |
| 17 | `0xeede` | 2JCSXKDF | exact_table_and_axes | SINGLE_PATH_PROVEN | MATCHED | 25.0 | PROMOTE_AS_PROVISIONAL_DONOR_BACKED_CANDIDATE |
| 18 | `0xf12e` | 2JCSXKDF | exact_table_and_axes | SINGLE_PATH_PROVEN | MATCHED | 25.0 | PROMOTE_AS_PROVISIONAL_DONOR_BACKED_CANDIDATE |
| 19 | `0xf256` | 2JCSXKDF | exact_table_and_axes | SINGLE_PATH_PROVEN | MATCHED | 25.0 | PROMOTE_AS_PROVISIONAL_DONOR_BACKED_CANDIDATE |
| 20 | `0xf2a6` | 2JCSXKDF | exact_table_and_axes | SINGLE_PATH_PROVEN | MATCHED | 25.0 | PROMOTE_AS_PROVISIONAL_DONOR_BACKED_CANDIDATE |

## 5. Donor-family comparisons

Best-donor FID distribution (targets where that donor is the best match):
- : 59 targets
- 2JCSXKDF: 58 targets
- D2JCSFEDA1: 22 targets
- 2JCS62D8: 7 targets
- Z3CMCJSPD4: 2 targets

Notes: donor symbol names and A2L descriptions are not retained in the published donor crosswalk; donor identity is given by decoded ROM SHA-256, FID, CPU, part number and application. A donor symbol name is not automatically an EL19A symbol identification.


## 6. Conflicting and unresolved cases

- 4 low-confidence targets (geometry/representation conflict or partial evidence):
  - `0x1037c` — GEOMETRY_OR_REPRESENTATION_CONFLICT; uncertainties: no MATCHED catalog row (NO_CATALOG_ROW) for all call sites; cfg classification PARTIAL; axis1 status implicit_grid_changed; no enclosing code-shape match; structural class GEOMETRY_OR_REPRESENTATION_CONFLICT; ev_hold_status=HOLD_MISSING_AXIS_LOOKUP_CONVENTION
  - `0x10b14` — GEOMETRY_OR_REPRESENTATION_CONFLICT; uncertainties: axis1 status axis_shape_or_type_changed; no enclosing code-shape match; structural class GEOMETRY_OR_REPRESENTATION_CONFLICT; ev_hold_status=HOLD_MISSING_AXIS_LOOKUP_CONVENTION
  - `0x10b34` — GEOMETRY_OR_REPRESENTATION_CONFLICT; uncertainties: axis1 status axis_shape_or_type_changed; no enclosing code-shape match; structural class GEOMETRY_OR_REPRESENTATION_CONFLICT; ev_hold_status=HOLD_MISSING_AXIS_LOOKUP_CONVENTION
  - `0xdab6` — EXACT_STRUCTURAL_MATCH; uncertainties: no MATCHED catalog row (NO_CATALOG_ROW) for all call sites; cfg classification CONFLICTING; no enclosing code-shape match; ev_hold_status=HOLD_MISSING_STORAGE_TYPE

- 47 targets have partial CFG (in-bounds pointer but no MATCHED catalog row).

- 1 target has a HOLD_STRUCTURAL_CONFLICT (`0x0DAB6`).

- 4 targets have exact payload but incomplete axes.


## 7. Recommended next investigations

- Promote the 95 HIGH-confidence targets as provisional donor-backed candidates (raw/provisional label, generic name, raw scaling, index axes) per the definition-progress policy.

- Resolve the 49 MEDIUM-confidence targets by obtaining the missing axis or catalog-row evidence.

- Investigate the 4 LOW-confidence targets (geometry conflicts) for addressing/geometry/scale discrepancies.

- Reconcile the donor cohort rollup defect noted in WO90026 closeout (named-cohort aggregates report zero) before relying on cohort-level claims.

- Obtain donor-side A2L symbol names for the top-ranked donors to generate hypotheses (not proof) for EL19A semantic identity.


## 8. Reconciliation summary

- Total targets audited: 148

- Targets with usable donor candidates: 148

- Exact structural matches: 141

- Strong structural matches: 4

- Payload-only matches: 0

- Geometry/representation conflicts: 3

- Concordant CFG cases: 0

- Single-path-proven cases: 100

- Proven GBR/index/PID joins: 100

- Conflicting cases: 1

- Unresolved cases: 0

- High-confidence intersection: 95


## Artifacts

- `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/EL19A_148_UNMAPPED_DONOR_AUDIT.tsv` (148 rows)

- `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/EL19A_148_DONOR_EVIDENCE_CROSSWALK.tsv` (2412 rows)

- `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/EL19A_148_DONOR_AUDIT_REPORT.md`

- `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/WO70131_summary.json`


**Findings disposition:** RECORD_ONLY (donor-backed structural leads; no material calibration-identity promotion without target-side proof).
