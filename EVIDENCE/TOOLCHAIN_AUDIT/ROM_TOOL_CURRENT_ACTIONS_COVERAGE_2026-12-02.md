# Current Actions tool-source coverage — 2026-12-02

**Scope:** 44 non-test Python tools under tools/ compared against the latest successful job log for each of the five current GitHub Actions workflows.

| Measure | Count |
|---|---:|
| Tool source files in scope | 44 |
| Explicitly compiled by a sampled current workflow | 28 |
| Explicitly invoked by a sampled current workflow | 9 |
| No direct compile/invocation evidence in these five latest successful logs | 14 |

## Important reading

- `compiled` means the path occurs in a `python3 -m py_compile` command. It does not prove test coverage or functional execution.
- `direct invocation` means a workflow log shows `python3 tools/...py`. It does not record implicit imports or internal function calls.
- `NO_DIRECT_CURRENT_ACTIONS_EVIDENCE` is deliberately scoped to the five latest successful workflow logs sampled here. These tools may have run in older Actions runs, one-off workflows, or local worker sessions.
- The scanner/workbench workflow compiles a broad set of tool and test files, but its 382-test synthetic group explicitly does not use real ROMs. Separate bounded cohort/data-build steps are listed in the run #187 audit.
- The reader-trace, cross-ROM and family-index workflows are narrow production entry points rather than a general command runner.

## Run totals context

Full 1,196-run registry is retained separately. The latest run per current pipeline and one recent failed run were inspected for root cause; this is not yet a deep log audit of every historical Actions run.

See the row-level TSV for tool-by-tool compile and direct invocation evidence. See the 44-file static tool inventory for imports/flags/source line counts.