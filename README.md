# EL19A ECU Reverse-Engineering Project

Private repository for the Nissan EL19A / SH7058 ECU reverse-engineering project and NissanDefinitions-compatible RomRaider XML development.

## Project identity
- Target: 2008 Nissan Versa / Sentra C11X, manual transmission
- ROM: `VERSA f501.bin`, 1 MiB
- MD5: `46991697c502052752a2cabcb84c9e27`
- CPU: Renesas SH7058 / SH705822N, SH-2 big-endian
- FID: `8CMCKRN5`
- ROM base: `0x00000000`

## Current project pointers
- [Three-mode calibration plan alignment review (2027-01-01)](CONTROL/EL19A_THREE_MODE_PLAN_ALIGNMENT_REVIEW_2027-01-01.md) — compares Normal / Sport / Ludicrous and the Stage-1 / Stage-2 implementation plan against the clarified powerband, shift-recovery, ETC, low-gear controllability, selector, default-mode and safety requirements; review only, no calibration changes.
- [MR18 usable-powerband, gearing and NA development goals (2027-01-01)](CONTROL/EL19A_MR18_USABLE_POWERBAND_AND_SHIFT_GOALS_2027-01-01.md) — user-directed objective: broad usable power and post-shift recovery, controllable first/second-gear torque, 7,000 rpm soft throttle ceiling / 7,100 rpm hard backup (neither a shift target), direct pedal authority, current bolt-on hardware, MR18 reference-dyno interpretation, and deferred internal-build options under the OEM valvetrain constraint. Now also defines precise pedal/ETC response, neutral blip/RPM control, and ShiftPower as a temporary optional workaround rather than a required final component.
- [FFFF8566 conditional service/loader RAM-write path](EVIDENCE/EL19A_FFFF8566_CONDITIONAL_SERVICE_LOADER_WRITE_PATH_2026-12-27.md) — establishes the registered `0x74` write handler, `FFFF8230` service-state gate, startup-initialized `FFFF83AD.bit3` check and CRC/range-limited copy capability; no actual descriptor or ordinary engine-runtime writer is proven.
- [Qualification-helper RAM-group and reset-path trace](EVIDENCE/EL19A_QUALIFICATION_HELPER_RAM_SEQUENCE_TRACE_2026-12-27.md) — corrected `sub_79688`/`sub_796F8` word offsets, shared `sub_79612` consumer callsites, and conditional zeroing of four separate RAM groups; producers remain unresolved.
- [Current integrated ROM cartography V1](EVIDENCE/EL19A_ROM_CARTOGRAPHY_INTEGRATED_ATLAS_V1_2026-12-30.md) — consolidates physical regions R01–R31, all 22 unchanged functional zones, calibration pathways, Z17 monitor districts, Mode 06 Row 0 evidence and Z20/Z21 HCAN1 boundaries.
- [Integrated physical-region/pathway register V1](EVIDENCE/EL19A_ROM_CARTOGRAPHY_INTEGRATED_REGION_REGISTER_V1_2026-12-30.tsv) — machine-readable region, zone and pathway overlay.
- [Imported 93-member cartography archive](EVIDENCE/ROM_CARTOGRAPHY_2026-12-29/) — original Markdown/TSV/XML source members extracted unchanged; original [ZIP](rom%20cartography.zip) remains preserved at repository root.
- [Baseline main-application zone cartography V2](EVIDENCE/EL19A_MAIN_APP_FUNCTIONAL_ZONES_V2_2026-12-28.md) — preserved authority for the original 22 end-exclusive functional-zone boundaries.
- [Historical V15 Z17 task-bundle and Z13 producer trace](EVIDENCE/EL19A_ROM_CARTOGRAPHY_V15_Z17_TASK_AND_Z13_PRODUCER_TRACE_2026-12-26.md) — earlier bounded cartography progression and companion pathway register.
- [Evidence library index](EVIDENCE/README.md)
- [Project state](PROJECT_STATE.md)
- [Three-mode calibration strategy](CONTROL/EL19A_THREE_MODE_CALIBRATION_STRATEGY.md) — user-directed Normal / Sport / Ludicrous programme, fuel assumptions, selector feasibility gates, safety constraints and validation sequence.
- [Stage 1 + Live Stage 2 master workplan](EL19A_STAGE1_STAGE2_LIVE_TUNING_WORKPLAN.md) — Phase 0 patcher is complete; Stage 1 / Stage 2 calibration design remains in progress.
- [One-shot Stage 1 / Stage 2 live-allocation decision (2026-12-31)](EVIDENCE/EL19A_ONE_SHOT_STAGE1_STAGE2_LIVE_ALLOCATION_DECISION_2026-12-31.md) — establishes the one-shot shop-flash constraint, Stage 2 major-surface dial-in purpose, candidate-selection criteria, unapproved 19-descriptor draft status, and the live-RAM persistence requirement.
- [Stage 2 live-candidate ranking V1 (2026-12-31)](EVIDENCE/EL19A_STAGE2_LIVE_CANDIDATE_RANKING_V1_2026-12-31.md) — first-pass ranking of major Sport live controls by runtime leverage, dependency and footprint; compares a provisional 1,884-byte / 14-descriptor core envelope with separate ignition-branch allocation, and treats the pedal-demand family as a 2,048-byte Stage 1 static group. Not a frozen manifest.
- [Stage 2 RAM retention and restore boundary (2026-12-31)](EVIDENCE/EL19A_STAGE2_RAM_RETENTION_AND_RESTORE_BOUNDARY_2026-12-31.md) — confirms `A2 02` is RAM-only, cold init reloads Flash Page 1 when the guard is absent, and map switching replaces the full mirror; documents the required host-side profile restore before the shop visit.
- [Work-order execution protocol and lifecycle authority](CONTROL/WORKER_PROTOCOL.md)
- [Fresh-context recovery procedure](CONTROL/CHATGPT_CONTEXT_RECOVERY.md)
- [ChatGPT workpath and continuity control](CONTROL/CHATGPT_WORKPATH_CONTROL.md)
- [Current project direction](CONTROL/PROJECT_DIRECTION_2026-11-26.md)
- [SH705x ROM tool plan](CONTROL/SH705X_ROM_TOOL_PLAN.md)
- [Dedicated EL19A Axis Completion plan](CONTROL/EL19A_AXIS_COMPLETION_PLAN.md)
- [Authority and snapshot conflicts](CONTROL/authority_and_conflicts.md)
- [Current V58 Master Workbook](WORKBOOK/EL19A_Master_Reverse_Engineering_Workbook_V58_WO65114_ThinReferenceCloseout_2026-11-21.xlsx)
- [V53 historical source manifest](WORKBOOK/V53_SOURCE_MANIFEST.md)
- [Artifact migration queue](MIGRATION_QUEUE.md)
- [Calibration register guide](CALIBRATIONS/README.md)
- [Dec 5 Shift & Protocol Profiles (`dec5-shift` vs `pre-dec5-conservative`)](CONTROL/DEC5_SHIFT_AND_PROTOCOL_PROFILES.md)


