# EL19A throttle, fuel-cut and VVT investigation sync — 2026-12-23

**Disposition:** V23 updated with bounded, target-supported corrections to fuel-cut RPM display scaling, TVO upper-opening schedules, and conditional air-quantity candidate titles/descriptions. Other throttle and VVT candidates remain provisional or record-only as stated below. No new work order created.  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB, big-endian.  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Scope:** Consolidates the current bounded candidate-pool investigation. It does not claim exhaustive reverse engineering or full final-consumer proof for every candidate.

## 1. Fuel-cut threshold pair — V23 symbol naming

The existing V23 additions at ROM bytes `0x868D` and `0x868E` are retained and their table titles now use the user's selected exact symbols:

| Address | Exact symbol/title | Target observation | Interpretation |
|---|---|---|---|
| `0x868D` | `mEXNFC` | Raw UBYTE `0x28` (40); higher-threshold comparison in `sub_480A4` | Fuel-cut cut-in / enable threshold; high-confidence function identification; target-backed display 2,000 RPM |
| `0x868E` | `mEXNRC` | Raw UBYTE `0x1E` (30); lower-threshold comparison in the same stateful routine | Fuel-cut recovery / resume threshold; high-confidence function identification; target-backed display 1,500 RPM |

The M4R A2L supplies matching symbol descriptions (“Continuous NO. Load cut-in speed” / “Continuous NO. Load cut recover speed”), assigns both to `KF7-312.6[34]` (“Fuel cut”), and uses `COMP_0020 = 50 RPM/count`. Independently, `EVIDENCE/EL19A_V19_RPM_AXIS_BATCH_V1.md` records the target RPM bank from Action C (`sub_3470C` / `sub_21FFC`) and explicitly establishes `U8[FFFF85A4] = 50 RPM/LSB`. The resulting target-backed displays are therefore `40 × 50 = 2,000 RPM` at `0x868D` and `30 × 50 = 1,500 RPM` at `0x868E`; the scale is no longer merely a donor-derived provisional display. Target code compares the shared live byte against the high and low constants in one stateful hysteresis routine (higher leg around `0x481F4–0x48204`, lower leg around `0x481DE–0x481E8`). The routine's entry gates, curve-derived bit-4 enable, and bit-5 hysteresis state all matter. The annotated target listing corrects the older polarity interpretation: the routine returns `FFFF1DC0.bit5` itself, not its inverse. Neither scalar nor return value is a final injector command. See `EVIDENCE/EL19A_SUB_480A4_FUELCUT_POLARITY_CORRECTION_2026-12-25.md` for the instruction-level erratum. Donor wording supports a continuous no-load fuel-cut family; equivalence to every moving-vehicle deceleration/overrun condition is not separately resolved.

**Address-crosswalk conflict retained:** the legacy `EVIDENCE/EL19A_scalar_alignment.tsv` and `EVIDENCE/EL19A_scalar_alignment_v2.tsv` rows 593–594 bracket donor `mEXNFC` at target `0x868E` and `mEXNRC` at target `0x868F`. That historical value/payload-alignment candidate does not agree with the direct target hysteresis pair selected here (`0x868D` high / `0x868E` low). Those generated TSVs are preserved unchanged; the V23 labels follow the target-side high/low hysteresis roles and the user's selected names. Keep `[P]` on the V23 titles as a visible reminder that exact donor-to-target address correspondence remains conflicted, even though the `U8[FFFF85A4]` display scaling is target-backed.

## 2. ETC throttle-opening upper-limit schedules — established, not motor-rate limits

The separate pair `0x0F3D6` / `0x0F3DE` remains under existing `FND-000002` / `REC-000002`:

