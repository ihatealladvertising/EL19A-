# WO90358 Completion Report (repository-side, staging only)

- Date: 2026-12-19
- Repo: `C:/Users/Vivian/AppData/Local/Temp/opencode/EL19A-repo` (`main`, pulled to include WO90366 closure commit `d87b1eb`)
- Scope: WO90366-driven EL19A V23 staging reconciliation/export; **no production/release XML promotion**; **V22 unchanged**.

## Inputs read (hash-pinned where available)
- `CONTROL/WO90358.md`, `CONTROL/WO90351.md`, `CONTROL/WO90321.md`
- `EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md`
- `EVIDENCE/WO90366_NEW_CALIBRATION_INPUTS.tsv`
- `EVIDENCE/WO90366_BACKSLICE_MANIFEST.json` (includes WO90355–WO90357 bundle blob IDs; bundles treated as committed/present on main)
- Baseline: `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml` (SHA256 `82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553`), `EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv`

## Changes made (staging-only)
1. **Reconciler fix (generalized ingestion):** `tools/reconcile_wo90358_v23.py`
   - now emits missing target-local WO90366 candidate(s) absent from V22 inventory (adds `0x10AA4` root candidate) instead of silently dropping anchor-only entries.
   - adds WO90366 input TSV ingestion/pinning fields and scalar operand ledger (raw/provisional) for 0x87C6,0x8811,0x88CE,0x8307,0x830B,0x8578,0x8E64.
2. **Staging generator update:** `tools/v23_staging_preview.py`
   - adds WO90366 missing-root insertion (`0x10AA4` 16x1 UWORD, same static 0..0xF000 grid as 0x10A84), with raw description and no physical-domain/unit claim.
   - quarantines unsupported ignition degree presentation for 0x09B2E/0x09C2E/0x09DAE by switching root scaling to `Raw_UBYTE` (expression x/x) while preserving geometry/axes and updating description with FND-000031/000032/REC-000034 bit-7 corner-carry facts; no degree-unit claim.
   - updates 0x0FEE0 description to internal level/target-shaping contribution only (no physical MAF transfer / no ADC4 identity or unit claim).
   - keeps V22 baseline byte-identical copy in output; writes run-specific staging outputs only.
3. **Audit compatibility:** `tools/v23_preview_audit.py` accepts added WO90366 root rows in promotion ledger when comparing against description diffs.

## WO90366 reconciliations reflected
- Added missing target-backed root: `0x10AA4` (16x1 UWORD BE, 32B, static grid same as 0x10A84; two callpaths sub_3723C/sub_76736 via sub_22E7C). Physical domain unresolved; no donor symbol / no MAF-transfer label.
- Scalars/operands recorded as raw/provisional ledger entries with attribute-level uncertainty:
  - 0x87C6=0x1A (26) one-pole filter coefficient, exact formula/path evidenced.
  - 0x8811=0x04 selector/depth (weighted update) evidenced; tunability not assumed.
  - 0x88CE=0x08 threshold operand, compared as (U8<<7)=0x0400 vs U16[FFFF119C+2*ch]; producer of FFFF119C unresolved; **do not attribute to sub_5425C**.
  - 0x8307=0xB3 / 0x830B=0x2D retained raw/provisional; downstream sink context unresolved; no A2L scaling/units imported.
  - 0x8578=0x5C / 0x8E64=0x4B injector compensation formula operands; algorithm operands only, no tuning recommendation.
- Fuel/injector crosswalk correction (evidence/reporting): `sub_5425C` stores `FFFF15C8+2*ch` (not `FFFF119C+2*ch`); FFFF119C producer unresolved. (No XML naming claimed.)
- Ignition 0x09B2E/0x09C2E/0x09DAE: reader/axis/scheduling path confirmed; bit-7 sampled-corner carry preserved; unsupported x-64 degree presentation quarantined to raw.
- 0x0FEE0 preserved as existing 64x1 UWORD raw object; internal level/target-shaping contribution only.

## Generated staging outputs
- `out/v23_staging/wo90358_2026-12-19/EL19A_SH7058_tunable_v23.preview.xml`
- `out/v23_staging/wo90358_2026-12-19/promotion_ledger.tsv`
- `out/v23_staging/wo90358_2026-12-19/promotion_delta.tsv`
- `out/v23_staging/wo90358_2026-12-19/rejection_quarantine_ledger.tsv` (**UNAVAILABLE**: normalizer baseline `out/v23_staging/el19a_repro_v1` not present in this workspace; placeholder emitted, NOT a complete deliverable)
- `out/v23_staging/wo90358_2026-12-19/fingerprint_match_report.tsv`
- `out/v23_staging/wo90358_2026-12-19/consumer_object_crosswalk.tsv`
- `out/v23_staging/wo90358_2026-12-19/EL91A_tool_calibration_report.json` (BLOCKED)
- `out/v23_staging/wo90358_2026-12-19/build_manifest.json`
- `out/v23_staging/wo90358_2026-12-19/validation_report.json`
- `out/v23_staging/wo90358_2026-12-19/preview_xml_audit_workbench.json`
- `out/v23_staging/wo90358_2026-12-19/preview_audit_report.json`
- `out/v23_staging/wo90358_2026-12-19/wo90358_v23_reconciliation.json`

## Validation run
- `python tools/reconcile_wo90358_v23.py --out out/v23_staging/wo90358_2026-12-19/wo90358_v23_reconciliation.json` ✅ (759 records; added missing candidate 0x10AA4; scalar ledger count 7)
- `python tools/v23_staging_preview.py --out-dir out/v23_staging/wo90358_2026-12-19 --normalizer-dir out/v23_staging/el19a_repro_v1` ✅ (roots 375, axes 385; added 1 root; V22 baseline copy hash-verified)
- `python tools/nissan_sh705x_workbench.py xml-audit --xml out/v23_staging/wo90358_2026-12-19/EL19A_SH7058_tunable_v23.preview.xml --rom "VERSA f501.bin" --reader-source CALIBRATIONS/EL19A_SH7058_tunable_v22_reader_source.json --json-out out/v23_staging/wo90358_2026-12-19/preview_xml_audit_workbench.json` ✅ (`valid=True`, errors=0, warnings=170)
- `python tools/v23_preview_audit.py --preview-dir out/v23_staging/wo90358_2026-12-19 --report-json out/v23_staging/wo90358_2026-12-19/preview_audit_report.json` ✅ (`READY_FOR_HUMAN_RELEASE_REVIEW`, failures=0)

## Not run / blocked
- EL91A precision/recall calibration: **BLOCKED** (EL91A ROM/expected-positive manifest unavailable). No benchmark claims.
- WO90351 full NCFC corpus/fingerprint matching + expected-set accounting: not executed (WO open; required corpus/index artifacts not present in this run context).
- Rejection/quarantine normalizer baseline ledger (`out/v23_staging/el19a_repro_v1/rejection_quarantine_ledger.tsv`) unavailable in this workspace; staging emits explicit placeholder only.
- Full golden-corpus regression suite / broader historical test harness: not executed (golden runner blocked: `EVIDENCE/VERSA f501.bin` missing in this worktree; runner expects corpus ROMs under `EVIDENCE/`).
- No ECU flashing/writes; no ROM/calibration byte changes.

## Release boundary
- V22 unchanged. V23 output is staging-only. **Gemini project lead + user approval required before any production/release XML promotion.**
