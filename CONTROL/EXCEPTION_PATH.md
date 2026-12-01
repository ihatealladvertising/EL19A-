# Exception Path

This is a short recovery guide, not another approval workflow. The live assignment list is the FIFO in `CONTROL/active_work_orders.md`.

## Normal work

Workers resolve ordinary missing inputs, broken paths, test failures and scope questions themselves when safe. If a listed prerequisite is stale or its required artifact is already available, record the evidence in the WO and proceed. Optional inputs never block. Do not remove a genuine prerequisite merely to make a task appear runnable.

## Genuine blocker

1. Make one bounded attempt using the assigned inputs and tools.
2. If the missing item truly prevents the stated work, mark the WO `BLOCKED`.
3. Record in the WO report:
   - exact blocker;
   - what was checked or attempted;
   - why it cannot be cleared safely;
   - whether user action is required, and the exact action.
4. Continue another independent assigned WO. Do not borrow another lane's work.

## Resolution

The owning worker may clear its own blocker when the issue is resolved: record the resolution and return the WO to `RESERVED`. No ChatGPT approval is needed for routine recovery.

Ask ChatGPT only for a genuine cross-lane authority issue, unavailable user-owned input, external access problem or project-level decision that the worker cannot resolve. ChatGPT cannot monitor GitHub or send unsolicited background notifications; surface the exact blocker in the report and mention it when the user next invokes project work.
