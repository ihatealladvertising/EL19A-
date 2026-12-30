# Calibration Register Guide

## Current engineering baseline

The current engineering workbook is **V58**:
`WORKBOOK/EL19A_Master_Reverse_Engineering_Workbook_V58_WO65114_ThinReferenceCloseout_2026-11-21.xlsx` (149 sheets).

Older V53–V57 workbooks are historical snapshots. Their sheet lists, inventory counts and handoff summaries must not be presented as current V58 accounting unless independently rechecked against V58.

The initial `candidate_register.csv` and `EVIDENCE/open_leads.csv` are compact historical seed subsets, not complete inventories. `discovered_tables_catalog.csv` is discovery staging, not the release inclusion list. Use V58 together with `FINDINGS/INDEX.md` and its linked records for current interpretation.

## Release 1

The user-authorized full-definition starting point remains:
`CALIBRATIONS/EL19A_best_guess_provisional_full_definition.xml`.

It is the **selected best-guess baseline**. Preserve it unchanged and refine the separate successor XML. The EL19A definition is a concrete, reachable deliverable and must progress in parallel with the SH705x workbench; do not wait for the generic toolchain to be complete. The current additive successor is `EL19A_release1_conservative_v17.xml` with matching `_v17_manifest.md` (273 preserved v16 objects plus 102 raw/provisional additions; holds 0x0D8D6/0x0DAB6 excluded). v16 inherits the v15 273-object definition, corrects the internal XMLID to v16 and the stale object-count comment to 273, and makes no calibration table or axis changes. v15 remains preserved as the historical label-correction release; v14 and earlier baselines also remain unchanged. The definition contains 273 objects (61 3D maps, 190 2D curves, 22 1D scalars), preserves the PID-derived Absolute Load (%) and Engine Speed (RPM) display axes on the three 16×16 ignition-family maps (0x09B2E/0x09C2E/0x09DAE), and retains the v13 fueling-axis and AN27 NTC coolant-query corrections. It corrects the unsupported Fuel Cut Timing labels on 0x0AB72/0x0AB62 to generic RAW/PROVISIONAL 4×4 UBYTE lookup surfaces in the Unassigned category; WO90064/FND-000040 establishes their identical payload and raw axes but leaves physical function unresolved. The bounded CF48D MBT Flame Speed / Cylinder Fresh Air Rate counterpart search is negative for the proposed EL19A locations, and Fuel Cut semantics are not proven for these objects (REC-000042). ED64/EDA0 remain strict/soft coolant-keyed fuel-cut thresholds with raw UBYTE outputs, not unsupported RPM×25 values. F10E remains a provisional cranking-fuel candidate; F426 is identified as a fuel-cut prohibition lookup. No Celsius conversion, spark-degree, AFR, or fuel-pulse conversion is invented; the ignition RPM/load axes use the target PID 0x0C/0x43 diagnostic encodings documented in REC-000041. The structural HOLD at `0x0D8D6` remains excluded. The 47 extra scalar candidates in the M4R master tree remain outside the definition until their target structural inclusion is registered. Earlier conservative, v2–v9 and 1.0–1.3 artifacts remain preserved historical builds. Dispositions are INCLUDE — ESTABLISHED, INCLUDE — PROVISIONAL, or EXCLUDE.

The tiered WO65325 XML and merged V3 XML are useful historical comparison artifacts; they are not silently substituted for the selected full-definition baseline. Reconcile their proven corrections and later Findings before constructing a successor.

## Release usability versus practical tuneability

A **definition-usable** object needs target-backed address/address-space mapping, element type/width, byte order, exact extent and dimensions/geometry. If its physical axis or conversion is not established, represent the object honestly with raw scaling, a labelled sample-index/raw-query axis and a generic or provisional name. Do not exclude it solely because full reader mechanics, physical units or a downstream consumer remain unresolved.

A **practically tuneable** object needs enough additional information to choose the intended operating region/cells defensibly and relate a change to an observable response. That may come from target-side axis/query/consumer tracing or a repeatable empirical operating-point/response correlation. Complete understanding of the entire ECU strategy or MBT calculation is not a universal prerequisite. However, structural correctness alone does not prove that an unknown cell corresponds to a particular RPM/load/temperature or that changing it will have a predictable effect.

