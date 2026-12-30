# EL19A V23 → V24 root-definition integration ledger

**Date:** 2026-12-30  
**Disposition:** additive reconciliation audit; no XML/XDF/ROM changes.  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / SH705822N.  
**Machine-readable register:** [EL19A_V23_TO_V24_ROOT_INTEGRATION_LEDGER_V1_2026-12-30.tsv](EL19A_V23_TO_V24_ROOT_INTEGRATION_LEDGER_V1_2026-12-30.tsv)

## 1. Scope and controlling interpretation

This is an address-by-address integration audit of the latest checked-in V23 XML against the in-progress V24 preview. It is **not** a fresh end-to-end function-analysis campaign. Reuse the established V23 target-reader, query, arithmetic, branch/state, result-RAM, consumer and endpoint work—especially the later Gemini operating findings and the active WO90390 integration notes. Do not reopen a settled software path merely because an older evidence note said OPEN. Keep remaining physical-unit, board-level, output-endpoint or individual missing-edge questions narrow and explicit.

The ledger does not replace the all-root operating-model register required by WO90390; it answers the distinct question: **what must be preserved, corrected, merged or held when constructing the V24 successor?**

## 2. Exact snapshot comparison

| Measure | Latest V23 main | V24 preview |
|---|---:|---:|
| Git blob SHA-1 | `0b1d71772b3afe63f6e91035ee4206c828225538` | `82c2cbc94e63d36c581bd2e9d872c773144096b7` |
| XML bytes | 689,753 | 729,085 |
| Root definitions | 499 | 545 |
| Nested axes | 462 | 504 |
| 2D / 3D / 1D | 330 / 66 / 103 | 362 / 71 / 112 |

Address census: **472 roots shared**, **27 roots present only in current V23**, and **73 roots present only in the older V24 preview**. The union is 572 unique root addresses. The V24 preview is therefore an additive-but-stale branch snapshot, not a direct export of the latest V23 plus four labels.

Across shared roots, 43 have some description, attribute, scaling or child-axis difference. No shared root's embedded root-level cell-data block changed. 2 roots have child-axis data changes; these are query/index axes, not calibration-cell payload rewrites. The important axis regression is at 0x0D8D6, where V24 replaces the V23 raw query grid (0..61440 step 4096) with 0..15 sample indexes.

## 3. Disposition key

- **KEEP:** retain the root once, with its current evidence/geometry/scaling. This includes V23-only roots that must be restored into V24 and V24-only additions that have target-side structural/reader evidence. A KEEP disposition does not turn a raw/provisional/constant object into a tuneable surface.
- **MERGE:** preserve the latest V23 object identity and end-to-end interpretation, while importing compatible V24 description/category/evidence improvements. Later Gemini/WO90390 conclusions govern over earlier preview wording.
- **CORRECT:** adopt a specific target-backed correction to label, extent, axis, or scaling; reject the conflicting older representation.
- **HOLD:** do not promote a candidate's uncertain physical semantics or tuning role. The raw structural row may still be retained in the XML.

Machine-readable action counts: KEEP 529; MERGE 35; CORRECT 8; HOLD 0.

## 4. High-priority integration decisions

| Address / group | Action | V24 decision |
|---|---|---|
| 27 roots missing from preview | KEEP | Restore exact current V23 roots. This includes the seven provisional Nissan speed-servo PI scalar labels added on 2026-12-29, the seven QH0 PI/qualification scalars, the rev-limiter members, four AFM diagnostic bounds and the 0x0F050 four-byte block. |
| 0x0A0F2 | CORRECT | Adopt the target-verified (x-128) deg-BTDC scaling and retain the target axes and gated ceiling path. |
| 0x0AB22 | CORRECT | Reject the V24 Target AFR / equivalence-ratio promotion. The later working model identifies a rich-operation/state contour with hysteresis feeding fuel correction, not a continuous AFR setpoint. Keep raw UBYTE. |
| 0x0CD56 + 0x11FC4 | MERGE | Carry forward the later paired forward/inverse QH0 / throttle-air-charge / torque-map model. Preserve each map's independent address, scaling, query and consumer evidence. |
| 0x0D8D6 | CORRECT | Keep the later mTENGMAP / engine-torque operating-map working identity from WO90390. Restore V23's 16-point raw query grids; do not replace them with V24's index-only 0..15 placeholders. |
| 0x0DAD6 | CORRECT | Replace the unsupported cylinder/RPM/knock-slice title with the selector-row-bank description. Preserve the 4×16 UWORD extent, selector 1..4 and raw query presentation. |
| 0x0E850 | CORRECT | Adopt the target-verified (x-128) ceiling conversion and RPM query (x25) scaling; preserve the dormant/conditional branch caveats. |
| 0x0EA0C / 0x0EA14 / 0x0EAB8 / 0x0EAC8 | MERGE | Retain the four Nissan family labels authorized by WO90384. Keep raw cells and raw query coordinates; do not claim the staged values are proven to reach final timing. |
| 0x0F316 + 0x0F31A | CORRECT | Split the packed eight-point V23 block into two target-supported four-point curves, with no overlap or duplicated cells. |
| 0x0F426 | CORRECT | Keep the raw internal-qualification lookup and status-record path. Remove the unsupported mTTXNEL / decel fuel-cut / RPM×25 interpretation. |
| 0x12844 | CORRECT | Expand the one-byte anchor to the exact 84-byte static group/subcode SupMask vector [0x12844, 0x12898). Keep raw UBYTE and non-tunable diagnostic status; validate an explicit sample-index axis or an axisless vector rendering in RomRaider. |
| 0x09B2E / 0x09C2E / 0x09DAE | MERGE | Retain frozen map identities, raw cell representation and the already-established load/RPM axes. Import bit-7, selector and dependent knock-retard edit warnings without replacing axis scaling or treating raw cells as direct degrees. |
| 0x0FEE0 / 0x0A552 / 0x094EE / 0x097F4 | MERGE | Preserve the later 64-entry MAF/operating-model path, both 0x0A552 consumers, Q15 gain and load-normalization dependencies. Do not reopen the completed target software joins. |

