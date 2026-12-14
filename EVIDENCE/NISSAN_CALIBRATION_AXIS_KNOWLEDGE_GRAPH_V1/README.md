# Nissan Calibration-Axis Knowledge Graph v1.1

**Status:** additive, target-pinned evidence graph overlay. Built from existing repository registers; no new ROM/LST census and no calibration XML changes.

## Scope and pinned inputs

- Target: `VERSA f501.bin`, FID `8CMCKRN5`, SH705822N, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Map axes: `EVIDENCE/EL19A_AXIS_COMPLETION/map_axis_register_v2.tsv` (ef0485aa211bb3949ee72bca8c1cc43cfd529a45).
- Map reader/query contracts: `EVIDENCE/EL19A_AXIS_COMPLETION/map_reader_query_register_v7.tsv` (1802bbc3586c3e67501a94f5326e6e625bbcdcfb).
- Curve reader/query contracts: `EVIDENCE/EL19A_AXIS_COMPLETION/curve_reader_query_register_v1.tsv` (6a2ea2032718702eaec1923271edb092f62d5a46).
- Corrected raw query-grid reconciliation: `EVIDENCE/EL19A_AXIS_COMPLETION/curve_axis_grid_reconciliation_2026-12-03.tsv` (77961483df86744b7c7ff916c58da18da0c608ea).

## Build counts

| Component | Count |
|---|---:|
| Map axis rows | 128 |
| Map reader/query rows | 180 |
| Curve reader/query rows | 286 |
| Corrected curve-grid rows | 61 |
| Graph nodes | 1108 |
| Graph edges | 1759 |
| Unique ROM-backed map-axis vectors | 59 |
| Map reader-call nodes | 168 |
| Curve objects | 185 |
| Curve reader-call nodes | 286 |
| Unique query RAM cells | 31 |
| Static-axis reference nodes (IDs only) | 8 |
| Map objects keyed by source map ID | 64 |
| Reader-only map candidates without a map-axis-register row | 0 |
| Corrected raw query-grid nodes | 61 |
| Exact reader-to-grid links | 72 |
| Curve ROM-axis vector nodes | 59 |
| M4R donor AXIS_PTS candidate nodes | 6 |
| Resolved curve-axis reference-to-vector links | 147 |
| M4R donor AXIS_PTS declarations represented in crosswalk source | 574 (6 lead nodes / 10 candidate edges explicitly materialized) |
| Dangling graph edges after readback validation | 0 |

## What the graph joins

- Map object → X/Y ROM axis vector, including exact raw values, width, signedness, byte order, extent, ordering, reader orientation, shared usage and evidence references.
- Map object → target reader/callsite → query RAM cell(s), helper, query transform, lookup contract and bounded result/consumer information.
- Curve object → reader/callsite → query RAM/register argument and explicit static-axis reference.
- Curve object and matching reader rows → corrected raw query-grid nodes from the curve-grid reconciliation. **Static record IDs are kept as references, not mistaken for the raw breakpoint values.** Grid links require matching curve row ID or call PC.

## Evidence and promotion rules

Structure, ROM axis identity, runtime query identity, physical conversion and semantic role remain separate. Raw query coordinates are valid graph facts even where engineering units are unknown. Shared query cells/vectors are represented once and connected to every source-supported consumer. Donor names, M4R curves and MR20 counterpart rows do not become target proof by virtue of this graph. Unresolved producers, consumers and physical roles remain explicit.

## Next layer

1. Continue packet-by-packet ingestion of the remaining 98 WO90271–WO90275 micro-packets as per-image MR18/MR20 CFG reader/call nodes and donor-only correspondence edges. Keep each donor ROM identity and address space separate; donor rows retain `is_target_proof=false`.
2. Expand the source-pinned M4R-712 and M4R-746 catalogue only where a candidate adds value; keep both source states separate and all matches donor-only.
3. Reconcile target callsite/query/consumer edges with Stage-4 and active WO90232/WO90258 evidence without duplicating their populations.

This graph is an axis/query overlay, not a replacement for the broader Stage-4 context graph or a calibration XML release.


## WO90271 packet 1/42 ingestion

