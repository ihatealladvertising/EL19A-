# ChatGPT Context Recovery Control — EL19A

**Purpose:** let a fresh ChatGPT session recover the project's actual state quickly without relying on compressed chat memory or stale summaries.

## Mandatory recovery sequence

1. Read current root-level `CONTROL/WO*.md` discovery from remote `main`. `CONTROL/active_work_orders.md` is a protected legacy FIFO snapshot; it may contain stale rows and conflicting historical dispatch prose. It is not a work-selection gate or live assignment authority.
2. Run `python tools/wo_registry.py discover-open` when a local checkout is available; otherwise inspect current root-level `CONTROL/WO*.md` files on remote `main`. Choose a structured `OPEN` WO according to user priority and genuine hard prerequisites. Legacy `RESERVED` records remain claimable equivalents of `OPEN`, but do not create new ones. `IN_PROGRESS`, `BLOCKED` and `CLOSED` are not available; do not duplicate them. The optional legacy owner field does not affect availability. Treat old `CLAIMED` records as legacy and inspect their checkpoint before deciding whether they can return to `OPEN`. Legacy/unstructured discovery rows require source reconciliation before being treated as executable work. The protected FIFO snapshot does not determine availability.
3. Read this file and `CONTROL/WORKER_PROTOCOL.md` for operating rules.
4. Read `FINDINGS/INDEX.md` and `FINDINGS/README.md` for the current technical-knowledge authority and migration state.
5. Read the relevant current WO report(s) and cited dependencies only as needed. Distinguish hard prerequisites from optional context.
6. Read the relevant calibration inventory and XML baseline/build manifest before definition work, and enforce `CONTROL/DEFINITION_PROGRESS_POLICY.md` **§9 (2026-12-05 Finite-Space & SH7058-Consensus Override)**. Do not infer current state from `PROJECT_STATE.md` unless its synchronization block is current; it may be historical.
7. For technical questions, follow finding IDs to their source WOs/evidence, and check `EVIDENCE/outside_investigation_blocker_hints.md` before launching any trace so known tool/address traps are not repeated. Chat summaries and memory are navigation aids, never technical authority.

Read `CONTROL/PROJECT_KNOWLEDGE_PROCESS_REVIEW.md` as part of recovery; its latest entry records known documentation gaps, contradictions, method changes and fresh-session test results. The review log is a diagnostic aid, not a substitute for the live register or findings index.

## Dec 5 Shift active defaults (effective 2026-12-05; updated 2026-12-06 — switchable per `CONTROL/DEC5_SHIFT_AND_PROTOCOL_PROFILES.md`)

