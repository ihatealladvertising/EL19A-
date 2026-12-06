# CONTROL directory guide

## Current operating rules
- The globally available work pool is the set of current `CONTROL/WO*.md` records.
- Follow [WORKER_PROTOCOL.md](WORKER_PROTOCOL.md); user priorities determine work selection.
- [WORKER_PROTOCOL.md](WORKER_PROTOCOL.md) defines the live `OPEN` / `IN_PROGRESS` / `BLOCKED` / `CLOSED` lifecycle and global work pool.
- [CHATGPT_CONTEXT_RECOVERY.md](CHATGPT_CONTEXT_RECOVERY.md) defines fresh-context recovery.
- [INTEGRATION_STATUS.md](INTEGRATION_STATUS.md) controls publication only, not technical investigation.
- `active_work_orders.md` is a protected legacy FIFO snapshot (which may contain stale rows), not a live assignment register or dispatch gate. Per-WO metadata under the flat-pool protocol is authoritative.
- Generated drafts are advisory only; do not promote without explicit review and assignment.

## Primary references
- [Worker protocol](WORKER_PROTOCOL.md)
- [Integration procedure](INTEGRATION_PROCEDURE.md)
- [Integration status](INTEGRATION_STATUS.md)
- [Definition progress policy](DEFINITION_PROGRESS_POLICY.md)
- [SH705x ROM tool plan](SH705X_ROM_TOOL_PLAN.md)
- [Cross-ROM calibration intelligence plan](CROSS_ROM_CALIBRATION_INTELLIGENCE_PLAN.md)
- [EL19A finite-space roadmap](EL19A_15H_FINITE_SPACE_ROADMAP.md)
- [Retired dashboard note](WO_LIVE_INDEX.md)
- [Archived generated drafts](ARCHIVE/2026-12-05/generated-investigation-drafts/README.md)
- [Archived legacy sidecars](ARCHIVE/2026-12-05/legacy-sidecars/README.md)

## Work-order archive boundary

The registry treats root-level `CONTROL/WO*.md` files as the live global work pool and also reads `CONTROL/ARCHIVE/**/WO*.md` as historical records for dependency and ID validation. Archived WOs must be CLOSED; any non-closed report found in the archive remains visible in discovery and is flagged by validation. Root-level WOs are not bulk-moved by this cleanup: a separate inbound-reference-aware migration is still required, and active or ambiguous reports must remain discoverable.

## Archive policy
Historical/generated records are relocated only after their operational role and references are checked. Every archive batch preserves original Git blobs and records original path, archived path, blob SHA-1 and size. Live WOs and active controls remain at established paths unless discovery and references are deliberately migrated.


## Closed work-order archive — batch 001

On 2026-12-06, 51 CLOSED work-order reports were relocated byte-for-byte to `CONTROL/ARCHIVE/2026-12-06/closed-work-orders/`. Their original Git blob IDs and sizes are recorded in that directory's `archive_manifest.tsv`; exact inbound path changes are recorded in `reference_rewrite_log.tsv`. The migration removes 51 root entries: the CONTROL root moves from 1,050 to 999 direct entries, and canonical root-level WOs from 986 to 935. The registry still loads archived reports for dependency and ID validation; only non-CLOSED reports belong in live discovery. Open, active, blocked, malformed and ambiguous reports were not moved.
