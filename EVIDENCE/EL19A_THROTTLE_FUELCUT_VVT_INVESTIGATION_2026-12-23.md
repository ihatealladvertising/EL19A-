# EL19A throttle, fuel-cut and VVT investigation sync — 2026-12-23

**Disposition:** RECORD_ONLY for newly interpreted throttle/VVT candidates; narrow V23 symbol-name correction for the already-added fuel-cut scalar pair. No new work order created.  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB, big-endian.  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Scope:** Consolidates the current bounded candidate-pool investigation. It does not claim exhaustive reverse engineering or full final-consumer proof for every candidate.

## 1. Fuel-cut threshold pair — V23 symbol naming

The existing V23 additions at ROM bytes `0x868D` and `0x868E` are retained and their table titles now use the user's selected exact symbols:

| Address | Exact symbol/title | Target observation | Interpretation |
|---|---|---|---|
| `0x868D` | `mEXNFC` | Raw UBYTE `0x28` (40); higher-threshold comparison in `sub_480A4` | Fuel-cut cut-in / enable threshold; high-confidence function identification, RPM display conversion provisional |
| `0x868E` | `mEXNRC` | Raw UBYTE `0x1E` (30); lower-threshold comparison in the same stateful routine | Fuel-cut recovery / resume threshold; high-confidence function identification, RPM display conversion provisional |

The M4R A2L supplies the matching symbol descriptions (“Continuous NO. Load cut-in speed” / “Continuous NO. Load cut recover speed”) and donor `COMP_0020` conversion of 50 RPM/count. This gives candidate displays of 2,000 RPM and 1,500 RPM. The target comparison mechanics establish the paired hysteresis thresholds; the target-side producer/physical scale of `U8[FFFF85A4]` is not independently closed here, so retain the 50-RPM/count display as provisional. Do not describe these scalars as final injector commands or claim that the donor wording proves every moving-vehicle deceleration-fuel-cut condition.

## 2. ETC throttle-opening upper-limit schedules — established, not motor-rate limits

The separate pair `0x0F3D6` / `0x0F3DE` remains under existing `FND-000002` / `REC-000002`:

- Two 8-point UBYTE TVO upper-limit schedules with separate target reader paths.
- Axes `0x0F3C6` / `0x0F3CE`, queried from `U8[FFFF85A9]` at 25 RPM/count.
- Breakpoints: 0, 25, 50, 700, 2200, 2600, 2800 and 3200 RPM.
- Their role is an RPM-indexed throttle-opening ceiling/limit schedule. This is not a limit on how quickly the throttle motor moves and must not be merged with an ETCS motor slew/rate table.
- The pair stops at 3200 RPM; it does not establish high-RPM TVO ceiling coverage.

No duplicate finding is created; this note records the explicit semantic boundary for future throttle-family work.

## 3. `0x0EE08` / `0x0EE28` — leading D/N air-quantity hypothesis, not confirmed throttle-rate tables

Both are separate 16-point UBYTE curves. Their target lookup paths use the fixed implicit UBYTE query grid `0, 16, …, 240` with final-point clamping. The target selects between the pair using `FFFF85FF.bit6`. The query producer / physical domain of the query values is not fully established, and a direct NSET0-axis interpretation is not yet target-proven.

Current ranked interpretation:

