# Project Knowledge and Process Review

**Purpose:** keep the repository independently usable as the project's memory. Conversation history and saved memory are supplementary navigation aids, never required technical authority.

## Recurrence

Run a short review at the first of:
- every 25 additional WO closeouts across all lanes; or
- 30 calendar days after the previous review.

The first worker/session to notice the threshold performs the review from current `main`. Check this log before starting; if another session has already recorded the due interval, do not duplicate it. A review is a bounded repository-maintenance task, not a new technical WO and not permission to change another lane's lifecycle. Re-read the latest file SHA before appending and verify readback.

## Five-point review

1. **Knowledge coverage:** list material conclusions still found only in WO reports or chat; identify the smallest migration needed into `FINDINGS/INDEX.md`, a durable method note, or another authoritative repository file. Chat-only claims are migration candidates, not facts.
2. **Contradictions:** identify superseded/current conflicts in labels, axes, query domains, dimensions, scaling, units or semantics. Link both sources and record additive reconciliation; do not silently rewrite history.
3. **Investigation efficiency:** name productive WO families and their reusable outputs; flag repeated negative boundaries, duplicate scope or low-information work. Add precise no-repeat guidance or retire/re-scope only through the normal lane lifecycle.
4. **Method improvement:** capture reusable reader patterns, comparison/alignment techniques, evidence rules and validation methods in a durable index/protocol with provenance and limits.
5. **Context integrity:** test whether a fresh investigator can reconstruct current assignments, findings, baseline, dependencies and blockers from repository files alone. Record missing links, stale snapshots and the exact recovery-path correction.

## Required entry format

Append one compact entry per review:

- **Date / reviewer / trigger:** date, session or lane, and WO-count or 7-day trigger.
- **Coverage:** highest-value WO-only/chat-only knowledge and migration disposition.
- **Contradictions:** unresolved or reconciled conflicts; affected finding/reconciliation IDs.
- **Efficiency:** productive/repetitive families and concrete no-repeat or reprioritization action.
- **Methods:** reusable methods promoted or missing documentation.
- **Fresh-session test:** PASS / PARTIAL / FAIL, with missing repository artifact(s) and exact repair.
- **Actions:** files changed, or explicit “none”; commit and readback SHA.

## Acceptance test

**Could another competent investigator, with no access to conversation history, resume the project without repeating major investigations or inheriting incorrect assumptions?**

A PASS requires that the live register, operating protocol, findings/reconciliation index, context-recovery guide, current calibration baseline/build state and linked source reports provide a coherent route to the current project state. Otherwise mark PARTIAL or FAIL and name the blockers. Do not claim PASS merely because files exist; verify that the links and current claims agree.

---

## Review log

## Review entry — 2026-11-25

- **Date / reviewer / trigger:** 2026-11-25 / ChatGPT integrator / first review after the findings-preservation control was adopted; more than ten additional WO closeouts were visible across the lanes.
- **Coverage:** Recent WO-only material includes the MAF scaling FOUND result (0x0F712 axis / 0x10F8A curve), the 0x848A/0x848B object-type distinction, the 0x8550 mDSHCUT premise conflict, and the corrected GBR-derived addresses in WO65865/WO65883/WO65886. WO66032 is queued to perform the bounded backfill; no FND/REC promotion is claimed by this review.
- **Contradictions:** WO65865's no-reader/no-writer result for FFFF1DB4 conflicts with WO65817's proposed mDSHCUT bit gate; WO65847's RAM-vs-ROM result for 0x848A/0x848B limits the earlier paired D/N interpretation in FND-000004/REC-000004; WO65883 corrects the staging/source addresses previously called FFFF109E and FFFF1054+0x2EC. These require source-linked reconciliation, not edits to historical WO reports.
- **Efficiency:** The highest-value method correction is per-function GBR resolution across function boundaries; fixed line windows and reuse of a nearby routine's GBR base are unsafe. Routine flag-consumer follow-ons should not be multiplied once a bounded internal-state/no-output result is established.
- **Methods:** Added a mandatory WO findings-disposition gate, a standing narrow authorization for FND/REC/index and safe existing inventory-pointer updates, collision-safe ID/index publication instructions, and a DEFERRED rule requiring a queued reconciliation WO.
- **Fresh-session test:** PARTIAL. The live register, worker protocol, Findings README/index and relevant recent WO reports were checked. The context-recovery guide and current baseline/build-manifest state were not re-audited in this maintenance pass; WO66032 remains pending for the historical findings backfill.
- **Actions:** Updated `CONTROL/WORKER_PROTOCOL.md`, `FINDINGS/README.md`, created `CONTROL/WO66032.md`, and assigned WO66032 to Worker 2 in `CONTROL/active_work_orders.md`. Commits: `2e39c794`, `346538a1`, `e9725cc1`, `a8b68d6d`, `e84e1522`, `c2ad9f5e`. Readback verification pending final integration check.



