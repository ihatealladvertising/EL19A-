# The Dec 5 Shift & Protocol Profiles (`pre-dec5-conservative` vs `dec5-shift`)

**Effective date:** `2026-12-05`  
**Target ROM:** `VERSA f501.bin` (`FID = 8CMCKRN5`, `SH705822N`, `1,048,576` bytes, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)

---

## 1. What "The Dec 5 Shift" Is

On **2026-12-05**, following an outside workpath consultation, the EL19A project adopted a second, **coexisting** engineering protocol alongside the pre-existing conservative target-only pipeline:

- **Before (`pre-dec5-conservative`):** Strict target-only semantic gating (`target_verified`-only promotions; cross-ROM / A2L / twin matches confined strictly to `is_target_proof=False` metadata; progressive raw/provisional structural expansion along `EL19A_release1_conservative_v10..v17.xml`; deep per-address / per-RAM-cell traces).
- **Dec 5 Shift (`dec5-shift`):** Finite-space elimination + batch `sub_20DCE` snapshot-alias propagation + convergent **same-architecture SH7058 consensus** promotion (`[SH7058-CONSENSUS]` / `[P]`) into a separate tunable XML line (currently `CALIBRATIONS/EL19A_SH7058_tunable_v7.xml` targeting `v8.xml`; `v2`–`v6` are preserved prior Dec 5 builds and `v1` remains the immutable archival source baseline), paired with explicit quarantine of `[CONST/FLAT]` clutter (`109` surfaces in `v7`) and cross-architecture M4R EMS3110 shape-only collisions (`36` remaining quarantined leads in `v7`), plus a Two-Tier continuation queue: Tier-A local-agent micro-WOs (`WO90146`–`WO90219`) and Tier-B integrator scaling/subsystem WOs (`WO90220`–`WO90223` → `v8.xml`).

**Core design invariant:** Neither protocol erases or overwrites the other's artifacts. Immutable XML baselines (`EL19A_best_guess_provisional_full_definition.xml`, `EL19A_release1_conservative_v10..v17.xml`, `EL19A_M4R_master_tree_v1.xml`), scanner core guarantees (`tools/context_aware_scantool.py`), and JSON provenance barriers (`is_target_proof=False` on donor/consensus leads) remain preserved under **both** profiles.

---

## 2. Side-by-Side Comparison of Protocol Profiles

| Dimension | Profile A: `pre-dec5-conservative` | Profile B: `dec5-shift` (Active Default) |
|---|---|---|
| **Governing Policy** | `CONTROL/DEFINITION_PROGRESS_POLICY.md` §§1–8; `CONTROL/WO90054.md`; `CONTROL/CONTEXT_AWARE_SCANTOOL.md` | `CONTROL/DEFINITION_PROGRESS_POLICY.md` §9 & §9.5; `CONTROL/EL19A_15H_FINITE_SPACE_ROADMAP.md` |
| **Active XML Lineage** | `CALIBRATIONS/EL19A_release1_conservative_v10.xml` -> `v17.xml` (`375` unique addresses via `tools/merge_el19a_release_delta.py`) | `CALIBRATIONS/EL19A_SH7058_tunable_v7.xml` → `v8.xml` (`321` calibration objects, `348` axes, `669` inline scales; `EL19A_SH7058_tunable_v7_manifest.md`; `v1`–`v6` preserved unchanged) |
| **XML Exporter Mode (`tools/romraider_xml_export.py`)** | `--protocol-profile pre-dec5-conservative` (or omit flags: `allow_sh7058_consensus=False`, `separate_const_flat=False`) | `--protocol-profile dec5-shift --sh7058-consensus <json>` (or `--allow-sh7058-consensus --separate-const-flat`) |
| **Scaling / Name Promotion Gate** | Only `target_verified` entries receive physical units/conversions; donor leads stay `Raw_*` / `Axis_Raw` (`target_verified_count` strict) | Convergent same-arch SH7058 signals (`EE310`, `8W83B`, `EL13A`, `CF48D`, V6/Juke A2Ls, `STAGE3`) emit `[SH7058-CONSENSUS]` / `[P]` names, `COMPU_METHOD` scalings, and axes; `is_target_proof=False` retained in provenance |
| **M4R Cross-Arch Handling** | Kept in standalone `EL19A_M4R_master_tree_v1.xml` & `reference_matches.json` as non-target-proof (`evidence_class="donor"`) | Explicitly quarantined (`m4r_quarantined_raw`, `Raw_*` scaling, never promotes `id_knks_thd_add` into tunable trees) |
| **Constant / Flat (`<=2` distinct bytes) Handling** | Retained structurally in `v17` (`76` constant + `26` non-constant additions in `v17`; holds `0x0D8D6`/`0x0DAB6` excluded) | Routed into `[System & Non-Tunable // Constant Surfaces]` (`109` entries in `v7`) to shrink active tuning surface |
| **RAM / Axis Resolution Strategy** | Individual caller/RAM/consumer trace WOs (`WO90037..WO90039`, `WO90044..WO90047`, `WO90075..WO90082`) | Batch 1-hop `sub_20DCE` snapshot-bank alias propagation (`24` block copies, `70` scalar mirrors, `35` OBD/Consult cells) + reader helper shift propagation (`×1`/`×4`/`×16`) |
| **Work Selection & Queue Focus** | Global flat `OPEN` -> `IN_PROGRESS` -> `CLOSED` pool (`RESERVED` legacy-only; `lane` required in `WO_META`) | Two-Tier flat pool: Tier-A local-agent micro-WOs (`WO90146`–`WO90219`, `RECORD_ONLY`/no-XML) + Tier-B consensus/subsystem integration (`WO90220`–`WO90223` → `v8.xml`) |

