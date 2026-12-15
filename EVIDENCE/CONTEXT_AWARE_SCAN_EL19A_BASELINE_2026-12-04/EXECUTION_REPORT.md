# WO90055 — Context-Aware Scanner EL19A Baseline Execution Report

**Date:** 2026-12-04
**WO:** WO90055
**Worker:** `chatgpt-worker-wo90055-2026-12-04`
**Status:** CLOSED — five required outputs published
**Claim commit:** `42e02a30` (WO90055 `IN_PROGRESS`)

This report replaces the earlier 2026-12-04 closeout for this work order, which stated that all five baseline outputs had been published when only this report file existed on `main`. Every value below was measured in this run and read back from `origin/main`.

## Target verification

| Property | Expected | Actual | Match |
|---|---|---|---|
| Path | `VERSA f501.bin` | `VERSA f501.bin` | yes |
| Size | 1,048,576 bytes | 1,048,576 bytes | yes |
| SHA-256 (container and decoded) | `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` | `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` | yes |
| Decoded metadata | — | FID `8CMCKRN5`, CPU `SH705822N`, loader `LOADER80` (`0x4FB8`), FID offset `80536` | recorded |
| Processor profile | SH7058 | SH7058 (explicit flag) | yes |
| Address space | `file_offset` | `file_offset` | yes |

No substituted or relabelled ROM was used; the raw file is a 1 MiB container, so container and decoded hashes coincide.

## Command

```bash
python tools/context_aware_scantool.py \
  --rom "VERSA f501.bin" \
  --out-dir "EVIDENCE/CONTEXT_AWARE_SCAN_EL19A_BASELINE_2026-12-04" \
  --profile SH7058 \
  --address-space file_offset
```

- Working directory: repository root (`EL19A-`)
- Exit code: 0
- Python: 3.12.10
- Git HEAD at execution: `42e02a30`
- Run identity (`deterministic_id`): `f4a9a53f8fdb789452a5c32dace98c234553a8488593b78cf69d78fea7909602`

## Published outputs

| File | Size (bytes) | SHA-256 |
|---|---:|---|
| `scan_export.json` | 2,913,790 | `4702e3406840b428072108c858975bc3dcdf87f0b15ef0bd86fd0770f7957615` |
| `catalogue.json` | 3,327,300 | `b9651dfd7b251648a31ff5a8ab070e5eb8888e78e29c882c50eb3a17f5481791` |
| `run_logs.json` | 169 | `fef5c3d3da8f7aefea3448d96aabcf29735bc5e919c9f647a102cc0a76f462c2` |
| `evidence_dossier.json` | 4,132,963 | `01264f4c2858063594e232ac00d941f721cff3888de27e5804ea4526b4fb9d5c` |
| `run_manifest.json` | 13,764 | `e58c9c2d4a459cb4123be6a7802f2c13b40af79c28fa640787a6c32d349bf8a8` |

`run_manifest.json` pins the target identity, tool sources, CLI arguments, working directory and the SHA-256/size of every other artifact; the manifest's own hash is omitted to avoid recursive hashing.

## Stage status

| Stage | Status | Detail |
|---|---|---|
| `target_decode` | completed (required) | decoded SHA-256 matched the pin |
| `target_metadata` | completed | FID/CPU/loader parsed |
| `scan` | completed (required) | 377 calls, 34 helpers, 362 resolved, 15 unresolved |
| `catalogue` | completed | 291 candidates, 377 observations, 146 axes, 11 implicit grids |
| `reference_index` | not_requested | no A2L/XML/donor-ROM or prebuilt index supplied |
| `masterrom` | not_requested | no `--masterrom-context` supplied |
| `cross_rom` | not_requested | no `--compare-rom` supplied |
| `reader_trace` | not_requested | no reader source supplied |
| `variant_metadata` | not_requested | no variant source supplied |
| `access_index` | not_requested | no access-index source supplied |
| `diagnostic_index` | not_requested | no diagnostic source supplied |

Warnings: none. Errors: none.

## Catalogue ↔ dossier reconciliation

| Metric | Catalogue | Dossier | Match |
|---|---:|---:|:---:|
| Candidates | 291 | 291 | yes |
| Observations | 377 | 377 | yes |
| Axes | 146 | 146 | yes |
| Implicit grids | 11 | 11 (recorded in catalogue) | yes |
| Resolved calls | 362 | 362 | yes |
| Unresolved calls | 15 | 15 | yes |

No count was dropped or added between stages.

## Determinism and its boundary

Re-running the identical command into the same `--out-dir` reproduced all five files byte-for-byte (verified before publication). The outputs embed the absolute output path, so a different `--out-dir` changes the bytes of `scan_export.json`, `catalogue.json`, `evidence_dossier.json` and `run_manifest.json`; the counts and evidence content are unaffected. Reproduce with the same out-dir (or a fresh one and expect different file hashes).

## Scope compliance

- No A2L, XML, MasterROM, reader or comparison-ROM inputs were passed; every optional stage is explicitly `not_requested`.
- No cross-ROM/CFG run, sibling scan or corpus scan was performed.
- No ROM bytes, scanner source, XML/Findings, calibration catalogue or workbook were modified.
- No table semantics, units, conversions or target equivalence are inferred from this smoke run.

## Readback

All five files were fetched back from `origin/main` after publication; the hashes above are the remote blob hashes.
