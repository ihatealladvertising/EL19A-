# EL19A V23 whole-XML disposition review — 2026-12-22

**Scope:** read-only semantic review followed by conservative XML-tree categorization on the existing review branch.  
**Branch:** `review/v23-rpm-axis-corrections-20261222`  
**XML blob after categorization:** `82a53ba051f2ead7ded974768bd5f1afd8283225`  
**Target:** VERSA f501.bin, FID 8CMCKRN5, SH7058/SH705822N, big-endian; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

## 1. Inventory and result

- 378 top-level calibration objects and 385 axis/child-table nodes.
- 108 roots now reside in the literal `Unknown` XML category: 100 previously under `Unresolved Dynamic Surfaces (SH7058 Raw)`, plus 6 previously under `Unassigned//Scalars`, plus two provisionally categorized control surfaces (0x0A452 and 0x0AF72) whose functional output roles remain unresolved.
- Six roots were promoted out of the generic unresolved category because target-side function/role evidence is sufficient to place them, even though physical units or tuning suitability remain unresolved.
- The 115 roots previously filed under `System & Non-Tunable // Constant Surfaces` were split: 113 are now `System//Static or Constant Data (Tunability Unproven)`; two explicit, target-supported non-tunable cases remain `System//Verified Non-Tunable Constants` (0x0FF60 and 0x10C28).
- Six `Active Tuned Surfaces // EL13A Sister-ROM Diffs` roots were relabeled `EL13A Sister-ROM Differences (Tuning Status Unproven)`. A sibling-ROM difference does not prove that a surface is tuned or tunable.
- Nine M4R donor hypotheses remain isolated in their non-target-proof category.
- No cell or axis scaling was changed in this pass. Child axes remain attached to their parent objects. This is a review-branch XML-tree organization change, not a production release.

## 2. Target-evidence promotions

| Address | New category | Supported statement | Explicit boundary |
|---|---|---|---|
| 0x0FEE0 | Airflow//MAF Internal-Level Conditioning | ADC selector 4 reaches a 64-byte UWORD lookup; result contributes to an internal level/filter path. | Not a proven physical MAF transfer curve; ADC board net and physical units unresolved. |
| 0x10A84 | Airflow//Load Query Conditioning | Branch-selected sibling lookup used by normal update and P0101 monitor. | Query/ordinate physical domain and tuning intent unresolved. |
| 0x10AA4 | Airflow//Load Query Conditioning | Target-confirmed 16×1 UWORD BE sibling selected on the other query branch. | Same physical-domain and tunability boundary as 0x10A84. |
| 0x87C6 | Airflow//MAF Internal-Level Filtering | Target byte 0x1A is the one-pole filter coefficient; state update uses K=26/256 plus a one-count endpoint rule. | Filtered signal's physical domain and tunability unresolved. |
| 0x8811 | Control Strategy//Weighted State Update | Target byte 0x04 selects weighted update and supplies selector/depth value 3 to the helper. | It is not a proven physical gain or percentage; tunability held. |
| 0x88CE | Fuel Delivery//Per-Channel Injector Judgement | Target byte 0x08 is shifted left seven to form threshold 0x0400 for per-channel signed comparison affecting fire/skip state. | Producer of FFFF119C+2*ch and physical units unresolved; do not link it to sub_5425C, whose corrected destination is FFFF15C8+2*ch. |

Also corrected the 0x08438 title to **OBD PID 0x10 MAF Reporting Scale Multiplier**. It is a serializer/reporting multiplier applied to U16[FFFF84A8], not a physical MAF transfer curve.

The ignition maps at 0x09B2E, 0x09C2E and 0x09DAE remain in the ignition category with Raw_UBYTE cell presentation. Their reader/scheduler path is target-confirmed, but x−64 as degrees is not target-proven. The 0x093DA pulsewidth-shaping family remains in Fuel Delivery//Pulsewidth Shaping; its hardware-facing timer path supports function classification, not a claim that all upstream fuel-quantity lineage is closed.

## 3. DDT4All and M4R A2L treatment

The DDT4All EMS3110 RD9 V19 source contributes a semantic vocabulary and cross-reference, not a target-ROM address map. Its 40 unique auto-identification tuples span multiple software identities. The curated 78-row crosswalk has 30 strong semantic candidates, 13 candidate-only rows, one related signal, eight explicit pre-injection non-equivalences, and 26 without a direct A2L match.

Useful examples retained as source-local semantic references:
- DIDs 0x2030/0x2031/0x2033: intake cam-phaser setpoint, measured position and PWM command.
- Request 22FD64: ten learned intake-camshaft edge positions, corresponding by name/description to M4R PSN_EDGE_1_AD_CAM_IN_1 through _10.
- DIDs 0x2069, 0x245E and 0x2422: final indicated torque setpoint, engine air load and air pumped into cylinder. These are distinct concepts, not interchangeable.
- Pre-injection fuel-mass diagnostics are not main-injection period or per-cylinder injection equivalents.

