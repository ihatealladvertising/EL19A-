# ROM Toolchain and Tool-Run Audit Plan — 2026-12-02

**Repository:** ihatealladvertising/EL19A- · **Authority branch:** main
**Audit started from:** e75b333af3c8829469df39f5f88964f57cfba70c
**Coordinator:** ChatGPT

## Objective

Inventory current ROM tools and tool runs, determine dependencies and actual ROM coverage, and classify what can run in ChatGPT, GitHub Actions or local Windows/IDA. This is an engineering audit, not a fresh ROM profiling campaign.

## Execution rules

- Keep each work package small and resumable.
- Inspect existing run artifacts and manifests before rerunning anything.
- Do not bulk-profile, rescan or hash the complete ROM corpus just to prepare this audit.
- Separate command success, exact input coverage, output integrity and semantic validity.
- Tie ROM comparisons to decoded payload SHA-256; do not substitute container hashes or Git blob IDs.
- Distinguish synthetic tests, structural scans, decoder-only results, data joins, static tracing and runtime observations.
- Worker 1 is Beam 1.0 and preferred for local environment work; Worker 2 has low output headroom and is reserved for short bounded tasks; Worker 3 is offline.

## Modular work packages

| Module | Work package | Owner | Status |
|---|---|---|---|
| A | Repository source/test/workflow path census | ChatGPT | COMPLETE — metadata-level |
| B | Actions run history and selected job/artifact inspection | ChatGPT | COMPLETE — 1,196 run records; selected logs/artifacts |
| C | Local Windows/Python/IDA/tool inventory | Worker 1 · WO70125 | RESERVED |
| D | Repository ROM/support-asset inventory | ChatGPT | COMPLETE — repository-only; local corpus pending |
| E | Tool-to-command-to-input-ROM-to-output coverage | ChatGPT | PARTIAL — 169 SHA identities across inspected artifacts; historical/local coverage remains |
| F | Test, validation and reproducibility audit | ChatGPT | PARTIAL — current CI and sampled failure triage |
| G | Portability/execution-class matrix | ChatGPT + Worker 1 | PENDING — local dependency data required |
| H | Consolidated inventory and migration plan | ChatGPT | PENDING |

## First verified findings

1. Source census: tools/ contains 69 Python and 7 Markdown files; lib/romtool/ has 19 Python files; tests/ has 16 Python modules; five current Actions workflows. The 44 non-test tools/ Python modules were statically inspected: 36 argparse CLIs, 3 other __main__ wrappers and 5 support/library modules. Imports identified in this static pass were stdlib or internal modules; no third-party import names were detected.
2. In the five latest successful workflow logs sampled, 28/44 tools were explicitly compiled and 9/44 were directly invoked. The 15 without direct compile/invocation evidence are not proven unused; this is a deliberately narrow sample.
3. Repository asset tree: 293 ROM/support-format files, 312,211,654 bytes, 21 duplicate Git-blob groups across 49 paths. This is a repository-only inventory; archive children, local E: and external files are not yet reconciled.
4. All 1,201 Actions run metadata records for main were recovered: 423 success, 724 failure, 49 cancelled. The shared wo-ownership.yml path has 779 runs (196 success, 563 failure, 20 cancelled). Failures have mixed causes; do not interpret aggregate failure as scanner failure.
5. Selected successful Actions artifacts inspected so far reconcile to **169 unique decoded ROM SHA-256 identities**: RR refresh 146; Cross-ROM adds 6; DAT donor batch adds 9; DAT screen adds 4; experimental D9 loader adds 3 decode-only; V6 adds 1. RR initial's 130 are a subset of refresh; family-index #123 repeats the exact refresh SHA set. These 169 are selected verified artifacts, not all historical or local runs.
6. Of 169 unique payloads, 166 have a scanner/workbench output record (including zero-recognition records); 3 D9 payloads are decoder-only with no CPU/FID/helper/table recognition. 141 carry non-empty call/helper/table metrics.
7. Family-index run #123 scans 146 unique ROMs from 177 inputs; its 541 FULL_GEOMETRY profiles are aggregated from 107 workbench, 431 mixed prior base/DAT/historical and 3 base-table-only profiles. 10,753 additional images are SUMMARY_ONLY. It is inaccurate to say run #123 freshly scanned 541 or 11,294 ROMs.
8. Cross-ROM run #30 scans 8 images (VERSA + 7 fixed siblings), 7 comparisons, and 25/25 manifest outputs hash/size validated. It does not cover all 36 WO90026 donors.
9. WO90026 cohort join: 4/36 donor hashes appear in cross-ROM #30; 0/36 in Family #123's fresh workbench scan inventory; 20/36 have existing FULL_GEOMETRY profiles in aggregated profile data; 16/36 are absent from that profile file. Four of those 16 are in cross-ROM #30; 12 are absent from the two audited scanner input sets.
10. Scanner/workbench run #187 has 424 tests: 422 pass, 2 skipped, 0 fail. The 382-test synthetic group explicitly uses no real ROMs. MR18 and G35 comparisons are bounded cohorts and mark semantic equivalence false.
11. Reader-trace run #40 processes VERSA only at targets 0x0F10E and 0x10F8A; it reuses existing static tracker and does not independently re-decode instructions or promote semantics.
12. Work-order metadata validation latest sampled run fails on nine existing metadata issues before unit tests; this is distinct from ROM-scanner health. Keep stale-main and publication-gate guards.
13. ChatGPT's current container has no mounted local checkout or E: drive. GitHub reads/writes, Actions history and workflow artifacts are accessible. Worker 1 has WO70125 for local Windows, Python, IDA/SH3B and staging-path verification.