Therefore, investigate axes, scaling and consumers selectively where they unlock a high-value map or a concrete tuning question. Do not make complete physical-axis identification for every object a blanket gate to a useful definition release. Keep raw/provisional objects visibly distinct from established physical tuning controls.

## Dedicated EL19A Axis Completion

[CONTROL/EL19A_AXIS_COMPLETION_PLAN.md](../CONTROL/EL19A_AXIS_COMPLETION_PLAN.md) governs the dedicated map-axis and deferred one-axis-curve completion workstream. It is separate from generic SH705x tool development and is not a gate to structural raw/provisional inclusion or the current definition release.

The registered sequence is WO70078–WO70081: (1) every target map's X/Y storage and link reconciliation; (2) unresolved map reader/query and target-supported physical domain; (3) the exact deferred 185 one-axis curve roster and its stored axes; (4) reader/query and physical-domain completion for those curves. The 185-curve denominator must be reproduced from source membership, not assumed by subtracting four ETC schedules.

For both maps and curves, record target ROM address, storage width/count/endian, exact raw values, stored ordering/orientation and all sharing relationships. Classify query inputs as ROM-axis, transformed RAM, timer/capture, inline index or implicit/fixed grid. Physical units/conversions are accepted only when EL19A arithmetic supports them. CF48D/CF49A/V6 and other Nissan definitions are discovery/cross-check resources, never target proof.

## Working rules (Dec 5 Shift vs Pre-Dec-5 Conservative — see `CONTROL/DEC5_SHIFT_AND_PROTOCOL_PROFILES.md`)

Two distinct, non-interfering XML definition tracks coexist cleanly:
- **Conservative target-proof release track (`pre-dec5-conservative`):** `CALIBRATIONS/EL19A_release1_conservative_v17.xml` (`375` unique objects via `tools/merge_el19a_release_delta.py`) retains strict raw/provisional gating without promoting donor/consensus units or scalings (`tools/romraider_xml_export.py --protocol-profile pre-dec5-conservative`).
- **Dec 5 Shift finite-space tunable track (`dec5-shift`):** the current checked-in EL19A working definition is `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml`, updated 2026-12-29 with seven provisional Nissan servo PI-family scalar labels (689,226 bytes; 499 roots / 462 child axes: 330 2D, 66 3D, 103 1D; Git blob SHA-1 `356b314756b8c8f862dd3440910bf0d11ad41a73`; label promotion commit `f35c4fd5055996a2d3dc7d2bcc566a902ee1ae80`). The checked-in `EL19A_8CMCKRN5_curated_v23.xdf` and export manifest remain stale relative to this XML; do not treat them as a matching export until regenerated and revalidated in the separate V24 release-integration pass. V23 remains the canonical working definition, not a final release: WO90358 remains `IN_PROGRESS`; older builder/workflow/test pins remain deferred to that separate V24 pass.
  - The preceding V22 artifact, `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml` (374 roots / 384 axes; SHA-256 `82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553`), remains an immutable comparison baseline, not the active definition pointer. Its manifest and reader-source supplement remain paired historical V22 artifacts. V21 and earlier `EL19A_SH7058_tunable_vN.xml` builds are preserved historical snapshots. Core `dec5-shift` rules continue to govern evidence-led provisional naming and same-architecture SH7058 consensus:
    - Promote **same-architecture SH7058 consensus** (`EE310`, `8W83B`, `EL13A`, `CF48D`, V6/Juke A2Ls, `STAGE3_EL19A_UNIFIED_LEADS`) under `[SH7058-CONSENSUS]` / `[P]` when convergent signals support them.
    - Propagate `sub_20DCE` RAM snapshot mirrors (`FFFF85C4->859C`, `FFFF8534->84D4`, `FFFF84A4->849A`) plus reader shift multipliers (`×1`, `×4`, `×16`) into working RPM, Load, and Temp axes only where supported.
    - **Ban cross-architecture M4R EMS3110 shape-only transfers** (`id_knks_thd_add`) unless declared donor axes and SH7058 context agree; quarantine `[CONST/FLAT]` surfaces from primary tuning categories.
