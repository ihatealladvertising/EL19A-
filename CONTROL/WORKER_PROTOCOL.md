# EL19A Worker Protocol

**Purpose:** Enable any available worker to execute useful, bounded work from one globally visible pool. The user controls priorities. Keep the process subordinate to the investigation; do not create administrative gates, artificial ownership restrictions, FIFO micromanagement or unnecessary dependencies.

**Assignment source:** The live work pool is the set of current root-level `CONTROL/WO*.md` records. Use `python tools/wo_registry.py discover-open` as a read-only discovery view, then inspect the WO itself. The protected `CONTROL/active_work_orders.md` is a legacy FIFO snapshot; it may retain stale queue rows and historical owner/order/status text. It is not a dispatch gate or a source of live assignments. `WO_META.lane` is an ID/allocation namespace, not an execution restriction.

**Simple worker loop:** Read `python tools/wo_registry.py discover-open` (or inspect current root-level `CONTROL/WO*.md` files on `main`). Choose any structured `OPEN` WO consistent with user priorities and genuine prerequisites; legacy `RESERVED` records remain claimable during migration but must not be created anew. Read its objective and last checkpoint. To claim it, refresh `main`, change only its status from `OPEN` to `IN_PROGRESS`, and publish the change with a normal non-force commit/push. **Do not fill in an owner field.** The first successful fast-forward push wins. If your push is rejected, refresh `main`: if the WO is now `IN_PROGRESS`, `BLOCKED` or `CLOSED`, leave it alone and choose another `OPEN` WO; if it remains `OPEN`, retry against the refreshed `main`.

**Lifecycle:** `OPEN` = globally available. `IN_PROGRESS` = claimed; other workers must leave it alone. `BLOCKED` = a genuine unavailable prerequisite or authorization blocker. `CLOSED` = completed, published and read back. **Status alone controls availability.** New work orders omit `owner`; existing values remain optional historical notes. Workers never need to add, update or clear this field, and validation does not depend on it. `RESERVED` is a legacy claimable synonym for `OPEN`; do not create new `RESERVED` WOs. `CLAIMED` is older legacy state; inspect its objective and checkpoint before deciding whether it can be returned to `OPEN`. Keep the body `**Status:**` line consistent with `WO_META.status`. No lease, queue, manager approval or separate claim registry is used.

**Dependencies:** Use `depends_on` only when a specific artifact is genuinely required before work can start. Related work, preferred order and useful context are not dependencies. Treat useful later-arriving material as optional. If a listed dependency is stale or its required artifact is already available, record that fact and proceed. There is no FIFO-order dependency and no worker-lane permission boundary.

**Routine recovery:** Workers resolve ordinary path, input, test and scope issues themselves when safe. Ask ChatGPT only for a genuine cross-lane, access, user-decision or technical exception that cannot be resolved locally.

## ChatGPT integrator execution loop

ChatGPT follows the same claim and recovery rules as every other executor, while retaining principal architecture and integration responsibility:

1. For a queue/progress inquiry, refresh `main` and report the current queue and parent progress from the actual WO records. For an outside evaluation, reconcile every material claim with current repository evidence before proposing new work.
2. Otherwise, on an execution/continuation request, choose the highest-value available `OPEN` WO under user priorities. If no existing WO owns the exact task, create the smallest bounded WO, publish it, claim it, and then start. Do not work around the WO lifecycle for substantial research, code or integration.
3. Perform all work practical in the available environment: remote source inspection, technical research, architecture, code/document changes, test design/execution where possible, CI review, result interpretation and integration.
4. Hand off only the narrow operation requiring a complete local workspace. Keep its scope in a separate WO and let the local executor own that WO while active. Do not duplicate its `IN_PROGRESS` investigation.
5. When the agent returns, read and review its outputs. Verify source identity/provenance, commands, exit codes, tests, hashes and unresolved cases. Distinguish source-verified, execution-verified and integration-verified status. Then take back the parent objective and continue practical integration/research under a ChatGPT-owned WO. Closing an agent task never closes the parent objective by implication.
6. Persist each validated increment in the active WO before broadening scope. Include last verified result, current commit and output hashes, changed paths, remaining acceptance conditions and one next action. Never promise background work or a future result.

