# WO90276 — DAT bundle rerun audit V1

**Rerun date:** 2026-12-15  
**Workflow run:** [49474167172](https://github.com/ihatealladvertising/EL19A-/actions/runs/49474167172)  
**Scope:** Repeat the existing 19-member `dat - Copy.zip` decode and structural-scan pipeline from the pinned repository inputs.

## Pinned input

- Archive: `dat - Copy.zip`
- Size: 15,876,909 bytes
- SHA-256: `11499e5e823f77bca2c5b92dc71c627197fe753868f7ebdb112bc6d5d6d075f0`
- Git blob SHA-1: `2fbeb2935a7b0fc82fa4ce887fb8ddd623dd4b75`
- Expected members: 19

## Rerun disposition

| Outcome | Count |
|---|---:|
| Newly decoded and structurally scanned | 17 |
| Existing detailed result reused on exact decoded hash | 1 |
| Unsupported fixed-stride frame format | 1 |
| Scanner process/decode failures | 0 |

The 17 newly scanned members all returned exit code 0 and produced table/catalogue/manifest outputs. Their status remains `SCANNED_DECODED_HASH_MISMATCH`: the decoded image SHA-256 differs from the prior mass-scan source-index expected SHA-256 for each corresponding member. This is an identity mismatch, not a failed scan, and must not be hidden by the successful process exit code.

The exact-hash reused member is `23710BB69B.dat` (277 tables, 34 helpers, 337 resolved calls). `23710BB45D.dat` remains unsupported as a fixed-stride frame stream; its bytes are not a supported raw ROM decode under this pipeline.

## Reproducibility comparison

The 17 per-member table TSV outputs were byte-identical to the previous WO90276 artifact. The raw scan JSONs and catalogue JSONs were not all byte-identical: the scan JSON contains run-path metadata, and the catalogue schema changed across the intervening scanner refactor (including address aliases and removal of previously emitted empty index/reader fields). Therefore the rerun confirms repeatability of the extracted table rows, but not full-file byte identity of every JSON layer.

## Interpretation and limits

- The rerun proves the currently tracked 19-member archive can be decoded/scanned again with the current pipeline.
- It does **not** prove that the 17 decoded images are byte-identical to the historical mass-scan images; the expected-vs-observed hash mismatches remain explicit.
- It does **not** rerun the historical 431 detailed-positive population from the external `E:\\Nissan Consult\\ReproProgramming` source root. That historical runner references that external root and the current repository contains the inventory/results, not a verified complete byte-for-byte copy of all 16,584 source files.
- No semantic calibration claims or ROM/XML tuning values were promoted.

The generated per-member evidence remains under `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/WO90276_RAW_SCANS_2026-12-14/`; the aggregate rerun manifest is `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/DAT_COPY_BUNDLE_REPROCESSING_2026-12-14.json`.
