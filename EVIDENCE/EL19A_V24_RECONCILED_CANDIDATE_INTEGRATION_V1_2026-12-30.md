# EL19A V24 reconciled definition candidate — integration and validation V1

**Date:** 2026-12-30  
**Work order:** [WO90392](../CONTROL/WO90392.md)  
**Status:** Candidate integration complete; noncanonical preview only.  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / SH705822N.

## 1. Result

Built a reconciled V24 definition candidate from the exact current V23 XML and the published 572-address V23→V24 root-integration ledger. The result contains the complete union exactly once, carries the V24-only additions, restores the V23-only entries, applies the ledger corrections, and has a freshly generated XDF from the final XML.

**V23 remains the canonical working definition.** The V24 candidate is explicitly marked `NONCANONICAL_PREVIEW_NOT_APPROVED`; this report is not a release approval or a tuned ROM.

## 2. Pinned inputs and outputs

| Artifact | Git blob SHA-1 / hash | Notes |
|---|---|---|
| Current V23 XML | `0b1d71772b3afe63f6e91035ee4206c828225538` | 499 roots / 462 axes; source baseline |
| Earlier V24 preview XML | `82c2cbc94e63d36c581bd2e9d872c773144096b7` | Noncanonical; 545 roots / 504 axes |
| Root integration TSV | `8df678ea40e915b9c01cc29003b2863558e6b984` | 572-address reconciliation authority |
| Reconciled V24 XML | Git blob `66e6d89841e54741db083a5253f11a60afec55f1`; SHA-256 `fe8c65338979b9ef9b9c6ad379a31e366ee5815972febced3831bdc7b8aeb2ce` | 775,317 characters |
| Reconciled V24 XDF | Git blob `362c8e9c4d5ae89ec5c82b05baa91674e3f8b07e`; SHA-256 `306a6cb62b85b70dcb73fc451d1493a9453a9fe861d633f7c53d4f592ca6472c` | 867,903 characters; freshly converted from the candidate XML |
| Generated manifest | Git blob `6c6990b31220fe671a3b778541aea4098dfa3bda` | Contains source pins, exact output hashes and validation summary |
| V24 validation workflow | Git blob `06f3c02a4939ad466381b17f4a9ceff99e9f0c55` | Dedicated V24 workflow; historical V23 workflow left unchanged |

The reconciled XML uses `EL19A_8CMCKRN5_CURATED_V24_RECONCILED_PREVIEW` for its XMLID and version/model text. The XDF header carries the same V24 identity and its generated-from comment identifies the exact reconciled XML.

## 3. Address integration

| Measure | Count |
|---|---:|
| Current V23 roots | 499 |
| Earlier V24-preview roots | 545 |
| Shared addresses | 472 |
| V23-only roots restored | 27 |
| V24-only roots retained | 73 |
| **Final unique root-address union** | **572** |
| Ledger dispositions: KEEP / MERGE / CORRECT / HOLD | 529 / 35 / 8 / 0 |

Each of the 572 ledger addresses is present exactly once. Current V23 root order was preserved; the 73 V24-only roots were appended in ascending ROM-address order. The 27 V23-only roots were restored rather than silently dropped. Root table titles all begin with the Nissan prefix.

Final XML root types are 139 1D, 362 2D and 71 3D definitions. There are 504 nested axes: 238 address-backed and 266 static/sample-index axes.

## 4. Material reconciliation decisions

