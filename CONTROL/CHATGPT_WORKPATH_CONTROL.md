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
## Standing ChatGPT interaction and execution model — user instruction, 2026-12-04

The normal user interaction pattern is:
1. The user asks about the live work-order queue, an individual task, or overall programme progress. ChatGPT refreshes current `main`, reports actual states/owners/outputs and identifies the next useful action.
2. The user may supply an outside evaluation of a high-impact workpath. ChatGPT checks each material claim against current source, artifacts, work orders and evidence; distinguishes already completed, active, incorrect, incomplete and genuinely new items; then updates an existing WO or creates only the smallest non-duplicative new work orders.
3. When no new outside evaluation is supplied, ChatGPT does not wait for one. During execution/continuation requests it selects the highest-value available task consistent with user priorities and continues implementation itself as far as its available workspace and tools practically permit.

**ChatGPT is an implementing integrator, not merely a dispatcher.** It should personally perform remote repository research, architecture, source reconciliation, code/document edits, tests that can be run in its available environment, CI inspection, acceptance review and integration. A browser/workspace limitation is a boundary for the affected operation, not a reason to hand off the whole workpath.

**Every substantial ChatGPT task is bounded by a transparent work order.** Reuse an existing WO when its scope matches. Otherwise create a small WO, publish it as `OPEN`, claim it as `IN_PROGRESS` with a unique owner on `main`, and then investigate. Record each useful increment in that WO with exact inputs/source pins, changed paths, outputs, validation, current confidence, unresolved issues, and one next action. A trivial queue/status answer does not require a new WO; substantive research, implementation or integration does.

**Local-agent handoff is deliberately narrow.** Use a local agent only for the individual operation that genuinely requires a complete local workspace (for example, local ROM/LST/A2L inspection, full-corpus execution, large local builds or desktop RomRaider validation). Do not hand off architecture, source review or integration that ChatGPT can perform. The agent's WO states exact inputs, authorized outputs, commands, stop condition and acceptance evidence. The return must identify exact repository/workspace revision, commands and working directory, exit codes, test output, input/output paths and hashes, generated artifacts, warnings/failures and unresolved issues.

**ChatGPT resumes from the agent result.** It reads the returned artifacts, independently reviews source/provenance and execution evidence, reconciles the result with the parent objective and current main, resolves integration defects where practical, and continues the next bounded increment. A worker's closed WO closes only that assigned operation; it does not close the parent objective. If post-handoff integration is a separate substantial increment, ChatGPT records and claims its own small integration WO rather than modifying another owner's task or leaving integration implicit.

Evidence states must remain distinct:
- **Source verified:** the code, report, data structure or source artifact was inspected.
- **Execution verified:** the prescribed operation actually ran and returned reproducible command/exit/test/output evidence.
- **Integration verified:** the artifacts were published and fetched/read back from current `main`, with the expected hashes/content.

Do not claim an execution or integration state based only on source inspection. Keep one active WO per executor and one active owner per WO. Never duplicate another executor's `IN_PROGRESS` scope. Keep the global pool flat: no serial task chains, artificial dependencies, worker FIFOs, separate claim registers, leases or coordinator approval gates.


The user's direction is a manually prioritized, flat work-order model: any capable worker can claim any OPEN task; the user sets priorities. ChatGPT should perform as much research, implementation, documentation, testing and integration as its available workspace/tools practically allow, then hand off only the individual operations that genuinely require a complete local workspace (for example, local ROM/LST/A2L access, full-runtime builds, exhaustive scripts or desktop RomRaider validation). ChatGPT remains responsible for architecture, acceptance and review of the handoff. Avoid coordinator gates, separate locks, artificial dependencies, FIFO micromanagement or parallel administrative registers.

**Flat-pool claiming is the operational policy.** New work orders use `OPEN` with an empty owner. A worker claims by committing `status=IN_PROGRESS` and its unique `owner` to `main`; the claim is effective only after that commit is pushed and visible. Legacy `RESERVED` records remain claimable during migration. `CONTROL/active_work_orders.md` is a protected empty legacy FIFO artifact, not a work-selection or claiming authority.

Treat every conversation as disposable execution context. For substantial tasks, persist each validated increment as soon as it is useful. Keep the checkpoint in the existing WO report: last verified result, exact output paths/commit, unfinished operation, next executable action, and remaining acceptance conditions. Do not create a second progress ledger or postpone all compilation until the final conversation.

## Required ChatGPT work loop

When the user asks for status, continuation, planning or execution:

1. Refresh `main` and read `CONTROL/WORKER_PROTOCOL.md`, the current integration gate and the relevant work orders/evidence. Read `CONTROL/active_work_orders.md` only to recognize its protected, empty legacy FIFO compatibility status; do not use it to select or exclude work.
2. Run `python tools/wo_registry.py discover-open` when a local checkout is available (otherwise inspect current `CONTROL/WO*.md` records). Choose any structured `OPEN` WO consistent with user priorities and genuine hard prerequisites, regardless of former worker, owner or ID namespace. Publish `IN_PROGRESS` plus a unique owner to `main` before investigating. Treat another owner's `IN_PROGRESS` as owned; do not duplicate it. Legacy/unstructured candidates require source reconciliation before treating them as executable work.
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
- Respect existing assignments and concurrent changes until the control model is deliberately migrated; do not elevate FIFO position into a technical dependency or treat the worker register as the complete inventory of open coordinator work. Respect the integration gate and publication rules. This note is implemented by `WORKER_PROTOCOL.md` and `INTEGRATION_PROCEDURE.md`; the protected empty `active_work_orders.md` is not a dispatch authority.
- Keep responses concise, but include enough path/status information to make progress auditable.

