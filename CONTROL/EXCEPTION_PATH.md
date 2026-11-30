# Exception Path

This is a procedure only. The single live queue remains in CONTROL/active_work_orders.md.

## Normal work

Workers own routine execution and routine recovery. Try the smallest safe fix, record it in the WO, and return the item to RESERVED. The registry recomputes READY from its dependencies. No manager approval or handoff is needed.

## When a worker is truly stuck

1. Make one bounded attempt using the assigned inputs and tools.
2. Set the WO lifecycle to BLOCKED.
3. Add a short section to the WO report:

    ## Exception
    - Exact blocker:
    - What I checked / attempted:
    - Why I cannot clear it safely:
    - User action required: none | [specific item, access, approval, or decision]

4. Continue another independent READY WO in the same lane. Do not remove dependencies or borrow another lane's task.

## Resolution

- The worker may clear its own BLOCKED item as soon as the issue is resolved: record the resolution and set status to RESERVED.
- Only blockers requiring cross-lane authority, unavailable user-owned inputs, external access, or a project-level decision need ChatGPT review.
- ChatGPT's role is limited to diagnosing that exception, researching it, generating a bounded follow-on WO, or telling the user exactly what input/decision is needed.
- The generated Exception Watch is a view of BLOCKED reports, not another queue.

ChatGPT cannot monitor GitHub or send an unsolicited background notification. The exception is therefore surfaced in the repository and reviewed when ChatGPT is next invoked for project work; when user action is necessary, the response must name the exact requirement.