## Review entry — 2026-12-04 (conversation-resilience and control-model audit)

- **Date / reviewer / trigger:** 2026-12-04 / ChatGPT integrator / user-reported stream/context exhaustion and repeated cross-chat work-order continuation.
- **Coverage:** Durable WO reports, evidence artifacts, `CHATGPT_CONTEXT_RECOVERY.md`, `CHATGPT_WORKPATH_CONTROL.md` and this recurring review already exist. WO90037 demonstrates incremental persistence: five consecutive commits produced a target-role report, JSON, TSV and provenance companions before the investigation was complete. The technical work was therefore preserved; the remaining failure was discovering and resuming it reliably after a reset.
- **Contradictions:** `active_work_orders.md` describes only the three Worker 1-3 FIFOs and those queues are currently empty; it does not enumerate coordinator-owned standalone investigations. WO90034-WO90037 use `lane=standalone`, with WO90037 currently `IN_PROGRESS`. The old recovery sequence treated the FIFO register as if it alone exposed all current lifecycle state. Metadata validation also did not accept the standalone lane / IN_PROGRESS state already in use; run 47327870188 (run 858, commit 97bfb861) failed at validation and skipped the registry tests.
- **Efficiency:** Resume WO90037 from its committed report and companions; do not reconstruct its technical investigation from previous chats. The latest report checkpoint has already resolved the caller stack gates and corrected several earlier register/selector attributions. Remaining work is now the upstream producer provenance for `FFFF1D3B` / `FFFF1CD1`, `FFFF85DA`, and `FFFF97C8` / `FFFF97D0`, plus any first meaningful consumers needed to establish physical meaning. The report records bounded direct-writer negatives; computed/aliased/bulk updates remain possible and must not be ruled out.
- **Methods:** Recovery now distinguishes Worker 1-3 assignment queues from unqueued coordinator WO status, requires scanning current `CONTROL/WO*.md` records, and requires increment-level persistence plus a precise last-verified checkpoint. Lane ranges remain ID-allocation ranges; the live worker FIFO validates actual owner/lane assignment. `IN_PROGRESS` is an explicit active state, and `standalone` is registered for current coordinator work. No second queue or progress ledger is introduced.
- **Fresh-session test:** PARTIAL. The current repository state and exact WO90037 outputs were recovered without relying on the earlier technical chats, but a separate clean conversation has not yet performed the end-to-end resume test. A PASS must wait until a fresh investigator reads the updated recovery guide, locates WO90037, verifies its last checkpoint and continues without repeating completed trace work.
- **Actions:** Updated `CONTROL/registry_pins.json`, `tools/wo_registry.py`, `tools/test_wo_registry.py`, `CONTROL/WORKER_PROTOCOL.md`, `CONTROL/CHATGPT_CONTEXT_RECOVERY.md`, `CONTROL/CHATGPT_WORKPATH_CONTROL.md` and this review log. No calibration interpretation, XML, ROM/LST, work-order assignment or FIFO was changed. The new validation run and all remote readbacks must be checked after publication.


### Post-publication CI readback — 2026-12-04

- The above changes were published atomically to `main` in commit `6fb3c26c50dcbe0c644f3ea257dd3aca2de2f1cb`; all seven changed files were fetched back and their Git blob SHAs matched the commit tree.
- Metadata-validation workflow run **862** (`47330889930`) executed `python3 tools/wo_registry.py validate` and **FAILED** before the registry test steps; both test steps were skipped. Therefore neither repository-wide validation nor the new regression test is yet verified as passing.
- Exact remaining validator findings:
  - `WO70110.md`, `WO70111.md`, `WO70135.md`, `WO70137.md`: missing structured `WO_META`.
  - `ARCHIVE/2026-12-06/closed-work-orders/WO70116.md`: metadata status is `CLOSED — BOUNDED COMPLETE`, not canonical `CLOSED`.
  - `ARCHIVE/2026-12-06/closed-work-orders/WO70132.md`, `WO70134.md`: explicit legacy values `priority=HIGH`, `lane=worker1` are outside the current registry vocabularies.
  - `WO90023.md`: malformed JSON caused by an unescaped Windows path backslash at line 11, column 13.
