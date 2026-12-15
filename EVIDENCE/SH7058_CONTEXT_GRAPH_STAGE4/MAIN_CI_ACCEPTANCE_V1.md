# SH7058 Stage 4 — main-branch integration acceptance

**Date:** 2026-12-12  
**Parent work order:** `CONTROL/WO90284.md` — remains **IN_PROGRESS**  
**Pull request:** [#66](https://github.com/ihatealladvertising/EL19A-/pull/66) — merged  
**Merge commit:** `e5c964d8e095aab7e586b6553946da1368ef96da`  
**Integration workflow:** [run 49039507372](https://github.com/ihatealladvertising/EL19A-/actions/runs/49039507372) — **SUCCESS**  
**Validation artifact:** [sh7058-stage4-original-graph-validation](https://github.com/ihatealladvertising/EL19A-/actions/runs/49039507372/artifacts/16644163203)  
**Artifact ZIP SHA-256:** `fe764aa4f8410e6c1c9dbf844d8fdfb9c317a00a459aecf58fbd877cca01918b`

## Integrated repository files

The original corrected package remains at repository root:

- `SH7058_Context_Graph_Stage4_Checkpoint_V1.zip`
- Archive SHA-256: `73b7e14c6608097fb2080240b0d90a2ba38aabf524b7a6ed67923b69c3aea84c`
- Git blob SHA-1: `c958270cc26dcf335cb8cb9801d5d3da0a6368ba`

The original builder and test suite are now ordinary repository files and were read back from `main`:

- `tools/sh705x_context_graph.py`
- `tools/build_stage4_context_matrices.py`
- `tests/test_sh705x_context_graph.py`
- `tools/validate_stage4_checkpoint_archive.py`
- `EVIDENCE/SH7058_CONTEXT_GRAPH_STAGE4/` — exact matrices, manifests, per-image summary, original report and original local logs.
- `.github/workflows/sh7058-stage4-review-bundle-integration.yml`

CI verifies the committed builder, test and matrix files are byte-identical to their corresponding ZIP members. The original 102,560-node / 95,744-edge JSONL graph remains preserved in the exact root ZIP and is loaded from that archive for validation; the large JSONL outputs were not separately duplicated in the repository tree.

## Main-branch validation results

| Check | Result |
|---|---:|
| Corrected ZIP SHA-256 | PASS |
| ZIP CRC / required entries | PASS |
| Original graph validator | **102,560 nodes / 95,744 edges / 0 validation errors** |
| Original focused graph tests | **13/13 PASS** |
| Regenerated callsite matrix | **7 rows; byte-identical** |
| Regenerated axis/query matrix | **14 rows; byte-identical** |
| Callsite matrix SHA-256 | `ccf1d42203b5b54b330ee1d495bc2f3739c30ab4636788ad9c9f61d2f98c22bd` |
| Axis/query matrix SHA-256 | `058f9547eabcb919480f3397d2a4592ff9231bd7f8d28f92e950b7094bee2b47` |

The graph validator was run against the exact archived node/edge JSONL using the original `Graph` and `validate_graph` implementation. It confirms no dangling or invalid graph relationships and preserves the recorded graph dimensions.

## Evidence boundaries retained

- MCT-02 remains an explicit `unresolved_reader_boundary`; no consumer edge was inferred.
- Qashqai remains at its supplied direct-reader evidence level; query/gate/consumer enrichment is still `NOT_PROVIDED`.
- 14ME6B remains helper/layout-only; direct-reader scan remains `NOT_REQUESTED`.
- The V6 A2L remains a separate source-local donor subgraph, paired only to its own companion HEX. Stage 4 associations remain `UNPAIRED`, with `is_target_proof=false`; no target names, addresses, units, axes or scalings were promoted.
- The V6 source-local adapter remains independently accepted by workflow run `49029726834`; this integration does not claim that raw V6 A2L declarations were parsed into the archived Stage-4 graph.

## Rebuild limitation and disposition

The archive manifest records ten upstream inputs staged in the original local `/mnt/data/stage4_inputs` tree. Those exact input files are not contained in the corrected ZIP or available as matching repository files. Therefore this main-branch run validates the supplied graph outputs, runs the original 13-test suite and regenerates the exact matrices; it does **not** claim a fresh full source-to-graph rebuild from the ten upstream inputs.

**WO90284 remains IN_PROGRESS.** Remaining work includes restoring the exact hash-pinned upstream input set for a clean source-to-graph rebuild, MCT-02 consumer resolution if later bounded evidence supports it, and Qashqai / 14ME6B contextual enrichment from exact source-paired evidence. No other work order was edited. No ROM, LST, A2L, calibration XML, Findings, workbook or tune-value files were changed by this integration.