The user's outside evaluations are high-value input, not the only source of direction. In their absence, useful progress should continue from the current repository and the user's established priorities rather than waiting for another evaluation.


## Start prompts

Use the user's simple worker prompt:

> You are Worker N. Follow `CONTROL/WORKER_PROTOCOL.md`, inspect `python tools/wo_registry.py discover-open`, and claim any `OPEN` WO consistent with user priorities. Publish `OPEN` → `IN_PROGRESS` before investigating. Do not fill in an owner field. If your push loses, refresh `main` and choose another WO unless the target is still `OPEN`.

Workers may claim any `OPEN` (or legacy `RESERVED`) WO regardless of creator or lane. The `IN_PROGRESS` status prevents duplicate claims; do not start work on a WO already `IN_PROGRESS`.

**Standalone and transferred work:** `standalone`, `reserve`, `aistudio`, `git-1` and `git-2` are historical WO ID/allocation namespaces, not execution lanes. Every structured `OPEN` WO and legacy `RESERVED` WO is in the same pool, including coordinator-created, transferred and formerly unqueued work. The protected legacy FIFO block is retained only for compatibility/forensics; any rows in it are historical snapshots, not live assignments. No separate coordinator queue or worker dispatch gate exists.

## Execution and reporting

1. Run `python tools/wo_registry.py discover-open` where a checkout is available (otherwise inspect current WO records on `main`). Choose any structured `OPEN` WO (or legacy `RESERVED` WO) according to user priority; do not filter by creator, owner field, ID namespace or former FIFO. Claim it by publishing `OPEN` → `IN_PROGRESS` to `main`. If another worker wins the push, refresh `main`; do not duplicate a WO whose status is no longer `OPEN`. Read only the source material needed for the selected objective.
2. Confirm its objective, scope, expected outputs and stop condition. Do not expand scope merely because adjacent questions arise.
3. Perform the technical investigation. Prefer direct target evidence; keep observation, inference, hypothesis and unresolved boundary distinct.
4. Write the substantive result to `CONTROL/WO<ID>.md` and create the specifically useful supporting evidence files authorized by the WO. Include exact source paths, hashes/addresses/PCs where relevant, commands or method, result, confidence, limitations and changed paths.
5. Read back the report and required outputs. Check that they exist and contain the expected data. Do not claim a file was written or verified unless it was actually read back.
6. Record a concise findings disposition: **PROMOTE** if the result materially changes calibration interpretation; **RECONCILE** if it corrects or qualifies an existing finding; otherwise **RECORD_ONLY**. Do not create formal FND/REC records for routine traces or negative results that do not change a material claim. Preserve uncertainty rather than forcing a conclusion.
7. Check the integration gate before publishing. If UNLOCKED, publish authorized files and update the WO status: use `IN_PROGRESS` when claiming, `OPEN` when releasing unfinished work, and `CLOSED` only after required outputs are published and read back. Keep the body `**Status:**` line consistent with structured metadata. The owner field is optional and does not affect any transition. If LOCKED or unreadable, save the complete local result and report it as publication-pending. Do not edit the protected legacy FIFO register.
8. Continue until no useful priority-aligned `OPEN` WO remains or every remaining candidate has a genuine prerequisite/blocker. In the handoff, state completed work, paths, publication/readback status and any real blocker.

All workers have the same execution and publication rights. No worker is confined to its historic slot or ID-allocation lane.

## Active EL19A definition-progress override — Dec 5 Shift (user-directed, 2026-12-05; Two-Tier sync 2026-12-06)

For all definition decisions under the active `dec5-shift` profile, apply [`CONTROL/DEFINITION_PROGRESS_POLICY.md`](DEFINITION_PROGRESS_POLICY.md) **§9 (Dec 5 Shift — Finite-Space & SH7058-Consensus Override)** and **§9.5 (Two-Tier Execution & Anti-Drift Rules)**. To re-implement or execute the prior strict target-proof `pre-dec5-conservative` protocol (§§1–8, `EL19A_release1_conservative_v17.xml`), follow [`CONTROL/DEC5_SHIFT_AND_PROTOCOL_PROFILES.md`](DEC5_SHIFT_AND_PROTOCOL_PROFILES.md). Do not unilaterally strip working `[SH7058-CONSENSUS]` names, scalings, or axes back to `Raw_UBYTE`/`Axis_Raw` while `dec5-shift` is active.