- These are source-record issues, not reasons to alter technical evidence. WO70110/70111 contain explicit owner/lane/priority/status fields and can be structured without invention; WO70116's body confirms its canonical closed disposition; WO90023's JSON path can be escaped without changing the path. WO70132/70134 explicitly say Worker 1 / HIGH but need a documented vocabulary mapping, not an arbitrary guessed P-level. WO70135/70137 lack complete canonical metadata; do not fabricate missing priority/assignment details merely to clear CI.
- **Current validation disposition: FAIL / PARTIAL REPAIR.** The recovery and standalone-state changes are persisted and read back, but repository-wide metadata validation remains failed. The next action is a bounded metadata reconciliation of the ten exact cases above, preserving source statements and distinguishing safe normalization from unresolved fields. No worker FIFO or technical calibration work should be blocked by this publication check.



### Focused regression result and reset checkpoint — 2026-12-04

- **Current main before this review append:** `862ca0fb614a029a0ce7a8af0713a39186e8e9ea`. The coordinator-control repair is in `6fb3c26c50dcbe0c644f3ea257dd3aca2de2f1cb`; the latest WO90037 status refresh is in `b7fc48e0df24ec14e36552cd95604b125e224433`.
- **Focused CI:** run 866, `47331711647`, executed three targeted registry regressions despite the earlier validator failure. All three passed: standalone/transferred-ID validation, unknown-lane/ambiguous-owner rejection, and overlapping-scope non-locking behavior. The result was `Ran 3 tests ... OK`.
- **Full validation remains FAIL:** the same ten record metadata errors remain in WO70110, WO70111, WO70116, WO70132, WO70134, WO70135, WO70137 and WO90023. The general registry and legacy-sidecar test steps remain skipped by the workflow after validator failure. Do not describe run 866 as a green CI pass.
- **WO90037 restart point:** latest report blob `1762102785162c9b05fad76640abd13717e89ac4`. Latest target-role companions read back on main: MD blob `f4317e6b1a3f3d03a6f3ce4854970bf18c9c7166`; JSON blob `c705901e2612e3ed19b170a70e2650c22f0a1e93`; TSV blob `0b2eb2cd3ea377b6caef1dcc8aad2112d8389ed8`. The stack gates and call-side register corrections are already resolved. Continue with source/producer provenance for `FFFF1D3B` feeding `FFFF1CD1`, `FFFF85DA`, and `FFFF97C8/FFFF97D0`; preserve the bounded negative direct-writer findings and do not exclude computed/aliased/bulk updates. No physical curve units or XML semantics are established.
- **No control migration falsely claimed:** three worker FIFOs remain unchanged; standalone WO discovery is now part of fresh-session recovery, but the full flat-pool control migration and a clean-session end-to-end recovery test are still outstanding.


### Metadata repair and clean CI checkpoint — 2026-12-04

- **Repair commit:** `811a36c0899ff33a1a62f45e1b70e7c961c876cf`. It records explicit metadata on WO70135 and WO70137 while preserving unavailable priority as JSON null and unavailable lane as the non-operational `legacy` marker. The registry now allows an explicit source-authored `HIGH` priority and closed historical Worker-slot lane labels without coercing them to P-level or execution-lane values. A regression test covers these preserved values.
- **Previously repaired records:** WO70110/WO70111 now have structured metadata copied from their explicit headers; WO70116 uses canonical metadata status `CLOSED`; WO90023's Windows source path is correctly JSON-escaped. WO70132/WO70134 retain their explicit `HIGH` / `worker1` fields.
- **CI PASS:** Work-Order Metadata Validation run **874** (`47333780635`) on commit `811a36c0899ff33a1a62f45e1b70e7c961c876cf` completed SUCCESS. Results: full repository metadata/FIFO validation passed; focused recovery tests **3/3 passed**; full work-order registry suite **15/15 passed**; legacy metadata sidecar tests **21/21 passed**.
- **Scope discipline:** No worker FIFO/assignment, technical calibration interpretation, ROM/LST, XML, workbook or Findings record was changed. The original full-flat-model migration remains unfinished; this patch only makes the actual mixed worker/standalone state discoverable and validator-compatible.
- **Fresh-session acceptance:** Still PARTIAL until a separate clean conversation independently reads the updated recovery guide and resumes WO90037 without this chat's history.


## Review entry — 2026-12-04 (flat-pool protocol and technical follow-on closeout)