## Current calibration definition pair

**Current checked-in working definition (not yet a final release):** [RomRaider XML](CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml) and matching [TunerPro XDF](CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xdf).

- XML: 657,222 bytes; SHA-256 `b4651b7787f11d70450c632a15416846feb16ac56e4659befa4a55c847dce3cf`; 472 roots (330 2D, 66 3D, 76 1D) and 462 nested axes.
- XDF: 737,290 bytes; SHA-256 `77e9729db09d977450d87169a27d6d6449897e870c12e9a96d4804b952256f6a`; 472 items and 462 axes. Machine-readable export record: [current XDF export manifest](EVIDENCE/EL19A_8CMCKRN5_curated_v23_xdf_export_manifest.json).
- Frozen predecessor / comparison baseline: `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml` (374 roots / 384 axes; SHA-256 `82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553`). V22 is not the current definition.
- Release state: WO90358 remains `IN_PROGRESS`. The current V23 file is ahead of the older builder, CI and test pins; do not regenerate XML/XDF through those stale gates. A separate V24/release-integration work order is required before regeneration or claiming release validation (see WO90381 and [Findings index](FINDINGS/INDEX.md)).
- V24 label-only preview (noncanonical; release gates pending): [XML](CALIBRATIONS/EL19A_8CMCKRN5_curated_v24.preview.xml), [XDF](CALIBRATIONS/EL19A_8CMCKRN5_curated_v24.preview.xdf), [WO90384](CONTROL/WO90384.md), and [promotion evidence](EVIDENCE/EL19A_NISSAN_IGNITION_SYMBOL_LABEL_PROMOTION_V24_2026-12-27.md). V23 remains the canonical working pair.


## Programme objective

The project has two co-equal deliverables: a usable, progressively more tuneable EL19A / MR18DE MT RomRaider definition, and a reusable, deterministic SH705x ROM engineering toolkit. The definition must advance with existing tools and evidence now; completion of the generic toolkit is not a prerequisite.

A structurally verified raw/provisional calibration object may be included with honest index axes and raw scaling even when physical semantics remain unresolved. Practical tuneability additionally requires defensible operating-cell selection and an observable relationship to the intended response. Do not let incomplete semantic knowledge block useful definition progress, and do not represent unknown axes or conversions as established facts.

