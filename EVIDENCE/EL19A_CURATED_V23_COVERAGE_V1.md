# EL19A curated V23 coverage report (V1)

- Curated base: `CALIBRATIONS\EL19A_8CMCKRN5_curated_v23.xml` SHA-256 `496ec3070bf4e8e0423c35f3d6687142a8198cc27cf66ee20e69c4132c448d7b`
- V22 baseline: `CALIBRATIONS\EL19A_SH7058_tunable_v22.xml` SHA-256 `82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553`
- NCFC report: `out\ncfc\el19a_ncfc_match_report.json` SHA-256 `d3ba76bba8260654faf547e2c3fe358f700afdaa4edbbbf245a46b66215a6309`
- No promotion: `is_target_proof=False`, `semantic_equivalence_asserted=False`.

## Counts

| Metric | Value |
|---|---:|
| curated_roots | 426 |
| curated_axes | 214 |
| curated_unique_addresses | 563 |
| v22_roots_inventory | 374 |
| v22_axes_inventory_unique | 152 |
| v22_roots_present_in_curated | 373 |
| v22_roots_missing_from_curated | 1 |
| v22_axes_present_in_curated | 152 |
| v22_axes_missing_from_curated | 0 |
| ncfc_exact_payload_geometry_roots | 307 |
| ncfc_near_pattern_roots | 14 |
| ncfc_cfg_or_lead_roots | 4 |
| ncfc_target_local_only_roots | 48 |
| ncfc_no_entry_roots | 53 |
| finder_hit_roots | 271 |
| non_raw_scaling_roots | 33 |
| scaling_diffs_vs_v22 | 9 |

## V22 gaps (curated base)

- Missing V22 roots: ['0x10c32']
- Missing V22 axis addresses: none

## V22→curated scaling diffs (13)

| Address | V22 scaling | Curated scaling | Name |
|---|---|---|---|
| 0x95dc | `RPM_x12_5` | `Raw_UWORD` | Hard Rev Limiter Entry RPM (Alternate Gate FFFF1D7C.bit5) [SH7058-TARGET] (0x095DC) |
| 0x95e4 | `RPM_x12_5` | `Raw_UWORD` | Hard Rev Limiter Recovery RPM (Alternate Gate FFFF1D7C.bit5) [SH7058-TARGET] (0x095E4) |
| 0x9b2e | `P_Ign_Degrees_RawMinus64_Bit7Preserving` | `Raw_UBYTE` | [P] Ignition Degrees Candidate Family (9B2E; bit7 unresolved) |
| 0x9c2e | `P_Ign_Degrees_RawMinus64_Bit7Preserving` | `Raw_UBYTE` | [P] Ignition Degrees Candidate Family (9C2E; bit7 unresolved) |
| 0x9dae | `P_Ign_Degrees_RawMinus64_Bit7Preserving` | `Raw_UBYTE` | [P] Ignition Degrees Candidate Family (9DAE; bit7 unresolved) |
| 0xc0d6 | `Raw_UWORD` | `Torque_Nm_x0p1_P` | mMRDRTQSP — [P] Torque Model / Monitor Surface (16x16 UWORD; RPM x Load -> Nm provisional) (0x0C0D6) |
| 0xfec0 | `Raw_UWORD` | `P_UWORD_SignedOffsetBinary` | [LINKED] Engine Operating Correction Curve [SH7058-CONSENSUS] (0x0FEC0) |
| 0x12c7e | `Raw_UWORD` | `P_ThrottleFlowPotential_Percent_x0p001525879` | mTTQH0SH_S — High-Flow Target Throttle Flow Potential (Mirror, 98.4..100%) (0x12C7E) |
| 0x12cbe | `Raw_UWORD` | `P_ThrottleFlowPotential_Percent_x0p001525879` | mTTQH0ST_S — Low-Flow Target Throttle Flow Potential (Mirror, 0..98.4%) (0x12CBE) |

## Missing strict SH7058 template families (NCFC expected-set; non-promoting triage)

These are family-level NCFC gaps; name-token hits are lexical only and do not prove identity.