1. **Leading hypothesis:** `0x0EE08` is a D-range NSET0 idle/basic-air-quantity reference, donor candidate `mTNQD1`; `0x0EE28` is the N-range counterpart, donor candidate `mTNQN1`. The two payloads are identical except at points 7–8: A has 63, 71; B has 47, 55. This is directionally consistent with separate D/N basic-airflow references.
2. **Alternatives retained:** `mTNQNCN` is a weaker candidate for the second curve; `mTNQND` is associated with the separate zero-valued `0x0EE48) object; `mTQENST` is a separate engine-deceleration air-compensation candidate; `mTREC` is a fuel-cut recovery candidate.
3. **Not established:** the D/N semantics, direct NSET0 axis, exact output endpoint, and physical units. Donor A2L indicates an L/min family and a 4-unit/count conversion candidate, but neither the L/min unit nor that multiplier is promoted to the EL19A XML.

A Nissan patent describing distinct D/N basic-airflow QD/QN tables indexed by NSET0 provides independent architectural plausibility, not proof that these exact EL19A addresses implement those tables. Keep both ROM curves raw and provisional. In particular, do not call them throttle actuator motor-rate limits merely because an older working alias used “Throttle Correction Rate Curve”.

## 4. Other throttle / airflow candidates retained as a bounded register

These candidates are useful for comparison, but donor names and units remain hypotheses unless the target evidence independently closes the mapping.

| Target addresses | Working family / evidence | Current disposition |
|---|---|---|
| `0x10EEA ↔ 0x1100A`; mirrors `0x12BDE ↔ 0x12CBE` | 32-point UWORD reciprocal low-flow QH0 pair; exact mirror payload identities, cross-ROM paired signatures and target interpolation paths; donor family `mTTGADNV` / `mTTQH0ST` | Corroborated family; donor units/conversions not transferred |
| `0x10F2A ↔ 0x1104A`; mirrors `0x12B9E ↔ 0x12C7E` | 32-point UWORD reciprocal high-flow QH0 pair; same evidence classes, separate high-flow query path | Corroborated family; donor units/conversions not transferred |
| `0x0F712 ↔ 0x10F8A`; mirrors `0x128FE ↔ 0x12D58` | 32-point UWORD TVO conversion family; donor candidates `mATGTVO` / `mTTGTVO`; target lookup, shift and clamp behavior identified | Strong structural/semantic candidate; target physical scale unresolved; do not apply donor multipliers |
| `0x0FEE0` | 64-point UWORD internal ETC/airflow conditioning lookup; target path runs from ADC selector 0x04 through internal conditioning/filtering state | Target geometry and internal conditioning role supported; not a proven MAF voltage-to-g/s transfer or direct throttle target map |
| `0x10206` / `0x10226`; `0x10CC2` / `0x10CE2`; mirrors `0x12A4E` / `0x12A6E` / `0x12D18` / `0x12D38` | Upstream APS/pedal candidate group | Candidate pool only; do not assign pedal-percent or final TVO semantics from donor names alone |
| `0x0C3D6` / `0x11944`; `0x10246) / `0x12A8E` | Candidate blend and gain companions in the pedal/torque/ETC path | Candidate pool only; output units and precise roles unresolved |

The QH0 and TVO relationships are documented in `EVIDENCE/EL19A_WHOLE_XML_VECTOR_RELATIONSHIP_PASS_2026-12-22.md`. Its limitations remain in force: exact vector identity and target lookup mechanics do not automatically establish physical units, and the donor A2L's `COMP_0130` parser-versus-ASAM disagreement prevents blindly transferring the TVO multiplier.

## 5. VVT / intake-cam investigation — no confirmed EL19A cam table yet

The best current VVT-context lead is `0x0EEDE`:

- 8×1 UBYTE payload: `[6, 16, 27, 38, 48, 60, 80, 80]`.
- Candidate axis at `0x0E04A`: `[0, 4, 8, 12, 16, 20, 28, 40]`.
- Target reader path: `sub_5FA70` → `sub_22EFC`.
- Competing donor-symbol interpretations: `mTPDNSLIM` versus `mTVTCKTN`; neither is selected. The query identity and first consequential consumer remain unresolved.

`0x1109A` and `0x10266` remain secondary unresolved leads, not confirmed cam targets. The EL19A/MR18 architecture has a single intake cam; dual-cam CF48D/CF49A VVT maps are not direct comparators. M4R/EMS3110 VVT labels, RAM layouts and execution behavior are donor-only and cannot be transferred to SH7058. The M4R DDT4All/EMS3110 context may guide hypotheses, but does not close EL19A target semantics.

## 6. Explicit exclusions and unresolved work

- No traction-control interpretation is applicable to this EL19A vehicle/ECU; do not introduce traction-control throttle maps.
- No confirmed APS-to-TVO target map or ETCS motor movement-rate/slew-limit table has been identified in this pass.
- Do not conflate throttle-opening ceiling (`0x0F3D6/0x0F3DE`), throttle/airflow conversion (QH0/TVO vectors), D/N air-quantity reference candidates (`0x0EE08/0x0EE28`), and actuator motor rate.
- The true MAF voltage-to-g/s transfer, high-RPM TVO ceiling, and single-intake-cam VVT target remain open candidate searches.
- No broad scanner/tool development, new WO assignment, ROM-byte edit, or unreviewed XML semantic promotion is part of this update.

## 7. Repository disposition

- V23 retains the provisional fuel-cut pair and now titles the two entries with the exact user-selected symbols `mEXNFC` and `mEXNRC`.
- The `0x0EE08/0x0EE28` curves remain raw in V23; this report does not promote the L/min conversion or donor labels into the XML.
- No VVT table is promoted by this report.
- Existing QH0/TVO vector work and `FND-000002` remain authoritative for their respective evidence; this note is an additive investigation synthesis, not a replacement finding or work order.
