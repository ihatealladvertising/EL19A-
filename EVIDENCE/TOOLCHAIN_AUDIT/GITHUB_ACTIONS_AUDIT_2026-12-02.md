# GitHub Actions history and execution audit — 2026-12-02

Repository: ihatealladvertising/EL19A-
Snapshot commit before audit writes: e75b333af3c8829469df39f5f88964f57cfba70c
Coverage: all 1,196 Actions run metadata records from 2026-11-24 through 2026-12-02 UTC, recovered through two non-overlapping created-date partitions.

## Totals by workflow path

| Workflow path | Runs | Success | Failure | Cancelled |
|---|---:|---:|---:|---:|
| .github/workflows/wo-ownership.yml | 779 | 196 | 563 | 20 |
| .github/workflows/sh7058-scanner-tests.yml | 184 | 107 | 77 | 0 |
| .github/workflows/nissan-rom-family-index.yml | 123 | 58 | 38 | 27 |
| .github/workflows/reader-trace-static-flow-production.yml | 40 | 18 | 21 | 1 |
| .github/workflows/sh7058-cross-rom-exports.yml | 30 | 24 | 5 | 1 |
| All remaining historical / one-off paths | 40 | 29 | 19 | 0 |

Note: the first five path totals already sum to 1,156. The final row is the remaining 40 run records grouped across temporary workflows; success/failure values are aggregate counts from the run registry and may overlap the table's display-name rename history only by path when explicitly grouped.

## Concrete execution boundaries

- Latest scanner/workbench regression run #187 succeeded. Its synthetic regression step explicitly says no real ROMs. Separate steps built an MR18 table cohort, a bounded G35 VQ35DE table-candidate pilot and a MasterROM application-context snapshot from repository datasets.
- Latest Nissan ROM family-index run #123 succeeded. It generated a 541-image structural index, refreshed the XML payload crosswalk, and produced an EL19A Stage 3 lead register. A previous run (#121) uploaded its artifact but refused publication because main advanced during the build; that stale-publication guard is correct behavior.
- Latest SH7055/SH7058 cross-ROM machine export run #30 succeeded, but its command hard-codes VERSA plus seven sibling ROMs: EL13A, 8W83B, EE310, EM62B, CF48D, Tiida and Qashqai. It is not a run across all 36 staged donor profiles or all remaining target ROMs.
- Reader static-flow production is bounded to VERSA and target addresses 0x0F10E / 0x10F8A with a pinned listing archive. It is not a broad multi-ROM scan.

## Control workflow failure

The latest run #788 of Work-Order Metadata Validation failed in the metadata validator before the test steps. It reported nine errors: WO70110 and WO70111 lack strict v4 metadata; WO70116 uses a noncanonical status; WO90016/17/18/24/26 have IDs outside the configured aistudio range; WO90023 contains invalid JSON escaping. Both registry and legacy-sidecar test steps were skipped. The broader workflow path has 779 runs, 563 failures, 196 successes and 20 cancellations across two display names. This is a serious CI/control-data issue, but it does not by itself imply the ROM scanners are incorrect.

## Artifact evidence inspected

- Scanner/workbench run #187: pinned Stage-16 helper windows, MR18 cohort, G35 candidate pilot, MasterROM application context (~33 MB).
- Family index run #123: ~64.6 MB, 352 files uploaded; workflow pushed commit 9ac9db4.
- Cross-ROM exports run #30: ~4.42 MB machine-export artifact.
- Family index run #121: ~63.9 MB retained artifact; publish rejected on stale-head check.

## What run records do not prove

A workflow success proves that its steps returned success. It does not prove that every intended ROM was read, unless the input manifest lists exact decoded ROM SHA-256 identities and the output manifest reconciles those inputs. The next coverage module must join run id, workflow commit, command, raw and decoded ROM SHA-256, output hashes, alias identity and validation outcome. Git blob SHA must not be substituted for binary SHA-256.