Keep structural status, semantic confidence and practical tuneability separate as metadata—never as a gate blocking useful display. Where target firmware proves structure and convergent **same-architecture SH7058** signals (`23710-EE310`, `23710-8W83B`, `23710-EL13A`, `CF48D`, `64811000p2_m.a2l`, `RFCC_2XHK19BDF1.a2l`, `STAGE3_EL19A_UNIFIED_LEADS`) align with compatible arithmetic, emit usable names, `COMPU_METHOD` scalings, and axes under explicit `[SH7058-CONSENSUS]` / `[P]` tags inside Tier-B XML WOs (`WO90220`–`WO90223` → `EL19A_SH7058_tunable_v8.xml`), while leaving Tier-A local-agent micro-WOs (`WO90146`–`WO90219`) `OPEN`/`RECORD_ONLY` with no XML changes. Prohibit cross-architecture M4R EMS3110 shape-only transfers (`id_knks_thd_add`).

A work order can stop at its own unresolved evidence boundary; that does not stop definition production or finite-space elimination. Record the boundary, propagate verified 1-hop `sub_20DCE` snapshot bank mirrors (`FFFF85C4->859C`, `FFFF8534->84D4`, `FFFF84A4->849A`), and move immediately to high-payoff Fuel/Ignition/VTC/ETC/Limiter sinks or `EL19A` vs `8W83B`/`EL13A` diffs. Halt `WO90092`-style cold-start reset, ATU interrupt-priority, or SCI diagnostic-parser deep dives unless a tuning table's axis is directly blocked by them.

## Dual-deliverable ROM engineering objective

The programme has two connected, co-equal deliverables:

1. **A usable EL19A / MR18DE MT RomRaider definition**, released in small, structurally verified and honestly labelled stages.
2. **A deterministic, modular, read-only ROM engineering toolkit**, initially targeting SH7055 and SH7058 SuperH firmware and using EL19A as its first end-to-end validation corpus.

The EL19A definition is not merely a generated byproduct and must not be postponed until the generic toolkit is complete. It may advance now using the current workbench, scanner, existing indexes, donor datasets, Findings, XML baselines and bounded manual analysis. The reusable toolkit should automate and improve that process progressively; it is not a universal prerequisite to definition releases. Likewise, definition-specific shortcuts must not contaminate the processor- and ECU-neutral shared core.

Keep the shared core processor- and ECU-neutral. Put CPU behavior in processor backends, memory maps and fingerprints in explicit profiles, and container/A2L/XML handling in format adapters. Preserve independently executable commands over shared libraries. Reuse existing proven modules incrementally; do not duplicate helper discovery or create a monolithic rewrite.

**Work-order priority:** the user sets priorities. Do not infer priority from FIFO position, lane, owner, age or dependencies. Any worker may claim any `OPEN` WO (or legacy `RESERVED` WO); owner/lane metadata does not restrict access. Keep only genuine start prerequisites in `depends_on`; convert related or later-arriving evidence to optional inputs. Prefer bounded work that removes an EL19A definition/release blocker, establishes operating-domain evidence for a high-value object, or automates a repeated step that accelerates both deliverables. Do not add approval gates or artificial dependency chains.

### Existing architecture work orders — global pool

The registered architecture work remains the immediate work:
- **WO70020 — Worker 1:** inventory existing tools and define migration boundaries.
- **WO70021:** specify the shared ROM/address/calibration/reader/evidence data model and JSON interchange.
- **WO70022:** audit Python/runtime/dependencies/test/CI readiness.

These are technical work packages, not worker-slot reservations. Any worker may claim one while it is `OPEN` (or legacy `RESERVED`), based on user priority and genuine prerequisites. Their historical ordering is not a dispatch gate. Reconcile their reports before committing shared interfaces, but do not let this roadmap block independent EL19A definition or evidence work.

### Tool implementation priorities

After the architecture reports are reconciled, create bounded implementation WOs in this order, adjusting only where the inventory or data-model results demonstrate a better reuse boundary:

