# ChatGPT Context Recovery Control — EL19A

**Purpose:** let a fresh ChatGPT session recover the project's actual state quickly without relying on compressed chat memory or stale summaries.

## Mandatory recovery sequence

1. Read current `CONTROL/WO*.md` discovery from remote `main`. `CONTROL/active_work_orders.md` is a protected, empty legacy FIFO artifact and is not a work-selection gate under the flat-pool policy.
2. Run `python tools/wo_registry.py discover-open` when a local checkout is available; otherwise inspect current `CONTROL/WO*.md` files on remote `main`. Choose from structured `OPEN` WOs according to user priority and real hard prerequisites; legacy `RESERVED` WOs remain claimable during migration. Claim by publishing `IN_PROGRESS` plus a unique owner to `main` before investigation. Treat another owner's `IN_PROGRESS` as owned and do not duplicate it. Legacy/unstructured entries are historical candidates requiring source reconciliation, not confirmed live assignments. Recent sequence `WO90037`–`WO90039` is CLOSED; verify the published evidence before starting any related follow-on work.
3. Read this file and `CONTROL/WORKER_PROTOCOL.md` for operating rules.
4. Read `FINDINGS/INDEX.md` and `FINDINGS/README.md` for the current technical-knowledge authority and migration state.
5. Read the relevant current WO report(s) and cited dependencies only as needed. Distinguish hard prerequisites from optional context.
6. Read the relevant calibration inventory and XML baseline/build manifest before definition work. Do not infer current state from `PROJECT_STATE.md` unless its synchronization block is current; it may be historical.
7. For technical questions, follow finding IDs to their source WOs/evidence. Chat summaries and memory are navigation aids, never technical authority.

Read `CONTROL/PROJECT_KNOWLEDGE_PROCESS_REVIEW.md` as part of recovery; its latest entry records known documentation gaps, contradictions, method changes and fresh-session test results. The review log is a diagnostic aid, not a substitute for the live register or findings index.

## ChatGPT default operating mode

For queue/progress inquiries, refresh `main` and report the actual current structured WO states, owners, recent completed outputs, blockers and next available task. Do not infer state from chat memory. For an outside evaluation, reconcile it against current artifacts and findings before generating tasks; update existing WOs when they already cover the work and create only non-duplicative bounded WOs for genuine gaps.

When the user has not supplied a new evaluation, continue the programme rather than waiting for one: on execution/continuation requests, select the highest-value available task under user priorities and perform as much as practical directly. Every substantial ChatGPT increment must have an existing or newly created WO, a published claim, a concrete stop condition and a durable checkpoint. Trivial status answers need no new WO.

Use local agents only for tasks that require a complete local workspace. After their outputs return, ChatGPT resumes as integrator: verify the returned provenance and execution evidence, reconcile it against source and current `main`, fix or integrate what is practical, and continue in the same parent objective through a separately bounded WO when needed. An agent handoff is not programme completion.

## Source-of-truth hierarchy

- Work-order lifecycle and active owner: structured metadata and the checkpoint in each `CONTROL/WO<ID>.md`.
- Work selection: structured `OPEN` WOs form one global claim pool; legacy `RESERVED` WOs remain claimable during migration. `active_work_orders.md` is an empty legacy FIFO compatibility artifact, not a second authority or a dispatch gate.
- Execution rules: `CONTROL/WORKER_PROTOCOL.md`.
- Calibration interpretation: `FINDINGS/INDEX.md` and linked finding/reconciliation records.
- Raw evidence: exact linked ROM/LST, screenshot, A2L, donor, diagnostic or literature artifact.
- Current calibration proposal: the designated calibration inventory, reconciled against findings.
- XML output: the designated immutable baseline plus its successor/build manifest.
- Chat history, saved memory and this recovery control: orientation only, subordinate to repository readback.

## Non-negotiable interpretation rules

- Do not present a WO closure count as a count of major semantic discoveries.
- Separate observation, inference, confidence, evidence grade and unresolved physical meaning.
- Do not silently overwrite an older interpretation; use additive reconciliation records.
- **Rev Hang exception:** E678/E688 retain the user's screenshot-finalized RPM presentation and values. Keep the ROM timer-derived 0–240 query domain as a separate runtime fact and investigate the mapping; do not replace those two finalized screenshot tables with timer-indexed curves.
- For all other calibration objects, apply ROM reader/query/consumer evidence normally. Screenshot/A2L/donor evidence remains source-specific and conflicts must be reconciled rather than automatically privileging one source.
- Before every XML generation/revision, reconcile the affected objects against the findings index, not merely recent WO summaries.
- Never claim an index migration, file update, commit or readback unless verified from GitHub in the current session.

