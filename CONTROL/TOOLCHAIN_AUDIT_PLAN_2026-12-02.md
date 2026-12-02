# ROM Toolchain and Tool-Run Audit Plan — 2026-12-02

**Repository:** ihatealladvertising/EL19A-  ·  **Authority branch:** main
**Audit started from:** e75b333af3c8829469df39f5f88964f57cfba70c
**Coordinator:** ChatGPT

## Objective

Inventory current ROM tools and tool runs, determine their dependencies and actual ROM coverage, and classify which tasks can run here, in GitHub Actions, or only in the local Windows environment. This is an engineering audit, not a fresh ROM profiling campaign.

## Execution rules

- Keep each work package small and resumable.
- Inspect existing run artifacts and manifests before rerunning anything.
- Do not bulk-profile, rescan or hash the entire ROM corpus just to prepare the audit.
- Separate success of a command from exact input coverage and output validation.
- Tie all ROM comparisons to decoded payload SHA-256; Git blob IDs are source-file identities only.
- Distinguish synthetic tests from commands that actually open repository ROM images.
- Worker 1 is Beam 1.0 and preferred for local environment work; Worker 2 has low output headroom and is reserved for tiny, narrowly scoped checks; Worker 3 is offline.

## Modular work packages

| Module | Work package | Owner | Status |
|---|---|---|---|
| A | Repository source/test/workflow path census | ChatGPT | COMPLETE — metadata-level |
| B | GitHub Actions history and selected job/artifact inspection | ChatGPT | COMPLETE — all run metadata; selected logs/artifacts |
| C | Local Windows/Python/IDA/tool inventory | Worker 1 · WO70125 | RESERVED |
| D | ROM and support-data corpus inventory | Next small WO | PENDING |
| E | Tool-to-command-to-input-ROM-to-output coverage matrix | ChatGPT + Worker 1 | PENDING |
| F | Test, validation and reproducibility audit | ChatGPT | PENDING |
| G | Portability/execution-class matrix | ChatGPT | PENDING |
| H | Consolidated findings and migration plan | ChatGPT | PENDING |

## First findings

1. Repository source census: tools/ has 69 Python and 7 Markdown files; lib/romtool/ has 19 Python files; tests/ has 16 Python modules; there are five current GitHub Actions workflows. Root utilities and EVIDENCE one-off scripts also exist.
2. Historical WO70020 inventory (46 capability rows across 17 paths) and WO70022 runtime review (23 Python files / two workflows) are stale baselines, not complete current inventories.
3. The Actions API returned 1,196 run records for main, all archived in the audit JSON. Work-order validation is the major CI/control failure: the shared workflow path has 779 runs, 563 failures, 196 successes and 20 cancellations.
4. Scanner/workbench regression run #187 and Nissan family-index run #123 most recently succeeded. The scanner workflow explicitly separates synthetic tests (no real ROMs) from MR18/G35 and application-context data builds.
5. Cross-ROM export run #30 processes VERSA plus seven fixed siblings; it is not a run over all 36 staged donor profiles. Family index workflow builds against a 541-image scan corpus. Static-flow production remains a narrowly scoped VERSA job.
6. ChatGPT has GitHub read/write and GitHub Actions history/artifact visibility, but this session has no mounted repository checkout or E: drive. The actual local Windows/IDA/staging inventory is assigned to Worker 1.

## First-pass artifacts

- EVIDENCE/TOOLCHAIN_AUDIT/REPO_CODE_AND_TEST_SURFACE_2026-12-02.tsv
- EVIDENCE/TOOLCHAIN_AUDIT/GITHUB_ACTIONS_RUN_HISTORY_2026-12-02.json
- EVIDENCE/TOOLCHAIN_AUDIT/GITHUB_ACTIONS_AUDIT_2026-12-02.md

## Queue

Worker 1: WO70125 only. Worker 2: empty. Worker 3: offline / no assignments. No second coordinator queue has been created.