- **Date / reviewer / trigger:** 2026-12-04 / ChatGPT integrator / continued user-directed incremental correction after the clean metadata CI checkpoint.
- **Coverage:** The discover-open command is a deterministic, read-only navigation view exercised in CI. The latest successful discovery run reported 75 non-CLOSED report candidates: five structured and 70 legacy/unstructured, with zero malformed metadata. The view separates structured tasks from legacy candidates so stale text-derived lifecycle labels are not presented as equivalent to current structured assignments.
- **Contradictions:** The protected CONTROL/active_work_orders.md still contains empty Worker 1-3 FIFOs and old FIFO-only dispatch prose. It is not edited because it is explicitly protected/generated. The worker protocol establishes a flat-pool policy for structured WOs: any worker can pick a RESERVED WO, irrespective of creator or ID-allocation lane; IN_PROGRESS plus owner identifies the single current executor. The protected register remains a documented residual inconsistency, not an operative dispatch gate.
- **Efficiency:** WO90037 and its comparator-state continuation WO90038 have both reached CLOSED. WO90038's published MD/JSON/TSV are present and were read back. Its critical result is that the range fill and explicit reset both write zero to FFFF9728 before the callback sweep; no nonzero post-reset update is proven in the audited direct/copy paths, but computed/aliased writes and opaque post-reset callee effects remain possible. Do not repeat the direct-reference/copy audit.
- **Methods:** Fresh-session recovery uses python tools/wo_registry.py discover-open; inspect structured RESERVED entries as available work, IN_PROGRESS entries as owned, and legacy/unstructured rows only as historical candidates until reconciled. Work selection is controlled by user priority and real hard prerequisites, not FIFO position, lane, creator or owner on a RESERVED record.
- **Fresh-session test:** PARTIAL. CI proves discovery, metadata validation and the registry/sidecar regressions, but a separate clean conversation has not yet demonstrated end-to-end resumption without access to this conversation. The protected FIFO register also retains contradictory historical prose; do not claim the control migration is fully reconciled.
- **Actions:** Removed remaining worker-FIFO / semantic-lane assumptions from the worker protocol, aligned recovery/workpath instructions with the global pool, and recorded the WO90037/WO90038 closeouts. No worker FIFO file, XML, ROM/LST, Findings or calibration values were changed. Remote readback and the latest validation result must be recorded.


### Status-discovery reconciliation after toolchain WO closeouts — 2026-12-04

- **Validation:** Work-Order Metadata Validation run 886 (47336311855) on commit 543ace21471b3c19a07f59d22f1a430a31a28540 completed SUCCESS: metadata/FIFO validation, focused recovery tests, complete registry suite, legacy metadata sidecar tests, and read-only discovery all passed.
- **Lifecycle cleanup:** WO70125 and WO70126 had completed reports and all six authorized output artifacts present on remote main, but their structured metadata remained RESERVED. Their lifecycle metadata and report headers are now CLOSED; WO70126's obsolete “do not start until Worker 1 FIFO predecessor” sentence was replaced with the flat-pool disposition. No deliverables or technical source files were modified.
- **Current discovery snapshot:** 73 non-CLOSED report candidates remain: 3 structured and 70 legacy/unstructured; 0 malformed. Structured set: WO70130 (CLAIMED; inspect current owner/checkpoint before takeover), WO90015 (RESERVED; available for any worker), WO90039 (IN_PROGRESS; active coordinator task; do not duplicate). WO90037/WO90038 are CLOSED.
- **Next eligible task:** WO90015 is the only structured P1 RESERVED item in this snapshot. Its hard prerequisites WO90014 and WO90012 are both CLOSED. A new executor may pick it from the global pool; the former reserve lane/creator is not an access restriction.
- **Fresh-session acceptance:** Still PARTIAL pending a true separate-chat resume test. The protected active_work_orders.md compatibility file remains empty and still contains outdated FIFO prose; it was not edited.


## Review entry — 2026-12-04 (WO90015 exact evidence join and publication boundary)

- Reconciled all 1,471 original G35/MR18 pair rows and 2,942 endpoint appearances to 1,091 distinct observations in the pinned 155,276-row full-geometry export. Production row IDs were recomputed; every copied source field matched; zero mismatches.
- Scanned the exact 431,940-row XML crosswalk and produced 9,517 endpoint links across 228 observations and 434 pair rows. Deduplicated document identities: 19 independent, 46 near-duplicate, 2 copied A2L, 2 inherited XML. All 1,783 geometry conflicts retained; every XML row remains non-target-proof.
- Two exact EL19A endpoints (0x10F8A and 0x0F10E) match by decoded SHA/address/extent/payload and occur in six MR18 pair rows. No G35 match or cross-ROM borrowing. The first join missed 0x0F10E due to leading-zero normalization (F10E versus 0F10E); the key was corrected and regressions require both endpoints and six pair rows.
- Axis storage descriptors cover 577/1,091 endpoints; no raw target axis bytes, decoded values or target-axis placements exist. EL19A catalogue context (Sentra/MR20DE) conflicts with documented Versa/MR18DE; both are preserved.
- No physical table names, units, conversions, semantic-equivalence, target-proof claims or evolution events promoted.
- Three detail TSVs validated locally with exact denominators/hashes. ZIP bundle SHA-256: `e85e12aaf8a530220d8e980942f08b2df18aa730db055519293f0573069c9f3a`. Report and compact JSON summary are committed in this checkpoint; individual remote publication/readback of the three TSVs remains pending, so WO90015 remains IN_PROGRESS.
- WO90039 is CLOSED. Flat-pool pickup remains the active policy; protected legacy FIFO file untouched. Fresh-session acceptance remains PARTIAL pending a separate-chat resume test.


