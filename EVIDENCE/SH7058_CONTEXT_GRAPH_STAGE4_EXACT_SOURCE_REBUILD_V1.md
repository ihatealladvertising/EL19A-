# SH7058 Stage 4 — exact source-to-graph rebuild V1

**Date:** 2026-12-13  
**Parent work order:** `CONTROL/WO90284.md` — remains **IN_PROGRESS**  
**Main commit:** `ad83fd4214291cab076187f18a2efb533524a2ad`  
**Rebuild workflow:** [49046966013](https://github.com/ihatealladvertising/EL19A-/actions/runs/49046966013) — **SUCCESS**  
**PRs:** [#68](https://github.com/ihatealladvertising/EL19A-/pull/68) added the exact-source workflow; [#69](https://github.com/ihatealladvertising/EL19A-/pull/69) corrected artifact extraction layout. Both merged.

## Result

The original Stage 4 graph was rebuilt from the recovered, hash-pinned Stage 1/2/3 GitHub Actions artifacts using the committed `tools/sh705x_context_graph.py` and `tools/build_stage4_context_matrices.py` on the main-branch workflow.

| Acceptance item | Result |
|---|---:|
| Original Stage 1 artifact | ID `16631787039`, run `49009608465`, digest pin `cd5a1d6e85b2c2832c96626dc859fd6bc63ad714a632776db92df18c70c3cba7` |
| Original Stage 2 artifact | ID `16633553377`, run `49013526204`, digest pin `27a0fd1577091d250a477d42b1bd771401783740c372bcd510d6e1e01c221074` |
| Original Stage 3 artifact | ID `16634381563`, run `49015286288`, digest pin `63afb94324e1f1db0e591d7669fbe76ac509be1e28adbe6c5d333daf3bdce5d3` |
| Upstream input-file hashes | **9/9 matched** the Stage 4 manifest |
| Regenerated callsite matrix | **Byte-identical**, SHA-256 `ccf1d42203b5b54b330ee1d495bc2f3739c30ab4636788ad9c9f61d2f98c22bd` |
| Regenerated axis/query matrix | **Byte-identical**, SHA-256 `058f9547eabcb919480f3397d2a4592ff9231bd7f8d28f92e950b7094bee2b47` |
| Rebuilt graph | **102,560 nodes / 95,744 edges / 0 validation errors** |
| Focused Stage 4 graph tests | **13/13 PASS** |

The nine upstream files individually hash-verified were: EL19A CFG `catalogue.json` and `scan_export.json`; Stage 3 `sh705x_layout_evidence.json`; EL19A audited direct-reader evidence and unified address catalogue; Qashqai direct-reader discovery and unified address catalogue; donor XML metadata leads; and `rom_inventory.json`. The two derived matrices were separately regenerated and compared byte-for-byte, making 11 total graph-builder inputs in the manifest.

## Comparison with the supplied checkpoint

| Output | Checkpoint vs rebuild | Disposition |
|---|---|---|
| `context_edges.jsonl` | SHA-256 `30e582fa835d4c91a3d845e025e503aaf2ee22b326accd3bc34d24d98de110df` on both; 35,035,612 bytes | Byte-identical |
| `context_links.tsv` | SHA-256 `89a9508975d4e0dc46e46be3036ff5d59122478759705df4da6ad28606e51c1f` on both; 24,957,849 bytes | Byte-identical |
| `context_objects.tsv` | SHA-256 `0fb3d07ef76406a95b832ffd0e16d3fe512ded169c3842fbc581ca223c2ccc76` on both; 1,199,209 bytes | Byte-identical |
| `context_nodes.jsonl` | Checkpoint SHA-256 `f5faa10d145cb3cf137262e7a8194161223f738320e610c20146246418b9988f`, 78,180,177 bytes; rebuild SHA-256 `f8b34a09bd04debfb15f74b9fd8f8c19214ad823587b9d2dfe5e6d922961ea3a`, 78,180,184 bytes | **Not byte-identical; 7-byte size delta; exact differing node/field not yet isolated** |

Therefore the source-to-graph rebuild is confirmed for the same graph dimensions, validity, edges, links, objects and matrices, but the node JSONL is not yet a full byte-for-byte reproduction. The 7-byte discrepancy is retained as an explicit residual and is not described as exact identity.

## Rebuilt artifact

- Main-run artifact: [sh7058-stage4-exact-source-rebuild, ID `16647089876`](https://github.com/ihatealladvertising/EL19A-/actions/runs/49046966013/artifacts/16647089876).
- Artifact ZIP SHA-256 from the accepted PR run: `f9cdd396c5f651de30ab344d90445197b86bada05ecb0f7e46426a364cd94ed8` (same workflow contents; main rerun completed successfully).

## Scope boundaries retained

- MCT-02 remains an explicit unresolved reader/consumer boundary; no result consumer was fabricated.
- Qashqai remains at the supplied direct-reader evidence level; its query, gate and consumer context is not supplied by this build.
- 14ME6B remains helper/layout-only; direct-reader scan is `NOT_REQUESTED`, not zero.
- V6 A2L remains source-local and donor-only, unpaired to the three Stage 4 images; no names, axes, units or scalings were transferred.
- This rebuild does not complete WO90232 or WO90258 and does not replace their broader EL19A consumer/population work.

**Disposition:** Stage 4 has now passed an exact-input source-to-graph rebuild on `main`. WO90284 remains **IN_PROGRESS** for remaining bounded context enrichment and the 7-byte `context_nodes.jsonl` discrepancy. No ROM, LST, calibration XML, Findings, workbook or tuning values were changed.