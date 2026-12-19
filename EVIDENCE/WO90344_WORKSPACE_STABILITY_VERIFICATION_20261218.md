# WO90344 Workspace Stability Verification — 2026-12-18

## Result

**Classification: NOT_REPRODUCED.** The workspace/editor stayed connected while the isolated EL19A hybrid-bounded workload and the complete 11-run evaluator completed. No resource-exhaustion, crash, hang, or workspace-disconnect event was observed. The original failure's root cause remains unknown, and no mitigation was tested. This is recovery evidence, not proof that the original issue is fixed.

## Source identities and worktrees

| Item | Identity |
|---|---|
| Preserved primary worktree | `C:\Users\Vivian\.config\freebuff-desktop\local-projects\929ab334-1870-4c22-8820-70001e724e35\EL19A-` |
| Primary branch | `fix/wo90344-cache-and-binding-metrics-20261218` |
| `origin/main` | `b3937ab41a3658fe4b8e1416160fa62553467fa8` |
| V2 feature branch | `68882b34340f3c78843c9c44712c07a7b035140e` |
| Merge base | `18819263719eab0254371b7a21e216c9c52ccfc0` |
| Divergence at test time | feature +11 / main +2 |
| Disposable main worktree | `C:\Users\Vivian\AppData\Local\Temp\wo90344_verify_main` — removed after test |
| Disposable feature worktree | `C:\Users\Vivian\AppData\Local\Temp\wo90344_verify_feature` — removed after test |

The primary worktree was reported preserved and unchanged. Disposable worktrees were removed after testing.

## ROM identity