- **0x0A0F2:** adopted the target-supported UBYTE `x−128` degrees-BTDC ceiling scaling and retained the target load and raw timer-capture/delta query axes and state/consumer explanation.
- **0x0AB22:** rejected the preview's Target AFR / equivalence-ratio scaling. The candidate uses Raw_UBYTE and describes the 129/130 rich-operation hysteresis, the map-derived `FFFF1C9C` write, the `FFFF1C9A` derived state and its per-cylinder fuel-correction path. It is not presented as a continuous AFR setpoint.
- **0x0D8D6:** adopted the WO90390 `mTENGMAP` / engine-torque operating-map working identity. Restored both 16-point raw query grids (0..61440, step 4096) and preserved signed offset-binary Z representation. No physical torque units are asserted.
- **0x0DAD6:** changed the unsupported cylinder/RPM/knock-slice identity to a 4×16 selector-row-bank description. Raw UWORD data and selector rows 1..4 are retained.
- **0x0E850:** adopted the target UBYTE `x−128` degrees-BTDC secondary-ceiling conversion and RPM query scaling (×25 RPM/count), with the conditional/dormant gate caveat retained.
- **0x0F316 / 0x0F31A:** split the previous packed eight-point object into two independent four-point raw UBYTE curves `mTTRADV2` and `mTTRADV22`.
- **0x0F426:** corrected the unsupported `mTTXNEL` fuel-cut/RPM interpretation to the target-reader-backed Raw_UBYTE internal qualification curve feeding the `FFFF2BF6` status-record path.
- **0x12844:** expanded the one-byte anchor to the exact 84-byte static group/subcode SupMask vector [0x12844, 0x12898), with a sample-index axis and diagnostic/non-tunable classification.
- **0x094EE:** corrected the stale KCONST/Base-MAF-to-TP identity to Operating-Model Q15 Gain; scaling displays raw 27891 / 32768 = 0.85116577. It is not described as a universal fuel K or injector-flow constant.
- **0x0FEE0:** corrected the inherited `MAF_Flow_gs` display to Raw_UWORD and a 0..63 sample-index axis. The target ADC4/operating-model software path is retained, while connector-to-AN4 mapping, physical voltage axis, lookup ordinate units and direct g/s conversion remain explicitly unproven.
- **0x0EA0C / 0x0EA14 / 0x0EAB8 / 0x0EAC8:** merged the four authorized Nissan provisional family labels with raw cells/query coordinates and the target-stage caveats; no unsupported final-spark effect was added.
- **0x09B2E / 0x09C2E / 0x09DAE:** preserved frozen map identities, Raw_UBYTE cells and established load/RPM axes, while retaining supplemental bit-7/selector/knock-dependency edit warnings. The cell values are not presented as direct spark degrees.

The remaining MERGE rows preserve the latest V23 identity, raw representation, axes and scaling unless the ledger records a compatible category or evidence improvement. Where older preview prose conflicts with later WO90390/Gemini conclusions or with a known bad axis/value statement (including the 0x14EE2 endpoint typo), the newer working evidence and current V23 definition take precedence. The Z08 fragment was not imported as duplicate root definitions.

## 5. Structural and export validation

The dedicated workflow `EL19A V24 Reconciled Preview Validation` completed successfully on main.