M4R A2L symbols and conversions remain hypotheses unless independently supported by EL19A target code. No EMS3110 RAM layout, address, execution behavior, or physical units were transferred to SH7058. DDT/M4R VVT semantics do not override the still-bounded EL19A VVT trace: the 0x0EEDE path, cam identity and actuator/pin connection remain unresolved.

## 4. Meaning of the Unknown folder

`Unknown` means the calibration object's functional identity or first consequential target consumer is not sufficiently established for a more specific functional folder. It does **not** mean that no evidence exists, and it does not mean every query axis is unknown.

Some Unknown entries retain useful partial facts in their names/descriptions, for example:
- 0x0E848/0x0E858: reader family queried through FFFF85A8, with an RPM-derived query candidate; output identity remains unresolved.
- 0x0E8B0, 0x0EBC8 and 0x0F10E: AN27/ECT query relationships are known, but their output functions are not established.
- 0x0E9BC: AN31/IAT query is known and the output is marked dead; no functional calibration role is promoted.
- 0x0EB30: timer-derived conditional feedback lookup; physical domain and functional role remain unresolved.
- 0x0FC90: AN27 NTC-derived query is known; Z/output meaning remains raw.
- 0x10BAE: selector-indexed Q15-style vector candidate; physical role unresolved.
- 0x10BC8/0x10BD8: effective-zero data and a monotonic breakpoint vector are known, but a consequential function assignment is not.
- 0x0E700: fixed raw query grid and caller-derived query are known; the multi-consumer output role is not.

The 108 Unknown root addresses are:

`0x0A452, 0x0AF72, 0x0AB22, 0x0E2ED, 0x0E424, 0x0E434, 0x0E4CC, 0x0E520, 0x0E590, 0x0E700, 0x0E748, 0x0E7D8, 0x0E7E0, 0x0E828, 0x0E848, 0x0E858, 0x0E8B0, 0x0E984, 0x0E9BC, 0x0E9C4, 0x0E9DC, 0x0E9EC, 0x0E9FC, 0x0EA4C, 0x0EA54, 0x0EA90, 0x0EB30, 0x0EB78, 0x0EBC0, 0x0EBC8, 0x0EBD8, 0x0EDF0, 0x0EE96, 0x0EEDE, 0x0EF9C, 0x0EFFC, 0x0F082, 0x0F0DE, 0x0F0E6, 0x0F10E, 0x0F256, 0x0F2A6, 0x0F39E, 0x0F426, 0x0F4C2, 0x0F536, 0x0F6D2, 0x0F8BE, 0x0FC90, 0x1007E, 0x1008E, 0x100DE, 0x10266, 0x102FC, 0x1040C, 0x1061C, 0x1064C, 0x10954, 0x10984, 0x10A54, 0x10A64, 0x10BAE, 0x10BC8, 0x10BD8, 0x10BE8, 0x10D42, 0x10D6A, 0x10ECA, 0x10F6A, 0x10FFA, 0x128FE, 0x12A2E, 0x12B5E, 0x12C7E, 0x12CBE, 0x12D58, 0x14EE2, 0x14FDC, 0x14FFC, 0x154D0, 0x154D8, 0x08367, 0x083A4, 0x083B8, 0x08485, 0x085E0, 0x08620, 0x0892D, 0x08B22, 0x09372, 0x09534, 0x091EE, 0x09392, 0x095A6, 0x095B4, 0x09660, 0x0971A, 0x0F1CA, 0x0F1D2, 0x0F1DA, 0x0F1E2, 0x0F1EA, 0x0F1F2, 0x0F316, 0x0F322, 0x11714, 0x11722, 0x08B98`

## 5. Evidence boundaries and non-actions

- The WO90366 correction is preserved: sub_5425C writes FFFF15C8+2*ch, not FFFF119C+2*ch. The latter producer remains unresolved.
- The target-side MAF evidence separates 0x0FEE0 internal-level shaping from the PID 0x10 reporting multiplier at 0x08438 and from the branch-selected 0x10A84/0x10AA4 query pair. They are not collapsed into one MAF linearization family.
- The torque-model/monitor surface at 0x0C0D6 remains provisional; donor-family plausibility does not make its RPM/load/Nm scaling target-proven.
- The 0x0F406 NTC linearization remains distinct from raw AN27 query cells and normalized temperature RAM values.
- No XML scaling, axis payload, table geometry, or map-cell payload was altered.
- No changes were made to `main`, no PR was opened, and no RomRaider import/regression or release validation is claimed. The preview remains explicitly DO_NOT_RELEASE.

## 6. Source anchors

- `CONTROL/WO90366.md`, `EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md`, `EVIDENCE/WO90366_NEW_CALIBRATION_INPUTS.tsv`, `out/v23_staging/wo90358_4415384fbc5c6cc4/consumer_object_crosswalk.tsv`, and `promotion_delta.tsv`.
- `EVIDENCE/WO90360_TARGET_LOCAL_IGNITION_BINDING_PROOF_V1.md` and `CONTROL/WO90375.md`.
- DDT4All/M4R crosswalk review: `DDT4All_EMS3110_RD9_V19_M4R_crosswalk_review.md` (Library review copy).