Unless explicitly instructed by the user to re-implement **`pre-dec5-conservative`** (per `CONTROL/DEC5_SHIFT_AND_PROTOCOL_PROFILES.md`, which preserves `EL19A_release1_conservative_v17.xml` and `romraider_xml_export.py --protocol-profile pre-dec5-conservative`), a fresh session operates under the **`dec5-shift`** profile and MUST advance `CALIBRATIONS/EL19A_SH7058_tunable_v7.xml` → `v8.xml` along these active decisions rather than drifting silently into raw-only paralysis:
- **Never strip tunable consensus back to `Raw_UBYTE`/`Axis_Raw` (`WO90220`):** `v7` fixed inline XML formatting and query-domain splits (`321` tables, `348` axes, `xml-audit` `valid=True`), but `311/321` tables (`73/83` named functional tables + ignition `0x09B2E/0x09C2E/0x09DAE`) are still `Raw_*`. Promote convergent same-architecture SH7058 names, `COMPU_METHOD` scalings, and axes under `[SH7058-CONSENSUS]` / `[P]` per `CONTROL/DEFINITION_PROGRESS_POLICY.md` §9 & §9.5 (leaving `EL19A_release1_conservative_v*` untouched).
- **Preserve the Two-Tier execution split:** Local agents process the tightly bounded single-surface micro-WOs (`WO90146`–`WO90219`) continuously (`RECORD_ONLY`, no XML edits). ChatGPT/integrators focus on `WO90220`–`WO90223` (batch consensus scaling into `v8`, Fuel/K-value/Injector latency, Rev/Speed limiters, VTC/MAF/variant pruning) and folding closed micro-WO facts into `v8+`—not duplicating individual micro-WOs or forbidding XML updates in Tier-B WOs.
- **Prioritize SH7058 twins over cross-arch M4R Pearson matches:** Do NOT stamp M4R (`RD9A0200_INV.A2L` / `RD96C000_INV.A2L`) shape-only labels (`id_knks_thd_add`, `0/44` axis matches) onto EL19A tables. Use `23710-EE310`, `23710-8W83B`, `23710-EL13A`, `CF48D`, `64811000p2_m.a2l`, `RFCC_2XHK19BDF1.a2l`, and `STAGE3_EL19A_UNIFIED_LEADS`.
- **Use `sub_20DCE` snapshot bank mirrors in axis resolution:** `0x020EF0` (`0x021F3C`, 96B) and `0x020F08` (`0x021FFC`, 40B) mirror live OBD/Consult banks (`FFFF85C4->859C`, `FFFF8534->84D4`, `FFFF84A4->849A`). Propagate PID domains + helper multipliers (`×1`, `×4`, `×16`) across dependent tables per `EVIDENCE/EL19A_SNAPSHOT_AND_QUERY_DOMAIN_MAP_V1.md` and `EVIDENCE/EL19A_HELPER_AXIS_QUERY_MULTIPLIER_CROSSWALK_V1.md`.
- **Hard stop on dead ends & startup/protocol deep dives:** Do NOT repeat `WO65118` double-scaled `w`/`l` EAs, `off_808B4 > 0xC5`, `0xFFFF1800` Flash-buffer confusion, Q4 `0xFF` padding, or multi-round cold-start/interrupt/SCI diagnostic parser deep dives (`WO90092`-style) unless directly blocking a tuning surface/axis.

## Source-of-truth hierarchy

- Work-order lifecycle: the `status` in each `CONTROL/WO<ID>.md`; its checkpoint records progress. The legacy owner field is optional and non-operative.
- Work selection: structured `OPEN` WOs form one global pool; legacy `RESERVED` WOs are claimable equivalents during migration. `IN_PROGRESS` marks a claimed WO. `active_work_orders.md` is a protected legacy FIFO snapshot, not a second authority or dispatch gate.
- Execution rules: `CONTROL/WORKER_PROTOCOL.md`.
- Calibration interpretation: `FINDINGS/INDEX.md` and linked finding/reconciliation records.
- Raw evidence: exact linked ROM/LST, screenshot, A2L, donor, diagnostic or literature artifact.
- Current calibration proposal: the designated calibration inventory, reconciled against findings.
- XML output: the designated immutable baseline plus its successor/build manifest.
- Chat history, saved memory and this recovery control: orientation only, subordinate to repository readback.

## Non-negotiable interpretation rules

- Do not present a WO closure count as a count of major semantic discoveries.
- Separate observation, inference, confidence (`[PROVEN]` vs `[SH7058-CONSENSUS]` vs `[P]` vs `[RAW]`), evidence grade and unresolved physical meaning—**without** withholding tunable SH7058-consensus scalings/axes or reverting to `Raw_*` placeholders.
- Do not silently overwrite an older interpretation; use additive reconciliation records.
- **Rev Hang exception:** E678/E688 retain the user's screenshot-finalized RPM presentation and values. Keep the ROM timer-derived 0–240 query domain as a separate runtime fact and investigate the mapping; do not replace those two finalized screenshot tables with timer-indexed curves.
- For all other calibration objects, apply ROM reader/query/consumer evidence, `sub_20DCE` snapshot-alias propagation, and SH7058-consensus rules (`DEFINITION_PROGRESS_POLICY.md` §9). Reject cross-arch M4R shape-only collisions unless confirmed by matching declared axes and SH7058 context.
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