### Post-publication validation — 2026-12-04

- WO90015 report and compact JSON summary were read back from main at commit 27481d689b7776faf51ea10955c9449e7815e23b.
- Work-Order Metadata Validation run 890 (47340701461) passed all steps: metadata validation, focused recovery tests, full registry tests, legacy metadata sidecar tests and discovery.
- Discovery snapshot: 72 non-CLOSED report records, 2 structured (WO70130 CLAIMED; WO90015 IN_PROGRESS), 70 legacy/unstructured and 0 malformed.
- WO90015 remains IN_PROGRESS solely for publication/readback of the three detailed TSVs. No semantic promotions or calibration changes.

### WO90015 remote evidence publication and lifecycle closeout — 2026-12-04

- The user supplied `EVIDENCE/wo90015/` as the remote location for the missing detailed artifacts. Main upload commit `b5d17d5ebb44fcda631a1f257c8f7813490f48de` contains the pair TSV, endpoint TSV, XML declaration TSV, report, summary JSON and five-file ZIP.
- All three detailed TSVs were checked against the generated local files. File sizes, SHA-256 values, and Git blob identities match exactly: pair TSV 1,471 rows / 2,656,930 bytes; endpoint TSV 1,091 rows / 1,827,859 bytes; XML declaration links 9,517 rows / 10,147,511 bytes. No transfer corruption or row loss.
- The report and ZIP also match their generated local bytes. The standalone summary's embedded report byte-count/SHA-256 entry was stale; it was corrected to the published 6,397-byte report in commit `6362b03578f226d4362b830bc8e991022b65a860`. The ZIP is retained as the original five-file generated snapshot with its pre-correction summary copy; the standalone repository JSON is authoritative for the corrected pin.
- `CONTROL/WO90015.md` status is now canonical `CLOSED`, with remote paths, row counts, hashes and the ZIP-summary caveat documented. `CONTROL/CROSS_ROM_CALIBRATION_INTELLIGENCE_PLAN.md` §14 records the completion in commit `6c81bfeea928a7133672dbb5190e2e88c0d6ba2d`.
- Technical boundary remains unchanged: no table physical names, units, conversions, semantic-equivalence claims, target proof or calibration-evolution events were promoted. No ROM binaries, calibration XMLs, matcher outputs or the protected FIFO compatibility artifact were changed.
- Work-Order Metadata Validation run 894 (`47344711833`) succeeded on closeout commit `726289cc54de097993c21e1b7cde10eb0a795f6e`: metadata validation, focused standalone/transferred registry regressions, full work-order registry tests, legacy metadata sidecar tests and read-only discovery all passed. Discovery returned 71 non-closed candidates: 1 structured (`WO70130` CLAIMED), 70 legacy/unstructured, 0 malformed; WO90015 is absent because it is CLOSED.


## Review entry — 2026-12-05 (outside consultation & durable strategic pivot)