---

## 3. How to Switch or Re-Implement Either Protocol Without Losing Data

### Option 1 — Run Pre-Dec-5 Conservative Mode Immediately (Zero Control Edits)

Tooling already preserves Profile A (`pre-dec5-conservative`) as the strict default behavior and keeps the `EL19A_release1_conservative_v17.xml` line completely separate:

1. **Strict Preview / Structural Export:**
   ```bash
   python3 tools/romraider_xml_export.py \
     --rom "VERSA f501.bin" \
     --out-dir /tmp/pre_dec5_preview \
     --stem el19a_strict \
     --protocol-profile pre-dec5-conservative
   ```
   - `pre-dec5-conservative` guarantees `allow_sh7058_consensus=False`, `separate_const_flat=False`, zero `[SH7058-CONSENSUS]` promotions, and rejects conflicting `--allow-sh7058-consensus` or `--separate-const-flat` flags.
2. **Read-Only Context-Aware Scanner Façade (Pure Structural Mode):**
   ```bash
   python3 tools/context_aware_scantool.py \
     --rom "VERSA f501.bin" \
     --out-dir /tmp/context_scan_strict \
     --profile SH7058 \
     --address-space file_offset
   ```
3. **Conservative XML Release Delta Line (`v16 -> v17 -> v18+`):**
   - Continue additive strictly-validated deltas using `CALIBRATIONS/EL19A_release1_conservative_v17.xml` and `tools/merge_el19a_release_delta.py` (never mixing `[SH7058-CONSENSUS]` entries into `EL19A_release1_conservative_v*.xml`).
4. **Target-Proof Work Orders:**
   - File new work orders with `"status": "OPEN"`, `"owner": ""`, explicit `"lane": "standalone"` (or assigned namespace), strict 7-check / trace-backed gates, and `HOLD` for overlaps (`0x0D8D6`, `0x0DAB6`).

---

### Option 2 — Full Policy Reversion to `pre-dec5-conservative` as Repo Default

If a future session is explicitly instructed by the user to **retire `dec5-shift` as the active programme directive and restore `pre-dec5-conservative` across repository governance**, follow this exact lossless playbook (preserve Dec 5 Shift history as an archived historical section rather than deleting facts):

1. **Keep All Dec 5 Technical Evidence Intact:**
   - Do **not** delete `EVIDENCE/EL19A_SNAPSHOT_AND_QUERY_DOMAIN_MAP_V1.*` (its `sub_20DCE` block copies, `OBD` handlers, and `sub_23254` reader orientation facts are pure SH7058 disassembly truths reusable under both protocols) or `CALIBRATIONS/EL19A_SH7058_tunable_v1.xml` (freeze it as an archival Dec-5 artifact).
