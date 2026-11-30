# EL19A — Live Work-Order Register

**Operational authority:** this file is the sole source of active assignments, FIFO order and lifecycle direction for Worker 1, Worker 2, Worker 3 and the coordinator reserve lane.
**Repository:** ihatealladvertising/EL19A- · **Authority branch:** main
**Full pre-repair history:** active_work_orders_history_2026-11-30.md. The archive is historical and is not a queue.
**Simple dispatch:** first READY item in each owned FIFO; RESERVED is normal; BLOCKED never self-unblocks. Workers resolve routine issues themselves. ChatGPT is involved only for research/work-order generation or an unresolvable exception.

## Current programme direction

The project has two co-equal deliverables: a usable, progressively more tuneable EL19A / MR18DE MT RomRaider definition and a reusable, read-only SH705x ROM engineering toolkit. Continue definition progress using target-backed structure and clearly labelled raw/provisional objects; incomplete physical semantics alone do not block a structurally valid incremental release. Never transfer donor names, units, axes or conversions into EL19A without target evidence.

DTC/CID/diagnostic/immobilizer isolation remains outside the current definition release scope. The 185 deferred one-axis curves remain on their separately registered evidence path and are not automatically added to the XML.

## The only live FIFO definition

Edit this JSON block to add, remove, transfer or reorder an active assignment. Each queued WO must have structured WO_META whose owner and lane match the queue. Dependencies live in the WO depends_on field and must reference an existing work order. Do not maintain a second queue in prose, archives or publication ledgers.

<!-- WO_QUEUE_DATA_START -->
{
  "schema": "wo-queue-v1",
  "queues": [
    {
      "slot": "Worker 1",
      "owner": "aistudio-sh705x-worker1",
      "lane": "aistudio",
      "work_orders": [
        "WO70077",
        "WO70095",
        "WO70096"
      ]
    },
    {
      "slot": "Worker 2",
      "owner": "aistudio-sh705x-worker2",
      "lane": "aistudio",
      "work_orders": [
        "WO70073",
        "WO70075",
        "WO70076",
        "WO70090",
        "WO70091",
        "WO70092"
      ]
    },
    {
      "slot": "Worker 3",
      "owner": "aistudio-sh705x-worker3",
      "lane": "aistudio",
      "work_orders": [
        "WO70093",
        "WO70094",
        "WO70097",
        "WO70098"
      ]
    },
    {
      "slot": "Coordinator reserve",
      "owner": "chatgpt-coordinator",
      "lane": "reserve",
      "work_orders": [
        "WO90002",
        "WO90003",
        "WO90004",
        "WO90005",
        "WO90006"
      ]
    }
  ]
}
<!-- WO_QUEUE_DATA_END -->

## Generated live dashboard

The following dashboard is rebuilt from the FIFO block and current WO metadata. Do not hand-edit the generated section.

<!-- WO_AUTO_DASHBOARD_START -->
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

_No active CLAIMED work orders._

## Target Scope Lock Table

_No active hex/key scope locks held._

## Exception Watch

| WO | Owner | Lane | Priority |
|---|---|---|---|
| [WO70006](WO70006.md) | Worker 3 | aistudio | P1 |

## Worker FIFO Queues & Dependency Readiness

ASSIGNED DEPTH: 18 · READY: 2 · ACTIVE: 0 · WAITING_DEPS: 16 · BLOCKED: 0 · MISSING_DEPS: 0

| Slot | Owner | Lane | Depth | READY | ACTIVE | WAITING_DEPS | BLOCKED | MISSING_DEPS | Next runnable |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| Worker 1 | aistudio-sh705x-worker1 | aistudio | **3** | 0 | 0 | 3 | 0 | 0 | none |
| Worker 2 | aistudio-sh705x-worker2 | aistudio | **6** | 0 | 0 | 6 | 0 | 0 | none |
| Worker 3 | aistudio-sh705x-worker3 | aistudio | **4** | 0 | 0 | 4 | 0 | 0 | none |
| Coordinator reserve | chatgpt-coordinator | reserve | **5** | 2 | 0 | 3 | 0 | 0 | WO90002 (position 1) |

Depth counts assigned non-closed WOs. READY is claimable now; WAITING_DEPS awaits prerequisites; BLOCKED is an explicit stop and never auto-unblocks. A worker may clear a resolved blocker by returning the WO to RESERVED; dependencies then determine readiness. The first READY item in FIFO order is next.

### FIFO detail