- **Date / reviewer / trigger:** 2026-12-05 / outside consultation requested by project owner / user flagged that published XMLs (`EL19A_release1_conservative_v10.xml`, `EL19A_M4R_master_tree_v1.xml`) and the Comparison Kit were not producing a tunable EL19A definition despite reduced end-to-end trace stipulations.
- **Coverage & Contradictions:** Direct audit showed `EL19A_release1_conservative_v10.xml` (`2/286` non-raw axes, `10/260` non-raw data) and `EL19A_M4R_master_tree_v1.xml` (`2/434` non-raw axes, `10/441` non-raw data) regressed in practical tuneability from `EL19A_best_guess_provisional_full_definition.xml` (`251/288` non-raw axes, `21/261` non-raw data). Meanwhile `tools/romraider_xml_export.py` stalled at `target_verified_count=0` (`Raw_*` gating), keeping `STAGE3_EL19A_UNIFIED_LEADS.md` (`166` exact 541-corpus donors, `112` V6 brackets) and `PROFILED_DONOR_VERSA_MATCHES_2026-12-03_QA_V1.md` (`105` exact+axes in `23710-EE310`, `74` in Qashqai, `57` in Juke, `37` in `CF48D`) unused, while M4R cross-arch Pearson shape collisions stamped `25` `[CONST/FLAT]` tables as `id_knks_thd_add` (`82` under `Knock & Misfire Control`).
- **Efficiency & Methods:** Three high-payoff unblocks were codified into permanent control rules: (1) authorize `INCLUDE_CONSENSUS` (`[SH7058-CONSENSUS]` / `[P]`) for names, `COMPU_METHOD` scalings, and axes when same-architecture SH7058 signals + compatible arithmetic agree, while banning cross-arch M4R shape-only promotions; (2) propagate `sub_20DCE` RAM snapshot mirrors (`0x021F3C`: `FFFF8534->84D4`, `0x021FFC`: `FFFF85C4->859C`, `FFFF84A4->849A`) + reader shifts (`×1`, `×4`, `×16`) to unlock RPM/Load/Temp axes in batch; (3) apply finite-space elimination (`[CONST/FLAT]` quarantine, `EL19A` MT vs `8W83B` AT / `EL13A` CVT diff, sink-first Fuel/Ignition/VTC/ETC closeout) and stop chasing documented dead ends (`EVIDENCE/outside_investigation_blocker_hints.md`: `WO65118` double-scaled `w`/`l` EAs, `off_808B4 > 0xC5`, `0xFFFF1800` Flash-buffer vs struct-base, Q4 `0xFF` padding).
- **Actions:** Updated `CONTROL/DEFINITION_PROGRESS_POLICY.md` (§9), `CONTROL/CHATGPT_CONTEXT_RECOVERY.md`, `CONTROL/CHATGPT_WORKPATH_CONTROL.md`, `CONTROL/WORKER_PROTOCOL.md`, `CONTROL/CROSS_ROM_CALIBRATION_INTELLIGENCE_PLAN.md`, `CONTROL/EL19A_AXIS_COMPLETION_PLAN.md`, `CONTROL/PROJECT_DIRECTION_2026-11-26.md`, `CALIBRATIONS/RELEASE1_PLAN.md`, `CALIBRATIONS/README.md`, `PROJECT_STATE.md`, `README.md`, and `tools/ROLLOUT_STATUS.md`. Protected generated files (`CONTROL/active_work_orders.md`, `CONTROL/WO_LIVE_INDEX.md`), ROMs, XMLs, and workbooks remain untouched.


### Dec 5 Shift reconciliation & protocol-profile codification — 2026-12-05

- **Trigger:** User requested naming the 2026-12-05 transition **"the Dec 5 Shift"**, documenting both tracks cleanly, and making future re-implementation of previous protocols (`pre-dec5-conservative`) straightforward without destroying evidence or conflicting with ongoing work.
- **Parallel tracks verified:**
  - `pre-dec5-conservative`: `CALIBRATIONS/EL19A_release1_conservative_v17.xml` (`375` unique objects via `tools/merge_el19a_release_delta.py`), `tools/context_aware_scantool.py`, and `tools/romraider_xml_export.py --protocol-profile pre-dec5-conservative` (strict default `allow_sh7058_consensus=False`, `separate_const_flat=False`).
  - `dec5-shift`: `EVIDENCE/EL19A_SNAPSHOT_AND_QUERY_DOMAIN_MAP_V1.{md,json,tsv}`, `CALIBRATIONS/EL19A_SH7058_tunable_v1.xml` (`313` audited surfaces, `0` swapped axes, `108` `[CONST/FLAT]` quarantined, `37` M4R leads quarantined, `39` `EL13A` sister-ROM diffs flagged), `tools/romraider_xml_export.py --protocol-profile dec5-shift`, and `CONTROL/EL19A_15H_FINITE_SPACE_ROADMAP.md` (`WO90040`–`WO90043`).
- **Registry hygiene observation:** `python3 tools/wo_registry.py validate` currently flags `WO90080.md`, `WO90081.md`, and `ARCHIVE/2026-12-06/closed-work-orders/WO90082.md` for missing `"lane"` in `WO_META`; preserved untouched per anti-overwrite rule and documented in `CONTROL/DEC5_SHIFT_AND_PROTOCOL_PROFILES.md`.
- **Actions:** Created `CONTROL/DEC5_SHIFT_AND_PROTOCOL_PROFILES.md`, updated dec5-shift control headers to reference explicit profile switching/reversibility, and added `--protocol-profile {pre-dec5-conservative,dec5-shift}` + regression tests in `tools/romraider_xml_export.py` and `tools/test_romraider_xml_export.py`.