## Minimal response format when user asks for project state

Report only what the request needs. For a restore-context handoff use:
- current WO / next action;
- dependencies;
- latest workbook or calibration baseline;
- blockers;
- relevant finding/reconciliation IDs;
- next exact action.

Avoid dumping historical queues, old project-state snapshots or unrelated memory. If live state is uncertain, reread the register instead of guessing.

## Update discipline

When a session makes a material project decision or discovers a reusable technical result:
1. Persist each independently useful, validated increment to its authorized evidence/report path; do not defer a large compilation until the end of a conversation.
2. Record the exact last verified checkpoint, completed outputs, unfinished operation and next executable action in the WO report.
3. Commit the exact source/report and verify remote readback.
4. Create/update finding and reconciliation records if calibration interpretation changes.
5. Update the calibration inventory pointers where affected.
6. Update the operational register only for lifecycle status and concise links.
7. Verify GitHub readback and record commit/blob SHAs in the response.

This file is a recovery guide, not a competing state register. Keep live status and technical claims in their authoritative files.

## Interruption recovery — mandatory

This section is the operational counterpart to the execution contract in `CONTROL/CHATGPT_WORKPATH_CONTROL.md`. It adds no parallel progress ledger.

### Resume procedure

1. Refresh remote `main`; identify the exact active WO from current structured metadata and its report.
2. Read the WO's latest checkpoint and verify the referenced report/evidence artifacts and their current blob/hash identities.
3. Confirm the last completed increment, the remaining acceptance conditions and the single next operation.
4. Do not repeat verified work. Do not infer that an operation ran merely because it appears in a prior chat message or an unverified draft.
5. Resume only the next operation inside the WO's existing scope. If the checkpoint conflicts with the source artifacts, stop and reconcile the discrepancy additively before continuing.

### Minimum checkpoint schema inside the existing WO

Each substantial increment must leave a compact checkpoint containing:

- **Checkpoint date and source revision:** remote `main` commit used.
- **Last verified increment:** one-sentence result, with exact function/PC/address/range anchors as applicable.
- **Evidence readback:** required artifact paths and current blob SHA / content hash; note anything local-only or publication-pending.
- **Source pins:** ROM, LST, A2L, donor or other input identity/hash relevant to the increment.
- **Unresolved boundary:** what is not known, what alternatives remain possible, and what was not searched.
- **Next operation:** one executable action with exact target function/address/file range.
- **Acceptance remaining:** explicit items still needed before the WO can close.

The checkpoint belongs in the WO report (or its already-authorized report/evidence package). Do not create a separate session log, scratch progress register or duplicate work order.

### Truncation or context-loss response

- A tool response marked truncated is incomplete. Re-fetch the required section in a smaller range or extract only the required fields. Never treat an unseen tail as inspected.
- If prior conversation context is missing, do not reconstruct technical facts from memory. Refresh `main` and recover from the last verified checkpoint and its cited evidence.
- If the current increment was not persisted, mark it unverified. Preserve only what can be reproduced from the current tool/source state; resume from the preceding verified checkpoint.
- If safe publication is unavailable, preserve the complete local result only where permitted, record publication as pending in the WO when that can be done safely, and tell the user exactly what remains unverified. Do not claim remote completion.

### Context-risk states

Context risk is not a token meter. ChatGPT cannot reliably inspect exact remaining context or predict a platform overflow point. Use the qualitative GREEN/AMBER/RED signals defined in `CHATGPT_WORKPATH_CONTROL.md`. RED means stop expanding the technical scope and recover a verified checkpoint first.

### Fresh-session acceptance

The process is not proven merely because these instructions are published. Mark fresh-session recovery **PARTIAL / NOT YET TESTED** until a separate clean conversation can identify a live WO, verify its checkpoint and continue at the next operation without repeating completed work. Record the outcome in the existing process review only after that test is actually performed.
