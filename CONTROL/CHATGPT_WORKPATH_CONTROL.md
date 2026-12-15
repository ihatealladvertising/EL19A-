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

**Flat-pool pickup is the operational policy for structured work orders.** Any worker may pick any available `OPEN` WO, regardless of creator or ID lane. Legacy `RESERVED` WOs remain claimable equivalents of `OPEN` during migration; do not create new ones. `IN_PROGRESS` marks a claimed WO. Status alone controls availability; the legacy owner field is optional and ignored. The protected `CONTROL/active_work_orders.md` is a legacy FIFO snapshot that may contain stale queue rows and contradictory dispatch prose; do not use it to assign, exclude, reserve or block work. Its historical contents remain preserved.

Treat every conversation as disposable execution context. For substantial tasks, persist each validated increment as soon as it is useful. Keep the checkpoint in the existing WO report: last verified result, exact output paths/commit, unfinished operation, next executable action, and remaining acceptance conditions. Do not create a second progress ledger or postpone all compilation until the final conversation.

## Required ChatGPT work loop

When the user asks for status, continuation, planning or execution:

1. Refresh `main` and read `CONTROL/WORKER_PROTOCOL.md`, the current integration gate and the relevant work orders/evidence. Do not use the protected `CONTROL/active_work_orders.md` FIFO snapshot to select or exclude work; it is retained for historical compatibility only.
2. Run `python tools/wo_registry.py discover-open` when a local checkout is available (otherwise inspect current root-level `CONTROL/WO*.md` records). Choose any structured `OPEN` WO consistent with user priorities and genuine hard prerequisites, regardless of creator or ID namespace; legacy `RESERVED` WOs are claimable equivalents. Do not duplicate `IN_PROGRESS`, `BLOCKED` or `CLOSED` work. Ignore the optional owner field when deciding availability. Treat `CLAIMED` as legacy and reconcile its checkpoint before acting. Legacy/unstructured candidates require source reconciliation before treating them as executable work.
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
- Respect existing assignments and concurrent changes until the control model is deliberately migrated; do not elevate FIFO position into a technical dependency or treat the worker register as the complete inventory of open coordinator work. Respect the integration gate and publication rules. This note is subordinate to `WORKER_PROTOCOL.md` and the integration procedure. The protected `active_work_orders.md` file is legacy compatibility material, not an operational authority.
- Keep responses concise, but include enough path/status information to make progress auditable.

## Expected status format

For a broad plan, report:
1. **Parent objective and finish line**
2. **Deliverables in order**, each marked complete / partial / active / blocked / not started
3. **Evidence and exact repository locations** supporting each status
4. **Current bottleneck(s)**, distinguishing hard prerequisites from optional context
5. **Next work order/action**
6. **What remains after that action**, so the broader path stays visible

## Current application

This control note is a standing instruction for future EL19A work. Apply it whenever the user supplies a new plan, outside evaluation, workpath observation or request to continue. Reconcile new information with the existing programme rather than replacing the programme with a fresh isolated plan.

## Dec 5 Shift active workpath — 2026-12-05 (reversibility preserved in `CONTROL/DEC5_SHIFT_AND_PROTOCOL_PROFILES.md`)

Under the active **`dec5-shift`** profile, the user reduced the requirement that full end-to-end firmware traces are the only acceptable basis to designate calibration tables, axes, or scalings, and directed **finite-space elimination + SH7058-consensus promotion** so the Comparison Kit produces and refines a tunable EL19A RomRaider definition (`CALIBRATIONS/EL19A_SH7058_tunable_v7.xml` → `v8.xml`; `v1`–`v6` remain preserved historical builds). At the same time, the strict **`pre-dec5-conservative`** protocol (`EL19A_release1_conservative_v17.xml`, `romraider_xml_export.py --protocol-profile pre-dec5-conservative`, `CONTROL/WO90054.md`) remains fully documented and re-implementable per [`CONTROL/DEC5_SHIFT_AND_PROTOCOL_PROFILES.md`](DEC5_SHIFT_AND_PROTOCOL_PROFILES.md). While `dec5-shift` is active, any continuation session MUST enforce these rules:

1. **Unblock the Comparison Kit & `v8` cell scalings (`tools/romraider_xml_export.py`, `WO90220`):** Use `--protocol-profile dec5-shift` (or `--allow-sh7058-consensus --separate-const-flat`) and promote `[SH7058-CONSENSUS]` / `[P]` data cell scalings, units, and categories onto raw functional tables (`311/321` tables remain `Raw_*` in `v7`). Keep provenance metadata (`is_target_proof=False`) accurate and leave `--protocol-profile pre-dec5-conservative` intact as the strict default.
2. **Model RAM snapshot bank aliasing once (`sub_20DCE`):** Propagate OBD/Consult PID semantics across `0x021F3C` (`FFFF8534 -> FFFF84D4`, 96B) and `0x021FFC` (`FFFF85C4 -> FFFF859C`, 40B; `FFFF84A4 -> FFFF849A`) plus reader shift multipliers (`×1`, `×4`, `×16`) (`EVIDENCE/EL19A_SNAPSHOT_AND_QUERY_DOMAIN_MAP_V1.md`).
3. **Use SH7058 structural/twin consensus, not M4R shape collisions:** Favor `23710-EE310` (105 exact+axes), `23710-8W83B`, `23710-EL13A`, `CF48D`, V6/Juke A2Ls, and `STAGE3_EL19A_UNIFIED_LEADS`; prohibit cross-arch M4R Pearson shape-only transfers (`id_knks_thd_add`).
4. **Preserve local-agent micro-WOs while keeping ChatGPT focused on integration & subsystem closure (`2026-12-06`):**
   - **Local-agent lane (`WO90146`–`WO90219`):** Keep these tightly bounded single-surface traces running continuously for local agents (`RECORD_ONLY`, no XML edits). Do not cancel or duplicate them in ChatGPT.
   - **ChatGPT/integrator lane (`WO90220`–`WO90223` + `WO90043`/`WO90094`):** Focus on consuming closed micro-WOs + cross-ROM consensus to ship `EL19A_SH7058_tunable_v8.xml` (`WO90220`), Fuel/K-value/Injector latency (`WO90221`), Rev/Speed limiters (`WO90222`), and VTC/MAF/variant pruning (`WO90223`).
   - **Anti-drift stop rule:** Do **not** carry Tier-A `"No XML changes"` boilerplate into `WO90220`–`WO90223`, and do **not** run multi-round reset-init/interrupt/SCI diagnostic parser traces (`WO90092`-style) unless a specific tuning map's axis or scaling is directly blocked by it.