## Review entry — 2026-12-06 (flat-pool lifecycle and fresh-context authority reconciliation)

- **Trigger:** User requested correction of inconsistent recovery/dispatch documentation that could cause a fresh session to miss `OPEN` work or treat stale FIFO rows as live assignments.
- **Contradictions found:** `CHATGPT_CONTEXT_RECOVERY.md` and `CHATGPT_WORKPATH_CONTROL.md` described structured `RESERVED` as the primary pool; `EXCEPTION_PATH.md` named the legacy FIFO as the live assignment list and returned resolved blockers to `RESERVED`; `README.md` and `PROJECT_STATE.md` still called `active_work_orders.md` the sole operational authority; `CROSS_ROM_CALIBRATION_INTELLIGENCE_PLAN.md` retained Worker-2 FIFO / reserve-lane dispatch language. `WORKER_PROTOCOL.md` incorrectly described the protected legacy register as empty, while its current snapshot still contained a stale `WO90081` FIFO row even though `WO90081` itself is CLOSED.
- **Canonical rule after correction:** structured root-level `CONTROL/WO<ID>.md` records form the global work pool. `OPEN` is the canonical available state (normally with an empty owner); `RESERVED` is accepted only as a legacy claimable equivalent; `IN_PROGRESS` plus its named owner is the active claim; `BLOCKED` requires a genuine unavailable prerequisite/authorization; `CLOSED` requires published outputs and remote readback. Inspect `CLAIMED`, populated-owner `OPEN`, and metadata/body disagreements instead of blindly claiming or duplicating them. Creator, former lane and FIFO position do not restrict pickup.
- **Legacy-file disposition:** `CONTROL/active_work_orders.md` remains protected and unchanged. Its FIFO content, including the stale `WO90081` row, is retained as historical/compatibility material and must never be used to assign, exclude, block or release work. No historical work-order report was rewritten or deleted.
- **Controls reconciled:** `CONTROL/WORKER_PROTOCOL.md`, `CONTROL/CHATGPT_CONTEXT_RECOVERY.md`, `CONTROL/CHATGPT_WORKPATH_CONTROL.md`, `CONTROL/EXCEPTION_PATH.md`, `CONTROL/CROSS_ROM_CALIBRATION_INTELLIGENCE_PLAN.md`, `CONTROL/README.md`, `README.md`, and `PROJECT_STATE.md`. The exception path now returns a resolved blocker to `OPEN` with an empty owner.
- **Validation boundary:** documentation and navigation only. No work-order lifecycle/owner, technical evidence, ROM/LST, A2L, calibration XML, Findings, workbook, scanner/tool source or protected legacy register was changed. Confirm current GitHub readback and the metadata/discovery CI run before describing the control patch as validated.

### Post-publication readback and validation — 2026-12-06

- Remote `main` readback confirmed the revised protocol, recovery, workpath, exception, README, project-state and plan files. The protected `CONTROL/active_work_orders.md` blob remained unchanged at `c5f8e50c3f9b8ead536fc29ceeaf8093482a98d7`.
- Work-Order Metadata Validation run `47681828184` completed **FAIL / PARTIAL**. The repository validator reported exactly two existing owner/lifecycle defects: `WO90168.md` and `WO90169.md` are `IN_PROGRESS` with empty `owner` fields. The full registry suite's real-repository validation test failed on the same two records. This documentation-only patch did not alter either work order or invent an owner.
- Focused standalone/transferred/flat-pool regression tests **PASS**; legacy metadata sidecar tests **PASS**; read-only non-closed discovery **PASS**. Do not describe repository-wide validation as green. The control-document changes are remotely published and read-back verified; repository-wide metadata validation remains blocked by the two independently scoped WO owner defects.

## Review entry — 2026-12-22 (administrative record-preservation recovery & tool synchronization)

