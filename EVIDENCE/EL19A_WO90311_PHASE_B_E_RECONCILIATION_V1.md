# EL19A V23 Definition Builder — WO90311 Phase B–E Re-Reconciliation Against Actual V22 Release

**Date:** 2026-12-15
**ROM:** VERSA f501.bin (SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a)
**Actual V22 XML:** `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml` (374 tables, 384 axes, 758 inline scalings)
**Previous baseline (Release 1 XML):** `CALIBRATIONS/EL19A_release1_conservative.xml` (254 tables, 104 axes)

---

## Phase B: Direct-Read Scalar Reconciliation (WO90296 re-run)

**Input:** 2,739 scalar candidates from `catalogue_v22_enhanced.json` (`scalar_candidates`)

| Classification | vs Release 1 XML | vs Actual V22 XML | Delta |
|---|---|---|---|
| ROOT_MATCH | 75 | 77 | +2 |
| AXIS_MATCH | 1 | 1 | 0 |
| ALIAS_OVERLAP | 2 | 14 | +12 |
| NOT_REPRESENTED | 2,661 | 2,647 | -14 |
| **Total represented** | **78** | **92** | **+14** |

**Evidence:** `EVIDENCE/EL19A_DIRECT_READ_V22_ACTUAL_RECONCILIATION_V1.tsv`, `EVIDENCE/EL19A_DIRECT_READ_V22_ACTUAL_RECONCILIATION_V1_summary.json`

**Key finding:** Actual V22 XML captures 14 more scalar candidates (92 vs 78) due to expanded table/axis coverage (374 vs 254 tables, 384 vs 104 axes). 2,647 scalar candidates remain outside V22 definitions.

---

## Phase C: Triage Slice Recheck (WO90297 re-run)

**Input:** First 100 scalar candidates in address range 0x04000–0x06013

| Classification | vs Release 1 XML | vs Actual V22 XML |
|---|---|---|
| NOT_REPRESENTED | 100 | 100 |
| ROOT_MATCH | 0 | 0 |
| AXIS_MATCH | 0 | 0 |
| ALIAS_OVERLAP | 0 | 0 |

**Evidence:** `EVIDENCE/EL19A_DIRECT_READ_TRIAGE_SLICE_02_ACTUAL_V22_V1.tsv`

**Key finding:** All 100 triage-slice candidates remain NOT_REPRESENTED in actual V22 XML. These are `evidence_class=target` scalar calibration targets in the 0x04000–0x06013 region with no corresponding V22 table/axis definition.

---

## Phase D: CFG Address Reconciliation (WO90298 re-run)

**Input:** 425 unique addresses from CFG context sweep (589 rows from `scan_v22_enhanced.json`)

| Metric | vs Release 1 XML | vs Actual V22 XML | Delta |
|---|---|---|---|
| Unique addresses (table+axis1+axis2) | 376 | 425 | +49 |
| Axis-only (not top-level) | 61 | 134 | +73 |
| Absent from V22 (roots+axes) | 59 | 2 | -57 |
| Top-level absent from V22 roots | 59 | 1 (ROOT_ABSENT) + 1 (HOLD) | -57 |
| Axis absent from V22 axes | N/A | 0 | — |

**Classification counts (actual V22):**
- ROOT_MATCH: 289
- AXIS_MATCH: 134
- ROOT_ABSENT: 1 (0x0DAB6)
- HOLD: 1 (0x0D8D6)

**Evidence:** `EVIDENCE/EL19A_CFG_1074_CONTEXT_SWEEP_V2_ACTUAL_V22.tsv`, `EVIDENCE/EL19A_CFG_V22_ACTUAL_ADDRESS_RECONCILIATION_V1.tsv`

**Key finding:** Actual V22 XML covers 423 of 425 CFG-discovered addresses (99.5%). Only 2 addresses remain absent:
- 0x0D8D6 (HOLD, 3D_IMPL helper 0x22AFC, 16×16 uint16) — structural hold from prior work
- 0x0DAB6 (ROOT_ABSENT, 2D_IMPL helper 0x22E7C, 16×1 uint16) — new finding

---

## Phase E: Quarantine Screening Recompute (WO90299 re-run)

**Input:** 2 CFG-absent addresses (from Phase D)

