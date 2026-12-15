# EL19A V23 Candidate Normalizer & Ledger Writer — Usage Note

**Work orders:** `WO90307` (Implementation), `WO90308` (Safety & Determinism Tests)  
**Contract:** `EVIDENCE/EL19A_V23_BUILDER_CONTRACT_V1.md` (`WO90306` CLOSED)  
**Target ROM:** `VERSA f501.bin` / FID `8CMCKRN5` / `SH705822N` (`bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)  
**Module:** `tools/v23_candidate_normalizer.py` (SHA-256 `36dd3f47ee4de88b5525640571c334b9c2138ceed1a731b7ca48a89b7ce1f1ba`)  
**Unit tests:** `tests/test_v23_candidate_normalizer.py` (SHA-256 `60c9a630f7d9a445b65a85dd995f9a43b72180a58e23d676723bc6e319b0efc8`)

## Overview

`tools/v23_candidate_normalizer.py` implements the evidence-gated normalization core and deterministic ledger writer specified by `WO90306`. It performs **no RomRaider XML generation** (`xml_generated: false`) and refuses any output path inside `CALIBRATIONS/` (`calibrations_modified: false`).

## Supported Producer Inputs

Required baseline inputs (validated fail-closed before processing):
- `--rom` (`VERSA f501.bin`, pinned SHA-256 verified)
- `--v22-xml` (`CALIBRATIONS/EL19A_SH7058_tunable_v22.xml`)
- `--inventory` (`EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv`, `758` rows = `374` roots + `384` child axes)

Repeatable candidate producer inputs (at least one required):
- `--cfg-recon` (`EL19A_CFG_V22_ACTUAL_ADDRESS_RECONCILIATION_V1.tsv`)
- `--cfg-screen` (`EL19A_CFG_CANDIDATE_SCREENING_V2.tsv`)
- `--catalogue` (`context_aware_scantool.py` / `sh705x_discovery_v2.py` `catalogue.json`)
- `--direct-reader` (`direct_reader_v22_reconciliation.tsv`)
- `--scalar-recon` (`scalar_v22_reconciliation.tsv`)
- `--corpus-join` (`EL19A_CORPUS_LEADS_SCANNER_JOIN_V2.tsv`)
- `--m4r-quarantine` (`EL19A_M4R_V22_ABSENT_QUARANTINE_V1.tsv`)
- `--extra-candidates` (`el19a-v23-candidate-v1` JSON records/fixtures)

## Safety & Determinism Invariants Enforced

1. **Gate 0 (Schema & Identity Hard Stop):** Missing files, mismatched target ROM SHA-256, or missing required TSV/JSON columns raise `ValueError`/`FileNotFoundError` before writing ledgers.
2. **Gate 1 (V22 Membership & Immutability):** Refuses any `--out-dir` resolving to `CALIBRATIONS/` or its children. Child axes already represented in V22 are blocked from duplicating as independent tunable roots.
3. **Gate 2 (Strict Promotion Gate):** `PROMOTION_PENDING_GATE` requires `evidence.class == "target_verified"`, `is_target_proof == true`, `bounds_status == "IN_BOUNDS"`, non-constant payload, proven geometry/storage without conflicts, verified axes, and at least one `TARGET_TRACED` + `TRACED` query/sink pair.
4. **Gate 3 (Zero Silent Drops):** Every normalized record is emitted in `candidate_records.jsonl` (sorted by `(address_space, start, role, byte_length, candidate_id)`) and routed cleanly to either `promotion_ledger.tsv` or `rejection_quarantine_ledger.tsv`. Donor-only evidence always keeps `is_target_proof=false` and `semantic_equivalence_asserted=false`.

## Sample & Full Repro Runs

### Small fixture sample (`out/v23_staging/wo90307_sample/`)
```bash
python3 tools/v23_candidate_normalizer.py \
  --out-dir out/v23_staging/wo90307_sample \
  --cfg-screen EVIDENCE/EL19A_CFG_CANDIDATE_SCREENING_V2.tsv \
  --m4r-quarantine EVIDENCE/EL19A_M4R_V22_ABSENT_QUARANTINE_V1.tsv
```
- `deterministic_run_id`: `37ea82505c0cb035`
- `total_candidates`: `111` (`0` promoted, `109` `QUARANTINED_DONOR_ONLY`, `2` `HOLD_GEOMETRY_CONFLICT`, `0` silent drops)
- `build_manifest.json` SHA-256: `eeef83e39d3c6703a6ffcda03c16f6ea39cfe3f726ebacf64d3f979c97b72a84`

### Full EL19A reproduced baseline run (`out/v23_staging/el19a_repro_v1/`)
```bash
python3 tools/v23_candidate_normalizer.py \
  --out-dir out/v23_staging/el19a_repro_v1 \
  --cfg-recon EVIDENCE/EL19A_CFG_V22_ACTUAL_ADDRESS_RECONCILIATION_V1.tsv \
  --cfg-screen EVIDENCE/EL19A_CFG_CANDIDATE_SCREENING_V2.tsv \
  --catalogue out/el19a-repro/cas/catalogue.json \
  --direct-reader out/el19a-repro/direct-reader/direct_reader_v22_reconciliation.tsv \
  --scalar-recon out/el19a-repro/target/scalar_v22_reconciliation.tsv \
  --corpus-join EVIDENCE/EL19A_CORPUS_LEADS_SCANNER_JOIN_V2.tsv \
  --m4r-quarantine EVIDENCE/EL19A_M4R_V22_ABSENT_QUARANTINE_V1.tsv
```
- `deterministic_run_id`: `25ae93796b324720`
- `total_candidates`: `6,015` (`0` `PROMOTION_PENDING_GATE`, `4,664` `HOLD_EXTENT_UNVERIFIED`, `841` `HOLD_GEOMETRY_CONFLICT`, `401` `QUARANTINED_DONOR_ONLY`, `109` `CONSTANT_PAYLOAD_REVIEW`, `0` silent drops)
- `build_manifest.json` SHA-256: `e244a2f8341919ff3766212e09a8a54aa0cca93c4e833efc3b61b1c822858afb`

## Verification Command
```bash
python3 -m unittest -v tests/test_v23_candidate_normalizer.py
```
Result: `Ran 11 tests in 0.054s — OK` (`10` `WO90308` required safety/determinism cases + `1` repository smoke check).
