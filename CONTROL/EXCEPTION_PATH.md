# Exception Path

This is a short recovery guide, not another approval workflow. The live work pool is the set of current root-level `CONTROL/WO*.md` records. `CONTROL/active_work_orders.md` is a protected legacy FIFO snapshot, not an assignment list or dispatch gate.

## Normal work

Workers resolve ordinary missing inputs, broken paths, test failures and scope questions themselves when safe. Select any available structured `OPEN` WO consistent with user priorities and genuine prerequisites; legacy `RESERVED` WOs remain claimable equivalents during migration. Treat `IN_PROGRESS` plus its named owner as an active claim and do not duplicate it. Inspect `CLAIMED` records and any status/owner/body disagreement before taking action. There are no worker-lane or FIFO restrictions. If a listed prerequisite is stale or its required artifact is already available, record the evidence in the WO and proceed. Optional inputs never block. Do not remove a genuine prerequisite merely to make a task appear runnable.

## Genuine blocker

1. Make one bounded attempt using the assigned inputs and tools.
2. If the missing item truly prevents the stated work, mark the WO `BLOCKED`.
3. Record in the WO report:
   - exact blocker;
   - what was checked or attempted;
   - why it cannot be cleared safely;
   - whether user action is required, and the exact action.
4. Continue another independent available `OPEN` (or legacy `RESERVED`) WO. Do not borrow or reassign another executor's `IN_PROGRESS` work.

## Resolution

The executor owning the blocked task may clear its own blocker when the issue is resolved: record the resolution, clear the owner and return the WO to `OPEN`. Do not use `RESERVED` for new lifecycle changes. No ChatGPT approval is needed for routine recovery.

Ask ChatGPT only for a genuine cross-project authority issue, unavailable user-owned input, external access problem or project-level decision that the executor cannot resolve. ChatGPT cannot monitor GitHub or send unsolicited background notifications; surface the exact blocker in the report and mention it when the user next invokes project work.