1. **Regression foundation:** synthetic tests for ROM loaders, address mappings, helper/call exports, duplicate and conflicting geometries, missing/unresolved fields, parser edge cases, deterministic output and complete manifests. Keep ordinary tests independent of protected project ROM/A2L files.
2. **First working vertical slice:** wire the existing SH7058 scanner's per-call exporter into the shared model/workbench; group observations into one per-address calibration-candidate record without discarding individual calls, disagreements or unresolved context. Complete the run manifest and attributable output package.
3. **ROM/address core and profiles:** preserve original container and decoded image identity; distinguish file offsets, ROM effective addresses and RAM addresses; validate processor/memory profiles and region bounds. BIN is the first supported input path.
4. **Relational metadata and symbol cross-reference:** index A2L object relationships and current XML/catalogue/scope sources. Attach exact-address, axis-link, helper/function-context, payload/shape and subsystem-neighbor matches as typed hypotheses with immutable source hashes.
5. **Optional evidence providers:** integrate EL19A static access/GBR/diagnostic/variant datasets only through hash-validated, explicitly typed adapters. Missing or stale optional inputs must be visible as unavailable.
6. **Definition output:** derive conservative RomRaider XML from verified structural records and current Findings/Reconciliation state. Produce a build manifest and validation report; never silently replace the selected baseline.

The first usable milestone is a supported SH7058 BIN producing a deterministic per-address JSONL catalogue, derived CSV/TSV review exports, per-call evidence and a full run manifest. Report scan coverage and unresolved boundaries; do not claim exhaustive table discovery or complete semantic proof.

### Target facts and symbol hypotheses must remain separate

- **Target structural facts** may be established from the target ROM bytes plus reproducible scanner/catalogue evidence: effective address and address-space mapping, element type/width/signedness, exact bounded extent, dimensions/geometry, byte order and payload identity. Full reader mechanics, query reconstruction, interpolation/clamp behavior and downstream consumer tracing are **not prerequisites** for a structurally supported raw/provisional entry.
- **Reader/runtime enrichment & snapshot aliases** (`sub_20DCE`: `0x021F3C` 96B copy `FFFF8534->84D4`, `0x021FFC` 40B copy `FFFF85C4->859C` and `FFFF84A4->849A`, plus reader helper shifts `×1`/`×4`/`×16`) apply across all maps/curves reading those mirrored structs; do not re-trace individual tables once the bank producer is proven.
- **Donor hypotheses & SH7058 consensus** separate provenance (`is_target_proof=False` in index/JSON reports) from XML usability: multi-signal **same-architecture SH7058** consensus (exact twin + A2L bracket + compatible width/shift math) IS eligible to populate working XML names, units, axes, and scalings under `[SH7058-CONSENSUS]` / `[P]`, whereas cross-architecture M4R Pearson shape-only matches must not be promoted into EL19A XML semantics.
- Preserve duplicate declarations, competing geometries, unresolved references and unsupported metadata. Use null/unresolved states rather than guessed values.
- A helper call, candidate base or donor match does not alone prove a complete table structure. Verify the target-byte extent and geometry, preserve conflicts, and retain the limitations of nearest-prologue caller candidates or bounded register-window heuristics.

### EL19A RomRaider definition — parallel deliverable and downstream acceptance

For the first EL19A profile, the tool should generate a conservative definition from target-side structures and the current Findings/Reconciliation state. This is a required programme outcome in parallel with toolkit implementation, not work that waits for the toolkit roadmap to finish. The current definition can be advanced directly from existing evidence and existing tools while reusable generation support is developed. Preserve owner-directed presentation decisions separately from firmware facts.

Each generated object must receive one release disposition:

- **INCLUDE — ESTABLISHED:** address/extent, storage type, geometry, usable axes and displayed scaling are supported; any physical name and units included in the definition are supported.
- **INCLUDE — RAW/PROVISIONAL:** target address, element type/width, byte order, exact extent and dimensions/geometry are structurally supported, but function, physical axes/query domain, units, conversion or consumer remain unresolved. Use a generic non-misleading name, raw scaling and explicit sample-index axes where a physical axis is not established.
- **EXCLUDE / HOLD:** address mapping, storage type/width, exact extent or dimensions/geometry cannot be established from target evidence, or material structural conflicts/overlaps prevent a non-misleading object. Missing reader mechanics, physical query semantics or downstream consumer evidence alone is not an exclusion reason.

