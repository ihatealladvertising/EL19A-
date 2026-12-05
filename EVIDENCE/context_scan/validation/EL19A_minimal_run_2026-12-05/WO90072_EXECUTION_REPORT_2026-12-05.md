# WO90072 — Fresh Pinned EL19A Minimal Scanner Run Package

**Date:** 2026-12-05
**WO:** WO90072
**Worker:** `aistudio-sh705x-worker2-wo90072`
**Status:** COMPLETE — one fresh current-main minimal run published
**Execution commit:** `73d335c591daf51854f1b3efd02f659acfe3dfef`
**Working directory:** `C:\Users\Vivian\AppData\Local\Temp\opencode\EL19A-publish-377-recon`
**Python:** 3.12.10

## Pinned identity verification

| Item | Expected | Actual | Match |
|---|---|---|---|
| `VERSA f501.bin` size | 1,048,576 | 1,048,576 | yes |
| ROM SHA-256 | `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` | `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` | yes |
| ROM MD5 | `46991697c502052752a2cabcb84c9e27` | `46991697c502052752a2cabcb84c9e27` | yes |
| Façade source blob | `b83651d73b80f1bc3d0c0a01eb61f6dc2dcb1173` | `b83651d73b80f1bc3d0c0a01eb61f6dc2dcb1173` | yes |
| Stage-16 listing member size | 27,045,080 | 27,045,080 | yes |
| Stage-16 listing member SHA-256 | `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549` | `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549` | yes |

The ROM was read from the repository root (`VERSA f501.bin`); the erroneous `EVIDENCE/VERSA f501.bin` path was not used. The Stage-16 listing member was read from `EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip` as provenance context only; the minimal command does not consume a listing.

## Exact run

```
python tools/context_aware_scantool.py --rom "VERSA f501.bin" --out-dir C:\Users\Vivian\AppData\Local\Temp\opencode\wo90072\out --profile SH7058
```

- Exit code: **0**
- `run_status`: **success**
- Warnings: none
- Errors: none
- `deterministic_id`: `0ae82a37285cb8be230af8ff0e76fa73ab1773fcb72cf8974be949a92bfd42e5`
- Target decoded SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
- Decoded metadata: FID `8CMCKRN5`, CPU `SH705822N`, loader `LOADER80` (offset 20404), FID offset 80536
- Processor profile: `SH7058`; address space: `file_offset`

### Counts (acceptance targets)

| Metric | Value |
|---|---:|
| Candidates | 291 |
| Observations | 377 |
| Axes | 146 |
| Implicit grids | 11 |
| Helpers | 34 |
| Calls | 377 |
| Resolved calls | 362 |
| Unresolved calls | 15 |

All values match the WO90072 acceptance expectations; no change to explain.

### Provider states

| Provider | State | Reason |
|---|---|---|
| `sh705x.access_index` | `not_requested` | No explicit `--access-index-dir` supplied |
| `sh705x.diagnostic_index` | `not_requested` | No explicit `--diagnostic-index-dir` supplied |
| `sh705x.reader_trace` | `not_requested` | No optional source paths supplied |
| `sh705x.variant_metadata` | `not_requested` | No optional source paths supplied |

`provider_unavailable_count = 0`; `stage_failed_count = 0`.

## Published artifact pins

All five files were copied byte-for-byte from the run output into `EVIDENCE/context_scan/validation/EL19A_minimal_run_2026-12-05/`.

| File | Size (bytes) | SHA-256 | Git blob SHA-1 |
|---|---:|---|---|
| `scan_export.json` | 2,913,722 | `5137ddb60abccb2f3e8863e983e5749913bb7bab8e9b8133f9076f4a7be8367e` | `a91dad69f1b81ea85d4daa8d95c591625cbc33e5` |
| `catalogue.json` | 3,327,196 | `d507942f1d2c734f23ac478729a9a5aea87e90951ec0f3bf72b3b0f8e55f3cc6` | `615b85c6017338a249fbe5e8a7cae22426627c58` |
| `run_logs.json` | 169 | `fef5c3d3da8f7aefea3448d96aabcf29735bc5e919c9f647a102cc0a76f462c2` | `5d9deb5268b1603d78091d374cd5c80ed68de7f9` |
| `evidence_dossier.json` | 4,132,753 | `690a8a5a1731365b873c42b28477c343bdd6361174644aadf58d67ce2c5ee68f` | `5f71f61055a37081ea9b300e7f1653bb49b30d8f` |
| `run_manifest.json` | 12,780 | `ab1f97fe5d8416554e025358590cb054d75c0b1cd5f9b079988638e0a080f47f` | `8c0d0cf38ece3d6cec1927265008b7927df58149` |

`run_manifest.json` omits its own hash by design; the manifest's declared artifact hashes and the separately pinned `run_logs.json` hash were reconciled against actual file bytes:

| Reconciliation | Result |
|---|---|
| `scan_export.json` pinned vs actual | match |
| `catalogue.json` pinned vs actual | match |
| `run_logs.json` pinned vs actual | match |
| `evidence_dossier.json` pinned vs actual | match |
| `run_logs.json` manifest `logs` entry vs actual | match |

## Notes

- The output files embed the original absolute run directory in path-bearing fields (`run_manifest.json` `working_directory`/`command_line`/artifact paths, dossier artifact paths, and the scan source path). The published copies are byte-identical to that run output; their SHA-256 and Git blob SHA-1 values are above.
- No MasterROM, indexed-provider, cross-ROM, or CFG stage was run, per WO90072 scope.
- No semantic names, units, conversions, or calibration relationships are inferred.

## Remote readback

After publication, all five output files were fetched back from `origin/main`; their Git blob SHA-1 values matched the table above, and the report and WO were read back as published.
