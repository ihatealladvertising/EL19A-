# EL19A — Live Work-Order Register

**Operational authority:** this file is the sole source of active assignments, FIFO order and lifecycle direction for Worker 1, Worker 2, Worker 3 and the coordinator reserve lane.
**Repository:** ihatealladvertising/EL19A- · **Authority branch:** main
**Full pre-repair history:** active_work_orders_history_2026-11-30.md. The archive is historical and is not a queue.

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
