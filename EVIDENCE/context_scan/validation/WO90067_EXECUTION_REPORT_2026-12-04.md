# WO90067 — Context-Aware Scanner Façade: Full-Workspace Execution Report

**Date:** 2026-12-04
**WO:** WO90067
**Worker:** `aistudio-sh705x-worker2-wo90067`
**Status:** COMPLETE — bounded EL19A execution and output-integrity assessment finished
**Execution HEAD:** `314ae9815ca9b63966f256c4a3fa6de43f5e521c`
**Working directory:** `C:\Users\Vivian\AppData\Local\Temp\opencode\EL19A-publish-377-recon`
**Python:** 3.12.10

This report records real execution of the existing façade (`tools/context_aware_scantool.py`). No source code, ROM bytes, XML, or scanner outputs were modified. Optional inputs were supplied only by explicit flags.

## 1. Pinned input verification (committed bytes)

| Input | Declared size | Actual size | Expected SHA-256 | Actual SHA-256 | Match |
|---|---:|---:|---|---|:---:|
| `VERSA f501.bin` | 1,048,576 | 1,048,576 | `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` | `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` | yes |
| Stage-16 listing | 27,045,080 | 27,045,080 | `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549` | `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549` | yes |
| MasterROM context `.json.gz` | — | 6,018,455 | `63fd3ab1610df0db89637484e44f60a67f3fa6d6616ff0ebd3aaa0aff26d7a93` | `63fd3ab1610df0db89637484e44f60a67f3fa6d6616ff0ebd3aaa0aff26d7a93` | yes |

ROM MD5: `46991697c502052752a2cabcb84c9e27` (matches the pin). The listing was extracted from the committed source archive `EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip`, member `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`; no similarly named listing was substituted.

**Path discrepancy (documentation, not substitution):** WO90067 `target_scope` and required execution name `EVIDENCE/VERSA f501.bin`. That path does not exist. The ROM is tracked at the repository root as `VERSA f501.bin`, which is the path used by the prior WO90055 baseline. The bytes, size, SHA-256 and MD5 match the pin exactly.

## 2. Unit tests

```
python -m unittest -v tests.test_context_aware_scantool tests.test_context_scan
```

- Tests run: **17**
- Result: **OK**
- Exit status: **0**
- Captured at `C:\Users\Vivian\AppData\Local\Temp\opencode\wo90067\logs\unittest.log`

## 3. Executed runs

All runs used `--profile SH7058` and `--address-space file_offset` (default). Every run wrote to a fresh output directory outside the repository.

Common result for every run: `run_status = success`, `exit_status = 0`, no warnings, no errors. Target decoded SHA-256 was `bfe037e8…f64fd6a` in all runs; decoded FID `8CMCKRN5`, CPU `SH705822N`, loader `LOADER80`, FID offset 80536. Every run produced 291 candidates, 377 observations, 146 axes, 11 implicit grids; scan stage: 34 helpers, 377 calls, 362 resolved, 15 unresolved.

### 3.1 Minimal target scan (A)

```
python tools/context_aware_scantool.py --rom "VERSA f501.bin" --out-dir C:\Users\Vivian\AppData\Local\Temp\opencode\wo90067\out\minimal_a --profile SH7058
```

Exit 0. All optional stages `not_requested`; all four providers `not_requested` with explicit reasons.

### 3.2 Minimal target scan (B, replay)

```
python tools/context_aware_scantool.py --rom "VERSA f501.bin" --out-dir C:\Users\Vivian\AppData\Local\Temp\opencode\wo90067\out\minimal_b --profile SH7058
```

Exit 0. See §6 for determinism comparison.

### 3.3 Pinned MasterROM-context run

```
python tools/context_aware_scantool.py --rom "VERSA f501.bin" --out-dir C:\Users\Vivian\AppData\Local\Temp\opencode\wo90067\out\masterrom --profile SH7058 --masterrom-context "EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_masterrom_application_context.json.gz" --expected-masterrom-sha256 63fd3ab1610df0db89637484e44f60a67f3fa6d6616ff0ebd3aaa0aff26d7a93
```

Exit 0. `masterrom` stage `completed`, `masterrom_load` `completed`.

| Field | Value |
|---|---|
| `resolution_status` | `EXACT_DECODED_SHA256_MATCH` |
| `application_disposition` | `RESOLVED_UNIQUE_APPLICATION` |
| `candidate_application_ids` | `["masterrom:EL19A"]` |
| `candidate_master_rom_ids` | `["EL19A"]` |
| context `observed_sha256` | `63fd3ab1610df0db89637484e44f60a67f3fa6d6616ff0ebd3aaa0aff26d7a93` |
| `context_sha256` (internal) | `d751d162fa67a555c61edbea7d7fabde5365247f3e7b73e78d902c0733d0bb5d` |