| Slot | Position | WO | Lifecycle | Effective state | Exact blockers | Title |
|---|---:|---|---|---|---|---|
| Worker 1 | 1 | [WO70077](WO70077.md) | RESERVED | WAITING_DEPS | WO70075 (RESERVED), WO70076 (RESERVED) | Design the optional AI advisory and local-model integration boundary |
| Worker 1 | 2 | [WO70095](WO70095.md) | RESERVED | WAITING_DEPS | WO70090 (RESERVED), WO70091 (RESERVED), WO70092 (RESERVED), WO70093 (RESERVED), WO70094 (RESERVED) | Separate diagnostic, monitor, configuration and non-calibration ROM objects |
| Worker 1 | 3 | [WO70096](WO70096.md) | RESERVED | WAITING_DEPS | WO70090 (RESERVED), WO70091 (RESERVED), WO70092 (RESERVED), WO70093 (RESERVED), WO70094 (RESERVED), WO70095 (RESERVED) | Reconcile the unified EL19A calibration-object inventory and coverage boundary |
| Worker 2 | 1 | [WO70073](WO70073.md) | RESERVED | WAITING_DEPS | WO70006 (BLOCKED) | Implement deterministic EL19A 1.0 build and provenance manifest |
| Worker 2 | 2 | [WO70075](WO70075.md) | RESERVED | WAITING_DEPS | WO70073 (RESERVED) | Implement the deterministic evidence-gap analyzer and draft-WO generator |
| Worker 2 | 3 | [WO70076](WO70076.md) | RESERVED | WAITING_DEPS | WO70075 (RESERVED) | Implement hash-validated optional evidence providers for the SH705x workbench |
| Worker 2 | 4 | [WO70090](WO70090.md) | RESERVED | WAITING_DEPS | WO70076 (RESERVED) | Trace direct-indexed calibration arrays, matrices and descriptor banks |
| Worker 2 | 5 | [WO70091](WO70091.md) | RESERVED | WAITING_DEPS | WO70090 (RESERVED) | Recover complete extents for scalar and non-helper one-dimensional calibration candidates |
| Worker 2 | 6 | [WO70092](WO70092.md) | RESERVED | WAITING_DEPS | WO70091 (RESERVED) | Resolve bounded computed and indirect calibration access paths |
| Worker 3 | 1 | [WO70093](WO70093.md) | RESERVED | WAITING_DEPS | WO70090 (RESERVED) | Reconcile MR18DE transmission and mode-selected calibration banks |
| Worker 3 | 2 | [WO70094](WO70094.md) | RESERVED | WAITING_DEPS | WO70090 (RESERVED), WO70091 (RESERVED), WO70093 (RESERVED) | Build the target-linked MR20DE, M4R and Nissan A2L symbol crosswalk |
| Worker 3 | 3 | [WO70097](WO70097.md) | RESERVED | WAITING_DEPS | WO70094 (RESERVED) | Resolve the third-mode QDSPT curve and its relationship to the EL19A basic-value branches |
| Worker 3 | 4 | [WO70098](WO70098.md) | RESERVED | WAITING_DEPS | WO70093 (RESERVED), WO70094 (RESERVED), WO70097 (RESERVED) | Publish EL19A 1.3 with completed axis/query provenance and object-level confidence |
| Coordinator reserve | 1 | [WO90002](WO90002.md) | RESERVED | READY | — | Build reproducible production trace batches and exact INDEX joins |
| Coordinator reserve | 2 | [WO90003](WO90003.md) | RESERVED | READY | — | Enrich MR18 Nissan code lineage with typed function-profile evidence |
| Coordinator reserve | 3 | [WO90004](WO90004.md) | RESERVED | WAITING_DEPS | WO90003 (RESERVED), WO70094 (RESERVED) | Build dense A2L function anchors and bracketed local reference evidence |
| Coordinator reserve | 4 | [WO90005](WO90005.md) | RESERVED | WAITING_DEPS | WO90002 (RESERVED), WO90004 (RESERVED), WO70091 (RESERVED), WO70094 (RESERVED) | Verify target arithmetic against donor COMPU_METHOD conversions |
| Coordinator reserve | 5 | [WO90006](WO90006.md) | RESERVED | WAITING_DEPS | WO90002 (RESERVED), WO90005 (RESERVED), WO70091 (RESERVED), WO70094 (RESERVED) | Extend Stage 3 ranking and evidence-gated 1D XML preview |

## Recent Closed Structured Work Orders

Showing the newest 25 of 52 CLOSED structured WOs, ordered by WO number. Older reports remain available at CONTROL/WO<ID>.md; they are not missing from the registry.
| WO | Lane | Priority | Owner | Closed/Claimed Timestamp | Title |
|---|---|---|---|---|---|
| [WO90001](WO90001.md) | `reserve` | P1 | `chatgpt-coordinator` | `2026-11-30T14:39:27Z` | Add typed RAM read/write provenance and bounded value origins |
| [WO90000](WO90000.md) | `reserve` | P1 | `chatgpt-coordinator` | `2026-11-30T14:16:24Z` | Implement exact per-call SH-2 call-state snapshots and branch alternatives |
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
<!-- WO_AUTO_DASHBOARD_END -->

## Dispatch rules

1. Read this file's FIFO block and the generated effective-state view. Select the earliest READY WO owned by your slot; skip earlier WAITING_DEPS items when a later independent READY item exists.
2. RESERVED is the normal unclaimed lifecycle state. READY is an effective dependency state, not a metadata status.
3. Depth is the number of WOs assigned to a FIFO. READY is the number claimable now. Depth greater than zero with READY equal to zero means blocked work remains; it does not mean the queue is empty.
4. A missing dependency is a validation error and is displayed as MISSING_DEPS. Do not silently treat a missing reference as an ordinary wait.
5. Execute one investigation at a time per slot. Follow WORKER_PROTOCOL.md, including artifact-first closeout and Findings disposition. Worker 2 executes only assigned WOs; Workers 1 and 3 may create fully specified tasks for Worker 2.
6. Do not change another lane's owner, lifecycle or FIFO except through the explicit user-directed transfer procedure.

## Required references

- Worker execution protocol: WORKER_PROTOCOL.md
- Definition progress policy: DEFINITION_PROGRESS_POLICY.md
- Integration procedure and gate: INTEGRATION_PROCEDURE.md
- Current integration gate: INTEGRATION_STATUS.md
- Coordinator-owned semantic bridge WOs: WO90000.md onward
- Current generated status index: WO_LIVE_INDEX.md