## Primary artifacts published

- EVIDENCE/TOOLCHAIN_AUDIT/REPO_CODE_AND_TEST_SURFACE_2026-12-02.tsv
- EVIDENCE/TOOLCHAIN_AUDIT/REPOSITORY_ROM_ASSET_INVENTORY_2026-12-02.tsv
- EVIDENCE/TOOLCHAIN_AUDIT/GITHUB_ACTIONS_RUN_HISTORY_2026-12-02.json
- EVIDENCE/TOOLCHAIN_AUDIT/ROM_TOOL_STATIC_INVENTORY_2026-12-02.tsv
- EVIDENCE/TOOLCHAIN_AUDIT/ROM_TOOL_CURRENT_ACTIONS_COVERAGE_2026-12-02.tsv
- EVIDENCE/TOOLCHAIN_AUDIT/CROSS_ROM_RUN_30_COVERAGE_2026-12-02.json
- EVIDENCE/TOOLCHAIN_AUDIT/NISSAN_FAMILY_INDEX_RUN_123_COVERAGE_2026-12-02.json
- EVIDENCE/TOOLCHAIN_AUDIT/SCANNER_WORKBENCH_RUN_187_AUDIT_2026-12-02.json
- EVIDENCE/TOOLCHAIN_AUDIT/READER_TRACE_RUN_40_AUDIT_2026-12-02.json
- EVIDENCE/TOOLCHAIN_AUDIT/WO90026_DONOR_COVERAGE_JOIN_2026-12-02.tsv
- EVIDENCE/TOOLCHAIN_AUDIT/CURRENT_ACTIONS_ROM_EXECUTION_COVERAGE_2026-12-02.tsv
- EVIDENCE/TOOLCHAIN_AUDIT/ONE_OFF_ROM_RUNS_AUDIT_2026-12-02.md
- EVIDENCE/TOOLCHAIN_AUDIT/ONE_OFF_ROM_RUNS_ADDITIONAL_17_2026-12-02.tsv
- EVIDENCE/TOOLCHAIN_AUDIT/UNIQUE_DECODED_ROM_EXECUTION_169_2026-12-02.tsv/json (152 current-run identities + 17 additional identities; zero duplicate SHA overlaps)

## Remaining work

- Wait for Worker 1's WO70125 read-only local environment inventory; do not treat local E: paths or IDA availability as known until verified.
- Reconcile all one-off/historical Actions artifacts and local worker run logs against decoded SHA-256. The 169-row union is a verified selected-artifact lower bound, not total program coverage.
- Extract AST-level CLI arguments, defaults, read/write paths and internal call relationships for the 44 tools; then extend source census to root scripts and EVIDENCE generators. WO70126 will cover the first core scanner/workbench/XML family after WO70125.
- Determine per-tool golden tests, synthetic versus real-ROM regression inputs, and exact output validation coverage.
- Produce a final execution-class matrix: ChatGPT runnable, needs data staging, GitHub Actions runnable, Windows-specific, IDA-specific or unknown.
- Do not initiate blanket rescans of the remaining ~98 ROMs until exact historical/local coverage and missing-input reasons are known.

## Current queue

Worker 1: WO70125 only. Worker 2: empty. Worker 3: offline / no assignments.