**Dec 5 Shift (`dec5-shift`, effective 2026-12-05 — see [Definition Progress Policy §9](CONTROL/DEFINITION_PROGRESS_POLICY.md) & [Protocol Profiles](CONTROL/DEC5_SHIFT_AND_PROTOCOL_PROFILES.md)):** Full end-to-end target traces are not required before promoting working names, `COMPU_METHOD` scalings, and axes under `[SH7058-CONSENSUS]` / `[P]` into the active EL19A definition line, now represented by the curated V23 working pair (`CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml` and matching `.xdf`); V22 and earlier `EL19A_SH7058_tunable_vN.xml` files are preserved historical builds, not the current definition pointer when convergent **same-architecture SH7058** signals (`EE310`, `8W83B`, `EL13A`, `CF48D`, V6/Juke A2Ls, `STAGE3_EL19A_UNIFIED_LEADS`) and `sub_20DCE` RAM snapshot-bank propagation (`FFFF85C4->859C`, `FFFF8534->84D4`, `FFFF84A4->849A`) support them. Cross-architecture M4R Pearson shape-only transfers (`id_knks_thd_add`) are banned, `[CONST/FLAT]` clutter is quarantined, and core tuning maps advance via finite-space elimination (`EL19A` vs `8W83B`/`EL13A` + sink-first Fuel/Ignition/VTC/ETC traces). The prior strict target-proof **`pre-dec5-conservative`** protocol (`EL19A_release1_conservative_v17.xml`, `romraider_xml_export.py --protocol-profile pre-dec5-conservative`) remains preserved and cleanly re-implementable.

The dedicated [EL19A Axis Completion workstream](CONTROL/EL19A_AXIS_COMPLETION_PLAN.md) is coordinator-owned and independent of generic tool development. It completes all map X/Y axis structures and reader/query domains, then the exact deferred 185 one-axis curve cohort, using target ROM/code as authority and Nissan donor definitions only for targeted cross-checks.

## Authority and evidence policy
- `CONTROL/WO<ID>.md` status and checkpoints: authoritative live lifecycle for each work order; the current root-level WO set is the global work pool. The legacy `owner` field is optional and does not control claims.
- `CONTROL/WORKER_PROTOCOL.md`: canonical `OPEN` / `IN_PROGRESS` / `BLOCKED` / `CLOSED` lifecycle and flat-pool execution rules.
- `CONTROL/active_work_orders.md`: protected legacy FIFO snapshot retained for compatibility/history only; its queue rows and dispatch prose are not operational.
- `CONTROL/PROJECT_DIRECTION_2026-11-26.md`: current strategic direction and priority standard.
- `CONTROL/WORKER_PROTOCOL.md`: current worker execution rules.
- Former OneDrive Control Notebook: superseded historical archive; leave unchanged.
- Master Workbook and Findings: technical archive for accepted evidence and decisions; use their current repository pointers.
- Original ROM/LST/XML/reports/scripts: source artifacts with their own provenance.
- Chat: temporary working context.
- Preserve conflicting snapshots; never silently merge or promote a hypothesis.
- Structural inclusion requires target-backed address, storage, extent and geometry. Full reader/consumer proof is required only when making the corresponding semantic claim or establishing a specific practical tuning relationship. Donor names/scaling are not target proof.

## Repository layout
- `CONTROL/` — operating protocol, work-order state and continuity notes.
- `EVIDENCE/` — evidence decisions and open leads.
- `CALIBRATIONS/` — provisional candidate register and definitions.
- `ANALYSIS/` — reusable scripts, tools and reports.
- `DISASSEMBLY/` — immutable source exports and separately versioned annotations.
- `WORKBOOK/` — workbook releases and migration manifests.

## Migration status
GitHub operational control is maintained in the individual structured `CONTROL/WO<ID>.md` records under `CONTROL/WORKER_PROTOCOL.md`; refresh `main` and inspect current WO metadata for lifecycle and ownership. `CONTROL/active_work_orders.md` is a protected legacy FIFO snapshot, not a live queue. The current Master Workbook pointer is the V58 workbook linked above. The former OneDrive Control Notebook is retained unchanged as a historical archive. Earlier V53–V57 workbook releases remain historical; use V58 for the current engineering archive. Original ROM/LST/A2L files and other protected evidence must retain their own provenance and must not be modified as part of definition generation.

## Safeguards
- Repository is private.
- Do not commit credentials, tokens or personal data.
- Preserve original ROM, listings, workbooks and scripts unchanged.
- Assess large listings for Git LFS.
- Do not alter or upload project files to OneDrive/Library without explicit authorization.
- No XML or workbook edits unless explicitly requested.
