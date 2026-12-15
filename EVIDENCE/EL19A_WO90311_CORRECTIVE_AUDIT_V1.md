# WO90311 Corrective Audit — 2026-12-15

## Disposition

WO90311 has been reopened. The prior COMPLETE status is invalid because required acceptance items are missing or incorrectly claimed complete.

## 1. Original 2,066-candidate dataset

Search of the available workspace outputs, catalogue/evidence artifacts, and discovery scripts found no artifact containing the original 2,066-candidate dataset referenced by WO90296. The verified `catalogue_v22_enhanced.json` populations are 2,739 `scalar_candidates`, 291 per-address `candidates`, 377 helper-call `observations`, and 146 `axes`. Other observed populations include 293 unique cross-ROM scanner tables, 374 address-level reconciliation records, 185 manual catalogue rows, 18 manual register rows, and 261 Release 1 scope-matrix rows.

Disposition: `UNRECOVERABLE_MISSING_ARTIFACT`. Do not reconstruct the 2,066 rows from these different populations and do not substitute the 2,739 scalar-candidate population. The latter may be reported as a separate available dataset only.

## 2. V22 artifact existence and identity

The repository contains the actual release artifacts:

| Path | Git blob SHA-1 |
|---|---|
| `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml` | `d7c58fb9d93cca479a307d8d269cdb73afec94c0` |
| `CALIBRATIONS/EL19A_SH7058_tunable_v22_manifest.json` | `3fa1786277aa7d4fe8b9a204c4b822c4ca754460` |
| `CALIBRATIONS/EL19A_SH7058_tunable_v22_reader_source.json` | `ecfc9b7087fa32e960e316689b440b63a6b3a075` |

The existing `EVIDENCE/EL19A_V22_RELEASE_PIN_V2.md` and its JSON manifest are stale: they say the V22 XML, manifest, and reader source were not found. This is contradicted by the committed files above.

Important hash correction: the identifiers above are Git blob SHA-1 values, not SHA-256. The SHA-256 strings supplied in the investigation note were not independently recomputed from the exact repository bytes in this audit and are intentionally not adopted as verified hashes. Recompute SHA-256 from downloaded file bytes before updating the pin manifest. The target ROM SHA-256 remains `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

## 3. Axis-count populations

| Reported count | Population | Interpretation |
|---:|---|---|
| 384 | Manifest `structural_counts.axes` | Logical axis slots, including inline 3D X slots, static grids, and shared references counted per table |
| 152 | `load_xml_tables()` | Explicit child `Y Axis` tables surfaced by that loader |
| 203 | Direct XML parse | Child axis elements counted under the direct parser's stated rule |

These are different counting rules and must not be presented as competing measurements of one identical population. The 384-vs-152 discrepancy is conceptually explained, but the 203 count and exact inclusion/exclusion rules still require machine-readable row-level support. The required `EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv` is missing; therefore the WO90311 inventory acceptance item remains OPEN.

## 4. Generator scripts

The following scripts exist at repository root, not under `tools/`: `gen_recon_v22_actual.py`, `gen_direct_read_recon_v22_actual.py`, `gen_triage_slice_v22_actual.py`, and `gen_quarantine_v22_actual.py`. The claim that they are absent from the repository is inaccurate. However, inspection shows hard-coded local Windows paths (for example `C:\\EL19A-\\...`) and no portable CLI argument contract. The WO requirement for reproducible scripts under `tools/` remains unmet.

## 5. Missing acceptance items

- `EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv`: missing.
- V2 direct-read reconciliation using the original 2,066-candidate source: impossible because the source dataset is unrecoverable.
- `EL19A_DIRECT_READ_TRIAGE_SLICE_01_V2_FINDINGS.md`: missing; the available Phase B-E report instead describes a 100-row slice and references a different generated TSV.
- Focused regression test for the real producer field name, root match, axis-only match, absent address, and incompatible address space: not evidenced.
- Portable generator scripts under `tools/`: not satisfied; root-level scripts are present but local-path-bound.

## 6. Existing Phase B-E report cannot close WO90311

`EVIDENCE/EL19A_WO90311_PHASE_B_E_RECONCILIATION_V1.md` reconciles the 2,739-row population, not the missing 2,066-row dataset. It reports 77 ROOT_MATCH, 1 AXIS_MATCH, 14 ALIAS_OVERLAP, and 2,647 NOT_REPRESENTED. Its CFG summary reports 289 ROOT_MATCH, 134 AXIS_MATCH, one ROOT_ABSENT, and one HOLD. These may be preserved as separate available-work results, but they do not satisfy the original 2,066-row requirement or the missing row-level inventory and regression test.

## Final status

WO90311 = `IN_PROGRESS`. The original 2,066-candidate dataset is `UNRECOVERABLE_MISSING_ARTIFACT`. V22 release artifacts are present; the previous pin report's missing-file claim is false. The row-level inventory, trustworthy SHA-256 pin, portable scripts, and focused regression test remain outstanding. No calibration XML, ROM, V23 output, or WO90278 evidence was modified.