The generated EL19A definition must identify the exact ROM, load successfully in RomRaider, represent correct address/extent/type/byte order/dimensions and any structurally established orientation, use a supported physical axis/conversion only when established (otherwise an explicit index axis and raw scaling), label provisional objects, and include a build manifest tied to the source XML baseline, ROM hash, Findings index revision, included/excluded objects and unresolved issues. Validation is static/offline; no live-vehicle testing is part of acceptance.

**Structural usability and practical tuneability are separate statuses.** A structurally supported raw/provisional object is eligible for the definition even when its complete reader, physical query domain or consumer is unknown. It must use an honest generic/provisional name, raw scaling and an explicit index/raw-query axis rather than misleading physical coordinates. Do not exclude it solely for semantic uncertainty.

A table should be described as **practically tuneable** only when the intended operating region/cell can be selected defensibly from a supported physical axis/query path or from a repeatable empirical correlation to an observable operating point and response. Full knowledge of the entire control algorithm, MBT calculation or every internal state is not a universal gate. But a correct address and cell geometry alone do not prove which operating condition a cell represents or what changing it will do. Target axis/reader work should be prioritized when it unlocks a concrete high-value table or a reliable validation path, not as a blanket prerequisite for every object.

### Efficient work-order rules

- Keep **Tier-A local-agent micro-WOs** (`WO90146`–`WO90219`, per-surface `RECORD_ONLY` traces processed continuously by local agents) intact and `OPEN`/claimable; do not close, cancel, or duplicate them in ChatGPT. At the same time, ChatGPT/integrator runs **Tier-B subsystem & XML integration batches** (`WO90220`–`WO90223` → `EL19A_SH7058_tunable_v8.xml`) without copying Tier-A `"No XML changes"` into Tier-B XML work orders.
- Do not create filler or maintain a fixed queue depth. Create work only where there is a distinct payoff and a real dependency or available worker.
- Route routine extraction/caller/reader tasks to whichever worker is available and capable; do not reserve such work to one slot.
- Do not use FIFO or one-task-per-lane limits. A WO can have only one active claim because its status changes to `IN_PROGRESS`; independent WOs may be executed in parallel by available workers.

The 1D scalar/limiter sweep over `0x7800–0x9B00` remains complete under WO65090. Do not repeat it. Likewise, do not open repetitive micro-WOs or deep dives on cold-start reset/ATU-interrupt/SCI-protocol paths (`WO90092`-style) or documented dead ends (`EVIDENCE/outside_investigation_blocker_hints.md`): double-scaled `w`/`l` displacements in `EVIDENCE/WO65118_ram_byte_bit_xref.tsv` (`4,822/22,308` rows), `off_808B4` out-of-bounds slots (`> 0xC5`), `0xFFFF1800` Flash-buffer vs struct-base confusion, or `EM43A` Q4 `0xFF` padding (`0xC8000..0xFFFFF`). Reuse existing reader indexes, helper crosswalks, `sub_20DCE` snapshot mirrors, `EL19A` vs `8W83B`/`EL13A` diffs, Findings records, and prior bounded negatives.

## Findings and reconciliation — proportionate, not ceremonial

The WO report is the primary record of the investigation. Every report should state one concise disposition:

- **PROMOTE:** Create or update a stable finding when evidence materially changes a calibration object's identity, address, storage, geometry, axes/query domain, scaling, units, confidence, evidence status or XML disposition.
- **RECONCILE:** Add an additive reconciliation when the result corrects or materially qualifies an earlier interpretation. Preserve the earlier record and link both sources.
- **RECORD_ONLY:** Use for routine tracing, bounded negatives and useful technical results that do not materially change a calibration claim.

Formal findings are required for material calibration-knowledge changes, not for every WO. Do not flood the index with routine RAM traces or create a finding merely to satisfy a template. A provisional finding is acceptable when it clearly separates verified observation from hypothesis and records the unresolved boundary.

When promoting or reconciling, consult the relevant existing finding(s), allocate a new ID only when actually publishing the record, update `FINDINGS/INDEX.md`, and read back the record and index entry. Never overwrite a historical finding or another worker's report. If publication is LOCKED, preserve the complete draft with the WO's local result and continue technical work; do not allocate IDs or create a separate ledger just to wait.