| Address | CFG Classification | Byte-pattern Disposition |
|---|---|---|
| 0x0D8D6 | HOLD | CANDIDATE_TABLE (15 distinct values in 32-byte window) |
| 0x0DAB6 | ROOT_ABSENT | CANDIDATE_TABLE (18 distinct values in 32-byte window) |

**Evidence:** `EVIDENCE/EL19A_CFG_CANDIDATE_QUARANTINE_V2_ACTUAL_V22.tsv`

**Key finding:** Quarantine reduced from 159 entries (vs Release 1) to 2 entries (vs actual V22). Both remaining addresses show structured byte patterns consistent with calibration tables, not constants/flat/repetitive regions.

---

## Summary: Impact of Actual V22 Release XML

| Work Order | Previous Baseline | Actual V22 Result | Assessment |
|---|---|---|---|
| WO90296 (Direct-read) | 78/2,739 represented | 92/2,739 represented | +14 captured; 2,647 remain unknown |
| WO90297 (Triage slice) | 0/100 represented | 0/100 represented | No change; slice region not in V22 |
| WO90298 (CFG recon) | 317/376 represented | 423/425 represented | **Major improvement**: 99.5% coverage |
| WO90299 (Quarantine) | 159 quarantined | 2 quarantined | **Major reduction**: only 2 candidates remain |

**Conclusion:** The actual V22 release XML (WO90267 output) provides substantially better coverage of ROM-discovered structures than the Release 1 successor XML used as provisional baseline. CFG reconciliation is nearly complete (423/425). The remaining gaps are:
1. ~2,647 scalar calibration targets with no V22 table/axis definition
2. 2 CFG-discovered table candidates (0x0D8D6, 0x0DAB6) not in V22
3. 100 triage-slice scalars in 0x04000–0x06013 not in V22

These gaps are expected: V22 defines tunable calibration tables/axes, not every scalar literal pool reference. V23 definition builder workstream should focus on promoting high-confidence CFG candidates and scalar targets with caller-context evidence to V23 staging.

---

## Files Generated (Phase B–E)

| File | Description |
|---|---|
| `EVIDENCE/EL19A_DIRECT_READ_V22_ACTUAL_RECONCILIATION_V1.tsv` | Scalar candidate ↔ actual V22 XML reconciliation |
| `EVIDENCE/EL19A_DIRECT_READ_V22_ACTUAL_RECONCILIATION_V1_summary.json` | Summary JSON |
| `EVIDENCE/EL19A_DIRECT_READ_TRIAGE_SLICE_02_ACTUAL_V22_V1.tsv` | Triage slice (100) vs actual V22 |
| `EVIDENCE/EL19A_CFG_1074_CONTEXT_SWEEP_V2_ACTUAL_V22.tsv` | CFG context sweep (589 rows) |
| `EVIDENCE/EL19A_CFG_V22_ACTUAL_ADDRESS_RECONCILIATION_V1.tsv` | CFG address ↔ actual V22 XML reconciliation |
| `EVIDENCE/EL19A_CFG_CANDIDATE_QUARANTINE_V2_ACTUAL_V22.tsv` | Quarantine screening of 2 CFG-absent addresses |

---

## Next Steps (V23 Staging)

1. **Promote 0x0D8D6 and 0x0DAB6** to V23 staging with `evidence_class=cfg_candidate` — both show structured table byte patterns and CFG call-site evidence.
2. **Triage scalar candidates** with `evidence_class=target` and multiple ref_pcs for V23 promotion consideration.
3. **Cross-reference** V23 candidate addresses against `EL19A_V22_541ROM_319XML_TRANSITIVE_LEADS_V1.tsv` for donor alignment.
4. **Update WO90295–WO90299** with supersession notes referencing this actual V22 reconciliation.

**WO90311 Status:** Phase A (pin) ✅, Phases B–E ✅ **COMPLETE**

## Supersession — Phase E correction V2 (2026-12-15)

The Phase E section and conclusion above are historical and **superseded** by `EVIDENCE/EL19A_CFG_CANDIDATE_SCREENING_V2.md`. The original generator counted distinct bytes in a fixed 32-byte window; it did not decode elements by declared width or endianness. Therefore its `CANDIDATE_TABLE` dispositions and recommendation to promote both addresses to V23 are withdrawn. The corrected helper-shaped U16 decode records 149 distinct elements at `0x0D8D6` and 10 at `0x0DAB6`, while explicitly retaining extent uncertainty and `semantic_disposition=UNRESOLVED`. Neither address is promoted by WO90311.