- Shared invariants for both tracks: keep addresses, extents, dimensions and reader/axis mechanics evidence-led; label sample-index or fixed raw query axes honestly; mark `[LINKED]` pairs cleanly; and keep `EL19A_best_guess_provisional_full_definition.xml`, `EL19A_release1_conservative_v10..v17.xml`, and `EL19A_M4R_master_tree_v1.xml` untouched by consensus promotions.


## V24 reconciled preview — automated candidate build (2026-12-30)

A separate noncanonical V24 candidate has been built from the exact current V23 XML plus the address-by-address V23→V24 integration ledger:

- XML: `EL19A_8CMCKRN5_curated_v24.reconciled.preview.xml` — SHA-256 `fe8c65338979b9ef9b9c6ad379a31e366ee5815972febced3831bdc7b8aeb2ce`; 572 roots / 504 nested axes (139 1D, 362 2D, 71 3D).
- Matching XDF: `EL19A_8CMCKRN5_curated_v24.reconciled.preview.xdf` — SHA-256 `306a6cb62b85b70dcb73fc451d1493a9453a9fe861d633f7c53d4f592ca6472c`; 572 items / 504 axes.
- Source/output manifest: `EL19A_8CMCKRN5_curated_v24.reconciled.preview_manifest.json`. It pins the stock ROM, V23 source, V24 preview source and root integration ledger.
- Integration report: [EL19A_V24_RECONCILED_CANDIDATE_INTEGRATION_V1_2026-12-30.md](../EVIDENCE/EL19A_V24_RECONCILED_CANDIDATE_INTEGRATION_V1_2026-12-30.md).

The dedicated V24 GitHub Actions workflow passed the root/ledger census, target ROM bounds, RomRaider XML validator (0 errors / 0 warnings), zero root overlaps, deterministic XML→XDF regeneration and XDF parser inventory. It checked 810 ROM extents, with all in bounds. The follow-on workflow run [52693135572](https://github.com/ihatealladvertising/EL19A-/actions/runs/52693135572) also passed the focused converter/XML regression suite (**16/16 tests**). GUI RomRaider load is **PASS — user-confirmed on 2026-12-30**; TunerPro application load remains `NOT_RUN`.

**Release status:** `NONCANONICAL_PREVIEW_NOT_APPROVED`. The canonical working definition remains `EL19A_8CMCKRN5_curated_v23.xml`; do not substitute this V24 preview as the released or active definition without separate review/approval.


## V24 reconciled preview — 0x0EBE8 RPM-axis supplement (2026-12-30)

The current preview revision includes one target-proven physical-axis promotion:
- 0x0EBE8 table query axis 0x0E09A now uses existing Axis_RPM_x25 (x*25, RPM), supported by WO90232 Action C / PID 0x0C calibration of the same U16[FFFF8596] source. Breakpoints [0,32,64,96,128,160,192,224] display as [0,800,1600,2400,3200,4000,4800,5600] RPM.
- Its Z cells remain Raw_UBYTE; the donor 1/64 Z conversion was not promoted.
- Two unrelated mTENBRTH donor-speed hypotheses at axes 0x0F932 and 0x1297E remain Raw_UWORD; their nested declarations now also say Raw_UWORD to match their outer declaration. The 0.1 km/h/count donor hypothesis remains in descriptions, not as a display scaling.

Latest XML SHA-256: 05ff6f50709a8ac49a00646888554b527268b8fd4cf73ea3c6a6694258d55d08  
Latest XDF SHA-256: 51a83b6889fb065befa8d40e61fdc5dde5288a0444147c7a52592fcc7f143be6

Validation run: [52835817077](https://github.com/ihatealladvertising/EL19A-/actions/runs/52835817077), rerun attempt 2 — PASS. 572 roots / 504 axes, XML valid with 0 errors and 0 warnings, zero root overlaps, 810 target ROM extents in bounds, deterministic XML→XDF regeneration, 572 XDF items, 16/16 focused XML/XDF tests. The generated XDF and manifest were committed successfully.

**GUI status for this updated revision:** RomRaider NOT_RUN; TunerPro NOT_RUN. The earlier user-confirmed RomRaider load applies to the prior V24 revision, not automatically to this updated XML/XDF pair. V23 remains canonical and V24 remains NONCANONICAL_PREVIEW_NOT_APPROVED.