The existing Findings index and record conventions remain the durable calibration-knowledge layer. Individual WO reports carry lifecycle status and recovery checkpoints. The protected `active_work_orders.md` file is a legacy FIFO compatibility snapshot and may contain stale entries; it does not assign, reserve, block or release work under the flat-pool policy.

## Reconciliation rules

Reconciliation is a normal part of the global work pool, not a coordinator-only duty.

- Compare new findings with the specifically relevant earlier WO reports and register claims. Reuse exact evidence and report anchors; do not conduct broad archive audits by default.
- If the current WO resolves a contradiction within its scope, state the old claim, corrected claim, evidence and confidence in the new report; append a concise reconciliation entry to the register.
- Never silently edit, overwrite or relabel another worker's report. Preserve it as historical evidence. A correction or synthesis is additive and points to both the old and new records.
- If a contradiction extends beyond the current scope, create a bounded reconciliation WO; include both source reports as dependencies only when they are genuine prerequisites. Do not leave a known material conflict unrecorded.
- Any worker may claim an `OPEN` (or legacy `RESERVED`) WO. Do not change an `IN_PROGRESS` WO without an explicit release or handoff.
- Keep status (active/closed/blocked), technical result (positive/negative/partial), and unresolved semantic boundary separate.

## Durable calibration knowledge preservation (effective 2026-11-23)

The authoritative calibration knowledge layer is `FINDINGS/INDEX.md`, governed by `FINDINGS/README.md`. Individual WO reports remain the lifecycle and checkpoint authority; the protected FIFO compatibility file is not the dispatch authority.

- Any result that materially changes a calibration object's proposed identity, geometry, axes/query domain, storage, scaling, units, confidence, XML disposition or evidence status MUST be promoted into a stable finding record. A sentence in a WO report or chat is not sufficient.
- Every finding must link to exact source evidence, source WO/report anchors, affected addresses and inventory/XML objects; distinguish observation, inference, confidence and unresolved boundary.
- When a finding changes an earlier interpretation, create an additive reconciliation record preserving old interpretation → corrected interpretation, reason and both source links. Never erase or silently rewrite historical claims.
- Update the address lookup in `FINDINGS/INDEX.md`; update calibration-inventory finding pointers only where the format supports safe additive changes. Keep the operational register to status and concise links.
- Do not flood the index with routine RAM-cell endpoint traces that do not affect calibration interpretation or reusable evidence methods.
- **Definition-build gate:** before generating or revising any XML definition, reconcile every included/affected object against the current findings and reconciliation index, then record the index revision and unresolved conflicts in a build manifest/report. Reading only recent WO summaries does not satisfy this gate.
- Existing evidence classes remain separate. The E678/E688 Rev Hang screenshot-finalized presentation is a narrow user-authorized exception; preserve their RPM presentation while recording timer-derived ROM query mechanics separately. Apply ROM reader/query/consumer evidence normally to all other tables and reconcile source conflicts.

## Recurring Project Knowledge and Process Review

Run the review defined in `CONTROL/PROJECT_KNOWLEDGE_PROCESS_REVIEW.md` every 25 additional WO closeouts across all lanes or every 30 calendar days, whichever comes first. A user-requested process review or a material protocol change may trigger one sooner. The first worker/session to observe the due trigger performs it; check the review log first to avoid duplicate work. This is a short repository-only maintenance review, not a new technical WO and not authority to alter another lane's lifecycle.

Use the five required lenses: knowledge coverage, contradictions, investigation efficiency, method improvement and fresh-session context integrity. Record a compact dated entry in the review log, including concrete actions or explicit no-change dispositions. Promote material calibration interpretations through the Findings system; preserve prior claims with additive reconciliation. Promote reusable methods to durable repository documentation. Do not treat chat history or saved memory as a substitute for missing repository evidence.

The acceptance test is whether a competent investigator without conversation access can resume from repository files without repeating major investigations or inheriting incorrect assumptions. Mark PASS only after checking the live register, protocol, findings/reconciliation index, recovery guide, current calibration baseline/build state and relevant linked reports. Otherwise mark PARTIAL or FAIL and name the blockers.