The target image joined to exactly one MasterROM application by decoded SHA-256; no semantic equivalence beyond that catalogue join is asserted.

### 3.4 EL19A access-index + diagnostic-index provider run

```
python tools/context_aware_scantool.py --rom "VERSA f501.bin" --out-dir C:\Users\Vivian\AppData\Local\Temp\opencode\wo90067\out\indexed --profile SH7058 --access-index-dir INDEX --diagnostic-index-dir INDEX --index-listing "<extracted Stage-16 listing>" --expected-index-rom-md5 46991697c502052752a2cabcb84c9e27 --expected-index-listing-sha256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
```

Exit 0. Both index providers validated the raw-ROM MD5 and listing SHA-256 before exposing payload.

| Provider | State | Reason | Payload row counts |
|---|---|---|---|
| `sh705x.access_index` | `available` | payload loaded from hash-validated sources | `wo65115_validation.tsv` 10; `function_gbr_map.tsv` 1218; `catalog_179_consumer_summary.tsv` 185 |
| `sh705x.diagnostic_index` | `available` | payload loaded from hash-validated sources | `obd_mode01_pid_map.tsv` 70; `consult_mode22_pid_map.tsv` 259; `dtc_198_and_writers.tsv` 936; `sh7058_mmio_census.tsv` 283 |
| `sh705x.reader_trace` | `not_requested` | No optional source paths supplied | — |
| `sh705x.variant_metadata` | `not_requested` | No optional source paths supplied | — |

Unrequested providers remain explicit `not_requested`; they did not silently succeed. `provider_unavailable_count = 0`.

## 4. Artifact hashes and manifest reconciliation

Manifest-pinned SHA-256 and size were compared to the actual bytes on disk for `scan_export.json`, `catalogue.json`, `run_logs.json`, `evidence_dossier.json`, and the separately pinned `run_logs.json` entry. **All pins matched actual bytes in all four runs.**

### Minimal A

| File | Size | SHA-256 |
|---|---:|---|
| `scan_export.json` | 2,913,733 | `ac1ad9d3639ea8d5a7611e076dbefd223b704cf82207ba2e394633c3d8436401` |
| `catalogue.json` | 3,327,207 | `703d8db10d94d4229b00ef1a7ea484d7c8a43f987311edd138e7291d51534dab` |
| `run_logs.json` | 169 | `fef5c3d3da8f7aefea3448d96aabcf29735bc5e919c9f647a102cc0a76f462c2` |
| `evidence_dossier.json` | 4,132,786 | `0830246ebdf78549cd085369d291cd7f8dd081057f53769f477930ff294fb18d` |
| `run_manifest.json` | 12,835 | `110a42ae038ae2197ebca80200f6375e7f9c392ae4e94d6d4bba68e6b5be8ff6` |

### Minimal B

| File | Size | SHA-256 |
|---|---:|---|
| `scan_export.json` | 2,913,733 | `94ddd1d2722fdb05fda78200018531dec8208afe69fa8da4ef1870326d72b716` |
| `catalogue.json` | 3,327,207 | `54312c86cb447b3592264e13ab60b6d169e83658fac9dd89e3a2d2465ecd21a3` |
| `run_logs.json` | 169 | `fef5c3d3da8f7aefea3448d96aabcf29735bc5e919c9f647a102cc0a76f462c2` |
| `evidence_dossier.json` | 4,132,786 | `f0c1c28a45867a24939a469970985bdaf6533003ea40875f473d1d4edf8ddaf0` |
| `run_manifest.json` | 12,835 | `619675533f4b9612cbf1ff27e8596ec5fb722883787938313e23b5a69e264d9f` |

### MasterROM

| File | Size | SHA-256 |
|---|---:|---|
| `scan_export.json` | 2,913,960 | `1ca8fcd7579d534de1932752edd30556c9f84028f596671fc173d3470af79a02` |
| `catalogue.json` | 3,327,442 | `ddb899f39e4ff982c66b91faa25cdf5d0d73494837cb46cad8dfaf5001bb8c71` |
| `run_logs.json` | 231 | `6159a711340551693a412d3b2efe8fcb8bb7ef4cec595275e7c08d28a9af9f85` |
| `evidence_dossier.json` | 4,207,267 | `14731242e24967a39d396932003abbb5ef7bceefd7afe9c98f34127c4c0d0c01` |
| `run_manifest.json` | 13,806 | `aa699485a6b6593419edf2dcbd14509b25cec6246ced460b13cfb3fde607f6ac` |

### Indexed