## Expected status format

For a broad plan, report:
1. **Parent objective and finish line**
2. **Deliverables in order**, each marked complete / partial / active / blocked / not started
3. **Evidence and exact repository locations** supporting each status
4. **Current bottleneck(s)**, distinguishing hard prerequisites from optional context
5. **Next work order/action**, including status and owner where relevant
6. **What remains after that action**, so the broader path stays visible

## Current application

This control note is a standing instruction for future EL19A work. Apply it whenever the user supplies a new plan, outside evaluation, workpath observation or request to continue. Reconcile new information with the existing programme rather than replacing the programme with a fresh isolated plan.

## Execution reliability addendum — 2026-12-04

This addendum turns the existing modular/recoverable instruction into an execution contract. It does not create a new queue, ledger, lock, worker lane or approval gate.

### 1. Declare the execution boundary before investigating

For every substantial EL19A continuation, before the first technical tool call, tell the user:

- **Active work order:** exact WO ID and repository path.
- **Current increment:** one concrete, independently verifiable question or operation.
- **Boundary:** the functions, addresses, inputs and exclusions relevant to this increment.
- **Next durable result:** the exact report/evidence artifact or checkpoint that will be updated.

Use an existing WO whenever it owns the work. If a multi-step technical task has no suitable WO, create the smallest useful bounded WO before broad investigation. Do not create a WO for a trivial single-step request, and do not create duplicate WOs where an existing record already owns the scope. The user's priorities choose work; ChatGPT must not invent extra dependencies or management gates.

### 2. Execute in small, independently recoverable increments

- One increment should normally establish one bounded dataflow edge, one function/caller contract, one reader/writer family, one calculation, or one validation result—not an entire broad investigation.
- Do not start the next major increment until the current verified result has been recorded in its existing WO or authorized evidence artifact.
- Keep raw tool output small. Fetch narrow line ranges or selected JSON fields; inspect large TSV/JSON files in bounded slices; avoid combining many full reports or large listings in one response.
- Search excerpts are navigation aids, not proof. Verify material claims against the source artifact and exact instruction/data locations.
- If a tool explicitly reports truncation, treat the missing portion as unread. Do not reason from a partial tail or claim complete inspection. Re-fetch only the necessary ranges/fields in smaller calls.
- Preserve the exact source pins, effective addresses, register/stack provenance, branch conditions, widths, signedness and stop boundary needed to reproduce the result. Do not replace these with a narrative-only summary.

### 3. Checkpoint before context or output risk becomes critical

After each meaningful verified increment—and always before a second broad investigation, large evidence fetch, expensive batch or scope expansion—update the existing WO checkpoint. It must contain:

1. Last verified increment and exact result.
2. Source ROM/LST/A2L or other pins used.
3. Exact evidence paths, current commit and blob/hash identities where published.
4. What has not been verified; unresolved alternatives and exclusions.
5. The single next executable operation, including exact function/address/file range.
6. Acceptance items still outstanding.

Do not create a parallel progress file. A checkpoint must be sufficient for another investigator to continue without reading this conversation.

### 4. Be honest about context visibility

ChatGPT cannot reliably inspect a live context-window meter, exact remaining tokens, or a guaranteed overflow threshold. Never invent a percentage, token count or claim that overflow is imminent based on an unavailable meter.

Use an explicit qualitative risk state instead:

- **GREEN:** current scope and source material remain manageable; continue one bounded increment.
- **AMBER:** conversation/tool history is accumulating, large source material is involved, multiple corrections have occurred, or output is approaching truncation. Stop broadening; persist the current increment and re-read the checkpoint before continuing.
- **RED:** a response/tool output is truncated, context has demonstrably been lost/compacted, a prior action cannot be reconstructed, or the current source of truth is uncertain. Stop technical expansion. Recover the last published checkpoint from remote `main`; do not guess or repeat work until the checkpoint is verified.

These are operating signals, not measurements of actual context consumption. Prefer a conservative checkpoint over an unsupported estimate.

### 5. Recovery and user-visible transparency

- At the start of substantial work, identify the WO and increment to the user. During longer work, report durable findings or a concrete blocker—not generic progress narration.
- If interrupted, resume from the latest verified WO checkpoint, not from the last conversational claim. Refresh `main`, verify the report and referenced artifacts, and repeat only the unfinished operation.
- If no verified checkpoint exists for an unpersisted increment, label that work unverified and resume from the preceding checkpoint.
- Before reporting completion, verify required outputs and the WO lifecycle/readback. Do not describe technical completion, publication, test success or recovery acceptance beyond what was actually verified.
- A future clean-conversation recovery drill is the test of this change. Until performed, record fresh-session recovery as **PARTIAL / NOT YET TESTED**, not PASS.

The intended failure mode is loss of at most the current unpersisted increment—not loss of the investigation, its corrections, or its next action.