## ChatGPT context recovery

A fresh ChatGPT session must follow `CONTROL/CHATGPT_CONTEXT_RECOVERY.md`. Start with current WO discovery using `python tools/wo_registry.py discover-open` where available, then this protocol and the findings index; inspect structured OPEN, legacy RESERVED, IN_PROGRESS and ambiguous CLAIMED reports before choosing work. Do not use the protected legacy FIFO snapshot as a dispatch gate or assignment list. Do not treat saved memory, chat summaries or stale `PROJECT_STATE.md` snapshots as authoritative. Never claim repository state without current readback.

## Semantic evidence workstream

Semantic investigations are ordinary work in the same global pool; they are not a separate lane or fourth worker slot. The purpose is to move from verified locations and reader mechanics toward defensible input, function and output identities. The semantic hypothesis and identity-layer requirements below apply to WOs explicitly labelled `SEMANTIC`; they do not apply to every XML inclusion decision. Release 1 may include structurally verified objects under generic raw/provisional labels without resolving their full physical identity.

For every new WO labeled `SEMANTIC`, and every existing semantic WO before execution/continuation, include a falsifiable hypothesis record with:
- **Hypothesis:** proposed input, function, output or physical role/name.
- **Evidence:** exact EL19A addresses, instruction PCs, report/index anchors and any diagnostic/donor/literature references, clearly separated by source class.
- **Prediction:** the specific observation required if the hypothesis is correct.
- **Cheap discriminator:** the smallest bounded test that could falsify or distinguish it.
- **Result:** supported, weakened, rejected or unresolved; do not claim an unrun test.
- **Information gain:** which competing interpretations the test separates and why this test is the least-cost useful discriminator.

Each semantic WO and closeout must state which identity layer it advances: **input identity**, **function identity**, and/or **output identity**. A diagnostic-symbol join can name an input but cannot by itself name the table's function. Literature and donor labels generate or challenge hypotheses but are not target-side proof. Execution validation establishes software behavior only. Physical calibration identity requires target-side consumer/endpoint evidence and compatible units/branches.

Preserve the existing evidence grades (Reader-Verified, Query-Traced, Semantic-Strong). Do not redefine or promote them based on auxiliary flags. Where useful, record descriptive flags such as `QUERY_SYMBOL_JOINED`, `LITERATURE_CORRELATED`, `DONOR_CORROBORATED`, `EXECUTION_VALIDATED`, `SINK_ANCHORED`, and `PHYSICAL_IDENTITY_UNRESOLVED`; these flags are annotations, not evidence grades.

Semantic workstream phases:
1. identify the actual query input and join it to Consult Mode $22, OBD Mode $01 or named DTC source cells;
2. establish vocabulary from the repository's relevant tuning literature with page-level citations;
3. validate a bounded pure-software reader path by controlled execution and an independent reference model;
4. identify outputs by tracing backward from selected MMIO/actuator sinks through command variables and calculations to lookup results;
5. corroborate only the strongest candidates against independent donor definitions and diagnostic/literature references.

Two bounded companion tracks are authorized when recorded as explicit WOs in the global work pool: (a) static Mode $06 service-support/dispatch and, only if present, monitor ID/result/limit/scaling provenance; vehicle access remains deferred; (b) sink-first actuator tracing from selected existing MMIO census endpoints. Neither permits a broad firmware/peripheral emulator, live-vehicle testing, or an indiscriminate MMIO sweep.

Rank semantic tests by expected information gain across competing hypotheses, not by the number of addresses inspected. Reuse completed WO65106 MMIO and WO65173 diagnostic joins; do not repeat their inventories. Donor comparisons must be selective and must test a concrete discriminator; address matching or donor-name agreement alone is insufficient.

## Evidence and technical standards

- Record exact instruction PCs/listing anchors, effective addresses, widths, signedness, query and axis construction, search/interpolation/clamp behavior and branch conditions when available or relevant. Trace arithmetic and the first meaningful consumer when establishing a functional identity, resolving a material structural conflict, or validating a claimed runtime role—not as a universal prerequisite for a structurally correct raw/provisional XML entry. This relaxed structural-inclusion threshold is permanent from 2026-11-27.
- Separate verified facts, hypotheses and unknowns. A name resemblance, shape match, donor label or plausible units is not semantic proof.
- A bounded negative is a valid result when the search method and coverage are stated.
- Reuse named reports, indexes, reader mechanics and ROM/LST anchors. Do not repeat completed scans, helper censuses, inventories or broad searches.
- Do not widen scope merely because a downstream physical meaning remains unresolved. Record the exact stop boundary and create a separate follow-on only when it has a concrete discriminator.