| File | Size | SHA-256 |
|---|---:|---|
| `scan_export.json` | 2,914,186 | `751493c6777e40f8a204f6f23ec13a6f33e170054d22ebeba8ace4e46801a258` |
| `catalogue.json` | 3,327,680 | `ee53a71d0ac06dd7b0a6c13bf95dc6c41d7c8fb1f7e8f00086c89c528fddca72` |
| `run_logs.json` | 293 | `c95217773a4b3613c6b52c5b382aadfc4f3657b140da512232c0e86628fb2c45` |
| `evidence_dossier.json` | 4,151,100 | `5a9f66c549916e18bebae30a4e04ea48543867c7a9c408f8802022126697dc96` |
| `run_manifest.json` | 22,289 | `4c8b1be6127530313b72c3364178a63a2e00c0a63476eca494709496f650e4d6` |

Manifest `deterministic_id` (minimal A): `cc976ca434d69b84badd8673922b931794df7df7b04bc3a61f8346cbf2926bba`; minimal B: `f49e31f3018eed529d26c4e2e50ce106bbd23d02a4059a97e27daa0db9267cdd` (path-dependent, expected).

## 5. Catalogue ↔ dossier reconciliation

| Metric | Manifest/catalogue | Dossier summary | Match |
|---|---:|---:|:---:|
| Candidates | 291 | 291 | yes |
| Observations | 377 | 377 | yes |
| Axes | 146 | 146 | yes |
| Implicit grids | 11 | 11 | yes |
| Resolved calls | 362 | 362 | yes |
| Unresolved calls | 15 | 15 | yes |
| Stage failures | 0 | 0 | yes |

## 6. Determinism / replay assessment

Minimal A and minimal B used different `--out-dir` values and the same inputs.

- `run_logs.json`: **byte-identical** (`fef5c3d3…f462c2`).
- `scan_export.json`: identical after substituting the output-directory path (the two files differ only by that embedded path).
- `catalogue.json`, `evidence_dossier.json`, `run_manifest.json`: differ only through the embedded absolute output path and values derived from it — the artifact hashes of path-bearing files and `deterministic_id`.

A field-level comparison of the two dossiers found exactly three differences outside the path: `artifacts[0].sha256` (catalogue), `artifacts[2].sha256` (scan export), and `deterministic_id`. All stage statuses, counts, sources, target identity, providers, and warnings/errors are identical.

**Conclusion:** the run is content-deterministic, not byte-identical across different output directories. Byte determinism is claimed only for `run_logs.json`.

## 7. Missing-required-tool-source regression path

The authored regression test was executed directly:

```
python -m unittest -v tests.test_context_aware_scantool.ContextAwareScanCliTests.test_missing_required_tool_source_marks_run_as_failure
```

Result: **ok**, exit 0. The test's run writes `run_manifest.json` with `run_status = failure`, `stages.tool_source_integrity.status = failed`, a positive `unavailable_count`, and a `required tool source integrity failure` error — a failure manifest, not a false success.

**Real-filesystem limitation observed:** temporarily moving `tools/osiris_rom_inspector.py` aside produced an uncaught `ModuleNotFoundError` at import time (it is imported indirectly via `sh705x_rom_loader`) before `main()` could run, so no manifest was written. The same holds for every source in the required-tool list, because all are imported at module load. The guard is therefore reachable only after import (as the patched-constant regression test demonstrates). This is recorded as a limitation, not edited, per WO scope.

Smallest correction recommendation (not applied): resolve/validate required tool sources before importing the modules that depend on them, or wrap module-level imports so a missing source is captured and written as a failure manifest.

## 8. Scope compliance

- No full corpus, cross-ROM/CFG pass, or implicit sibling discovery: no `--compare-rom`, `--crossrom-cfg`, or corpus loop was used.
- No ROM bytes, scanner source, XML/Findings, catalogue, or workbook modified.
- Indexed run used only the explicit `INDEX/` directory and the exact Stage-16 listing.
- No table semantics, units, conversions, or target equivalence inferred beyond the explicit MasterROM catalogue join.

## 9. Machine-readable summary

`EVIDENCE/context_scan/validation/WO90067_VALIDATION_SUMMARY_2026-12-04.json` (size 24,906 bytes, SHA-256 `262ca9fcea5dc43579b4ebfb71859b9c28f690e81135f559b4297b9abe3489a9`) carries the same results in structured form.

## 10. Handoff

Execution bounded to the pinned EL19A target and explicit optional evidence. Manifest pins reconcile against actual bytes; deterministic replay is content-level; optional-provider states are correct; the missing-tool-source path yields a failure manifest under the authored regression test. Returned to ChatGPT for independent integration review.
