# SH705x Context Evidence Graph — Stage 4 bounded pilot

**Schema:** `sh705x-context-evidence-graph-v1`  
**Validation:** `102560` nodes / `95744` edges; valid.  
**Boundary:** contextual evidence only; no calibration XML/scaling/name promotion and no global calibration boundary selected.

## Per-image coverage

| Image | Helper objects | Helper readers | Direct candidates | Direct observations (resolved / unresolved) | Audited objects/paths | Supplemental direct objects/readers | Query sources/links | Gates | Consumers | Context matches / unmatched helper readers | CFG function coverage | Direct scan status |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 14ME6B_20180703 | 511 | 642 | NOT_REQUESTED | NOT_REQUESTED | NOT_PROVIDED | NOT_PROVIDED | NOT_PROVIDED | NOT_PROVIDED | NOT_PROVIDED | NOT_PROVIDED | NOT_PROVIDED | NOT_REQUESTED |
| EL19A | 376 | 1074 | NOT_CENSUSED | NOT_CENSUSED | 12/11 | 4/3 | 14/14 | 3 | 6 | 7/1074 (REUSED_TARGET_TRACE_MATRIX) | 217 functions; 1046 calls resolved / 28 unresolved | NOT_CENSUSED_REUSED_AUDITED_TRACES |
| Qashqai_1TRKH1HN6 | 483 | 603 | 1740 | 33547 (8221 / 25326) | NOT_PROVIDED | NOT_PROVIDED | NOT_PROVIDED | NOT_PROVIDED | NOT_PROVIDED | NOT_PROVIDED | NOT_PROVIDED | AVAILABLE |

## Interpretation constraints

- Helper and direct-reader observations remain distinct. Same-start observations are linked only as separate evidence records; they are never merged automatically.
- Qashqai direct-read observations retain their bounded unknown-base/index/CFG denominators. Candidate count is the number of candidate records (not unique base/width groups); one pointer is not a proven object extent. Its supplied 0x08200–0x19260 search envelope is not a global calibration boundary.
- Pairwise exact cross-ROM matches mean only identical raw payload SHA-256, extent, geometry and storage descriptor. Multiple matches can result from repeated payload signatures; this is not a count of unique semantic-equivalence classes.
- EL19A direct-reader coverage is not a new population census: 12 audited WO70090 objects / 11 paths and four supplemental records (WO90203 0x10BAE; WO90280 packed 0x0F316 parent plus two subranges) are imported from closed evidence. WO90258 remains the broader target-reader census owner.
- EL19A's supplied Stage-4 callsite context matrix contains 7 rows and joins exactly 7 of 1074 CFG helper readers. These are exact object+call-PC joins reused from the published WO70079 map-consumer/query registers plus the existing WO90232 exact callsite row; rows retain their individual selector/consumer limitations. The remaining 1067 helper reader observations have no exact row in this supplied context matrix; that is not evidence that no other query/consumer traces exist elsewhere. WO90232/WO90258 remain active owners of wider target work.
- EL19A CFG path coverage remains bounded: function start and call-event truncation/termination counts are retained in per-image_summary.tsv and context_manifest.json. A call event marked BOUNDED_COMPLETE means bounded traversal of that inferred routine; it is not proof of whole-program path completeness.
- EL19A CFG coverage denominator: 217 inferred function candidates; 84 BOUNDED_COMPLETE, 99 PARTIAL_UNSUPPORTED, 32 PARTIAL_TRUNCATED_AND_UNSUPPORTED and 2 TRUNCATED. Of 1,074 call events, 619 are BOUNDED_COMPLETE, 326 TRUNCATED and 129 NOT_REPORTED. The 1,046 resolved / 28 unresolved summary is separate from these path-coverage statuses.
- EL19A CFG termination observations: 7,524 normal returns; 47 unsupported computed jumps; 123 instruction-budget exhaustion; 21 state-budget exhaustion; 423 unresolved-indirect-callee assumed returns; 1,831 untraced-direct-callee assumed returns; and 9,620 untraced-indirect-callee assumed returns. These are scanner termination classifications, not a count of unique high-level execution paths.
- The 4ME6B inherited A2L member is represented as donor XML metadata only: 331 table metadata records, source-local axes and a metadata-only scaling-tag count; no storage-address table declarations, no raw XML bytes or COMPU_METHOD bodies, and zero Stage-4 target joins. It is unpaired to all three pilot images.
- The inherited XML metadata lead references child member `Nissan Definitions/Sentra/4ME6B.xml` (SHA-256 `c4a7ddd1b41e995a8b83d13b3cf3fa706da55287eee6c2cae4d31c5a3bdb3639`) and inherited base `Nissan Definitions/A2L.xml` (SHA-256 `da3c802a95139e4a66987fad19823afce7c3b03182268a968ed73b58e9141311`). Child and base raw archive bytes were not ingested in Stage 4; the source-local metadata index was used.
- The V6 64811000p2_m.a2l / 64810223F121200000.hex pair is recorded as an external donor reference only under WO65212. It is not paired to any Stage-4 image, and the raw A2L was not parsed in this run; no V6 symbols or COMPU_METHODs are linked to target objects.
- 14ME6B has helper/table references only in this pilot; direct-reader coverage is **NOT_REQUESTED**, not zero readers.
- ROM-EA to decoded-offset relations are point mappings only where Stage 3 explicitly records a point. Archive-container offsets do not map to selected member offsets unless a global mapping record proves it.
- Checksum intervals and complement-of-fill regions are layout evidence, not calibration boundaries.
- A2L symbols remain donor-only/unpaired unless an exact source-ROM pairing is independently established. No names, units or COMPU_METHOD conversions are transferred to target objects.
- Query, branch and consumer links are only added from exact callsite/path evidence; missing links remain unresolved rather than inferred from map shape.

