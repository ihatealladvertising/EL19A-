# Nissan Calibration-Axis Knowledge Graph v1

**Status:** additive, target-pinned evidence graph overlay. Built from existing repository registers; no new ROM/LST census and no calibration XML changes.

## Scope and inputs

- Target: `VERSA f501.bin`, FID `8CMCKRN5`, SH705822N, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Map structure and exact ROM-backed axis vectors: `EVIDENCE/EL19A_AXIS_COMPLETION/map_axis_register_v2.tsv` (blob ef0485aa211bb3949ee72bca8c1cc43cfd529a45).
- Map reader/query/helper relationships: `EVIDENCE/EL19A_AXIS_COMPLETION/map_reader_query_register_v7.tsv` (blob 1802bbc3586c3e67501a94f5326e6e625bbcdcfb).
- Curve reader/query/implicit-grid relationships: `EVIDENCE/EL19A_AXIS_COMPLETION/curve_reader_query_register_v1.tsv` (blob 6a2ea2032718702eaec1923271edb092f62d5a46).
- Supplemental raw-grid reconciliation: `EVIDENCE/EL19A_AXIS_COMPLETION/curve_axis_grid_reconciliation_2026-12-03.tsv` (blob 77961483df86744b7c7ff916c58da18da0c608ea).

## Build result

| Source / graph component | Count |
|---|---:|
| Map axis register rows | 128 |
| Map reader/query rows | 180 |
| Curve reader/query rows | 286 |
| Supplemental curve-grid reconciliation rows | 61 |
| Graph nodes | 843 |
| Graph edges | 1045 |
| Unique ROM-backed axis vectors | 59 |
| Map reader-call nodes | 168 |
| Curve object nodes | 185 |
| Curve reader-call nodes | 286 |
| Unique query-cell nodes | 31 |
| Unique implicit/index-grid nodes | 55 |

## Graph relationships

- Map object → X/Y axis vector → exact target raw values, extent, storage, ordering, reader orientation, shared-use metadata and source references.
- Map object → reader/callsite → query RAM cell(s), helper, query transform, lookup contract and result/consumer boundary.
- Curve object → reader/callsite → runtime query cell and explicit implicit/index grid, including endpoint/clamp behavior.
- Shared axis vectors and shared query RAM cells are represented once and linked from every evidenced consumer; no one-to-one assumption is imposed.

## Confidence and semantic policy

Structural identity, axis-vector identity, query-domain identity, physical conversion and functional role remain separate. A target-side raw query or axis is valid graph content even where the engineering unit is unresolved. Donor symbols, M4R shapes and MR20 exact-payload CFG counterparts are not converted into target proof by this graph. The graph preserves source-only/overlay/excluded rows and unresolved producer/consumer boundaries rather than silently dropping them.

## Known limits and next integration layer

1. This first graph is EL19A-target centric. The 2012 MR20 micro-packets (WO90271–WO90275) contain per-table query RAM, post-call stores and exact donor CFG counterpart rows. Those should be ingested as source-image-local nodes and explicitly typed cross-ROM relationship edges, not flattened into target facts.
2. M4R-712 and M4R-746 A2L axis catalogues must be integrated as two distinct donor sources, with their own A2L/HEX pairing and source hashes; only explicit axis/payload/geometry joins may connect them to target candidates, and every donor fact remains `is_target_proof=false`.
3. The Stage-4 graph already carries query/branch/consumer enrichment for a bounded subset; this overlay does not replace it. Reconcile exact target callsite rows to Stage-4 and preserve WO90232/WO90258 ownership of wider trace populations.
4. No physical labels or unit conversions are inferred from matching shape, address, or donor declaration.

## Reproducibility

The manifest pins all input blob SHAs, target ROM and LST identities, source row denominators and graph counts. Rebuild by parsing the listed TSVs as tab-delimited records and applying stable node/edge IDs defined in the JSONL. The graph is additive and does not modify the V22 XML, target ROM, LST, A2Ls, Findings or existing work-order denominators.
