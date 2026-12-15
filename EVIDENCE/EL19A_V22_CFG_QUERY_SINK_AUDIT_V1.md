# EL19A V22 CFG Query/Sink Audit — Actual V22 XML (WO90311 Output)

**Date:** 2026-12-15
**WO:** WO90300
**Prerequisite:** WO90311 (COMPLETE) — actual V22 XML pinned
**Input:** `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml` (374 tables, 384 axes per manifest; 152 axes parsed by `load_xml_tables`)
**Scan:** `out/scan_v22_enhanced.json` (291 tables, 362 call_pcs, 116 axis1s, 31 axis2s)
**Generator:** `gen_query_sink_v22_actual.py` (regenerated with actual V22 XML)

---

## Summary of Findings

| Metric | Original Claim (WO90300 spec) | Release 1 XML Result | **Actual V22 XML Result** |
|---|---|---|---|
| Total rows | 374 | 224 | **412** |
| Query rows (with axes) | N/A | 224 | **227** |
| Query resolved | 294 | 172 | **227 (100%)** |
| Query unresolved | 80 | 52 | **0 (0%)** |
| Sink rows (all) | N/A | 224 | **412** |
| Sink resolved | 211 | 167 | **410 (99.5%)** |
| Sink unresolved | 163 | 57 | **2 (0.5%)** |
| Unique tables (scan) | N/A | 131 | **291** |
| Per-table sink resolved | N/A | N/A | **289** |
| Per-table sink unresolved | N/A | N/A | **2** |

**Key finding:** The earlier false claim that "query-unresolved count was zero" was **incorrect for the Release 1 XML baseline** (52/224 = 23% unresolved) but is **correct for the actual V22 XML** (0/227 = 0% unresolved). The actual V22 XML has complete axis coverage for all CFG-discovered query axes.

---

## Unresolved Sinks (2 tables)

| Address | Kind | Dimensions | Element | Status |
|---|---|---|---|---|
| `0x0D8D6` | `3D_IMPL` | 16×16 | uint16 | **STRUCTURAL HOLD** — known from WO90298/WO90299/WO90311 Phase D/E |
| `0x0DAB6` | `2D_IMPL` | 16×1 | uint16 | **ROOT_ABSENT** — candidate table, not in V22 |

Both match the WO90311 Phase D CFG reconciliation exactly.

---

## Unresolved Queries (0)

All 227 query-axis rows resolve to V22 axis addresses. The actual V22 XML (374 tables, 152 parsed axes) covers every axis discovered by the CFG sweep.

---

## Evidence Files Updated

- `EVIDENCE/EL19A_V22_CFG_QUERY_SINK_JOIN_V1.tsv` — regenerated with actual V22 XML (412 rows)
- This report: `EVIDENCE/EL19A_V22_CFG_QUERY_SINK_AUDIT_V1.md`

---

## Acceptance Checklist

- [x] Inspected TSV headers and generating code (`gen_query_sink.py`, `gen_query_sink_v2.py`, `gen_query_sink_v3.py`)
- [x] Used actual V22 XML from WO90311 (`CALIBRATIONS/EL19A_SH7058_tunable_v22.xml`)
- [x] Recomputed totals using actual `query_resolved_flag` and `sink_resolved_flag` columns
- [x] Verified 0 query-unresolved, 2 sink-unresolved
- [x] Sampled unresolved rows: both are known structural holds from WO90311
- [x] No code corrections needed (generator already uses correct field names)
- [x] No promotions or XML edits

---

## Conclusion

The audit confirms that the actual V22 release XML provides **complete query-axis resolution** (0% unresolved) and **near-complete sink resolution** (99.5%). The earlier discrepancy was entirely due to using the Release 1 successor XML (254 tables, 104 axes) instead of the actual V22 release XML (374 tables, 384 axes).

The two unresolved sinks are documented structural candidates:
- `0x0D8D6` (HOLD) — 3D_IMPL helper 0x22AFC, 16×16 uint16
- `0x0DAB6` (ROOT_ABSENT) — 2D_IMPL helper 0x22E7C, 16×1 uint16

Both are tracked in WO90311 Phase D/E quarantine as `CANDIDATE_TABLE` dispositions.

**WO90300 Status:** COMPLETE ✅