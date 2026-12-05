# EL19A — Live Work-Order Register

**Operational authority:** this file is the sole source of active assignments, FIFO order and lifecycle direction for Worker 1, Worker 2 and Worker 3. There is no active coordinator-reserve queue.
**Repository:** ihatealladvertising/EL19A- · **Authority branch:** main
**Full pre-repair history:** active_work_orders_history_2026-11-30.md. The archive is historical and is not a queue.
**Simple dispatch:** follow your owned FIFO and start the next useful assigned WO whose genuine prerequisites are available. The dashboard/registry is not a dispatch gate. Workers resolve routine issues themselves and continue independent work when one task is blocked.

## Current programme direction

The project has two co-equal deliverables: a usable, progressively more tuneable EL19A / MR18DE MT RomRaider definition and a reusable, read-only SH705x ROM engineering toolkit. Continue definition progress using target-backed structure and clearly labelled raw/provisional objects; incomplete physical semantics alone do not block a structurally valid incremental release. Never transfer donor names, units, axes or conversions into EL19A without target evidence. The additive cross-ROM calibration-intelligence workstream is governed by `CONTROL/CROSS_ROM_CALIBRATION_INTELLIGENCE_PLAN.md`; it reuses the existing v1.0 data model, family index and evidence providers and does not gate EL19A definition releases.

DTC/CID/diagnostic/immobilizer isolation remains outside the current definition release scope. The 185 deferred one-axis curves remain on their separately registered evidence path and are not automatically added to the XML.

## The only live FIFO definition

Edit this JSON block to add, remove, transfer or reorder an active assignment. Each queued WO must have structured WO_META whose owner and lane match the queue. WO_META.depends_on contains hard start prerequisites only; FIFO position is not a dependency. Record useful later-arriving evidence as non-blocking optional inputs in the WO body. Do not maintain a second queue in prose, archives or publication ledgers.

<!-- WO_QUEUE_DATA_START -->
{
  "schema": "wo-queue-v1",
  "queues": [
    {
      "slot": "Worker 1",
      "owner": "aistudio-sh705x-worker1",
      "lane": "aistudio",
      "work_orders": []
    },
    {
      "slot": "Worker 2",
      "owner": "aistudio-sh705x-worker2",
      "lane": "aistudio",
      "work_orders": []
    },
    {
      "slot": "Worker 3",
      "owner": "aistudio-sh705x-worker3",
      "lane": "aistudio",
      "work_orders": [
        {
          "wo_id": "WO90055",
          "title": "Run the context-aware scanner on the pinned EL19A ROM",
          "status": "CLOSED"
        },
        {
          "wo_id": "WO90065",
          "title": "Resolve practical operating axes for EL19A fueling and transient maps",
          "status": "RESERVED"
        }
      ]
    }
  ]
}
<!-- WO_QUEUE_DATA_END -->

## Dispatch rules

1. The JSON FIFO above is the only assignment list. Work only on WOs explicitly assigned to your slot.
2. Start the next useful assigned WO. A dependency blocks only when its specific required artifact is genuinely unavailable; related work and optional inputs never block. If an artifact already exists, record that and proceed.
3. `RESERVED` means assigned and available (it may remain RESERVED while being worked); `BLOCKED` means a genuine unresolved blocker; `CLOSED` means published and read back. `CLAIMED` is legacy/optional; no claim commit or generated READY/WAITING state is required.
4. Keep at most one active investigation per slot. If one task is blocked, record the exact reason and continue another independent task in your FIFO.
5. Change only your own WO lifecycle and queue entries. Refresh this file before editing it and preserve other workers' concurrent changes.
6. Follow `WORKER_PROTOCOL.md` and `INTEGRATION_PROCEDURE.md` for reporting and publication. The publication gate never stops technical work.

## Required references

- Worker execution protocol: WORKER_PROTOCOL.md
- Definition progress policy: DEFINITION_PROGRESS_POLICY.md
- Integration procedure and gate: INTEGRATION_PROCEDURE.md
- Current integration gate: INTEGRATION_STATUS.md