`VERSA f501.bin`: 1,048,576 bytes; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`. Identity verified.

## Compile and regression tests

Python 3.12.10. `python -m compileall -q tools tests` exited 0 on both source revisions.

### Current main — `b3937ab41a3658fe4b8e1416160fa62553467fa8`

- 62 tests: 60 passed, 2 failed.
- Pattern discovery 7/7; axis isolation 2/2; table binding 10/10.
- Direct ROM reads 10/12; Nissan alias workbench 20/20; direct-reader candidate discovery 8/8; direct-reader audit provider 3/3.
- The two failing tests are `test_verified_ram_alias_read_maps_to_file_offset_only_with_explicit_delta` and `test_ram_alias_without_explicit_file_delta_stays_in_rom_ea_domain`. Both fail because `ram_alias_mapped_read_event_count` is 2 where the assertion expects 1.

### V2 feature revision — `68882b34340f3c78843c9c44712c07a7b035140e`

- 37 tests: 35 passed, 2 failed.
- Evaluator integrity 6/6; table binding 10/10; axis isolation 2/2; pattern discovery 7/7.
- The same two direct-ROM-read alias event-count assertions fail with the same 2-versus-1 result.

The identical failures on both tested revisions show that this WO90344 feature-branch comparison did not introduce a difference in those tests. The available evidence does **not** establish how long the failures have existed or whether the assertions or event accounting are wrong. Do not dismiss them as harmless or alter the expected count without inspecting the underlying events.

## Application and runtime checks

- Node v20.18.1; npm 10.8.2.
- `npm install` exited 0 but emitted engine warnings.
- Lint exited 0 after manually installing optional `@typescript/typescript-win32-x64@7.0.2`.
- Build exited 0 after manually installing optional native bindings for Rolldown, Lightning CSS and Tailwind CSS.
- Development server started and stopped; port 3000 was freed.
- HTTP: `/` 200 (1,261 bytes), `/api/overview` 200 (6,759 bytes), `/@vite/client` 200 (885 bytes).

The lockfile contains dependencies with Node engine requirement `^20.19.0 || >=22.12.0` (including Vite/Rolldown-related packages). Thus Node 20.18.1 is below the declared engine range of those dependencies, despite lint/build succeeding with warnings and manual optional-package installation. `package.json` itself does not declare a root-level `engines` field in the inspected revision. Treat this as a separate runtime-conformance cleanup, not as evidence of the disconnect's cause.

## Heavy workload and telemetry

### Isolated hybrid-bounded run

Command:

```powershell
python tools/context_aware_scantool.py --rom "VERSA f501.bin" --profile SH7058 --scan-strategy hybrid --helper-call-flow-mode bounded --compare-run-dir <work>/el19a_helper_bounded --out-dir <work>/el19a_hybrid_bounded
```

- Helper-bounded prerequisite: exit 0, 3.4 s.
- Hybrid-bounded: exit 0, 54.7 s (run manifest reports 54.234 s).
- Hybrid run manifest SHA-256: `476c941383d41a4f564fa3ca6b404c477e00b391aca4b2fd52258881eb0ae486`.
- `reused_existing_artifacts=false`.
- Peak Python working set 632.1 MB; private bytes 628.7 MB.
- Peak pagefile use 3,771.0 MB.
- Minimum available system memory 3,393.2 MB.

### Full evaluator

Command:

```powershell
python tools/evaluate_wo90344_pattern_axis.py --work-dir <fresh-temp> --keep-work-dir
```

- Started 2026-12-18 23:30:05 UTC; completed 23:39:34 UTC.
- Duration 9m 28s; exit 0.
- All 11 runs completed with `run_status=success`, `exit_status=0`, `reused_existing_artifacts=false`.
- Report JSON SHA-256: `d81ac75635d1057847c0f8dee2d72439d68daa3807f3ac2d465c758fe962b9da`.
- Report Markdown SHA-256: `9eab313d865f67155cd7862bb8b45a3e671d1338e31b17dc231cecbac1f0972a`.
- 21 Python process instances across sequential runs.
- Peak single-process Python working set 988.9 MB; private bytes 987.9 MB.
- Peak pagefile use 3,818.0 MB.
- Minimum available system memory 2,942.9 MB of 16,308 MB total.

### Host events and workspace availability

- Same Windows host/project/ROM, Python and Node versions; 16.3 GB physical memory.
- No container/cgroup memory limit observed.
- Raw approximately 500 ms telemetry samples were retained locally under `C:\Users\Vivian\AppData\Local\Temp\wo90344_verify_diag\`.
- No System event 2004 and no Application events 1000, 1001 or 1002 in the 23:28–23:41 UTC run window.
- Workspace/editor remained connected during all heavy runs.

The test report does not explicitly identify the exact source commit used to launch the heavy hybrid and full-evaluator runs, nor does it provide the full evaluator run-manifest hash. The report hashes and hybrid manifest hash above are recorded, but source-to-run provenance for those two heavy executions remains to be closed by reading the retained manifests and comparing their recorded source pins with the two tested revisions. No rerun is required for that check.

## Interpretation and remaining actions

1. Workspace outcome remains **NOT_REPRODUCED**, not `MITIGATION_VERIFIED`. The original disconnect mechanism is unknown. These runs were on a 16.3 GB host with no observed cgroup limit; they do not demonstrate stability under a lower-memory or container-limited environment.
2. Recover exact source revision/source-pin provenance from the retained hybrid and full-evaluator manifests. Validate report JSON/MD hashes and record the run-manifest hash. This is an artifact-only check; do not rerun the benchmark.
3. Investigate the two alias-read event-count failures separately. Inspect the emitted CFG memory events, including instruction PC, event ID and path-state ID, to determine whether the second count is a duplicate path representation or a distinct read. Do not change address translation, alias policy, or assertions before event semantics are established.
4. Bring the local Node runtime to a dependency-supported version (`20.19+` or `22.12+`) before treating the build as environment-conformant. No dependency or source changes are implied by this report.
5. Keep WO90344 OPEN. Its pattern-first binding, negative-set precision and held-out portability acceptance gaps remain unchanged.

## Evidence availability

The report JSON/Markdown outputs and raw resource CSVs were generated in disposable/local temporary locations and were not present in the repository at the time of writing. Their hashes and local paths are recorded above; this Markdown is the committed summary, not a substitute for the raw CSVs or run bundles.