2. **Mark Dec 5 Override Sections Historical / Superseded in Control Docs:**
   Every file modified during the Dec 5 Shift is enumerated below so reversal is deterministic:
   - `CONTROL/DEFINITION_PROGRESS_POLICY.md` — change **§9** status header from active operating override to `HISTORICAL ARCHIVE (superseded on <YYYY-MM-DD> by restored pre-dec5-conservative directive)`; §§1–8 again govern exclusively.
   - `CONTROL/WORKER_PROTOCOL.md` — mark `## Active EL19A definition-progress override — Dec 5 Shift (user-directed, 2026-12-05)` as historical/inactive; revert consensus clause in `### Target facts and symbol hypotheses must remain separate` back to strict donor-isolation (`is_target_proof=False` never promoted to XML names/scalings without target proof); restore `OPEN`-only creation rule and strict `RESERVED` deprecation.
   - `CONTROL/CHATGPT_CONTEXT_RECOVERY.md` — deactivate `## Dec 5 Shift active defaults (effective 2026-12-05 — switchable per CONTROL/DEC5_SHIFT_AND_PROTOCOL_PROFILES.md)` and point recovery item 6 back to `CONTROL/DEFINITION_PROGRESS_POLICY.md` §§1–8 + `CALIBRATIONS/EL19A_release1_conservative_v17.xml` (or latest conservative `v*`).
   - `CONTROL/CHATGPT_WORKPATH_CONTROL.md` — deactivate `## Dec 5 Shift active workpath — 2026-12-05` and resume `CONTROL/WO90054.md` strict target-proof WO boundaries.
   - `CONTROL/CROSS_ROM_CALIBRATION_INTELLIGENCE_PLAN.md` — revert **§11** (Explicit exclusions) and **§14** resumption priority back to strict no-consensus XML promotion (`Raw_*` until `target_verified`), preserving Phase A–F and `WO90015` checkpoints.
   - `CONTROL/EL19A_AXIS_COMPLETION_PLAN.md` — mark the 2026-12-05 amendment notes in `Release-gate clarification` and `§3` as historical; keep only direct SH7058 ROM/disassembly proof (`sub_20DCE` direct target chains allowed when instruction-verified; cross-ROM consensus excluded from XML).
   - `CONTROL/PROJECT_DIRECTION_2026-11-26.md` — mark the 2026-12-05 override blockquote historical so `## Working evidence standard` (item 1 & item 2) applies strictly again.
   - `CALIBRATIONS/RELEASE1_PLAN.md` & `CALIBRATIONS/README.md` — remove `INCLUDE — SH7058_CONSENSUS` from active Release 1 selection; designate the latest `CALIBRATIONS/EL19A_release1_conservative_v*.xml` (`v17+`) as the sole active XML release track.
   - `PROJECT_STATE.md`, `README.md`, and `tools/ROLLOUT_STATUS.md` — archive the 2026-12-05 override blocks under historical notes and restore `pre-dec5-conservative` summary wording.
   - `CONTROL/WO90040.md`–`WO90043.md` & `CONTROL/EL19A_15H_FINITE_SPACE_ROADMAP.md` — either transition remaining open `WO90040..WO90043` to `OPEN` with strict `target_verified`-only acceptance criteria (no XML scaling promotion without target sink/math proof) or mark them `CLOSED` / `SUPERSEDED` if retiring the queue.
3. **Append Audit Trail:**
   - Record the protocol switch in `CONTROL/PROJECT_KNOWLEDGE_PROCESS_REVIEW.md` and run validation checks (`python3 tools/wo_registry.py validate` and unit tests).

---

### Option 3 — Continue or Resume `dec5-shift` (Current Default)

1. Run `tools/romraider_xml_export.py` with `--protocol-profile dec5-shift --sh7058-consensus <consensus.json>` (or explicit `--allow-sh7058-consensus --separate-const-flat`).
2. Keep Tier-A local-agent micro-WOs (`WO90146`–`WO90219`, `RECORD_ONLY`/no-XML) running continuously for per-surface caller/producer/sink traces, while executing Tier-B integrator WOs (`WO90220` → `WO90221` / `WO90222` / `WO90223`) per `CONTROL/EL19A_15H_FINITE_SPACE_ROADMAP.md` (`CALIBRATIONS/EL19A_SH7058_tunable_v7.xml` → `v8.xml`). Do not start `WO90092`-style cold-start/SCI-protocol deep dives.
3. Always audit any generated XML with `tools/nissan_sh705x_workbench.py xml-audit --reader-source CALIBRATIONS/EL19A_M4R_master_tree_reader_source.json` and require `valid=True`, `error_count=0`, `swapped=0`.

---

## 4. Known Registry Validation Note (`WO90080`–`WO90082`)

At the time of the Dec 5 Shift documentation pass, parallel conservative-track closeouts `CONTROL/WO90080.md`, `CONTROL/WO90081.md`, and `CONTROL/ARCHIVE/2026-12-06/closed-work-orders/WO90082.md` were committed on `main` without `"lane"` in their `WO_META` JSON blocks, causing `python3 tools/wo_registry.py validate` and `tools/test_wo_registry.py::test_real_repository_wos_parse_and_validate_cleanly` to report 6 missing-`lane` errors on those three files. Meanwhile `WO90040`–`WO90043` declare `"lane": "standalone"` cleanly (`python3 tools/wo_registry.py next-id --lane standalone` returns `WO90044`, and `discover-open` lists `WO90040`–`WO90043`). Do not silently alter historical closed WOs outside an explicit registry maintenance authorization.