- XML parser and root-ledger census: **572/572** addresses; no duplicates, missing addresses or extras.
- Definition type counts: **139 1D / 362 2D / 71 3D**.
- Nested axes: **504** (238 address-backed, 266 static).
- Root/root storage-extent overlaps: **0**.
- RomRaider XML structural validator: **valid=true, errors=0, warnings=0**.
- Target ROM: exact pinned 1 MiB `VERSA f501.bin` SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- XML and address-backed nested-axis bounds: **810 extents checked; all in bounds**.
- XDF conversion: **433 tables + 139 constants = 572 items**, 504 axes, 67 categories.
- XDF parser: **572 items** successfully parsed.
- Deterministic regeneration: two independent conversions to separate output paths were byte-identical.
- Workflow run with focused regression suite: [52693135572 — success](https://github.com/ihatealladvertising/EL19A-/actions/runs/52693135572). The added converter/XML regression command completed **16/16 tests successfully**.

The automated structural validator, XDF parser and focused XML/XDF regression suite (16 tests) passed. **RomRaider GUI load: PASS, user-confirmed on 2026-12-30** (the user reports that V24 loads successfully in RomRaider on their system; application version/build was not supplied). **TunerPro GUI load: NOT RUN.** The RomRaider result is recorded as user-confirmed application validation, not an independently observed test in this workflow.

## 6. Boundaries and release disposition

- No ROM bytes, calibration-cell values, tuned payloads, XDF source values or ECU state were modified.
- The canonical V23 XML/XDF pair was not changed.
- The old `xdf-el19a-v23-bridge.yml` and its historical tests were not repurposed or weakened.
- The V24 candidate remains noncanonical and unapproved. A separate human release review and desktop-application load check remain outside this completed candidate-build/validation operation.
- The completed software operating model from WO90390 was consumed as the functional baseline; no blanket reader/query/consumer rediscovery was performed.

**Disposition:** WO90392 candidate-build and automated-validation scope is complete. V23 remains the canonical working definition until the user explicitly approves a future release transition.


## Post-closeout GUI validation update — 2026-12-30

The user subsequently confirmed that the reconciled V24 definition loads successfully in RomRaider on their system. This closes the RomRaider desktop-load check as **PASS — user-confirmed**. No RomRaider version/build was provided. TunerPro remains **NOT RUN**. The manifest was updated to distinguish this user-confirmed GUI result from the automated workflow results. V23 remains canonical; this GUI confirmation does not itself constitute V24 release approval.


## Post-validation target-axis supplement — 2026-12-30 (current V24 preview revision)

A narrow metrology update was applied after the address-by-address V23→V24 integration. Target WO90232 Action C / V18 evidence calibrates the same U16[FFFF8596] source through OBD PID 0x0C: U16[FFFF85DA]=U16[FFFF8596]>>6 is 12.5 RPM/LSB, so U16[FFFF8596] is 0.1953125 RPM/LSB and U8[FFFF85A9]=min(U16[FFFF8596]>>7,255) is **25 RPM/count**. Since 0x0EBE8/axis 0x0E09A consumes U8[FFFF85A9] (with R0→R6 in the JSR delay slot before sub_22EFC), its axis breakpoints [0,32,64,96,128,160,192,224] are now displayed as [0,800,1600,2400,3200,4000,4800,5600] RPM using the existing Axis_RPM_x25 scaling.

Only that query-axis presentation changed for 0x0EBE8. The Z cells remain Raw_UBYTE; donor x/64 is not promoted as target proof. The two mTENBRTH candidate axes 0x0F932 and 0x1297E remain Raw_UWORD, with stale nested inline donor speed scaling declarations aligned to Raw_UWORD; their donor 0.1 km/h/count proposition remains description-only.

**Latest outputs:**
- XML SHA-256: 05ff6f50709a8ac49a00646888554b527268b8fd4cf73ea3c6a6694258d55d08
- XDF SHA-256: 51a83b6889fb065befa8d40e61fdc5dde5288a0444147c7a52592fcc7f143be6
- Manifest: CALIBRATIONS/EL19A_8CMCKRN5_curated_v24.reconciled.preview_manifest.json (blob bf184ccbe47e5f29518bce3fa972789810e8134f).

Dedicated workflow [52835817077](https://github.com/ihatealladvertising/EL19A-/actions/runs/52835817077), rerun attempt 2, passed every step: root/ledger/geometry/bounds check, RomRaider XML validation (0 errors, 0 warnings), zero root overlaps, all 810 extents in the pinned 1 MiB ROM, deterministic XDF regeneration, XDF parse (572 items / 504 axes), and focused regression tests (16/16). The generated XDF and manifest were committed to main by the workflow.

**GUI validation boundary:** RomRaider and TunerPro loads for this exact updated pair are both NOT_RUN. The earlier user-confirmed RomRaider load applied to the preceding V24 revision and is not silently carried forward. V23 remains canonical; V24 remains a noncanonical preview, not approved for release.
