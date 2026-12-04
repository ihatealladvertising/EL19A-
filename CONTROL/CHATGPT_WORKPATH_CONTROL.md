# ChatGPT Workpath Control Note

**Purpose:** Preserve continuity across conversations and keep the EL19A programme advancing beyond its first isolated tasks. This note records the user's explicit operating instruction for ChatGPT when the user supplies plans, external evaluations, technical observations or handoff material.

## User's operating model

The user uses work orders as the primary mechanism for retaining project context and preserving ChatGPT's investigation path. Work orders are not merely task tickets: together with their evidence, dependencies, status and completion reports, they are the durable working memory that prevents repeated rediscovery and loss of the broader plan.

The user will provide plans and observations, including material from external evaluations. ChatGPT is expected to:
1. Interpret and reconcile that material against the live repository, existing work orders, published evidence and current programme direction.
2. Break broad objectives into small, executable, independently verifiable work packages.
3. Preserve the parent objective and ordered end-to-end path while workers execute individual packages.
4. Record exact dependencies, optional inputs, source pins, authorized outputs, tests, acceptance conditions, stop boundaries and unresolved questions in the relevant work orders.
5. Reuse existing work orders and artifacts wherever possible; do not duplicate completed work or create new administrative layers.
6. Track progress across conversations by reading the repository records, not by relying on conversational recall or reconstructing the plan from scratch.
7. Continue the broader plan after each bounded task closes. A completed first or second task is a checkpoint, not a reason to stop or restart the programme.

## Current control-model mismatch and context-loss response — 2026-12-04

The user's later direction is a manually prioritized, flat work-order model: work should be discoverable and available to any capable worker; the user sets priorities; ChatGPT concentrates on research and producing/maintaining useful work orders, escalating only exceptional conflicts. Avoid adding more coordinator gates, locks, artificial dependencies, FIFO micromanagement or parallel administrative registers.

**Flat-pool pickup is the operational policy for structured work orders.** Any worker may pick any `RESERVED` WO regardless of original owner or ID lane; `IN_PROGRESS` plus current `owner` identifies the single active executor. The protected `CONTROL/active_work_orders.md` still contains an empty FIFO block and contradictory legacy dispatch prose; do not use that file as a work gate. It has not been edited because it is protected. The remaining inconsistency is documented and must be reconciled only through an authorized maintenance path.

Treat every conversation as disposable execution context. For substantial tasks, persist each validated increment as soon as it is useful. Keep the checkpoint in the existing WO report: last verified result, exact output paths/commit, unfinished operation, next executable action, and remaining acceptance conditions. Do not create a second progress ledger or postpone all compilation until the final conversation.

## Required ChatGPT work loop

When the user asks for status, continuation, planning or execution:

1. Refresh `main` and read `CONTROL/WORKER_PROTOCOL.md`, the current integration gate and the relevant work orders/evidence. Read `CONTROL/active_work_orders.md` only to recognize its protected, empty legacy FIFO compatibility status; do not use it to select or exclude work.
2. Run `python tools/wo_registry.py discover-open` when a local checkout is available (otherwise inspect current `CONTROL/WO*.md` records). Choose any structured `RESERVED` WO consistent with user priorities and genuine hard prerequisites, regardless of former worker, owner or ID namespace. Treat `IN_PROGRESS` as owned; do not duplicate it. Legacy/unstructured candidates require source reconciliation before treating them as executable work.
3. Identify the parent objective, its ordered deliverables, completed work, in-progress work, genuine blockers and next eligible actions.
4. Keep the parent roadmap visible in durable control/work-order records. Each child WO must state which parent deliverable it advances and what remains after it closes.
5. Prefer the next useful existing assignment or the smallest missing package. Do not create a new WO when an existing one already owns the work.
6. If a dependency is merely preferred context, mark it optional rather than blocking execution. If a genuine blocker exists, state the precise missing artifact or decision and continue independent work.
7. After each meaningful increment, record reproducible methods, source identities/hashes, outputs, validation, limitations and explicit completion disposition in the WO. Publish and read back according to the worker/integration protocol.
8. Update the broader roadmap/status so the next conversation can resume from the actual next action, not from a generic project summary.

## Continuity and reporting rules

- Treat repository control records and published evidence as the durable source of truth. Chat summaries are navigation aids, not authority.
- Never claim that code, tests, batch runs, publication, readback or acceptance are complete unless verified.
- Distinguish implementation availability, bounded test completion, production execution and end-to-end acceptance.
- Preserve denominators and reconcile every population; do not let a successful sample or anchor trace stand in for a complete batch.
- Preserve unresolved cases explicitly. Do not silently drop calls, paths, events, joins or candidates.
- Keep evidence, inference, hypothesis and semantic interpretation separate.
- Do not mark a parent deliverable complete merely because its child WO is closed; evaluate the parent's full acceptance conditions.
- Do not allow a local blocker or one completed task to erase the remaining sequence. Always state the next actionable work package and the downstream path.
- Respect existing assignments and concurrent changes until the control model is deliberately migrated; do not elevate FIFO position into a technical dependency or treat the worker register as the complete inventory of open coordinator work. Respect the integration gate and publication rules. This note does not override `WORKER_PROTOCOL.md`, `active_work_orders.md`, or the integration procedure.
- Keep responses concise, but include enough path/status information to make progress auditable.

## Expected status format

For a broad plan, report:
1. **Parent objective and finish line**
2. **Deliverables in order**, each marked complete / partial / active / blocked / not started
3. **Evidence and exact repository locations** supporting each status
4. **Current bottleneck(s)**, distinguishing hard prerequisites from optional context
5. **Next work order/action**, including owner and queue position where relevant
6. **What remains after that action**, so the broader path stays visible

## Current application

This control note is a standing instruction for future EL19A work. Apply it whenever the user supplies a new plan, outside evaluation, workpath observation or request to continue. Reconcile new information with the existing programme rather than replacing the programme with a fresh isolated plan.
