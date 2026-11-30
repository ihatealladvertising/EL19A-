# EL19A — Auto-Generated Work-Order Ownership Dashboard

> **Do not hand-edit this view.** Generated deterministically from `CONTROL/WO*.md` and `CONTROL/registry_pins.json` by `tools/wo_registry.py`.

- **Repository:** `ihatealladvertising/EL19A-` · **Authority branch:** `main`
- **Current Workbook:** `WORKBOOK/EL19A_Master_Reverse_Engineering_Workbook_V58_WO65114_ThinReferenceCloseout_2026-11-21.xlsx` (149 sheets)
- **XML Baseline:** `public/assets/aistudio/EL19A_merged_definition_v3_08a300db.xml` + `EL19A_ignition_decoded_fragment_33ea8e67.xml`
- **Catalog Staging:** `CALIBRATIONS/discovered_tables_catalog.csv`
- **Parsed Records:** `864` total (`70` structured v4, `794` legacy)

## Lane Allocation (Zero-Collision Prefixes)

| Lane | ID Range | Highest Used | Next Free | Session Assignment |
|---|---|---|---|---|
| `git-1` | `WO65200`–`WO69999` | `WO66051` | `WO66052` | Primary Git IDE / coordinator worker lane |
| `aistudio` | `WO70000`–`WO79999` | `WO70098` | `WO70099` | Stateless AI Studio container lane (no local .git; disjoint files only) |
| `git-2` | `WO80000`–`WO89999` | — | `WO80000` | Secondary Git IDE / parallel external worker lane |
| `reserve` | `WO90000`–`WO99999` | `WO90006` | `WO90007` | Reserved synthesis / coordinator batch lane |

## Active Claims & Lease Health

| WO | Lane | Priority | Owner | Claimed At | Lease Health | Target Scope |
|---|---|---|---|---|---|---|
| [WO90000](WO90000.md) | `reserve` | P1 | `chatgpt-coordinator` | `2026-11-30T14:16:24Z` | OK (0.3h / 24h) | `repo:lib/romtool/processors/sh705x.py`, `repo:tools/reader_trace_static_flow_adapter.py`, `repo:tools/reader_trace_graph.py`, `repo:tests/test_reader_trace_v02.py`, `tool:cfg-exact-call-state-snapshots`, `control:wo90000` |

## Target Scope Lock Table

| Canonical Scope Lock | Held By | Owner | Lane |
|---|---|---|---|
| `control:wo90000` | [WO90000](WO90000.md) | `chatgpt-coordinator` | `reserve` |
| `repo:lib/romtool/processors/sh705x.py` | [WO90000](WO90000.md) | `chatgpt-coordinator` | `reserve` |
| `repo:tests/test_reader_trace_v02.py` | [WO90000](WO90000.md) | `chatgpt-coordinator` | `reserve` |
| `repo:tools/reader_trace_graph.py` | [WO90000](WO90000.md) | `chatgpt-coordinator` | `reserve` |
| `repo:tools/reader_trace_static_flow_adapter.py` | [WO90000](WO90000.md) | `chatgpt-coordinator` | `reserve` |
| `tool:cfg-exact-call-state-snapshots` | [WO90000](WO90000.md) | `chatgpt-coordinator` | `reserve` |

## Structured Queue & Dependency Unblocking

The lifecycle value in `WO_META.status` is distinct from the effective dependency state. `RESERVED` plus all dependencies `CLOSED` is **READY**; do not treat `RESERVED` as unavailable. This inventory shows every queued owner; execution order still comes from the current worker FIFO in `active_work_orders.md`.

