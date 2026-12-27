# EL19A curated V23 coverage report (V1)


> **Historical snapshot notice — 2026-12-27:** The V1 coverage counts and input pin below describe an earlier curated-V23 snapshot (431 roots / 214 axes; SHA-256 `aaf21889...`). They are retained as run-specific evidence, not the current definition register. Current canonical files are `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml` (472 roots / 462 nested axes; SHA-256 `b4651b7787f11d70450c632a15416846feb16ac56e4659befa4a55c847dce3cf`) and `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xdf` (SHA-256 `77e9729db09d977450d87169a27d6d6449897e870c12e9a96d4804b952256f6a`). See `CALIBRATIONS/README.md`, `PROJECT_STATE.md` and `CONTROL/WO90381.md` for current pointers and the V24 release-integration boundary. The original JSON/report measurements are not rewritten.


- Curated base: `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml` SHA-256 `aaf21889fad0d073f22d691a09e275b7d9435d678741dbab949fd6f4af2ba4f8`
- V22 baseline: `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml` SHA-256 `82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553`
- NCFC report: `out/ncfc/el19a_ncfc_match_report.json` SHA-256 `e4fcf9d68c56667065230d89dc3b2b77a284ee391b60cdabde05fefcd7f04c85`
- No promotion: `is_target_proof=False`, `semantic_equivalence_asserted=False`.

## Counts

| Metric | Value |
|---|---:|
| curated_roots | 431 |
| curated_axes | 214 |
| curated_unique_addresses | 568 |
| v22_roots_inventory | 374 |
| v22_axes_inventory_unique | 152 |
| v22_roots_present_in_curated | 373 |
| v22_roots_missing_from_curated | 1 |
| v22_axes_present_in_curated | 152 |
| v22_axes_missing_from_curated | 0 |
| ncfc_exact_payload_geometry_roots | 317 |
| ncfc_near_pattern_roots | 44 |
| ncfc_cfg_or_lead_roots | 4 |
| ncfc_target_local_only_roots | 66 |
| ncfc_no_entry_roots | 0 |
| finder_hit_roots | 271 |
| finder_axis_lead_candidates | 346 |
| non_raw_scaling_roots | 33 |
| scaling_diffs_vs_v22 | 13 |

## V22 gaps (curated base)

- Missing V22 roots: ['0x10c32']
- Missing V22 axis addresses: none

**Subsequent disposition:** `0x10C32` is not a missing independent calibration object. `REC-000048` resolves it as an 8×1 UWORD all-zero reader window beginning five UWORDs into the existing `0x10C28` zero vector and overlapping that object by six bytes. The current curated V23 XML deliberately contains only the single non-tunable `0x10C28` representation; `0x10C32` must not be added as a separate table.

## V22→curated scaling diffs (13)

