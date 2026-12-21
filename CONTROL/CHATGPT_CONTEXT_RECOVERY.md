# ChatGPT Context Recovery Control — EL19A

**Purpose:** let a fresh ChatGPT session recover the project's actual state quickly without relying on compressed chat memory or stale summaries.

## Current authority and mandatory advisory hook — 2026-12-18

Before substantive EL19A work, ChatGPT MUST read `CONTROL/CHATGPT_WORKPATH_CONTROL.md`. That file defines ChatGPT's current subordinate advisory role, user background, anti-overengineering rules, local-worker prompt conventions, and decision-support standard. This recovery file defines the repository read sequence; neither file substitutes for current project evidence.

**Authority correction:** the user is project owner and final decision authority. Gemini leads project architecture, strategy, priorities, sequencing, implementation/integration direction, and delivery oversight. ChatGPT is a subordinate/back-up consultant for independent research, evidence criticism, specific integration/implementation consultation, explanation, and backup support. ChatGPT must not assume project leadership, independently redirect the programme, or turn uncertainty into additional infrastructure by default.

**Stale-instruction safeguard:** date-bound ChatGPT assignments and historical work plans in this file—including the Dec 5 shift details below—must not be treated as current work orders or current sequencing merely because they remain documented here. Preserve them as historical technical context. Before acting on any such direction, reconcile it against current user/Gemini direction, live WOs, current calibration inventory/XML baseline, and current evidence. The active technical profile and next priorities must be established from current project records, not inferred from an old ChatGPT note.

## Mandatory recovery sequence

1. Read current root-level `CONTROL/WO*.md` discovery from remote `main`. `CONTROL/active_work_orders.md` is a protected legacy FIFO snapshot; it may contain stale rows and conflicting historical dispatch prose. It is not a work-selection gate or live assignment authority.
2. Run `python tools/wo_registry.py discover-open` when a local checkout is available; otherwise inspect current root-level `CONTROL/WO*.md` files on remote `main`. Choose a structured `OPEN` WO according to user priority and genuine hard prerequisites. Legacy `RESERVED` records remain claimable equivalents of `OPEN`, but do not create new ones. `IN_PROGRESS`, `BLOCKED` and `CLOSED` are not available; do not duplicate them. The optional legacy owner field does not affect availability. Treat old `CLAIMED` records as legacy and inspect their checkpoint before deciding whether they can return to `OPEN`. Legacy/unstructured discovery rows require source reconciliation before being treated as executable work. The protected FIFO snapshot does not determine availability.
3. Read this file, `CONTROL/CHATGPT_WORKPATH_CONTROL.md`, and `CONTROL/WORKER_PROTOCOL.md`. The workpath control is mandatory for ChatGPT's role and advisory behaviour.
4. Read the current integration gate, `FINDINGS/INDEX.md`, and `FINDINGS/README.md` for publication status and the current technical-knowledge authority/migration state.
5. Read the relevant current WO report(s) and cited dependencies only as needed. Distinguish hard prerequisites from optional context.
6. Read the relevant calibration inventory and XML baseline/build manifest before definition work. Establish the active protocol from current user/Gemini direction and current project records; do not blindly apply date-bound profile instructions copied into this recovery guide. Do not infer current state from `PROJECT_STATE.md` unless its synchronization block is current; it may be historical.
7. For technical questions, follow finding IDs to their source WOs/evidence, and check `EVIDENCE/outside_investigation_blocker_hints.md` before launching any trace so known tool/address traps are not repeated. Chat summaries and memory are navigation aids, never technical authority.

Read `CONTROL/PROJECT_KNOWLEDGE_PROCESS_REVIEW.md` as part of recovery; its latest entry records known documentation gaps, contradictions, method changes and fresh-session test results. The review log is a diagnostic aid, not a substitute for the live register or findings index.

## Historical Dec 5 Shift profile reference — verify before use

The following Dec 5 Shift decisions are preserved historical technical context, not an automatic statement of today's priorities or a current assignment. Apply them only after confirming that they remain consistent with the current Gemini-led programme and current repository baselines. The strict `pre-dec5-conservative` profile and `dec5-shift` profile remain documented as switchable historical/technical profiles per `CONTROL/DEC5_SHIFT_AND_PROTOCOL_PROFILES.md`.

Historically, the Dec 5 Shift included:
- SH7058-consensus promotion of names, scalings and axes, rather than reverting all objects to raw placeholders.
- A two-tier execution split between local-agent micro-WOs and subsystem/XML integration WOs.
- Preference for same-architecture SH7058 evidence over cross-architecture M4R shape-only matches.
- Reuse of `sub_20DCE` snapshot-bank mirrors and query-domain multipliers.
- Avoidance of documented dead ends and broad startup/interrupt/SCI parser deep dives unless they directly blocked a tuning surface or axis.

The specific WO ranges, XML versions, candidate counts, and sequencing in older notes are historical snapshots. Re-read the live records before using them.

## Source-of-truth hierarchy

- Work-order lifecycle: the `status` in each `CONTROL/WO<ID>.md`; its checkpoint records progress. The legacy owner field is optional and non-operative.
- Work selection: structured `OPEN` WOs form one global pool; legacy `RESERVED` WOs are claimable equivalents during migration. `IN_PROGRESS` marks a claimed WO. `active_work_orders.md` is a protected legacy FIFO snapshot, not a second authority or dispatch gate.
- Execution rules: `CONTROL/WORKER_PROTOCOL.md`.
- ChatGPT role and advisory behaviour: `CONTROL/CHATGPT_WORKPATH_CONTROL.md`.
- Calibration interpretation: `FINDINGS/INDEX.md` and linked finding/reconciliation records.
- Raw evidence: exact linked ROM/LST, screenshot, A2L, donor, diagnostic or literature artifact.
- Current calibration proposal: the designated calibration inventory, reconciled against findings.
- XML output: the designated immutable baseline plus its successor/build manifest.
- Chat history, saved memory and this recovery control: orientation only, subordinate to repository readback.

## Non-negotiable interpretation rules

- Do not present a WO closure count as a count of major semantic discoveries.
- Separate observation, inference, confidence (`[PROVEN]` vs `[SH7058-CONSENSUS]` vs `[P]` vs `[RAW]`), evidence grade and unresolved physical meaning.
- Do not silently overwrite an older interpretation; use additive reconciliation records.
- **Rev Hang exception:** E678/E688 retain the user's screenshot-finalized RPM presentation and values. Keep the ROM timer-derived 0–240 query domain as a separate runtime fact and investigate the mapping; do not replace those two finalized screenshot tables with timer-indexed curves.
- For calibration objects, apply the currently authorised protocol and target-side evidence. Reject cross-architecture M4R shape-only collisions unless confirmed by matching declared axes and relevant target architecture/context.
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
6. Update only the relevant WO's own lifecycle metadata and checkpoint. Do not update the protected legacy FIFO snapshot for routine claims, releases or closeouts.
7. Verify GitHub readback and record commit/blob SHAs in the response.

This file is a recovery guide, not a competing state register. Keep live status and technical claims in their authoritative files.
