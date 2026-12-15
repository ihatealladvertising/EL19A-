# EL19A corpus leads ↔ live scanner reconciliation — V2

**Status:** END-TO-END VALIDATED — fresh hash-pinned Nissan corpus sweep and context-aware scan executed against the pinned EL19A target. The full dossier is preserved in GitHub Actions artifact `el19a-corpus-enabled-scan-d310ba28bd882c2aff68ac42a63a7e18661f3c54` from run [48999830448](https://github.com/ihatealladvertising/EL19A-/actions/runs/48999830448).

## Pinned execution

- Target: `VERSA f501.bin`, FID `8CMCKRN5`, CPU `SH705822N`, decoded SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- V22 definition: `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml`, SHA-256 `82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553`.
- Sweep manifest schema: `nissan-corpus-auto-def-sweep-manifest-v1`; manifest SHA-256 `3a8e03f5bd113a350c3584d42002b1f5e80e5ff9fbd565cb9d506d4c7d2726ea`.
- Corpus lead TSV SHA-256 `30dae3109890996437b74c8d53dbda6a8c76c9f00336de83522f985990e3c686`.
- Scanner run manifest deterministic ID: `cd958e4330553a001a27ad4ff76793ae042194817017d53863ab31e79f65923f`.
- Scanner output SHA-256: `scan_export.json` `f890dc8fd7b590279dfd7cb5268b6c6133bfc86bc26b393ab0987baad3f54bd7`; `catalogue.json` `c81b7ded4473f85c37da714b64c917f2f94114ad7a0fe25220540aaa90238de0`; `evidence_dossier.json` `ea245c01d8bb6d51ffd7610234d508080c40be2d8a96b4a446e48f8530c59b6d`.

## Live structural discovery

| Output | Count |
|---|---:|
| Table candidates | 293 |
| Axes | 147 |
| Implicit grids | 11 |
| Helpers | 34 |
| Call observations | 377 |
| Calls resolved | 369 |
| Calls unresolved | 8 |
| Failed required stages | 0 |
| Unavailable optional providers | 0 |

## Live corpus join

The current scanner output has two more table candidates and one more axis than the archived 2026-12-05 minimal catalogue. Reconciliation therefore uses the new live scan, not the V1 snapshot. One additional raw-axis match is now exact at `0x0F4CA` (U8[FFFF8494 >> 8], 8 bytes).

| Corpus role | Input rows | Exact same-role | Cross-type address-only | No scanner counterpart | Extent/hash conflicts |
|---|---:|---:|---:|---:|---:|
| V22 table roots | 200 | 178 | 3 | 19 | 0 |
| V22 raw axes | 92 | 90 | 0 | 2 | 0 |
| **Total** | **292** | **268** | **3** | **21** | **0** |

Cross-type address-only overlaps remain at `0x10BD8`, `0x12B9E`, and `0x12BDE`. These are table-root leads sharing a numeric offset with scanner axis objects; they are not exact same-role matches. The live exact axis result at `0x0F4CA` supersedes its V1 `NO_SCANNER_COUNTERPART` disposition.

## Evidence boundary

The scanner provider confirmed availability and validated both input hashes and the manifest target-ROM SHA-256. All 292 source rows remain `evidence_class=donor`, `is_target_proof=false`, `semantic_equivalence_asserted=false`, and `physical_units_or_conversions_promoted=false`. The 268 exact joins prove only matching target-side structural address, extent and payload; they do not automatically prove physical purpose, units, calibration semantics or safe tunability.

## Historical V1

The earlier `EL19A_CORPUS_LEADS_SCANNER_JOIN_V1.md/.tsv` is intentionally retained as the archived comparison against the 2026-12-05 minimal scanner catalogue. Its 178/89/3/22 totals were accurate for that older catalogue and are superseded for current use by this live V2 reconciliation.
