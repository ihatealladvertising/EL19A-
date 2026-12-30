# COMPU_METHOD target verification — V3 direction audit

**Result:** PASS  
**Workflow:** [ASAM RAT_FUNC Direction Verification run 52822973359](https://github.com/ihatealladvertising/EL19A-/actions/runs/52822973359)  
**Artifact:** `el19a-rat-func-direction-verification-v3` (artifact ID 18270324352; 90-day Actions retention at creation).

The workflow regenerated the pinned 109-record verifier population, compared exact source coefficients against both conversion directions, asserted the unchanged target dispositions, and uploaded:
- `compu_method_target_verification_v3.jsonl`
- `compu_method_target_verification_v3.tsv`
- `compu_method_target_verification_v3_summary.json`

**Verification totals:** 109 records; 71 affine RAT_FUNC checks; 71 declared physical→internal checks agree; 71 internal→physical inverse checks agree; zero formula disagreements. Target disposition counts remain 0 `MATCH_TARGET_ARITHMETIC`, 2 `PARTIAL_MATCH_MISSING_FACTOR`, 0 `CONTRADICTED`, 1 `DONOR_ONLY`, and 106 `UNAVAILABLE`. This is parser conformance, not new EL19A target physical-unit proof.

The compact, source-pinned record and SHA-256 hashes are committed as `verification_summary.json`. The full JSONL/TSV are preserved in the linked Actions artifact; V2 historical outputs are not overwritten.
