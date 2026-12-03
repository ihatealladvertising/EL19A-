# GitHub Actions history and execution audit — 2026-12-02

Repository: ihatealladvertising/EL19A-
Snapshot commit before audit writes: e75b333af3c8829469df39f5f88964f57cfba70c
Coverage: all 1,201 Actions run metadata records from 2026-11-24 through 2026-12-03 01:07 UTC (2026-12-02 local time), recovered through two non-overlapping created-date partitions.

## Totals by workflow path

| Workflow path | Runs | Success | Failure | Cancelled |
|---|---:|---:|---:|---:|
| .github/workflows/wo-ownership.yml | 784 | 196 | 568 | 20 |
| .github/workflows/sh7058-scanner-tests.yml | 184 | 107 | 77 | 0 |
| .github/workflows/nissan-rom-family-index.yml | 123 | 58 | 38 | 27 |
| .github/workflows/reader-trace-static-flow-production.yml | 40 | 18 | 21 | 1 |
| .github/workflows/sh7058-cross-rom-exports.yml | 30 | 24 | 5 | 1 |
| .github/workflows/el19a-dat-donor-batch.yml | 5 | 4 | 1 | 0 |
| .github/workflows/el19a-new-dat-screen.yml | 3 | 2 | 1 | 0 |
| .github/workflows/el19a-followon-donor-screen.yml | 7 | 6 | 1 | 0 |
| .github/workflows/rr-roms-workbench.yml | 1 | 1 | 0 | 0 |
| .github/workflows/rr-roms-workbench-refresh.yml | 1 | 1 | 0 | 0 |
| .github/workflows/v6-first-class-donor.yml | 2 | 0 | 2 | 0 |
| .github/workflows/v6-first-class-donor-rerun.yml | 2 | 1 | 1 | 0 |
| .github/workflows/v6-legacy-306-reconcile.yml | 5 | 2 | 3 | 0 |
| .github/workflows/v6-legacy-306-reconcile-retry.yml | 3 | 0 | 3 | 0 |
| .github/workflows/v6-legacy-306-reconcile-finalize.yml | 1 | 1 | 0 | 0 |
| .github/workflows/v6-legacy-306-reconcile-dedup.yml | 1 | 0 | 1 | 0 |
| .github/workflows/v6-legacy-306-reconcile-validated.yml | 1 | 1 | 0 | 0 |
| .github/workflows/v6-publish-evidence.yml | 5 | 0 | 5 | 0 |
| .github/workflows/v6-publish-evidence-retry.yml | 1 | 0 | 1 | 0 |
| .github/workflows/v6-publish-evidence-final.yml | 1 | 1 | 0 | 0 |
| .github/workflows/v6-publish-evidence-final2.yml | 1 | 0 | 1 | 0 |
| **Total** | **1,201** | **423** | **729** | **49** |

## Concrete execution boundaries

- Latest scanner/workbench regression run #187 succeeded. Its synthetic regression step explicitly says no real ROMs. Separate steps built an MR18 table cohort, a bounded G35 VQ35DE table-candidate pilot and a MasterROM application-context snapshot from repository datasets.
- Latest Nissan ROM family-index run #123 succeeded. It generated a 541-image structural index, refreshed the XML payload crosswalk and produced an EL19A Stage 3 lead register. A previous run (#121) uploaded its artifact but refused publication because main advanced during the build; that stale-publication guard is correct behavior.
- Latest SH7055/SH7058 cross-ROM machine export run #30 succeeded, but its command hard-codes VERSA plus seven sibling ROMs: EL13A, 8W83B, EE310, EM62B, CF48D, Tiida and Qashqai. It is not a run across all 36 staged donor profiles or all remaining target ROMs.
- Reader static-flow production is bounded to VERSA and target addresses 0x0F10E / 0x10F8A with a pinned listing archive. It is not a broad multi-ROM scan.

## Control workflow failure

The latest run #793 of Work-Order Metadata Validation failed in the metadata validator before test steps. It reported nine errors: WO70110 and WO70111 lack strict v4 metadata; WO70116 uses a noncanonical status; WO90016/17/18/24/26 have IDs outside the configured aistudio range; WO90023 contains invalid JSON escaping. Registry and legacy-sidecar test steps were skipped. The shared workflow path has 784 runs, 568 failures, 196 successes and 20 cancellations across two display names. This is a serious CI/control-data issue, but it does not by itself imply that ROM scanners are incorrect.

## Artifact evidence inspected

- Scanner/workbench run #187: pinned Stage-16 helper windows, MR18 cohort, G35 candidate pilot and MasterROM application context (~33 MB).
- Family index run #123: ~64.6 MB artifact, 352 files uploaded; workflow pushed commit 9ac9db4.
- Cross-ROM exports run #30: ~4.42 MB machine-export artifact.
- Family index run #121: ~63.9 MB retained artifact; publish rejected on stale-head check.

## What run records do not prove

A workflow success proves its steps returned success. It does not prove every intended ROM was read unless an input manifest lists exact decoded ROM SHA-256 identities and an output manifest reconciles those inputs. Next step is to join selected run IDs, workflow commits, commands, raw/decoded ROM SHA-256, output hashes, aliases and validation outcomes. Git blob SHA is not decoded ROM SHA-256.
## Post-snapshot workflow runs

The 1,201-record JSON archive ends at run #793 (2026-12-03 01:07:04 UTC / 2026-12-02 local). Two subsequent runs were triggered by audit-control document commits: #794 failed at the same nine pre-existing metadata errors, and #795 was still `in_progress` at the latest readback (2026-12-03 01:09:28 UTC). These are deliberately not represented as completed rows in the frozen 1,201-record snapshot.