## Source and output manifest

Graph nodes: 102560. Graph edges: 95744. Exact cross-ROM payload+extent+geometry+storage pairwise matches: 10372. Same-start unmerged relations: 12 total (3 inferred within this graph; 9 imported from source catalogue). Overlapping bounded spans: 9.

Full raw records and source hashes are in `context_nodes.jsonl`, `context_edges.jsonl` and `context_manifest.json`.

## Exact target-context enrichment

The seven-row callsite matrix and fourteen-row axis/query matrix were regenerated deterministically from the pinned Stage-1 scan and previously published target traces. Six rows reuse WO70079 consumer records MCT-01 through MCT-06; the existing WO90232 AEE4C callsite row is retained. Every row pins the target ROM SHA-256 and Stage-16 LST SHA-256.

- Callsite matrix SHA-256: `ccf1d42203b5b54b330ee1d495bc2f3739c30ab4636788ad9c9f61d2f98c22bd`.
- Axis/query matrix SHA-256: `058f9547eabcb919480f3397d2a4592ff9231bd7f8d28f92e950b7094bee2b47`.
- Published source evidence: WO70079 map-consumer TSV Git blob `41e5a68e2391f990c5ac6ca6323b9c227121d58c`; WO70079 map reader/query TSV Git blob `1830cf391e0757a5686b7fe1185c7827dccfed57`.
- Exact EL19A context: 7 of 1,074 CFG helper-reader observations matched this supplied matrix; 1,067 unmatched here are not a global no-trace claim. Query sources/links: 14/14. Branch/gates: 3. First consumers: 6.
- MCT-02 has no established downstream consumer in its bounded trace. It remains an explicit unresolved-reader-boundary node, not a consumer edge.
- WO90232 / WO90258 remain the active owners of the broader EL19A query/consumer denominator. No re-trace or edits to those WOs occurred.

## Current output and reproducibility boundary

The deterministic local rebuild produced 102,560 graph nodes and 95,744 edges, with zero validator errors. The 13 focused graph tests pass. The seven graph output files and build sources have been bundled for review; the local bundle SHA-256 is `1dd227b534bf35c37a6dc8b76571e4d41595e63119e118816e9b66f45c06fa75`.

This checkpoint report is committed to `main`. The generated graph bundle and Stage-4 implementation/matrix-builder source have **not yet been integrated as repository files or rerun through a new main-branch workflow**. The A2L relational parser is available in the repository, but the V6 raw A2L has not yet been parsed into this local graph run; its independently paired HEX remains external to all three Stage-4 images. Therefore this is a bounded Stage-4 validation checkpoint, not WO90284 completion.

## Package hash correction — 2026-12-12

The review ZIP was rebuilt after correcting the optional A2L reporting branch. The prior bundle hash in the initial checkpoint paragraph is superseded by **SHA-256 `73b7e14c6608097fb2080240b0d90a2ba38aabf524b7a6ed67923b69c3aea84c`**. The rebuilt bundle includes the latest graph source, 13-test suite, matrix generator, exact matrices and the previously validated graph outputs. Focused tests pass 13/13; both generated matrices compare byte-for-byte with the pinned copies. The graph output itself remains the no-raw-A2L run described above.