- **Date / reviewer / trigger:** 2026-12-22 / Senior engineering recovery pass / user-reported integrator/manager administrative drift and record-loss risk; consolidated tool + web workbench completion.
- **Coverage & Missing-Record Audit:**
  - `FINDINGS/INDEX.md` omitted cross-links for `FND-000077`/`REC-000079` (`0x093EC–0x093ED`, alongside `FND-000080`/`REC-000082`) and misreported `FND-000068/069`, `REC-000069`, `REC-000075–000088`, and `REC-000079` as absent even though all 85 `FND-*` and `REC-000001–000090` (except `REC-000014/015`) exist on disk. Historical `FND-000045` ID collision (`0x10C28–0x10C37` vs `0x0E848`/`0x0E858`) documented without overwriting records.
  - Unissued/missing root `WO` IDs in sequence: `WO90367` and `WO90369`–`WO90372` have no `CONTROL/WO*.md` file on this snapshot. Active recent open batch `WO90373`–`WO90376` (`476 MB archive`, `MR18/MR20/M4R mining`, `EL19A VVT bounded traces`, `pattern-first provenance reproduction`) verified `OPEN` in `CONTROL/`.
  - `WO90359` remains `BLOCKED` (`NOT_RECOVERABLE_FROM_KNOWN_PATH`); `WO90376` is its independent clean-main reproduction WO. Other `BLOCKED` WOs: `WO90247`, `WO90326`, `WO90327`.
  - Workspace root contains uncommitted/unindexed scratch clutter left from prior sessions (`benchmark.zip`, `bins.zip`, `cf48d files.zip`, `ddt4all ecus.zip`, `el19a_*.zip`, `WO90292.zip`, `D96C002553_B_ED_BMS.ULP`, `gov3`, `CF48D_SEARCH_ANCHORS.md`, `MIGRATION_QUEUE.md`, `WO90265_*.md`, `WO90344_*.md`, `WO90356_*`, `WO90357_*`, `wo90358_v23_reconciliation.json`) — inventoried without silent deletion.
  - Full `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_xml_table_payload_crosswalk.tsv.gz` (`26,700,402` bytes) is absent from this sandbox snapshot (only `7,926`-row subset `.tsv` is present); must be executed on full `main` checkout for complete crosswalk ingestion.
  - Protected `CONTROL/registry_pins.json` (`6b05b06d...`) retains historical pinned digest metadata and was left untouched per immutability guard.
- **Contradictions Reconciled:**
  - `WO90358`: historical `2026-12-19` `COMPLETE` header conflicted with `WO_META` `IN_PROGRESS` and superseded `EL91A` typo; reconciled cleanly.
  - `WO90351`: status updated to include standard definition-mode `<stem>.ncfc_matches.json` emission and refreshed NCFC index (`c742d642...`, `cdf2df760f9e3d5c`) while keeping explicit remaining gaps (16 direct-indexed V22 roots, unattached explicit axes, full `.tsv.gz` on full `main`).
  - Web workbench ignition axis swap (`0x0E4AC` vs `0x0E4BC`) fixed to match `FND-000032`/`WO90360` proof (`Y = 0x0E4BC` `x*50 RPM`, `X = 0x0E4AC` `x*200/255 %`, `-64 deg` provisional/unproven).
- **Regenerated `out/` Artifacts & Verification:**
  - `out/ncfc/ncfc_unified_index_v1.json.gz`: `c742d64202ae53e157fdcc670a46aada4e090e73f55d176b575b302a718eb983` (`cdf2df760f9e3d5c`)
  - `out/wo90358_v23_reconciliation.json`: `3885eed5012a5b05d9d1076933cd6e9b49eb769b30f0e1be9210073e3f5bd2d4`
  - `out/v23_staging/el19a_repro_v1/build_manifest.json`: `6c60f81ff07ba0c5b202a71d82456f2909a65ff87601543413ecfc1f38625083` (`1,128` candidates, `0` silent drops)
  - `out/v23_staging/wo90358_v2/EL19A_SH7058_tunable_v23.preview.xml`: `ee8aae9d29793bee2bae6850f7a5700e04443eb5a5fa91835e1d72c609de06b6` (`378` roots / `385` axes, `281` refinement updates, `0` errors)
  - `python3 tools/wo_registry.py validate` PASS (`646` root WOs: `289` `CLOSED`, `24` `IN_PROGRESS`, `15` `OPEN`, `4` `BLOCKED`, `1` `CLAIMED`, `313` `NO_META`); `tests/` **705 tests (`OK`, `skipped=6`)**.
- **Fresh-session test:** **PARTIAL** — local sandbox lacks `.git` history and full `.tsv.gz`, while `FINDINGS/`, `CONTROL/`, `PROJECT_STATE.md`, `tools/ROLLOUT_STATUS.md`, `out/`, and the web workbench are now mutually consistent and verifiable on disk.
- **Actions:** Reconciled `FINDINGS/INDEX.md`, `CONTROL/WO90358.md`, `CONTROL/WO90351.md`, `CONTROL/INTEGRATION_STATUS.md`, `PROJECT_STATE.md`, `tools/ROLLOUT_STATUS.md`, this log, `tools/` V23/NCFC pipeline, `server.ts`, and `src/*`. Protected baselines verified unchanged.

