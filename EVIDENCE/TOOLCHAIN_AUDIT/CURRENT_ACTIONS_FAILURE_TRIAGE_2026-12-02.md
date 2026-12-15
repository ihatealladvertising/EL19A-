# Current GitHub Actions failure triage — 2026-12-02

## Sampled latest failures by current workflow

| Workflow | Failed run | Observed cause | Classification |
|---|---|---|---|
| Work-Order Metadata Validation | #788 / 46989014790 | 9 pre-existing metadata errors; validator stops before registry tests | Control data/schema failure |
| Scanner & Workbench Regression Tests | #185 / 46907238638 | `test_rom_pair_summary_tsv_writes_quality_fields` raised `TypeError: "delimiter" must be a 1-character string` | Genuine test/code regression; later successful run #187 passes |
| Nissan ROM Master Index & Structural Families | #121 / 46814085868 | Scan, crosswalk and Stage 3 outputs built; publish check refused because main advanced during scan | Stale-publication guard, not scan failure |
| Reader Trace Production Static-Flow | #38 / 46778426919 | Production export reached publish stage; integration gate was not UNLOCKED, so publication refused | Publication precondition, not trace-build failure |
| SH7055/SH7058 Cross-ROM Machine Exports | #28 / 46788215628 | Exports/manifests built; publish check refused because main advanced during scan | Stale-publication guard, not scanner failure |

## Work-order validator errors in run #788

- WO70110 and WO70111 missing strict v4 JSON metadata blocks.
- WO70116 uses noncanonical metadata status `CLOSED — BOUNDED COMPLETE`.
- WO90016, WO90017, WO90018, WO90024 and WO90026 are outside the configured aistudio ID range `[70000..79999]`.
- WO90023 has an invalid JSON escape in its metadata block.
- Because metadata validation fails first, both registry test and legacy-sidecar test steps are skipped.
- New WO70125 follows the configured aistudio range and its metadata/FIFO ownership were locally parsed and checked before publication.

## Interpretation

The 1,196-run summary (423 success, 724 failure, 49 cancelled) is not a direct measure of ROM analysis reliability. A large fraction of failures are workflow dispatch/publication/control failures. The latest scanner test failure was a real code/test error and then passed on the next successful run. The stale-main checks are intentional safety interlocks and should not be removed merely to improve the green rate.

## Recommended remediation order

1. Repair the nine existing work-order metadata problems in a dedicated control-data cleanup task; restore the work-order validation workflow's actual tests.
2. Keep stale-main and gate checks; reduce contention by isolating artifact generation and publication, or by retrying from a fresh main snapshot after an artifact has been retained.
3. Ensure the scanner regression suite has the real-ROM regression TSV it currently skips, and preserve its hashes as fixture inputs.
4. Keep CI success/failure reporting split into analysis, test, artifact and publication phases.