- Source: uploaded `el19a-reorg-and-packets.zip` SHA-256 `0ad04656cf0da4c89f1577b6503b144ae8fe754a5f4d8f8136362bbfbeb368e1`; packet SHA-256 `19769b2abefba979ca69cdebc195b1c96f2cf63ad6806df6a0362da4beaa39a7`.
- Ingested 6 target table placements and 44 donor CFG call rows, consolidated to 28 unique donor reader-call nodes across eight donor ROM labels. Donor ROM hashes were not included in this packet and remain unjoined; all donor nodes and edges are explicitly non-target-proof.
- Target query linkage confirms `0x0AB62` and `0x0AB72` both query `FFFF85A4`; their target post-call stores differ (`FFFF2B4B` vs `FFFF2BF7`). The same donor callsite families recur for both target objects. The graph preserves both target placements and shared donor call nodes without merging the tables.
- `0x0C0D6` is recorded with query argument `extu.w(arg_R5)`; no RAM source or physical axis meaning is inferred from that expression alone.
- Packet index denominator: 99 total packets. Packet-by-packet intake remains staged; 98 packets remain un-ingested in this graph layer.


## Map identity normalization correction

The first graph pass keyed map objects by formatted address strings and consequently split identical objects into apparent structural and reader-only nodes. This was a formatting mismatch: `map_axis_register_v2` and `map_reader_query_register_v7` use different zero-padding conventions. The graph is now keyed by source `map_id`, with addresses retained as attributes. Exact join result: **64 structural map IDs / 64 reader map IDs / all 180 reader rows linked / zero reader-only map candidates**. There are 58 unique map start addresses for those 64 map IDs, so the graph preserves multiple source map identities at shared addresses rather than collapsing them. This correction supersedes the initial 58+50 node count in the first checkpoint.


## Structural pair discovered from WO90271 packet 1

`MAP-AB62` (`0x0AB62`) and `MAP-AB72` (`0x0AB72`) are retained as **two distinct map objects**, but the target register shows:

- Both are 4×4 UBYTE / 16-byte objects with the same verified target payload SHA-256: `fc748890f384f6580d98ec165be97c1035444ca3cb4f3c6b68f2fc404d98b9c2`.
- Their ROM extents are adjacent: `[0x0AB62,0x0AB72)` and `[0x0AB72,0x0AB82)`.
- Both link to the same registered raw axis vectors: `V-ROM-0F552-1-4 = [0,23,40,45]` and `V-ROM-0F54E-1-4 = [0,44,70,80]`. These are raw breakpoint values; the map-register orientation is not independently reasserted in the reader-query register, and no physical units are promoted.
- Packet 1 reports `FFFF85A4` for both maps, with distinct target stores `FFFF2B4B@0x6E708` and `FFFF2BF7@0x6E6C2`. This RAM association is packet-level; the map reader-query register still describes the caller query source as unresolved. The graph does not assert that `FFFF85A4` is the immediate argument at the ROM-axis search boundary.
- The two packet records share **16 donor CFG callsite nodes** across their counterpart lists. Those are source-local donor relationships; all remain non-target-proof.

The graph adds a `byte_identical_adjacent_table_pair` relationship node and preserves both table objects, their separate reader PCs/stores, and the shared donor callsite family. This is structural evidence, not proof that the two tables have identical control roles.


## Bulk packet intake (99/99 packets — WO90284)

- Automated ingestion via `tools/ingest_wo90284_packets.py` across **99/99** micro-packets (`WO90271`-`WO90275`).
- Preserved `packet:wo90271:01` verbatim; added **0** remaining micro-packet subgraphs (**249** packet-table placements across **214** unique EL19A V22 tables).
- Consolidated **2527** unique donor SH-2 CFG reader-call nodes across **9** donor ROM labels (`3HN8A, 4ME6B, 8W83B, 9AH3E, 9SA1A, BB13D, EL13A, EM43A, Qashqai`). All donor nodes and edges enforce `is_target_proof=false` and `semantic_equivalence_asserted=false`.
- Readback validation: **8002 nodes / 17942 edges / 0 duplicate IDs / 0 dangling edges / 0 donor-proof violations**.
- Exported `UNRESOLVED_ADJUDICATION_QUEUE_V1.tsv` & `.md`: **90** queued surfaces (**15** `EL19A != EL13A` raw-axis roots, **28** differing unresolved-query tables, **47** non-constant unresolved-query tables).
