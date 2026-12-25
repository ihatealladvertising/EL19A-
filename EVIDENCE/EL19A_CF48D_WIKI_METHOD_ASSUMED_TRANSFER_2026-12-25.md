# CF48D wiki-method table identity transfer into EL19A V23 — 2026-12-25

**Disposition:** The user directed that the CF48D correspondences identified by the wiki-method pass be carried into the target calibration as **assumed-correct working identities**. The V23 table names/categories and root descriptions below now reflect that instruction. This is an assumption policy for the working definition, not a claim that CF48D and EL19A are byte-identical or share every physical unit.

**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058, 1 MiB.  
**Donor:** Nissan 350Z CF48D `fceae3e6`, SH7058, 1 MiB.  
**Updated file:** `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml`.

## Applied working identities

| EL19A target | CF48D source | Target working identity carried into V23 |
|---|---|---|
| `0x0A0E2` | `0x09191` MBT Flame Speed Map | MBT Flame Speed Map |
| `0x0A272` | `0x091A1` Cylinder Fresh Air Rate Map | Cylinder Fresh-Air Rate Map |
| `0x0AB22` | `0x09701` Target AFR Map | Target AFR Map |
| `0x0D8D6` | `0x0AF0C` Engine Torque Map | Engine Torque Map / Operating Correction Surface |
| `0x0A552` | `0x09471` Fuel Compensation Map | Fuel Compensation Main (existing user-settled target identity retained) |
| `0x0CD56` | `0x0A78C` QH0 / Torque Conversion Map | QH0 / Torque Conversion Map |
| `0x11FC4` | `0x0DBCA` Trustful QH0 / Torque Conversion Map | QH0 / Torque Conversion Trustful Placement |
| `0x0B756` | `0x0A08C` AFR Correction Map Bank 1 | AFR Correction Map Bank 1 |
| `0x0B7D6` | `0x0A10C` AFR Correction Map Bank 2 | AFR Correction Map Bank 2 (stock payload neutral) |
| `0x0AC62`, `0x0ACA2` | `0x091B1` Acceleration Fuel Compensation Map | Acceleration Fuel Compensation Bank 1A/1B |
| `0x0ACE2`, `0x0AD22` | `0x091F1` Deceleration Fuel Compensation Map | Deceleration Fuel Compensation Bank 2A/2B |
| `0x0B012` | `0x09CF1` Misfire Diagnosis Map A | Misfire Diagnosis Map A |
| `0x0B112` | `0x09DF1` Misfire Diagnosis Map B | Misfire Diagnosis Map B |
| `0x0B212` | `0x09EF1` Misfire Diagnosis Basic Map | Misfire Diagnosis Basic Map |
| `0x0A342` | `0x092B1` P-Gain Computed Map Bank 1 | P-Gain Computed Map Bank 1 |
| `0x0A382` | `0x09271` P-Gain Computed Map Bank 2 | P-Gain Computed Map Bank 2 |
| `0x0B622`, `0x0C3D6` | `0x0AE8C` TTEPTD Torque Compensation Map | TTEPTD Torque Compensation placements A/B |

The following target roots were also annotated with assumed CF48D family anchors where the donor has no named XML symbol to transfer:

| EL19A target | CF48D payload/axis family | Treatment |
|---|---|---|
| `0x0A8A2` | `0x09681`, `0x09231` | Existing Intake-Air Temperature Compensation identity retained; donor payload family added as supporting assumed reference. |
| `0x11BC4` | `0x0A38C`, `0x0D9CA` | Existing Correction Surface B Mirror identity retained; duplicate UWORD payload and axis family added as assumed counterpart. |
| `0x0D456` | `0x0A98C` | Existing mTAPTR1 Weighted Correction Surface A identity retained; inverse-pattern UWORD family added as assumed counterpart. |

## Target-side definitions deliberately preserved

The transfer changes semantic display identities, categories and root descriptions. It does **not** relocate addresses or rewrite ROM payloads. Target data widths, geometry, byte order, and the target-side axis arrays/query definitions remain unchanged.

Target-side conversions are kept where the target reader already establishes them. In particular, `0x0D8D6` uses the signed-offset-binary presentation because its target lookup subtracts `0x8000`; `0x0CD56` retains its existing signed-offset-binary conversion, and `0x11FC4` remains raw UWORD because its target consumer path differs. The constant `0x0B7D6` remains all-`0x8000` in the stock ROM. The transient-fuel axes remain target-defined and their physical RPM presentation remains provisional.

The target B-family maps retain their target query and selector details: `0x0B012` and `0x0B112` are selector-exclusive alternatives, while `0x0B212` is the separate unconditional lookup. The target timer-capture / rolling-event-history evidence remains the reason the family is classified as misfire diagnosis rather than spark-retard maps.

## Exclusions

The transfer does not revive previously rejected false friends merely because dimensions or payload correlations look attractive. In particular, CF48D MAF `0x0C862` is not transferred to EL19A ETC conditioning `0x0FEE0`; CF48D fuel-cut `0x09841/0x09851` are not transferred to the `0x0AB62/0x0AB72` arbitration pair; and the CF48D VVT family is not used to overwrite target ignition-timing identities. These are target-side contradictions or architecture-specific non-equivalences, not omissions from the accepted correspondence set.

## Change control

- Direct update to `main`, preserving the existing V23 XML structure and child-axis definitions.
- No scanner/tool development, ROM modification, A2L modification, or work-order creation.
- This file records the assumption status; later review may refine one-to-one donor placement without reverting the user's chosen working identities.