| WO | Lane | Owner | Declared Lifecycle | Effective State | Priority | Depends On | Title |
|---|---|---|---|---|---|---|---|
| [WO70077](WO70077.md) | `aistudio` | `aistudio-sh705x-worker1` | `RESERVED` | WAITING_DEPS | P3 | `WO70074`, `WO70075`, `WO70076` | Design the optional AI advisory and local-model integration boundary |
| [WO70095](WO70095.md) | `aistudio` | `aistudio-sh705x-worker1` | `RESERVED` | WAITING_DEPS | P2 | `WO70089`, `WO70090`, `WO70091`, `WO70092`, `WO70093`, `WO70094` | Separate diagnostic, monitor, configuration and non-calibration ROM objects |
| [WO70096](WO70096.md) | `aistudio` | `aistudio-sh705x-worker1` | `RESERVED` | WAITING_DEPS | P1 | `WO70031`, `WO70051`, `WO70078`, `WO70079`, `WO70080`, `WO70081`, `WO70083`, `WO70087`, `WO70089`, `WO70090`, `WO70091`, `WO70092`, `WO70093`, `WO70094`, `WO70095` | Reconcile the unified EL19A calibration-object inventory and coverage boundary |
| [WO70073](WO70073.md) | `aistudio` | `aistudio-sh705x-worker2` | `RESERVED` | WAITING_DEPS | P2 | `WO70006`, `WO70058`, `WO70059`, `WO70065`, `WO70067`, `WO70072`, `WO70071` | Implement deterministic EL19A 1.0 build and provenance manifest |
| [WO70075](WO70075.md) | `aistudio` | `aistudio-sh705x-worker2` | `RESERVED` | WAITING_DEPS | P2 | `WO70073`, `WO70059`, `WO70067`, `WO70074` | Implement the deterministic evidence-gap analyzer and draft-WO generator |
| [WO70076](WO70076.md) | `aistudio` | `aistudio-sh705x-worker2` | `RESERVED` | WAITING_DEPS | P3 | `WO70075`, `WO70055`, `WO70058`, `WO70059`, `WO70067`, `WO70069` | Implement hash-validated optional evidence providers for the SH705x workbench |
| [WO70090](WO70090.md) | `aistudio` | `aistudio-sh705x-worker2` | `RESERVED` | WAITING_DEPS | P1 | `WO70071`, `WO70076`, `WO70089` | Trace direct-indexed calibration arrays, matrices and descriptor banks |
| [WO70091](WO70091.md) | `aistudio` | `aistudio-sh705x-worker2` | `RESERVED` | WAITING_DEPS | P1 | `WO70090` | Recover complete extents for scalar and non-helper one-dimensional calibration candidates |
| [WO70092](WO70092.md) | `aistudio` | `aistudio-sh705x-worker2` | `RESERVED` | WAITING_DEPS | P1 | `WO70071`, `WO70091` | Resolve bounded computed and indirect calibration access paths |
| [WO70093](WO70093.md) | `aistudio` | `aistudio-sh705x-worker3` | `RESERVED` | WAITING_DEPS | P1 | `WO70087`, `WO70089`, `WO70090` | Reconcile MR18DE transmission and mode-selected calibration banks |
| [WO70094](WO70094.md) | `aistudio` | `aistudio-sh705x-worker3` | `RESERVED` | WAITING_DEPS | P1 | `WO70090`, `WO70091`, `WO70093` | Build the target-linked MR20DE, M4R and Nissan A2L symbol crosswalk |
| [WO70097](WO70097.md) | `aistudio` | `aistudio-sh705x-worker3` | `RESERVED` | WAITING_DEPS | P1 | `WO70081`, `WO65183`, `WO70050`, `WO70061`, `WO70094` | Resolve the third-mode QDSPT curve and its relationship to the EL19A basic-value branches |
| [WO70098](WO70098.md) | `aistudio` | `aistudio-sh705x-worker3` | `RESERVED` | WAITING_DEPS | P1 | `WO70031`, `WO70078`, `WO70079`, `WO70080`, `WO70081`, `WO70084`, `WO70085`, `WO70086`, `WO70087`, `WO70088`, `WO70093`, `WO70094`, `WO70097` | Publish EL19A 1.3 with completed axis/query provenance and object-level confidence |
| [WO90001](WO90001.md) | `reserve` | `chatgpt-coordinator` | `RESERVED` | WAITING_DEPS | P1 | `WO90000` | Add typed RAM read/write provenance and bounded value origins |
| [WO90002](WO90002.md) | `reserve` | `chatgpt-coordinator` | `RESERVED` | WAITING_DEPS | P1 | `WO90001`, `WO70089` | Build reproducible production trace batches and exact INDEX joins |
| [WO90003](WO90003.md) | `reserve` | `chatgpt-coordinator` | `RESERVED` | WAITING_DEPS | P2 | `WO90000`, `WO70082`, `WO70089` | Enrich MR18 Nissan code lineage with typed function-profile evidence |
| [WO90004](WO90004.md) | `reserve` | `chatgpt-coordinator` | `RESERVED` | WAITING_DEPS | P2 | `WO90003`, `WO70046`, `WO70094` | Build dense A2L function anchors and bracketed local reference evidence |
| [WO90005](WO90005.md) | `reserve` | `chatgpt-coordinator` | `RESERVED` | WAITING_DEPS | P1 | `WO90002`, `WO90004`, `WO70091`, `WO70094` | Verify target arithmetic against donor COMPU_METHOD conversions |
| [WO90006](WO90006.md) | `reserve` | `chatgpt-coordinator` | `RESERVED` | WAITING_DEPS | P1 | `WO90002`, `WO90005`, `WO70082`, `WO70091`, `WO70094` | Extend Stage 3 ranking and evidence-gated 1D XML preview |

## Recent Closed Structured Work Orders