| Address | V22 scaling | Curated scaling | Name |
|---|---|---|---|
| 0x848a | `Percent_ThrottleReduction` | `Raw_UBYTE` | mDDSHPTD — QDSPT Reduction-Rate Candidate A [P; donor lead; branch/unit unresolved; not the single screenshot scalar] (0x0848A) |
| 0x848b | `Percent_ThrottleReduction` | `Raw_UBYTE` | mDDSHPTN — QDSPT Reduction-Rate Candidate B [P; donor lead; branch/unit unresolved; not the single screenshot scalar] (0x0848B) |
| 0x95dc | `RPM_x12_5` | `Raw_UWORD` | Hard Rev Limiter Entry RPM (Alternate Gate FFFF1D7C.bit5) [SH7058-TARGET] (0x095DC) |
| 0x95e4 | `RPM_x12_5` | `Raw_UWORD` | Hard Rev Limiter Recovery RPM (Alternate Gate FFFF1D7C.bit5) [SH7058-TARGET] (0x095E4) |
| 0x9b2e | `P_Ign_Degrees_RawMinus64_Bit7Preserving` | `Raw_UBYTE` | [P] Ignition timing trim — cold engine [XDF donor; bit7 and x-minus-64 unresolved] (0x09B2E) |
| 0x9c2e | `P_Ign_Degrees_RawMinus64_Bit7Preserving` | `Raw_UBYTE` | [P] Ignition timing trim — warm, high-octane [XDF donor; bit7 and x-minus-64 unresolved] (0x09C2E) |
| 0x9dae | `P_Ign_Degrees_RawMinus64_Bit7Preserving` | `Raw_UBYTE` | [P] Ignition timing trim — warm, regular-fuel [XDF donor; bit7 and x-minus-64 unresolved] (0x09DAE) |
| 0xc0d6 | `Raw_UWORD` | `Torque_Nm_x0p1_P` | mMRDRTQSP — [P] Torque Model / Monitor Surface (16x16 UWORD; RPM x Load -> Nm provisional) (0x0C0D6) |
| 0xf3d6 | `TVO_Degrees_Ref` | `TVO_Degrees_x0p3575_RR` | TVO Upper Limit Table — Schedule A [RomRaider tree match; runtime interpretation provisional] (0x0F3D6) |
| 0xf3de | `TVO_Degrees_Ref` | `TVO_Degrees_x0p3575_RR` | TVO Upper Limit Table 2 — Schedule B [RomRaider tree match; runtime interpretation provisional] (0x0F3DE) |
| 0xfec0 | `Raw_UWORD` | `P_UWORD_SignedOffsetBinary` | mQHTTE / mQHTTE_S — [P] [LINKED] Engine Operating Correction Curve [V6 donor symbol candidate; XDF exact-address link is an axis of a different-sized donor table] (0x0FEC0) |
| 0x12c7e | `Raw_UWORD` | `P_ThrottleFlowPotential_Percent_x0p001525879` | mTTQH0SH_S — High-Flow Target Throttle Flow Potential (Mirror, 98.4..100%) (0x12C7E) |
| 0x12cbe | `Raw_UWORD` | `P_ThrottleFlowPotential_Percent_x0p001525879` | mTTQH0ST_S — Low-Flow Target Throttle Flow Potential (Mirror, 0..98.4%) (0x12CBE) |

## Missing strict SH7058 template families (NCFC expected-set; non-promoting triage)

These are family-level NCFC gaps; name-token hits, template geometry shapes, and near-motif correlations are non-promoting leads.

