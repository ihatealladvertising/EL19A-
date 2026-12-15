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