## 5. V24-only additions

All 73 new root addresses are listed individually in the TSV. Retain target-reader-backed additions, including the knock control scalar/threshold cohort, paired 3×3 maximum-retard clamp maps (0x0E19C / 0x0E1B7), the 0x09ADE threshold-binned monitor lookup, 0x0AFD2 / 0x0AFE2 branch-selected constant siblings, catalyst thermal schedules, EVAP/emissions curves, mode-step vectors and the Q10 gear-ratio vector at 0x10BA4.

Preserve the distinction between:
- target-proven active calibration/control inputs;
- target-proven but constant/zero/sentinel support objects;
- provisional family/semantic matches; and
- diagnostic/internal-monitor structures that should not be placed in primary tuning categories.

A target reader or exact extent is enough to preserve an honestly named definition. It does not automatically prove a physical unit or make a constant diagnostic helper tuneable.

## 6. Z08 fragment handling

Do **not** merge `EL19A_Z08_ignition_maps_additive_v24_fragment.xml` as three new root objects. It re-declares the existing roots 0x09B2E / 0x09C2E / 0x09DAE and their axes at 0x0E4AC / 0x0E4BC. Extract only non-conflicting description/evidence improvements and merge them into the current roots. Keep V23's established X axis `Axis_Abs_Load_x200_255`, Y axis `Axis_RPM_x50`, and Raw_UBYTE map-cell scaling. The fragment's raw-axis redeclaration is not an axis correction.

## 7. Release-integrity items still open

1. Rebase the V24 successor on the exact current V23 main blob above, not the preview's historical parent.
2. Resolve all 27 V23-only roots; none should disappear without an explicit exclusion decision.
3. Apply the per-address MERGE/CORRECT decisions in the TSV; preserve all 73 V24 additions with their raw/provisional/non-tunable distinctions.
4. Update the V24 `xmlid`, model/notes and source manifest so they identify a V24 successor rather than a V23-derived preview.
5. Reconcile the deterministic XML→XDF builder, export manifest, GitHub workflow and tests against the exact current V23 source before producing the V24 XDF. Do not treat the existing V23 XDF/export manifest as current for the 499-root XML.
6. Run XML parse/tag, RomRaider load, XDF/TunerPro load, exact ROM bounds, root/nested overlap, axis-data, payload-preservation, and corpus regression checks. Obtain release review before changing the canonical pointer.

WO90384's current authorization is narrow (four Nissan ignition labels); the actual 545-root preview has a broader delta. Reconcile that broader integration scope in its governing V24 work order before claiming release approval. No production XML/XDF or source workflow has been changed by this ledger.

## 8. Working-model frontiers—not general missing function analysis

Most calibration families already have target-side function-path analysis. Remaining work should stay focused on specifically open joins or physical boundaries: the final missing P-term/Bank-2/LTFT handoff edges in WO90390; the remaining VVT/IVT actuator and cam-target path in WO90375; physical MAF transfer/connector mapping; injector timer-to-physical-output conversion; and other explicitly recorded external-unit or endpoint boundaries. Do not reopen the completed QH0, A/F PI, 0x0A552, knock/timing, or table-reader paths for general rediscovery.

## 9. Source-of-truth references

- `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml` — exact current main snapshot; blob `0b1d71772b3afe63f6e91035ee4206c828225538`.
- `CALIBRATIONS/EL19A_8CMCKRN5_curated_v24.preview.xml` — compared noncanonical preview; blob `82c2cbc94e63d36c581bd2e9d872c773144096b7`.
- `CONTROL/WO90384.md` — four-label V24 authorization and preview limitations.
- `CONTROL/WO90381.md` and `EVIDENCE/EL19A_GEMINI_PATH_RESIDUAL_AND_V23_GAP_ADJUDICATION_2026-12-26.md` — 0x09ADE, 0x0AFD2/0x0AFE2, 0x0DAD6, 0x0F426 and 0x12844 correction evidence.
- `CONTROL/WO90390.md` — latest adopted end-to-end calibration operating model, Gemini working baseline and remaining focused edges.
- `EVIDENCE/EL19A_NISSAN_SERVO_PI_FAMILY_LABEL_PROMOTION_V1_2026-12-29.md` — seven latest V23-only servo PI labels.
- `EVIDENCE/EL19A_Z08_IGNITION_MAP_ADDITIVE_V24_MANIFEST.md` — separate Z08 fragment boundaries.

**Boundary:** this is a RECORD_ONLY integration ledger. It does not edit XML/XDF, change calibration values, alter work-order lifecycle, or claim a V24 release. The latest V23 remains canonical until a separately authorized V24 successor passes every release gate.