- `Acceleration Fuel Compensation Map`: 5 lexical hits, 0 near-motif hits, template geoms=[8x8:uint8].
  - 0xa552 `Fuel Compensation - Main / Target Fuel Enrichment Compensation Map (16x16) [SH7058-CONSENSUS] (0A552)` (Main//Fuel Delivery//Main & Enrichment)
  - 0xac62 `Fuel Compensation Map (Transient Throttle) 1A [SH7058-CONSENSUS] (0x0AC62)` (Main//Fuel Delivery//Transient & Wall-Wetting)
  - 0xaca2 `Fuel Compensation Map (Transient Throttle) 1B [SH7058-CONSENSUS] (0x0ACA2)` (Main//Fuel Delivery//Transient & Wall-Wetting)
- `Cold Ignition Trim`: 3 lexical hits, 0 near-motif hits, template geoms=[16x16:uint8]. XDF donor hint: 19BE2A.xdf 0x9951 -> EL19A 0x09B2E structural lead only
  - 0x9b2e `[P] Ignition timing trim — cold engine [XDF donor; bit7 and x-minus-64 unresolved] (0x09B2E)` (Main//Ignition Timing//Base & Blend Maps)
  - 0x9c2e `[P] Ignition timing trim — warm, high-octane [XDF donor; bit7 and x-minus-64 unresolved] (0x09C2E)` (Main//Ignition Timing//Base & Blend Maps)
  - 0x9dae `[P] Ignition timing trim — warm, regular-fuel [XDF donor; bit7 and x-minus-64 unresolved] (0x09DAE)` (Main//Ignition Timing//Base & Blend Maps)
- `Cylinder Fresh Air Rate Map`: 0 lexical hits, 5 near-motif hits, template geoms=[4x4:uint8].
  - near-motif 0x0A0E2 (4x4:uint8, r=0.9788)
  - near-motif 0x0AB62 (4x4:uint8, r=0.9019)
- `Engine torque value map`: 0 lexical hits, 0 near-motif hits, template geoms=[16x16:uint16].
- `Exhaust Cam Timing`: 1 lexical hits, 0 near-motif hits, template geoms=[16x16:uint8].
  - 0xadf2 `Cold Intake Cam Timing Map [CONST 0x80 Neutral; Donor 15-ROM Match] (0x0ADF2)` (Other//Static, Near-Constant & Step Data (Tunability Unproven)//Constant & Binary-Step Blobs)
- `Exhaust Cam Timing Map`: 1 lexical hits, 0 near-motif hits, template geoms=[16x16:uint8].
  - 0xadf2 `Cold Intake Cam Timing Map [CONST 0x80 Neutral; Donor 15-ROM Match] (0x0ADF2)` (Other//Static, Near-Constant & Step Data (Tunability Unproven)//Constant & Binary-Step Blobs)
- `Fuel Compensation`: 6 lexical hits, 2 near-motif hits, template geoms=[16x16:uint8].
  - 0xa552 `Fuel Compensation - Main / Target Fuel Enrichment Compensation Map (16x16) [SH7058-CONSENSUS] (0A552)` (Main//Fuel Delivery//Main & Enrichment)
  - 0xac62 `Fuel Compensation Map (Transient Throttle) 1A [SH7058-CONSENSUS] (0x0AC62)` (Main//Fuel Delivery//Transient & Wall-Wetting)
  - 0xaca2 `Fuel Compensation Map (Transient Throttle) 1B [SH7058-CONSENSUS] (0x0ACA2)` (Main//Fuel Delivery//Transient & Wall-Wetting)
  - near-motif 0x0B212 (16x16:uint8, r=0.9266)
  - near-motif 0x0B112 (16x16:uint8, r=0.9261)
- `Fuel Compensation Map (16x16)`: 5 lexical hits, 5 near-motif hits, template geoms=[16x16:uint8].
  - 0xa552 `Fuel Compensation - Main / Target Fuel Enrichment Compensation Map (16x16) [SH7058-CONSENSUS] (0A552)` (Main//Fuel Delivery//Main & Enrichment)
  - 0xac62 `Fuel Compensation Map (Transient Throttle) 1A [SH7058-CONSENSUS] (0x0AC62)` (Main//Fuel Delivery//Transient & Wall-Wetting)
  - 0xaca2 `Fuel Compensation Map (Transient Throttle) 1B [SH7058-CONSENSUS] (0x0ACA2)` (Main//Fuel Delivery//Transient & Wall-Wetting)
  - near-motif 0x0B212 (16x16:uint8, r=0.9576)
  - near-motif 0x0B012 (16x16:uint8, r=0.957)
- `Fuel Cut Extreme Short Rest Time Map`: 0 lexical hits, 2 near-motif hits, template geoms=[4x4:uint8].
  - near-motif 0x0AB62 (4x4:uint8, r=0.907)
  - near-motif 0x0AB72 (4x4:uint8, r=0.907)
- `Fuel Cut Suspension Time:Operation Time Ratio Map`: 0 lexical hits, 0 near-motif hits, template geoms=[4x4:uint8].
- `High Octane Ignition Trim`: 1 lexical hits, 0 near-motif hits, template geoms=[16x16:uint8]. XDF donor hint: 19BE2A.xdf 0x9A51 -> EL19A 0x09C2E structural lead only
  - 0x9c2e `[P] Ignition timing trim — warm, high-octane [XDF donor; bit7 and x-minus-64 unresolved] (0x09C2E)` (Main//Ignition Timing//Base & Blend Maps)
- `Intake Cam Timing (8x8)`: 1 lexical hits, 0 near-motif hits, template geoms=[8x8:uint8].
  - 0xadf2 `Cold Intake Cam Timing Map [CONST 0x80 Neutral; Donor 15-ROM Match] (0x0ADF2)` (Other//Static, Near-Constant & Step Data (Tunability Unproven)//Constant & Binary-Step Blobs)
- `MBT Flame Speed`: 0 lexical hits, 0 near-motif hits, template geoms=[4x4:uint8].
- `MBT Flame Speed Map`: 0 lexical hits, 3 near-motif hits, template geoms=[4x4:uint8].
  - near-motif 0x0A0E2 (4x4:uint8, r=0.9758)
  - near-motif 0x0A0E2 (4x4:uint8, r=0.9631)
- `MSATH`: 0 lexical hits, 0 near-motif hits, template geoms=[16x16:uint8].
- `MSATHA`: 0 lexical hits, 0 near-motif hits, template geoms=[16x16:uint8].
- `MSATHB`: 0 lexical hits, 0 near-motif hits, template geoms=[16x16:uint8].
- `Maximum Injector Pulsewidth Table`: 0 lexical hits, 1 near-motif hits, template geoms=[16x1:uint8].
  - near-motif 0x0F2DA (1x16:uint8, r=0.9191)
- `Misfire Diagnosis Basic Map`: 0 lexical hits, 2 near-motif hits, template geoms=[16x16:uint8].
  - near-motif 0x09C2E (16x16:uint8, r=0.9577)
  - near-motif 0x09DAE (16x16:uint8, r=0.9577)
- `Misfire Diagnosis Map A`: 0 lexical hits, 3 near-motif hits, template geoms=[16x16:uint8].
  - near-motif 0x0B012 (16x16:uint8, r=0.9614)
  - near-motif 0x09C2E (16x16:uint8, r=0.9577)
- `Misfire Diagnosis Map B`: 0 lexical hits, 2 near-motif hits, template geoms=[16x16:uint8].
  - near-motif 0x0B112 (16x16:uint8, r=0.9282)
  - near-motif 0x0B212 (16x16:uint8, r=0.9282)
- `P-Gain Computed Map (Bank 1)`: 0 lexical hits, 0 near-motif hits, template geoms=[8x8:uint8].
- `Regular Ignition Trim`: 3 lexical hits, 0 near-motif hits, template geoms=[16x16:uint8]. XDF donor hint: 19BE2A.xdf 0x9B51 -> EL19A 0x09DAE structural lead only
  - 0x9b2e `[P] Ignition timing trim — cold engine [XDF donor; bit7 and x-minus-64 unresolved] (0x09B2E)` (Main//Ignition Timing//Base & Blend Maps)
  - 0x9c2e `[P] Ignition timing trim — warm, high-octane [XDF donor; bit7 and x-minus-64 unresolved] (0x09C2E)` (Main//Ignition Timing//Base & Blend Maps)
  - 0x9dae `[P] Ignition timing trim — warm, regular-fuel [XDF donor; bit7 and x-minus-64 unresolved] (0x09DAE)` (Main//Ignition Timing//Base & Blend Maps)
- `Steady State Judgement Smoothing Coefficient Map`: 0 lexical hits, 0 near-motif hits, template geoms=[4x4:uint8].
- `TTEPTD torque compensation map`: 0 lexical hits, 0 near-motif hits, template geoms=[8x8:uint16].
- `Torque Request 1`: 0 lexical hits, 0 near-motif hits, template geoms=[16x16:uint8].
- `Torque Request 2`: 0 lexical hits, 0 near-motif hits, template geoms=[16x16:uint8].
- `Torque Request 3`: 0 lexical hits, 0 near-motif hits, template geoms=[16x16:uint8].
- `mMTFDD`: 0 lexical hits, 0 near-motif hits, template geoms=[16x16:uint16].
- `mMTFDDS`: 0 lexical hits, 0 near-motif hits, template geoms=[16x16:uint16].
- `mMTFDD_S`: 0 lexical hits, 0 near-motif hits, template geoms=[16x16:uint16].
