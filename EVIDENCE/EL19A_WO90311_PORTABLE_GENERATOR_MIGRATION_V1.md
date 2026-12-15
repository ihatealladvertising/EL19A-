# WO90311 — Portable V22 generator migration map V1

**Date:** 2026-12-15  
**Scope:** Replace the root-level Windows-path-dependent V22 generator execution path with committed, portable CLI tools under `tools/`. The root scripts remain as historical source references; they are not the supported execution path.

## Legacy-to-portable mapping

| Legacy root script | Supported portable execution path | Notes |
|---|---|---|
| `gen_recon_v22_actual.py` | `tools/nissan_sh705x_workbench.py scan`, `tools/v22_xml_inventory.py`, `tools/v22_cfg_role_audit.py`, and `tools/v22_cfg_candidate_screen.py` | Regenerates target scan context from the pinned ROM, independently inventories actual V22 XML, audits CFG address-role arithmetic, and uses the corrected width-aware screen. The old `out/scan_v22_enhanced.json` file is not required. |
| `gen_direct_read_recon_v22_actual.py` | `tools/reconcile_scalar_candidates_v22.py` and `tools/reconcile_direct_reader_candidates_v22.py` | These are deliberately separate providers: 2,739 scalar candidates are not interchangeable with the fresh 2,072 direct-reader candidates. |
| `gen_triage_slice_v22_actual.py` | `tools/v22_triage_slice.py` | Consumes the preserved V1 slice and actual-V22 membership TSV to produce the corrected V2 triage; it does not reconstruct the missing original catalogue. |
| `gen_quarantine_v22_actual.py` | `tools/v22_cfg_candidate_screen.py` | Supersedes the withdrawn byte-diversity heuristic with bounded, width-aware big-endian U16 screening. It retains `candidate_table_status=NOT_ESTABLISHED` and `semantic_disposition=UNRESOLVED`; it does not infer table/axis identity or non-tunability from flatness. |

The portable tools accept command-line paths/options and use repository-relative defaults where appropriate. They do not contain the legacy `C:\\EL19A-\\...` workspace dependency. Repository search found no active workflow invocation of the four root scripts; references are limited to audit/work-order documentation and the release-pin manifest.

## CI verification

The scanner CI workflow now compiles the portable tools, runs each CLI's `--help` smoke check, and executes the focused tests:

- `tests.test_v22_xml_inventory`
- `tests.test_v22_direct_read_join`
- `tests.test_v22_cfg_role_audit`
- `tests.test_reconcile_scalar_candidates_v22`
- `tests.test_reconcile_direct_reader_candidates_v22`
- `tests.test_v22_triage_slice`
- `tests.test_v22_cfg_candidate_screen`

Run [49487349691](https://github.com/ihatealladvertising/EL19A-/actions/runs/49487349691), step **Run portable V22 generator CLI regressions**, completed successfully: Python compilation, all CLI help checks, and all seven test modules passed.

## Input and semantic boundaries

- The original `out/catalogue_v22_enhanced.json` and `out/scan_v22_enhanced.json` paths remain unrecovered historical intermediates. Fresh replacements are available in the hash-pinned target regeneration artifact recorded in `EL19A_WO90311_DIRECT_READER_REGENERATION_V1.md`.
- The exact historical 2,066-row direct-reader output/configuration remains unreproduced. The current reproducible direct-reader baseline is 2,072; the 2,739 scalar population remains separate.
- The old `gen_quarantine_v22_actual.py` byte-only labels are withdrawn, not ported. The corrected screen does not promote candidate-table or candidate-axis semantics.
- No ROM, calibration XML, V22 release, V23 output, or WO90278 artifact was modified.

**Disposition:** the portable-generator acceptance item is satisfied by the committed tools, their documented mapping, and passing CI. The original 2,066-row historical input remains a separately documented blocked item; it is not silently substituted by the new 2,072-row population.