## Git and shared-register discipline

### Publication gate and shared-repository discipline

`CONTROL/INTEGRATION_STATUS.md` is the publication gate. Fetch/read it immediately before publishing; do not rely on a cached copy.

- **UNLOCKED:** publish your authorized report/evidence and update the relevant WO's own lifecycle metadata on `main`. Use explicit paths, fetch the latest version before editing shared files, preserve concurrent changes, and read back every published file.
- **LOCKED or unreadable:** do not stage, commit, push or edit the protected shared register. Save the complete local result, mark it publication-pending in your WO/handoff, and continue with another independent technical task. Do not create a mandatory local ledger or stop work.
- The gate controls publication only. It never blocks investigation, analysis, local report preparation or selection of any available `OPEN` work.
- Any worker may publish its authorized work on a picked-up WO when the gate is UNLOCKED. No extra coordinator approval is needed for routine publication within the WO's scope.
- Use `main` only. Do not create branches or PRs; do not force-push, rewrite history, or use broad add/cleanup/reset operations.
- Before changing a WO report or its metadata, fetch its latest version and edit only the authorized WO/evidence paths. Do not edit the protected `active_work_orders.md` compatibility register. If a write is rejected, fetch again, reconcile concurrent changes and retry once. If it still fails, preserve the local result and report the exact error.
- Publish reports and required evidence/findings before marking a WO CLOSED. Read back the published artifacts and the WO metadata from remote `main`; only then report remote closure. Do not modify the protected legacy FIFO register as part of routine pickup or closeout.
- Use explicit authorized paths. Treat ignored, untracked and user-owned files as protected. Never use `git add .`, `git add -A`, `git clean`, destructive reset/restore or force-add.

## Closeout and stop conditions

- CLOSED — BOUNDED COMPLETE means the issued question was answered to its stated boundary, including a supported negative or unresolved external endpoint.
- BLOCKED is reserved for a genuinely unavailable required input/dependency. Explain the exact missing item and continue with another independent `OPEN` WO when possible.
- Do not leave a bounded, completed investigation active merely because physical semantics or a later external endpoint remain unknown.
- Stop only when no useful priority-aligned `OPEN` WO remains, a genuine technical/authorization blocker prevents safe work, or a repository write fails after one safe retry. Do not wait for another worker.

## Protected and user-owned material

Unless a specific WO explicitly authorizes the exact change, do not modify ROMs, LSTs, XML definitions, A2L files, workbooks, calibration catalogues, evidence indexes, scripts, tools or Library content.

All ignored, untracked and user-owned local files are protected. A .gitignore rule is not permission to inspect, read, open, move, rename, delete, back up, stage, commit, force-add or otherwise alter a protected file. Do not use git clean, reset --hard, broad checkout/restore, git add ., or git add -A.

In particular, using youtube videos.txt is a user-owned local file and must remain untouched and uncommitted. Do not open it, alter it, move it, delete it, back it up, stage it, commit it or force-add it. The .gitignore entry only keeps it out of ordinary Git status; it does not change ownership or grant permission.

## One-glance lane rules

| Metadata | Meaning |
|---|---|
| `status=OPEN` | Globally available |
| `status=IN_PROGRESS` | Claimed; other workers leave it alone |
| `status=BLOCKED` | Genuine blocker |
| `status=CLOSED` | Complete |
| `status=RESERVED` | Legacy claimable equivalent of OPEN; do not create new ones |
| `lane` | ID/allocation namespace only; not an execution restriction |

The work-order status commit on `main` is the claim record. A normal non-force push is fast-forward-only: concurrent claims from the same base cannot both win. The losing worker refreshes `main`; if the WO is no longer `OPEN`, it picks another available WO. No owner field, separate registry, lease, lock, FIFO or coordinator approval is needed.
