# WO90311 — December 12 Scanner Artifact Recovery Audit V1

**Audit date:** 2026-12-15  
**Scope:** Inspect the recovered GitHub Actions artifact `el19a-corpus-enabled-scan` from run `48999830448` for the original 2,066-row direct-read dataset or its producer/schema.  
**Disposition:** `NOT_RECOVERED`; the WO90296 source remains `UNRECOVERABLE_MISSING_ARTIFACT`.

## Artifact identity

- Artifact: `el19a-corpus-enabled-scan.zip`
- Downloaded archive size: 932,348 bytes
- Archive SHA-256: `f48d4925145f4017c842413efd2ae770800a0c1b7a7731ccc64ab0d491b4ae2c`
- Workflow run: [48999830448](https://github.com/ihatealladvertising/EL19A-/actions/runs/48999830448)
- Files inspected: `catalogue.json`, `scan_export.json`, `evidence_dossier.json`, `run_manifest.json`, `run_logs.json`.

## Measured contents

| File | Bytes | SHA-256 |
|---|---:|---|
| `catalogue.json` | 3,336,507 | `c81b7ded4473f85c37da714b64c917f2f94114ad7a0fe25220540aaa90238de0` |
| `scan_export.json` | 2,920,409 | `f890dc8fd7b590279dfd7cb5268b6c6133bfc86bc26b393ab0987baad3f54bd7` |
| `evidence_dossier.json` | 5,386,163 | `ea245c01d8bb6d51ffd7610234d508080c40be2d8a96b4a446e48f8530c59b6d` |
| `run_manifest.json` | 13,387 | `ac02384193412a9f0a1980a3a4b04a8b852aa9911debdebde3c9faec736003a1` |
| `run_logs.json` | 169 | `fef5c3d3da8f7aefea3448d96aabcf29735bc5e919c9f647a102cc0a76f462c2` |

The catalogue contains these actual populations:

| Population | Count |
|---|---:|
| `candidates` | 293 |
| `axes` | 147 |
| `helpers` | 34 |
| `observations` | 377 |
| `implicit_grids` | 11 |
| `leads` | 0 |

The scan export independently reports 293 tables, 377 calls, and 34 helpers. The evidence dossier reports 293 candidate-evidence rows and 8 unresolved observations.

**Important correction:** this artifact's catalogue schema has `candidates`, not `scalar_candidates`. It is not the 2,066-row direct-read dataset and not the separate 2,739-entry `scalar_candidates` population. No row-level identity, producer field, or schema mapping to the missing 2,066 rows is established.

## Run provenance and limitations

The run manifest reports:
- `run_status=success`, `exit_status=0`, zero warnings, zero errors.
- Target ROM SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`, size 1,048,576 bytes, FID `8CMCKRN5`, CPU `SH705822N`, address space `file_offset`.
- 18 tooling source records with observed SHA-256 hashes.
- Two available variant-metadata inputs, each hash-validated.
- Catalogue and target scan completed; 369 resolved calls and 8 unresolved calls.
- Cross-ROM comparison, reference index, MasterROM context, and reader-trace stages were `not_requested`. No explicit comparison ROM, A2L, XML, or donor-ROM inputs were supplied to this run.

Thus the recovered artifact is valid scanner provenance for its own run, but it does not contain or recreate the missing direct-read source. Its 293 candidates must not be substituted for either 2,066 or 2,739 populations.

## Acceptance impact

- **Recovery avenue checked:** December 12 scanner artifact downloaded, extracted, hashed, and structurally inspected.
- **Original 2,066-row source/schema:** still `UNRECOVERABLE_MISSING_ARTIFACT`.
- **2,739 scalar-candidate population:** remains a separate dataset; not present as such in this artifact.
- **V22 baseline, corrected 100-row triage, CFG role arithmetic, and width-aware screening:** no change to their independently recorded acceptance states.
- **WO90311:** remains `IN_PROGRESS`; this negative recovery result does not satisfy the original direct-read reconciliation acceptance item and does not authorize V23 generation.

No ROM, calibration XML, V23 output, or WO90278 evidence was modified.


## Provenance qualification — 2,066 versus 2,739

A follow-up read of `CONTROL/WO90296.md` and `EVIDENCE/EL19A_V23_BASELINE_PIN_V1.md` found an important distinction that limits the missing-source claim:

- WO90296's **objective** says the prior comparison classified 2,066 direct-read candidates as absent.
- WO90296's **Work performed** section says the actual executed reconciliation used 2,739 scalar candidates, with 75 root matches, 1 child-axis match, 2 alias/overlaps, and 2,661 not represented against the then-used Release 1 baseline.
- The V23 baseline pin independently records 2,739 scalar candidates as a measured population from `discover_cal_scalars`, alongside 291 main candidates, 377 observations, and 146 unique axes. It identifies planning-versus-measured discrepancies and does not identify a separate 2,066-row file or schema.
- The 2,066 figure also appears in the WO90295 planning narrative and later WO90311 requirements, but the reviewed records do not establish its producer, exact source path, schema, or row identity.

Accordingly, do not state as an established historical fact that a separate 2,066-row dataset existed and was lost. The defensible status is: **2,066-row source identity/provenance not established; no such source artifact located in the inspected workspace or recovered December 12 artifact.** The existing formal `UNRECOVERABLE_MISSING_ARTIFACT` label is retained as the current acceptance disposition for the required input, but it must be understood as an unavailable/unverified required input—not proof that a distinct 2,066-row file once existed. The 2,739 scalar population remains the only measured direct-read scalar population identified in the reviewed records and cannot be relabelled as 2,066.


## Superseding operational result — fresh direct-reader regeneration

The historical 2,066-row artifact/config remains unrecovered, but a fresh direct-reader population has now been regenerated from the pinned VERSA ROM. See `EVIDENCE/EL19A_WO90311_DIRECT_READER_REGENERATION_V1.md`.

This confirms that the direct-reader provider is a distinct population from the 2,739 scalar candidates recorded in WO90296's executed work. The new direct-reader baseline is 2,072 candidates / 2,070 unique bases. Five historical provider snapshots and eleven CFG budget profiles were replayed; none reproduces 2,066 (the closest tested profile is 2,064). The exact historical 2,066 count therefore remains unverified, but the absence of that old derived output is no longer an operational blocker.

Do not substitute the 2,739 scalar population for the direct-reader population. Preserve 2,072 as the current reproducible direct-reader baseline and 2,066 as an unreproduced historical count claim.
