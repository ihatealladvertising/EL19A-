# EL19A V23 Staging Preview — Change Summary (WO90358/WO90366)

- **Staging tag:** `EL19A_V23_STAGING_PREVIEW_DO_NOT_RELEASE`
- **Target ROM:** `VERSA f501.bin` (SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)
- **Pinned V22 baseline (untouched):** `EL19A_SH7058_tunable_v22.xml` (SHA-256 `82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553`)
- **XML audit result:** `valid=True`, `tables=378`, `axes=385`, `errors=0`, `warnings=173`

## New-Object Additions vs Discovery Quarantine
- Normalizer input candidates (`out/v23_staging/wo90358_4415384fbc5c6cc4/`): `115`
- New objects promoted (`PROMOTION_PENDING_GATE`): `4`
- Held / quarantined (`rejection_quarantine_ledger.tsv`): `111` (`0` silent drops)

## Staging Description / HOLD / WO90366 Updates Applied

| Address | Table Name | Kind | WO Ref | `is_target_proof` |
|---|---|---|---|---|
| `0x87C6` | Raw One-Pole Filter Coefficient Scalar (0x87C6) [WO90366 RAW] | `WO90366_NEW_TARGET_VERIFIED_RAW_SCALAR` | `WO90366` | `true` |
| `0x8811` | Raw Weighted-Update Selector Scalar (0x8811) [WO90366 RAW] | `WO90366_NEW_TARGET_VERIFIED_RAW_SCALAR` | `WO90366` | `true` |
| `0x88CE` | Raw Per-Channel Injector Judgement Threshold Scalar (0x88CE) [WO90366 RAW] | `WO90366_NEW_TARGET_VERIFIED_RAW_SCALAR` | `WO90366` | `true` |
| `0X09B2E` | [P] Ignition Degrees Candidate Family (9B2E; bit7 unresolved) | `WO90366_FLAG_X_MINUS_64_DEGREE_SCALING_UNPROVEN (P_Ign_Degrees_RawMinus64_Bit7Preserving -> Raw_UBYTE)` | `WO90366` | `false` |
| `0X09C2E` | [P] Ignition Degrees Candidate Family (9C2E; bit7 unresolved) | `WO90366_FLAG_X_MINUS_64_DEGREE_SCALING_UNPROVEN (P_Ign_Degrees_RawMinus64_Bit7Preserving -> Raw_UBYTE)` | `WO90366` | `false` |
| `0X09DAE` | [P] Ignition Degrees Candidate Family (9DAE; bit7 unresolved) | `WO90366_FLAG_X_MINUS_64_DEGREE_SCALING_UNPROVEN (P_Ign_Degrees_RawMinus64_Bit7Preserving -> Raw_UBYTE)` | `WO90366` | `false` |
| `0x0C0D6` | RAW_0x0C0D6_3D_AXIS_uint16_16x16 [EL13A-DIFF] | `ANNOTATION_PROVISIONAL_RETAIN_RAW` | `WO90301` | `false` |
| `0x0E800` | Warm-Up Decay Curve [SH7058-CONSENSUS] (0x0E800) | `TARGET_QUERY_DESCRIPTION_CORRECTION` | `WO90302` | `true` |
| `0x0E904` | Barometric Pressure Correction Curve [SH7058-CONSENSUS] (0x0E904) | `HOLD_AXIS_ANOMALY_ANNOTATION` | `WO90301` | `false` |
| `0x0E914` | Pressure-Dependent Operating Correction Curve [SH7058-CONSENSUS] (0x0E914) | `HOLD_AXIS_ANOMALY_ANNOTATION` | `WO90301` | `false` |
| `0x0F062` | Ambient Pressure Reference Curve mTRPAMB [SH7058-CONSENSUS] (0x0F062) | `TARGET_QUERY_SINK_ANNOTATION` | `WO90302` | `true` |
| `0X0FEE0` | RAW_0x0FEE0_2D_IMPL_uint16_64x1 [RAW] | `WO90366_INTERNAL_LEVEL_SHAPING_ANNOTATION` | `WO90366` | `false` |
| `0x10206` | RAW_0x10206_2D_AXIS_uint16_16x1 [EL13A-DIFF] | `TARGET_COHORT_QUERY_ANNOTATION` | `WO90303` | `false` |
| `0X10A84` | RAW_0x10A84_2D_IMPL_uint16_16x1 [RAW] | `WO90366_SIBLING_PLACEMENT_ANNOTATION` | `WO90366` | `true` |
| `0x10AA4` | RAW_0x10AA4_2D_IMPL_uint16_16x1 [RAW] | `WO90366_NEW_TARGET_LOCAL_16X1_UWORD_PLACEMENT` | `WO90366` | `true` |
| `0x10CC2` | RAW_0x10CC2_2D_AXIS_uint16_16x1 [EL13A-DIFF] | `TARGET_COHORT_QUERY_ANNOTATION` | `WO90303` | `false` |
| `0x12A4E` | RAW_0x12A4E_2D_AXIS_uint16_16x1 [EL13A-DIFF] | `TARGET_COHORT_QUERY_ANNOTATION` | `WO90303` | `false` |
| `0x12D18` | RAW_0x12D18_2D_AXIS_uint16_16x1 [EL13A-DIFF] | `TARGET_COHORT_QUERY_ANNOTATION` | `WO90303` | `false` |

## WO90358 / WO90366 Notes
- EL91A expected-positive package is absent; benchmark precision/recall is DEFERRED, not substituted with EM43A.
- WO90366 corrections recorded: sub_5425C writes FFFF15C8+2*ch, not FFFF119C+2*ch; FFFF119C producer remains unresolved.
- Ignition x-64 degree scaling is flagged unproven; raw UBYTE values and axis/bit-7 contract retained.