| WO | Lane | Priority | Owner | Closed/Claimed Timestamp | Title |
|---|---|---|---|---|---|
| [WO70089](WO70089.md) | `aistudio` | P1 | `aistudio-sh705x-worker1` | `2026-11-30T02:34:53Z` | Build the EL19A calibration access-pattern coverage matrix |
| [WO70088](WO70088.md) | `aistudio` | P1 | `aistudio-sh705x-worker2` | `2026-11-29T22:56:43Z` | Trace first consumers for selected non-ignition EL19A map families |
| [WO70087](WO70087.md) | `aistudio` | P1 | `aistudio-sh705x-worker3` | `2026-11-30T01:20:00Z` | Publish EL19A 1.2 with a provisional ignition-map family and object confidence metadata |
| [WO70086](WO70086.md) | `aistudio` | P1 | `aistudio-sh705x-worker2` | `2026-11-30T02:40:00Z` | Trace EL19A ignition-family result-byte, bit-7 and first-consumer semantics |
| [WO70085](WO70085.md) | `aistudio` | P1 | `aistudio-sh705x-worker2` | `2026-11-30T01:05:00Z` | Trace EL19A ignition-family X/Y query producers and lookup domains |
| [WO70084](WO70084.md) | `aistudio` | P1 | `aistudio-sh705x-worker2` | `2026-11-30T00:20:00Z` | Trace EL19A ignition-family map-pointer callers and runtime selection |
| [WO70083](WO70083.md) | `aistudio` | P1 | `aistudio-sh705x-worker1` | `2026-11-29T21:19:28Z` | Build an axis-reconciled EL19A 1.1 RomRaider definition candidate |
| [WO70082](WO70082.md) | `aistudio` | P1 | `aistudio-el19a-coordinator` | `2026-11-29T17:24:59Z` | Complete Stage 3's 541-image XML payload bridge and unified EL19A lead batch |
| [WO70081](WO70081.md) | `aistudio` | P1 | `aistudio-el19a-coordinator` | `2026-11-30T04:04:00Z` | Complete reader, query-domain and supported physical-axis evidence for the deferred 185 EL19A curves |
| [WO70080](WO70080.md) | `aistudio` | P1 | `aistudio-el19a-coordinator` | `2026-11-30T02:40:00Z` | Reconcile the exact deferred 185 EL19A one-axis curves and their stored axes |
| [WO70079](WO70079.md) | `aistudio` | P1 | `aistudio-el19a-coordinator` | `2026-11-30T02:22:00Z` | Complete unresolved EL19A map reader, query-domain and physical-axis classification |
| [WO70078](WO70078.md) | `aistudio` | P1 | `aistudio-el19a-coordinator` | `2026-11-29T18:29:55Z` | Reconcile every target EL19A map against the ROM and X/Y axis-link inventory |
| [WO70074](WO70074.md) | `aistudio` | P2 | `aistudio-sh705x-worker1` | `2026-11-29T22:50:46Z` | Specify a deterministic evidence-gap and investigation work-order generator |
| [WO70072](WO70072.md) | `aistudio` | P2 | `aistudio-sh705x-worker1` | `2026-11-29T22:19:25Z` | Specify deterministic EL19A 1.0 definition provenance and build manifest |
| [WO70071](WO70071.md) | `aistudio` | P1 | `aistudio-sh705x-worker2` | `2026-11-30T12:53:00Z` | Implement Reader Trace v0.2 bounded CFG and per-call state propagation |
| [WO70070](WO70070.md) | `aistudio` | P1 | `aistudio-sh705x-worker1` | `2026-11-29T22:08:15Z` | Specify Reader Trace v0.2 control-flow and per-call provenance |
| [WO70069](WO70069.md) | `aistudio` | P2 | `aistudio-sh705x-worker1` | `2026-11-29T21:53:19Z` | Extract the SH705x processor backend and Nissan ECU profiles |
| [WO70068](WO70068.md) | `aistudio` | P2 | `aistudio-sh705x-worker2` | `2026-11-30T12:40:00Z` | Retire duplicate A2L parsers and the matcher fixed-buffer ROM loader |
| [WO70067](WO70067.md) | `aistudio` | P1 | `aistudio-sh705x-worker1` | `2026-11-29T21:35:47Z` | Implement the R1 synthetic regression foundation for canonical SH705x data contracts |
| [WO70066](WO70066.md) | `aistudio` | P1 | `aistudio-sh705x-worker1` | `2026-11-29T07:18:18Z` | Specify the remaining R1 synthetic regression matrix for canonical SH705x modules |
| [WO70065](WO70065.md) | `aistudio` | P1 | `aistudio-sh705x-worker1` | `2026-11-29T07:03:44Z` | Prove or bound the EL19A file-offset versus ROM-effective-address domain |
| [WO70064](WO70064.md) | `aistudio` | P3 | `aistudio-workbench-worker2` | `2026-11-29T12:40:00Z` | Refactor workbench command boundaries after regression hardening |
| [WO70063](WO70063.md) | `aistudio` | P2 | `aistudio-workbench-worker2` | `2026-11-29T07:48:37Z` | Build a non-destructive legacy work-order metadata sidecar |
| [WO70062](WO70062.md) | `aistudio` | P2 | `aistudio-workbench-design-worker1` | `2026-11-29T06:52:40Z` | Audit safe structured-metadata backfill for legacy work orders |
| [WO70061](WO70061.md) | `aistudio` | P1 | `aistudio-workbench-worker2` | `2026-11-29T12:10:00Z` | Implement multi-donor scalar alignment and duplicate safeguards |