- `Acceleration Fuel Compensation Map`: 5 lexical name hits.
  - 0xa552 `Target Fuel Enrichment / Compensation Map (16x16) [SH7058-CONSENSUS] (0A552)` (Main//Fuel Delivery//Main & Enrichment)
  - 0xac62 `Fuel Compensation Map (Transient Throttle) 1A [SH7058-CONSENSUS] (0x0AC62)` (Main//Fuel Delivery//Transient & Wall-Wetting)
  - 0xaca2 `Fuel Compensation Map (Transient Throttle) 1B [SH7058-CONSENSUS] (0x0ACA2)` (Main//Fuel Delivery//Transient & Wall-Wetting)
- `Cold Ignition Trim`: 0 lexical name hits. XDF donor hint: 19BE2A.xdf 0x9951 -> EL19A 0x09B2E structural lead only
- `Cranking Ignition Timing Table`: 0 lexical name hits.
- `Cylinder Fresh Air Rate Map`: 0 lexical name hits.
- `Engine torque value map`: 0 lexical name hits.
- `Exhaust Cam Timing`: 1 lexical name hits.
  - 0xadf2 `Cold Intake Cam Timing Map [CONST 0x80 Neutral; Donor 15-ROM Match] (0x0ADF2)` (Other//Static, Near-Constant & Step Data (Tunability Unproven)//Constant & Binary-Step Blobs)
- `Exhaust Cam Timing Map`: 1 lexical name hits.
  - 0xadf2 `Cold Intake Cam Timing Map [CONST 0x80 Neutral; Donor 15-ROM Match] (0x0ADF2)` (Other//Static, Near-Constant & Step Data (Tunability Unproven)//Constant & Binary-Step Blobs)
- `Fuel Compensation`: 6 lexical name hits.
  - 0xa552 `Target Fuel Enrichment / Compensation Map (16x16) [SH7058-CONSENSUS] (0A552)` (Main//Fuel Delivery//Main & Enrichment)
  - 0xac62 `Fuel Compensation Map (Transient Throttle) 1A [SH7058-CONSENSUS] (0x0AC62)` (Main//Fuel Delivery//Transient & Wall-Wetting)
  - 0xaca2 `Fuel Compensation Map (Transient Throttle) 1B [SH7058-CONSENSUS] (0x0ACA2)` (Main//Fuel Delivery//Transient & Wall-Wetting)
- `Fuel Compensation Map (16x16)`: 5 lexical name hits.
  - 0xa552 `Target Fuel Enrichment / Compensation Map (16x16) [SH7058-CONSENSUS] (0A552)` (Main//Fuel Delivery//Main & Enrichment)
  - 0xac62 `Fuel Compensation Map (Transient Throttle) 1A [SH7058-CONSENSUS] (0x0AC62)` (Main//Fuel Delivery//Transient & Wall-Wetting)
  - 0xaca2 `Fuel Compensation Map (Transient Throttle) 1B [SH7058-CONSENSUS] (0x0ACA2)` (Main//Fuel Delivery//Transient & Wall-Wetting)
- `Fuel Cut Extreme Short Rest Time Map`: 0 lexical name hits.
- `Fuel Cut Suspension Time:Operation Time Ratio Map`: 0 lexical name hits.
- `Fuel Target`: 2 lexical name hits.
  - 0xa552 `Target Fuel Enrichment / Compensation Map (16x16) [SH7058-CONSENSUS] (0A552)` (Main//Fuel Delivery//Main & Enrichment)
  - 0x93da `Fueling Pulsewidth Piecewise Shaping Parameters (4x1 UWORD) [SH7058-TARGET] (0x093DA)` (Main//Fuel Delivery//Pulsewidth Shaping & Injector Cut)
- `High Octane Ignition Trim`: 0 lexical name hits. XDF donor hint: 19BE2A.xdf 0x9A51 -> EL19A 0x09C2E structural lead only
- `Intake Cam Timing (8x8)`: 1 lexical name hits.
  - 0xadf2 `Cold Intake Cam Timing Map [CONST 0x80 Neutral; Donor 15-ROM Match] (0x0ADF2)` (Other//Static, Near-Constant & Step Data (Tunability Unproven)//Constant & Binary-Step Blobs)
- `MBT Flame Speed`: 0 lexical name hits.
- `MBT Flame Speed Map`: 0 lexical name hits.
- `MSATH`: 0 lexical name hits.
- `MSATHA`: 0 lexical name hits.
- `MSATHB`: 0 lexical name hits.
- `Maximum Injector Pulsewidth Table`: 0 lexical name hits.
- `Misfire Diagnosis Basic Map`: 0 lexical name hits.
- `Misfire Diagnosis Map A`: 0 lexical name hits.
- `Misfire Diagnosis Map B`: 0 lexical name hits.
- `P-Gain Computed Map (Bank 1)`: 0 lexical name hits.
- `Regular Ignition Trim`: 0 lexical name hits. XDF donor hint: 19BE2A.xdf 0x9B51 -> EL19A 0x09DAE structural lead only
- `Steady State Judgement Smoothing Coefficient Map`: 0 lexical name hits.
- `TTEPTD torque compensation map`: 0 lexical name hits.
- `Target AFR Map (8x8)`: 0 lexical name hits.
- `Torque Request 1`: 0 lexical name hits.
- `Torque Request 2`: 0 lexical name hits.
- `Torque Request 3`: 0 lexical name hits.
- `mMTFDD`: 0 lexical name hits.
- `mMTFDDS`: 0 lexical name hits.
- `mMTFDD_S`: 0 lexical name hits.
