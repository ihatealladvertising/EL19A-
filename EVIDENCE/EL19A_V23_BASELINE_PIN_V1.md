# EL19A V23 Baseline Pin — V1


> **Artifact identity clarification — 2026-12-27:** Despite this document's legacy filename, its `baseline_id`, catalogue paths and outputs identify the **2026-12-15 V22 scan-input baseline**, not the current curated V23 definition. Keep its V22 pins immutable. The current canonical working XML/XDF pair is `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml` / `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xdf`; see `CALIBRATIONS/README.md` and `PROJECT_STATE.md`. The separate V24 release-integration gate remains open.


**Work Order:** WO90295  
**Date:** 2026-12-15  
**Status:** COMPLETE  
**ROM:** VERSA f501.bin (SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a)  
**CPU:** SH705822N | **FID:** 8CMCKRN5

---

## 1. Pipeline Execution

**Tool:** `tools/nissan_sh705x_workbench.py` (SHA-256: 1be4584e1334a104dd3072395a99c02efcdfcad4428b53dbab73b4be07ad9d01)  
**Command:** `scan --enhanced-window 128 --include-scalars`  
**Data Model:** sh705x-datamodel-v1.0.0  

**Outputs:**
- Scan JSON: `out/scan_v22_enhanced.json`
- Lossless Catalogue: `out/catalogue_v22_enhanced.json` (SHA-256: 0152271c22bc679075415212d648d4e3a17be37a14e8d00bfd54c6aac772ad65, 2,542 KB)
- Run Manifest: `out/manifest_v22_enhanced.json`
- Preview XML: `out/v22_export/EL19A_SH7058_tunable_v22.preview.xml` (SHA-256: add4dfdb9996c5d7c0eb1b3b5b942a828c067f3c633914b5d43147da53ff59f0, 157 KB)
- Provenance JSON: `out/v22_export/EL19A_SH7058_tunable_v22.provenance.json`
- Unresolved JSON: `out/v22_export/EL19A_SH7058_tunable_v22.unresolved.json`
- Validation JSON: `out/v22_export/EL19A_SH7058_tunable_v22.validation.json`

---

## 2. Catalogue Inventory (Measured)

| Category | Count | Notes |
|----------|-------|-------|
| Main candidates (roots) | 291 | From helper-backed call sites |
| &nbsp;&nbsp;3D tables | 45 | dim2 > 1 |
| &nbsp;&nbsp;2D tables | 246 | dim1 > 1, dim2 ≤ 1 |
| &nbsp;&nbsp;1D tables | 0 | No main candidates with dim1=1, dim2=0 |
| Main RAW candidates | 0 | All main candidates have `in_bounds=true` geometry variants |
| Scalar candidates | 2,739 | Separate provider (`discover_cal_scalars`), all type `unknown` |
| Axes (explicit ROM) | 146 | Unique axis addresses in catalogue |

**Resolution Statuses (main candidates):** All 291 carry `candidate_r4_pointer_inside_inferred_calibration_window_and_extent_in_bounds`.

**Observations:** 377 call-site observations, all with `extent_status=unknown`.

---

## 3. XML Export Validation (Measured)

| Metric | Value |
|--------|-------|
| Exported tables | 291 |
| &nbsp;&nbsp;3D | 45 |
| &nbsp;&nbsp;2D | 246 |
| &nbsp;&nbsp;1D | 0 |
| Target-verified | 0 |
| Unknown raw only | 291 |
| Provisional donor leads | 0 |
| Validation status | ✅ Valid |
| Overlap warnings | 1 (0x0D8D6 / 0x0DAB6) |

All exported tables carry `export_eligibility=eligible_raw_only`, `semantic_confidence=unknown_raw_only`, `structural_confidence=verified_in_bounds`, and raw placeholder names (e.g., `RAW_0x09B2E_3D_AXIS_uint8_16x16`).

---

## 4. Planning Figures vs. Measured Reality

| Metric | Planning Figure (WO90295) | Measured | Disposition |
|--------|---------------------------|----------|-------------|
| Total roots | 374 | 291 main + 2,739 scalar | **Discrepancy** |
| 3D tables | 50 | 45 | **Discrepancy** |
| 2D tables | 284 | 246 | **Discrepancy** |
| 1D tables | 40 | 0 (main) / 2,739 (scalar) | **Schema difference** |
| Child axes | 384 | 146 | **Discrepancy** |
| RAW roots | 232 | 0 (main) | **Definition difference** |
| RAW axes | 226 | N/A | **Definition difference** |

**Key Observations:**
1. The planning figures appear to combine main candidates and scalar candidates differently than the current pipeline output.
2. "RAW" in planning likely refers to a different classification than the pipeline's `resolution_statuses` (all main candidates are `in_bounds`).
3. Scalar candidates (2,739) are a separate provider output, not merged into main candidate roots.
4. Child axis count (146) is substantially lower than planned (384) — many helper call sites share axes.

---

## 5. V22 Immutable Declaration

Per WO90295 and the V23 workstream rules:

- **V22 is immutable.** The artefacts listed in Section 1 constitute the frozen V22 baseline.
- **V23 must be a separate staging artifact.** No V23 work may modify the V22 baseline files.
- **Evidence boundary:** Cross-ROM and donor leads are comparative only, never target-side proof on EL19A.

---

## 5. Machine-Readable Manifest

Saved to: `EVIDENCE/EL19A_V23_BASELINE_PIN_V1_manifest.json`

Contains complete hashes, counts, pipeline parameters, and planning-figure comparison.

---

## 6. Acceptance Checklist

- [x] V22 XML, manifest, and reader-source files generated and hashed
- [x] SHA-256, byte size, root count by dimensionality recorded
- [x] Child-axis count, RAW counts, category counts recorded
- [x] Planning figures reproduced/corrected with discrepancies documented
- [x] CONTROL work-order IDs and queue conventions inspected
- [x] V22 declared immutable; V23 staging boundary established
- [x] No calibration or source evidence modified

---

## 7. Next Eligible Work Order

**WO90296 — Correct direct-ROM candidate field reconciliation** (depends on WO90295 ✅)

The field mismatch causing 2,066 direct-read candidates to be classified as absent from V22 should be investigated in `sh7058_cross_rom_scanner.py` / `sh705x_discovery_v2.py` producer/consumer schema.

---

*End of baseline pin.*