- Two 8-point UBYTE TVO upper-limit schedules with separate target reader paths.
- Axes `0x0F3C6` / `0x0F3CE`, queried from target `U8[FFFF85A9]`; Action C / V19 establishes this RPM-bank byte at 25 RPM/count.
- Breakpoints: 0, 25, 50, 700, 2200, 2600, 2800 and 3200 RPM.
- Both target curves are 8-point UBYTE schedules. Their lookup outputs are multiplied by 13 and clamped: F3D6 uses dynamic bounds `4×FFFF9866..4×FFFF9868`, while F3DE uses fixed bounds 908..2908. Both contribute to the target TVO upper-opening ceiling calculation.
- These are RPM-indexed throttle-opening / commanded-TVO upper-limit schedules, not limits on how quickly the throttle motor moves and not ETCS motor slew/rate tables.
- The pair's explicit breakpoint coverage ends at 3200 RPM; it does not establish high-RPM TVO ceiling coverage. The donor `TVO_Degrees_Ref` conversion (`raw × 0.3575°`) is not executed by target code, so the V23 cell values are now `Raw_UBYTE`; only the breakpoint axis is scaled to RPM. Donor `mTTVOULM` / `mTTVOULMS` labels remain analogues rather than exact target symbol declarations.

No duplicate finding is created; this note records the explicit semantic boundary for future throttle-family work.

## 3. `0x0EE08` / `0x0EE28` — leading D/N air-quantity hypothesis, not confirmed throttle-rate tables

Both are separate 16-point UBYTE curves. Their target lookup paths use the fixed implicit UBYTE query grid `0, 16, …, 240` with final-point clamping. The target selects between the pair using `FFFF85FF.bit6`. The query producer / physical domain of the query values is not fully established, and a direct NSET0-axis interpretation is not yet target-proven.

Current ranked interpretation:

1. **Leading hypothesis:** `0x0EE08` is a D-range NSET0 idle/basic-air-quantity reference, donor candidate `mTNQD1`; `0x0EE28` is the N-range counterpart, donor candidate `mTNQN1`. The two payloads are identical except at points 7–8: A has 63, 71; B has 47, 55. This is directionally consistent with separate D/N basic-airflow references.
2. **Alternatives retained:** `mTNQNCN` is a weaker candidate for the second curve; `mTNQND` is associated with the separate zero-valued `0x0EE48` object; `mTQENST` is a separate engine-deceleration air-compensation candidate; `mTREC` is a fuel-cut recovery candidate.
3. **Not established:** the D/N semantics, direct NSET0 axis, exact output endpoint, and physical units. Donor A2L indicates an L/min family and a 4-unit/count conversion candidate, but neither the L/min unit nor that multiplier is promoted to the EL19A XML.

A Nissan patent describing distinct D/N basic-airflow QD/QN tables indexed by NSET0 provides independent architectural plausibility, not proof that these exact EL19A addresses implement those tables. The V23 titles now read `Conditional Air-Quantity Correction Candidate A [mTNQD1 hypothesis; P]` and `Conditional Air-Quantity Correction Candidate B [mTNQN1 hypothesis; P]`. Both remain `Raw_UBYTE`; neither donor L/min nor the donor ×4 conversion is transferred. The exact D/N mode identity, direct NSET0 query and physical endpoint are still unresolved. In particular, do not call them throttle actuator motor-rate limits merely because the older working alias used “Throttle Correction Rate Curve”.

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
- No broad scanner/tool development, new WO assignment, or ROM-byte edit is part of this update. The bounded V23 XML edits are limited to the target-supported fuel-cut scale, the target-supported TVO-axis / raw-cell distinction, and provisional descriptions for the conditional air-quantity pair. The VVT lookup remains unresolved and no VVT function, unit or table identity is promoted.

## 7. Repository disposition

