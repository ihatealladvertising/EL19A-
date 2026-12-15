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
- Read the current gate and latest `main` head. Claim/lifecycle authority is in each `CONTROL/WO*.md`; do not use the protected FIFO artifact for dispatch.
- Confirm the paths are within the WO's authorized scope and do not overwrite another worker's active work.
- Stage or update explicit paths only. Never use broad add-all or cleanup operations.
- Preserve unrelated and concurrent changes. For Git writes, use normal fast-forward-only pushes to `main` (never force). A claim is complete only after the `OPEN` → `IN_PROGRESS` WO commit is visible on `main`. For direct GitHub API writes, create blobs/tree/commit parented to the fetched `main` head and update `refs/heads/main` with `expected_sha` compare-and-swap; a stale head must be rejected. Verify the branch head and read back the exact paths.
- Use `main` only. Do not create branches or PRs. Never force-push, rewrite history, or use destructive reset/restore/clean commands.
- If an ordinary work push is rejected, fetch latest `main`, inspect concurrent changes, merge/rebase only authorized non-conflicting work, rerun affected checks and retry once. If a claim push is rejected, refresh `main`: if the same WO is now `IN_PROGRESS` under another owner, abandon that claim and choose another `OPEN` WO; never rebase a losing claim over the winner. If the retry fails, stop repository writes and report the exact error.
- Read back every published artifact and lifecycle update from remote `main`; verify the commit and content. Do not claim publication or closure based only on a successful local write or chat message.

## Findings

Formal FND/REC records are required when a result materially changes calibration interpretation or corrects a prior material claim. Routine traces and bounded negatives may be recorded in the WO report without a formal finding. When a formal record is needed, use the current Findings index, allocate a unique ID against the latest remote version, preserve historical records and read back the new record and index entry.

## Protected material

Use only the exact paths authorized by the work order. Ignored, untracked and user-owned files remain protected. Never use `git add .`, `git add -A`, `git clean`, destructive reset/restore or force-add. Do not alter ROMs, LSTs, XML definitions, A2L files, workbooks, calibration catalogues, scripts, tools or Library content unless the specific WO authorizes that exact change.

## Acceptance

A publication is complete only when:
- the authorized report and required outputs are on remote `main`;
- any required Findings records and index updates are on remote `main`;
- each individual WO file accurately reflects lifecycle and owner;
- all changed paths have been fetched/read back and verified.

A locked gate delays publication only. It does not invalidate local technical completion or prevent the worker from continuing other independent work.
