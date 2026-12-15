# WO90311 Generator Input and Portability Audit V1

**Date:** 2026-12-15  
**Repository:** `ihatealladvertising/EL19A-` main  
**Purpose:** Establish which legacy V22 Phase B–E generators can be reproduced from committed inputs and which remain local-workspace dependent.

## Legacy generator audit

| Legacy script | Inputs referenced | Repository availability | Current disposition |
|---|---|---|---|
| `gen_recon_v22_actual.py` | `C:\\EL19A-\\out\\catalogue_v22_enhanced.json`, `C:\\EL19A-\\out\\scan_v22_enhanced.json`, V22 XML, hard-coded `C:\\EL19A-\\tools` import path | `out/catalogue_v22_enhanced.json` and `out/scan_v22_enhanced.json` both return GitHub 404; no `out/` directory is committed | CFG sweep/reconciliation outputs can be audited, but the original generation cannot be reproduced from main |
| `gen_direct_read_recon_v22_actual.py` | `C:\\EL19A-\\out\\catalogue_v22_enhanced.json`, V22 XML, hard-coded tools path | Catalogue returns GitHub 404 | Existing 2,739-candidate reconciliation remains a preserved result; regeneration is blocked by missing catalogue |
| `gen_triage_slice_v22_actual.py` | Same missing `out/catalogue_v22_enhanced.json`, V22 XML | Catalogue returns GitHub 404 | Superseded for V2 triage generation by portable `tools/v22_triage_slice.py`, which consumes committed V1 slice and actual-V22 membership TSV |
| `gen_quarantine_v22_actual.py` | CFG reconciliation, `EVIDENCE/VERSA f501.bin`, V22 XML, hard-coded local paths | `EVIDENCE/VERSA f501.bin` returns GitHub 404; root `VERSA f501.bin` is present and pinned | Old byte-window labels withdrawn; superseded by portable `tools/v22_cfg_candidate_screen.py` using root ROM and expected SHA-256 |

## Portable replacements and CI

The following corrected outputs now have portable generators under `tools/` and deterministic isolated CI checks:
- V22 root/axis inventory: `tools/v22_xml_inventory.py`
- CFG observation-role and reconciliation arithmetic: `tools/v22_cfg_role_audit.py`
- Width-aware helper-shaped payload screen: `tools/v22_cfg_candidate_screen.py`
- Actual-V22 100-row triage reconciliation: `tools/v22_triage_slice.py`

Run [49470476820](https://github.com/ihatealladvertising/EL19A-/actions/runs/49470476820) regenerated and byte-compared all four outputs and passed 16 tests.

## Remaining source blockers

1. The original 2,066-candidate dataset and its producer schema are `UNRECOVERABLE_MISSING_ARTIFACT`.
2. The later 2,739-candidate source `out/catalogue_v22_enhanced.json` is also not committed to main and cannot be regenerated here. Its existing reconciliation is not the missing 2,066 source.
3. `out/scan_v22_enhanced.json` is not committed to main, so the 589-row CFG sweep's original scanner source cannot be regenerated from the current repository checkout.
4. The exact old quarantine ROM path `EVIDENCE/VERSA f501.bin` is absent; the replacement uses the byte-pinned root `VERSA f501.bin`.

These are missing-input/provenance blockers, not permission to substitute a similar catalogue, scan, ROM path, or inferred dataset. Preserve the existing V1 outputs as historical evidence. No V22 XML, ROM, V23 output, or WO90278 artifact is changed.


## Actions artifact recovery check — 2026-12-15

Inspected non-expired GitHub Actions artifacts from run `48999830448`:
- Artifact `el19a-corpus-enabled-scan`, ID `16628090069`, archive digest `sha256:f48d4925145f4017c842413efd2ae770800a0c1b7a7731ccc64ab0d491b4ae2c`.
- Archive contains `catalogue.json`, `scan_export.json`, `evidence_dossier.json`, `run_manifest.json`, and `run_logs.json`.
- Catalogue schema: `sh705x-per-address-catalogue-v1`; 293 per-address candidates, 147 axes, 377 observations. Scan export has 293 table bases, 377 calls, 369 resolved calls, 8 unresolved calls, and 34 helpers.
- Target identity matches the pinned VERSA ROM exactly: SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

This is a valid related scanner artifact, but it contains no `scalar_candidates` array and does not contain either the original 2,066 population or the separate 2,739 population. It also does not reproduce the preserved 589-row CFG sweep (the artifact's scan export has 369 resolved calls). It cannot be substituted for the missing Phase B/D source inputs.

Also inspected the artifact listing for `calibration-intelligence-wo90015`, ID `16627189570`; its archive contains a calibration-intelligence bundle plus graph nodes/edges, not the missing direct-read candidate population.

Disposition: preserve these artifacts as related target-matched evidence. The original 2,066 source/schema and the 2,739 enhanced scalar-candidate catalogue remain unrecovered; no substitution is authorized.


## Superseding regeneration and portable-generator disposition — 2026-12-15

The earlier missing-`out/` statements remain historically accurate for those exact paths, but they no longer mean that the current scan/reconciliation pipeline cannot be reproduced:

- Fresh target regeneration run [49482457234](https://github.com/ihatealladvertising/EL19A-/actions/runs/49482457234) produced a new pinned `catalogue.json`, a 1,074-row `EL19A_CFG_1074_CONTEXT_SWEEP_V1.tsv`, 2,739 scalar candidates, and the separate 2,072-row direct-reader population. Its artifact and hashes are recorded in `EVIDENCE/EL19A_WO90311_DIRECT_READER_REGENERATION_V1.md`.
- The old `out/catalogue_v22_enhanced.json` and `out/scan_v22_enhanced.json` historical paths were not recovered; fresh outputs are not represented as byte-identical copies of those old files.
- The four root-level scripts are now mapped to supported portable CLI replacements under `tools/`. See `EVIDENCE/EL19A_WO90311_PORTABLE_GENERATOR_MIGRATION_V1.md`.
- Scanner CI run [49487349691](https://github.com/ihatealladvertising/EL19A-/actions/runs/49487349691), step **Run portable V22 generator CLI regressions**, passed compilation, CLI `--help` smoke checks, and seven focused test modules.
- The old Phase E byte-only quarantine heuristic remains withdrawn. Its supported replacement is the width-aware `tools/v22_cfg_candidate_screen.py`; no `CANDIDATE_TABLE` or `CANDIDATE_AXIS` semantics are inferred.

**Updated disposition:** the portable-generator requirement is satisfied. The exact historical 2,066-row direct-reader output/configuration remains unrecovered and unreproduced; the fresh 2,072-row direct-reader baseline is available and must remain a separate population from the 2,739 scalar candidates. The missing old `out/` files are historical-source gaps, not blockers to using the current portable scan pipeline.