- V23 titles `0x868D` / `0x868E` with the exact user-selected symbols `mEXNFC` / `mEXNRC`. Their ×50 RPM display is now target-backed by the `U8[FFFF85A4]` RPM-bank trace; `[P]` is retained solely as a caution about the conflicting historical donor-to-target address alignment and remaining no-load/decel terminology boundary.
- V23 defines `0x0F3D6` / `0x0F3DE` as two separate TVO upper-opening limit schedules with target-backed 25-RPM/count breakpoint axes and `Raw_UBYTE` cells. Their ×13/clamp behavior is documented; donor degree scaling is not applied. They are not throttle motor slew/rate limits, and no physical actuator endpoint or degree unit is claimed.
- V23 renames `0x0EE08` / `0x0EE28` as conditional air-quantity correction candidates A/B with `mTNQD1` / `mTNQN1` only as ranked donor hypotheses; both remain raw, and exact D/N/NSET0 identity is unresolved.
- No VVT table is promoted. `0x0EEDE` remains a raw VTC-context lookup lead with unresolved query meaning and first consequential consumer under open `WO90375`.
- Existing QH0/TVO vector work, the throttle pattern-match register, and `FND-000002` remain authoritative for their respective evidence; this note is an additive investigation synthesis, not a replacement finding or work order.


## 8. Cross-references and source boundary

- `EVIDENCE/EL19A_V19_RPM_AXIS_BATCH_V1.md` — Action C RPM bank; target scales for `U8[FFFF85A4]` and `U8[FFFF85A9]`.
- `EVIDENCE/EL19A_0x65XXX_0x6FXXX_ETC_BATCH_SOLVE_V1.md` and `EVIDENCE/EL19A_THROTTLE_TABLE_PATTERN_MATCH_REGISTER_2026-12-22.md` — QH0/TVO reciprocal vectors, `0x0F3D6/0x0F3DE` ×13/clamp behavior, `0x0FEE0`, pedal and ETC family dispositions.
- `FINDINGS/records/FND-000002.md` and `CONTROL/WO65181.md` — bounded F3D6/F3DE reader/query/clamp history and later RPM-axis reconciliation.
- `EVIDENCE/EL19A_WO90228_VECTOR_TRACE_V6_ROOT_REGISTER_AND_MAP_ERRATA.md` and `EVIDENCE/EL19A_V20_COMPU_AUDIT/v20_candidate_callsite_dispositions_remaining73_v1.tsv` — target-side conditional `0x0EE08/0x0EE28` lookup contexts and donor candidate limits.
- `EVIDENCE/EL19A_scalar_alignment.tsv` / `EVIDENCE/EL19A_scalar_alignment_v2.tsv` — retained legacy scalar address brackets that conflict with the adopted V23 high/low hysteresis placement.
- `EVIDENCE/EL19A_VVT_CANDIDATE_VALUE_PATTERN_REVIEW_2026-12-22.md`, `EVIDENCE/EL19A_VVT_XML_GOV_CROSSCHECK_2026-12-22.md`, `EVIDENCE/EL19A_WO90223_VTC_MAF_CVT_REVIEW_V1.md`, and open `CONTROL/WO90375.md` — unresolved single-intake-cam VVT candidate scope and no-promotion boundary.
- Canonical definitions: `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml`. Target-specific conclusions are not transferred from 350Z/CF48D/CF49A architecture; M4R references remain donor analogues unless the target itself supports the mapping.


## 9. 2026-12-25 instruction-level fuel-cut polarity correction

The annotated target listing resolves the previously misstated `sub_480A4` branch polarity. The `0x0EB30` curve result contributes to the `FFFF1DC0.bit4` cut-in enable; `FFFF1DC0.bit5` is the hysteresis state and the routine returns bit 5 itself. The entry `TST`/branch predicates are also corrected. The high/low ROM bytes, ×50 RPM display scaling, provisional donor-address caveat, and shared injector-aggregate boundary are unchanged. Historical WO65202 / WO90170 reports are preserved; this additive erratum supersedes their affected prose. See `EVIDENCE/EL19A_SUB_480A4_FUELCUT_POLARITY_CORRECTION_2026-12-25.md`.
