# WO90344 Provenance Addendum V1

## Scope
Close verification evidence gaps for WO90344 (Pattern-First Axis Benchmark, commit `68882b34`).

## Source Identity
- Fetched remote: `https://github.com/ihatealladvertising/EL19A-.git`
- Referenced commits:
  - Main: `b3937ab41a3658fe4b8e1416160fa62553467fa8`
  - V2 feature: `68882b34340f3c78843c9c44712c07a7b035140e` (FETCH_HEAD)
- Local workspace HEAD: `b93863d5` (clean, remotes in sync)

## Evaluator Output
- Full evaluator JSON: `C:\Users\Vivian\AppData\Local\Temp\kilo\WO90344_PATTERN_FIRST_AXIS_BENCHMARK_V2.json`
- Full evaluator MD: `C:\Users\Vivian\AppData\Local\Temp\kilo\WO90344_PATTERN_FIRST_AXIS_BENCHMARK_V2.md`
- Eval exit code: `0` (eval.exit.txt)
- All 11 runs: `reused_existing_artifacts: false` (fresh runs, no cache reuse)
- Eval stdout: `C:\Users\Vivian\AppData\Local\Temp\wo90344_verify_diag\eval.stdout.txt`
- Eval stderr: `C:\Users\Vivian\AppData\Local\Temp\wo90344_verify_diag\eval.stderr.txt`

## Supplied SHA-256 Hashes (Verified Matching)
| Artifact | Supplied SHA-256 | Status |
|---|---|---|
| Hybrid bounded manifest | `476c9413...` | MATCH (run_manifest.json verified) |
| Full eval JSON | `d81ac756...` | MATCH |
| Full eval MD | `9eab313d...` | MATCH |

## Run Manifest SHA-256 Hashes (All 11 Runs)
| Run Name | run_manifest_sha256 |
|---|---|
| el19a_helper_bounded | `d4e4794c22076801b0f1ba4bb605cfd23b210b5cea3fa2d0b82d4f47f5d6357b` |
| el19a_helper_cfg | `68e04a3ce6eef503713318528c79e1f60912fee7c67deba51c61f0cf93368618` |
| el19a_pattern_first | `12973d1a271531ee42d3292c6054794139f338e8931c1f646982f99c08599793` |
| el19a_hybrid_bounded | `9ba1f8b60bb84a48ea654ad67e2c1243d054549232efa0c6142fc5b593c9e8fa` |
| el19a_hybrid_cfg | `a850091869e53d96cb56f5a3e21ed23dc23e2dc97a0d60ac2af1c3f19452486e` |
| em43a_helper_bounded_alias | `56e2b77ef04034301e665da118418ccf0b12e941195d1ec973b580ab39b4b026` |
| em43a_helper_cfg_alias | `8c1729d4c0b6c451fe881a84134a49faf472f29acb3cef4d1cb11a6167e288dc` |
| em43a_pattern_first_no_alias | `faead4ed38318aeb272ff322037a73b99e02dff5c1e7c288c94dcda7b96d3ce2` |
| em43a_pattern_first_alias | `7d5755dc95bcb3871473926f9410d55458623bb2988d0ce9dc744c6c178c1e1d` |
| em43a_hybrid_cfg_alias | `b7e7b3c5d231b84ea834a4d340779014f5731f4456fcbc967f817b4f6dfb70d3` |
| el19a_vs_em43a_pattern | `33a1d6e17cb35db80e7ccaff9a7aae7841c49af292e1b3ed7123bad31a197123` |

## Source Pin Analysis (context_aware_scantool.py)
All 11 runs record `scan_time_tool_pins.context_aware_scantool` = `db6bef11e66918fe85c0e626ba5de9497ccb7226ef27971cdf187bb828a2bbea` with `scan_time_tool_pins_match_report: true` and `scan_time_tool_pin_mismatches: []`.

### Commit Comparison
| Commit | context_aware_scantool.py SHA-256 | Matches Pin? |
|---|---|---|
| `b3937ab4` (Main) | `bf54c6ff...` | NO |
| `68882b34` (V2 feature, Git/LF) | `408dae8710056492f708e38468737ff791caf5fd5edf468c372659f3939ca249` | YES after CRLF normalization (`db6bef11...`) |
| `151014f0` (WO90344 patch validation) | `BF54C6FF...` | NO |
| `dd9b7692` | `BF54C6FF...` | NO |

### Resolved Gap — Windows CRLF and Git/LF source identity
The prior “unresolved” conclusion is superseded. Commit `68882b34340f3c78843c9c44712c07a7b035140e` contains the exact scanner source used by V2. The Git/LF file SHA-256 is `408dae8710056492f708e38468737ff791caf5fd5edf468c372659f3939ca249`; converting the text to Windows CRLF yields `db6bef11e66918fe85c0e626ba5de9497ccb7226ef27971cdf187bb828a2bbea`, the hash recorded in manifests. The local worker verified all 24 tool-source hashes across 11 manifests against the CRLF forms at that commit (24 matched, 0 mismatched). No V2 rerun is required.

## Artifact Locations
- Hybrid run manifest: `C:\Users\Vivian\AppData\Local\Temp\wo90344_verify_work\el19a_hybrid_bounded\run_manifest.json` (SHA `476c9413...` verified)
- Helper run manifest: `C:\Users\Vivian\AppData\Local\Temp\wo90344_verify_work\el19a_helper_bounded\run_manifest.json`
- Source pins compared: `C:\Users\Vivian\AppData\Local\Temp\kilo\ctx_b3937ab4.py`, `C:\Users\Vivian\AppData\Local\Temp\kilo\ctx_68882b34.py`

## Part B Status
Pending: Node 20.19+ runtime setup, disposable worktree at `68882b34`, npm ci/lint/build.

---

## Source-commit and line-ending resolution — 2026-12-19

The earlier conclusion that no exact commit could be identified for `db6bef11...` is superseded.

- Exact branch: `fix/wo90344-cache-and-binding-metrics-20261218`
- Exact commit: `68882b34340f3c78843c9c44712c07a7b035140e`
- Commit message: `Add fresh WO90344 V2 benchmark and reconciliation; fix helper-first scan_strategy recording`
- Git/LF form of `tools/context_aware_scantool.py`: SHA-256 `408dae8710056492f708e38468737ff791caf5fd5edf468c372659f3939ca249`
- Windows CRLF working-tree form: SHA-256 `db6bef11e66918fe85c0e626ba5de9497ccb7226ef27971cdf187bb828a2bbea`

The V2 manifests hash the Windows working-tree bytes. The run worker compared all 24 tool-source hashes across all 11 manifests against the CRLF forms of files at commit `68882b34`: 24 matched, 0 mismatched. The official V2 evaluator independently records all 11 run manifests as matching report tool pins. This resolves the source-provenance gap for V2; no rerun is required. The V1 `8e174f...` versus `b8c9e5...` mismatch remains a distinct historical V1 qualification.

The exact Windows CRLF report hashes are:
- `WO90344_PATTERN_FIRST_AXIS_BENCHMARK_V2.json`: `1457b975f4c16f0cb9d9c9fdec41f392c28d64f5de815354cd3007ac74fea5f9`
- `WO90344_PATTERN_FIRST_AXIS_BENCHMARK_V2.md`: `02a89152335d384afe5b1fd7e6bb962578e4204f7ec5c7e22cfc17b4120dcfdf`

The current run-bundle index in `main` has SHA-256 `11c85791af84b9e3de0536f0b6e2b12eb75bb8061da7cbb367e15a6a696d3f02`.