# EL19A Publication Procedure

**Purpose:** Publish completed technical work safely to shared `main`. This procedure protects repository integrity; it must not slow or gate technical investigation.

**Authority:** `CONTROL/INTEGRATION_STATUS.md` is the publication gate. `CONTROL/WO*.md` structured metadata is the assignment and lifecycle authority; `CONTROL/active_work_orders.md` is a protected empty legacy artifact. `CONTROL/WORKER_PROTOCOL.md` governs investigation and reporting.

## Worker behavior

1. Continue technical work regardless of gate state. A publication lock is not a work stop.
2. Before publishing, fetch latest `main` and read `CONTROL/INTEGRATION_STATUS.md`. Do not use or edit the protected empty FIFO file.
3. If **LOCKED**, do not stage, commit, push or edit the remote register. Preserve the completed report and outputs locally, mark the WO publication-pending in its report/handoff, and continue independent assigned work. A separate pending-publication ledger is optional, not required.
4. If **UNLOCKED**, publish the complete authorized output set to `main`. This applies equally to Workers 1, 2 and 3; no worker has a local-only publication restriction.
5. Publish reports and required evidence/findings before changing the WO lifecycle to CLOSED.
6. Fetch/read back every published report, evidence file, finding/index update and register change from remote `main`. Mark the WO CLOSED only after the readback confirms the complete package.
7. Report the commit SHA, changed paths, closed WO IDs, readback result and any genuine blocker.

## Safe publication checklist

- Refresh remote `main` immediately before preparing the publication.
- Read the current gate and current `CONTROL/active_work_orders.md`.
- Confirm the paths are within the WO's authorized scope and do not overwrite another worker's active work.
- Stage or update explicit paths only. Never use broad add-all or cleanup operations.
- Preserve unrelated and concurrent changes. For shared register/index updates, use the latest content and blob SHA; make additive/minimal edits.
- Use `main` only. Do not create branches or PRs. Never force-push, rewrite history, or use destructive reset/restore/clean commands.
- If a write or push is rejected, fetch latest `main`, reconcile against the new version, preserve concurrent changes and retry once. If the retry fails, stop repository writes, preserve the local work and report the exact error.
- Read back every published artifact and lifecycle update from remote `main`; verify the commit and content. Do not claim publication or closure based only on a successful local write or chat message.

## Findings

Formal FND/REC records are required when a result materially changes calibration interpretation or corrects a prior material claim. Routine traces and bounded negatives may be recorded in the WO report without a formal finding. When a formal record is needed, use the current Findings index, allocate a unique ID against the latest remote version, preserve historical records and read back the new record and index entry.

## Protected material

Use only the exact paths authorized by the work order. Ignored, untracked and user-owned files remain protected. Never use `git add .`, `git add -A`, `git clean`, destructive reset/restore or force-add. Do not alter ROMs, LSTs, XML definitions, A2L files, workbooks, calibration catalogues, scripts, tools or Library content unless the specific WO authorizes that exact change.

## Acceptance

A publication is complete only when:
- the authorized report and required outputs are on remote `main`;
- any required Findings records and index updates are on remote `main`;
- the live register accurately reflects the WO lifecycle;
- all changed paths have been fetched/read back and verified.

A locked gate delays publication only. It does not invalidate local technical completion or prevent the worker from continuing other independent work.
