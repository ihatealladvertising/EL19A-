# EL19A 7,000 rpm soft-limit boundary and Sport axis coverage V1

**Date:** 2026-12-31  
**Target:** Stock VERSA f501.bin, FID 8CMCKRN5, SH7058/SH705822N  
**Disposition:** RECORD_ONLY. No ROM, calibration values, XML/XDF, patcher or ECU contents changed.  
**Design authority:** 7,000 rpm absolute engine-speed ceiling; Sport is the sole active development priority. Shift point remains a measured powerband / gear-ratio decision, not the ceiling.

## 1. Executive result

1. The stock image has a proven **hard injector-cut** path, but the normal-mode stock entry/recovery values are 6,550 / 6,250 rpm. This is not the requested 7,000 rpm soft throttle intervention.
2. A distinct **7,000 rpm RPM-driven soft-throttle cut has not been joined** from a high-side RPM comparison through a throttle-target/control state and on to an effective throttle intervention. The existing ETC target conditioning / feedback path is known, but its post-comparison motor/PWM output stage remains unresolved. This is a bounded static-evidence result, not a claim that no separate indirect runtime path can exist.
3. 0x102E6 is not a usable soft rev limiter on the traced path; its eight stock words are 0xFFFF, returning a maximum/no-limit-compatible value to FFFF2B8C. 0x0F0B2 is a vehicle-speed-indexed **lower-side** RPM threshold path associated provisionally with APS/TPS degraded operation; it is not the high-side rev intervention. 0x0F3D6 / 0x0F3DE are RPM-indexed TVO upper-opening schedules, not engine-speed limiters.
4. Of the surveyed performance surfaces, the two clearest axis-extension priorities are:
   - warm ignition maps 0x09C2E / 0x09DAE, current top breakpoint 6,400 rpm;
   - main fuel-compensation map 0x0A552, current top breakpoint 6,400 rpm.

   These are high-value Sport controls with target RPM queries and material operating-path consumers. Their axes must be deliberately re-gridded to end at 7,000 rpm, with associated cells re-interpolated/reviewed. No cell values are selected in this note.
5. Other RPM-indexed functions either already hold their top cell into the 7,000 rpm region, have a capped query below 7,000, have uncertain physical query scaling, or do not have a proven performance-control endpoint. They must not be indiscriminately extended.

## 2. Limiter path reconciliation

### 2.1 Proven hard injector cut

The normal-mode hard-limit path in stock f501.bin is:

**U16[FFFF85B2] (12.5 RPM/count mirror)**  
→ compare against normal-mode U16[0x095D6] entry and U16[0x095DE] recovery  
→ sub_48024 / latched state FFFF1DFD.bit6  
→ sub_47B54 / sub_48876 aggregate cylinder-cut request  
→ FFFF1C70 → sub_4A912 → FFFF100E channel mask  
→ sub_4A876 / sub_28794  
→ ATUII DCNT8A..D firing suppression (FFFFF640..FFFFF646).

Stock normal-mode values are 0x020C = 524 (6,550 rpm) and 0x01F4 = 500 (6,250 rpm). Alternate words 0x095DC / 0x095E4 are selected under FFFF1D7C.bit5; their stock 0xFFFE values are disabled sentinels. Delay and latch behavior are part of the path and must be retained in any future 7,000 rpm calibration design.

**Implication:** the stock hard injector cut intervenes before the desired 7,000 rpm operating ceiling. The one-shot Stage-1 design must reconcile its active entry/recovery branch with the chosen 7,000 rpm ceiling. It must not create a 7,100 rpm hard-cut margin. The exact hard-cut setpoint and hysteresis must be finalized only after the separate soft-intervention path and branch selection are understood.

### 2.2 Candidates that are not the 7,000 rpm soft cut

| Candidate | Target evidence | Disposition |
|---|---|---|
| 0x102E6 | Eight UWORD entries are 0xFFFF; sub_6758C always returns the maximum and stages signed +32767 at FFFF2B8C. The final consumer of that state is unresolved. | **Reject as the soft rev limiter.** It does not provide an RPM-varying ceiling on the traced path. |
| 0x0F0B2 | VSS-indexed query U8[FFFF8531]; table value is converted to an RPM threshold and compared with measured RPM. Its request/flag path is active on the lower-side comparison, not a high-side overspeed intervention. | **Keep separate.** Provisional APS/TPS degraded-mode / limp-home-related threshold; not a normal 7,000 rpm soft limiter. |
| 0x0F3D6 / 0x0F3DE | Independent RPM-indexed TVO upper-opening schedules. Query U8[FFFF85A9] is 25 rpm/count, but the stored axis tops out at 3,200 rpm; output is multiplied by 13 and used in target-TVO ceiling calculation. | **TVO ceiling only.** Verify it permits the intended Sport throttle target through 7,000 rpm; do not describe it as a rev cut. |
| 0x0AB62 / 0x0AB72 | Separate 4×4 diagnostic/state lookups stage to FFFF2B4B / FFFF2BF7; no first consequential consumer or bridge into FFFF1840, FFFF1810, or a terminal ETC command is established. | **Not promoted.** Keep distinct and raw/provisional. |

### 2.3 ETC software stop boundary

The target throttle-target conditioning route is established as:

**FFFF848E → FFFF184C → sub_22E98(0x0FEE0) → FFFF84A6 → clamp FFFF1840 → sub_36A26 filter → FFFF1810 → sub_36E02 comparison against FFFF1820 → post-comparison controller/output path unresolved.**

This makes 0x0FEE0 a consequential throttle-target conditioning lookup, not a proven stand-alone MAF voltage-to-g/s table. A conditional MAF-source relationship remains a separate question: the ADC4 / ECM F11-45-to-MCU AN4 physical bridge is not closed. Do not put a grams/second scale on 0x0FEE0 or describe it as the confirmed engine airflow-to-load transfer.

The available static path does not yet establish an RPM-conditioned high-side soft-throttle cut. The next legitimate discriminator is the missing post-comparison / indirect controller path, including any branch that consumes the RPM snapshot. Do not substitute a TVO opening schedule or a diagnostic threshold merely because it contains an RPM axis.

## 3. Sport RPM-axis coverage register

### 3.1 Priority A — extend to a 7,000 rpm endpoint

| Surface | Current target axis | Query / reader evidence | Sport disposition |
|---|---|---|---|
| 0x09C2E / 0x09DAE warm ignition | 0x0E4BC, 16 UBYTE breakpoints; helper compares stored breakpoints ×4 against U16[FFFF85B2]; displayed domain ends at 6,400 rpm (50 rpm per stored breakpoint). | Final ignition timing-state path reaches FFFF1992 / FFFF85CB and ATU-II Timer11 scheduling. FFFF1D7D.bit7 selects the warm pointer; the two tables are also read together in a separate knock-differential path. | **Priority A.** Re-grid the RPM axis to 7,000 and re-interpolate/review the affected map cells. Keep the pair identical unless a deliberate Sport octane-branch split is proven and intended; do not accidentally create a knock-differential offset. |
| 0x0A552 main fuel compensation | 0x0E291, 16 UBYTE breakpoints; helper ×4 against U16[FFFF85DA]; displayed domain ends at 6,400 rpm (50 rpm per stored breakpoint). | Multiplicative correction; raw 128 is neutral. Two separate target consumer routes affect the running operating model / calculated-load and per-channel fuel path. X query FFFF857A remains raw-domain, not a proven load percentage. | **Priority A.** Re-grid Y to 7,000 and re-interpolate/review cells. Keep both consumer effects in the edit-effect prediction; do not treat the map as a direct WOT AFR target or MAF K. |

For both surfaces, the high-rpm extension should preserve the existing proven operating region as closely as the 16-point geometry permits. The final breakpoint schedule and Z-cell interpolation must be designed together; changing only an axis byte while leaving old cells untouched would redefine the upper rows. Use a monotonic 50-rpm breakpoint convention through 7,000 rpm and allocate resolution according to the measured gradients / available operating data. Do not choose final cell values from the static ROM alone.

### 3.2 Priority B — ensure the upper cell is appropriate; do not blindly extend

| Surface | Existing coverage / query limit | Consequence at 7,000 rpm | Sport disposition |
|---|---|---|---|
| 0x0A0F2 active timing clamp | 8×8 map with static query grid 0,32,…,224; X is load-derived. Y is FFFF85D1, a timer-derived coordinate whose engineering interpretation / table-axis convention remains disputed in the current definition. | Its active gate and clamp are proven and it can cap the warm spark path. The current WOT top-load rows are consequential. | **Keep active; do not disable or blindly rescale.** Reconcile the Y-query convention and inspect the high-rpm / WOT clamp before changing the warm maps. The separate 0x0E850 path is dormant/non-limiting in stock. |
| 0x0E424 intermediate coolant-retard input | Static 16-point RPM grid 0–6,000 in 400-rpm steps; target query U8[FFFF85A9] is 25 rpm/count and caps at 6,375 rpm. | The final cell is carried from the last breakpoint through the query cap; the capped query then remains at its maximum value. It contributes to a coolant/temperature-dependent intermediate timing correction, not a direct degree command. | **Preserve the branch.** Review the final cells at hot and cold operating conditions; do not delete it because the car is catless. No extra breakpoint is available above the UBYTE query cap without a different target query. |
| 0x0EBE8 temperature / cold-load fuel correction | Axis 0x0E09A has eight breakpoints 0,800,…,5,600 rpm. Query FFFF85A9 is 25 rpm/count and caps at 6,375 rpm. | The top row is held above 5,600 rpm; query saturation extends the same endpoint through the 7,000 rpm engine ceiling. This path contributes to the final fuel calculation together with ECT/load terms. | **Preserve and review the top-row value.** Do not remove this compensation; assess its high-rpm influence in the actual warm/cold gates. |
| 0x0F3D6 / 0x0F3DE TVO upper schedules | Separate 8-point axes 0x0F3C6 / 0x0F3CE: [0,1,2,28,88,104,112,128] ×25 = 0–3,200 rpm. Query FFFF85A9 caps at 6,375 rpm. | Last schedule value is used above 3,200 rpm; at the query cap it remains the top value through 7,000 rpm. | **Validate WOT headroom, do not extend as a rev limiter.** Only alter if the stock schedule demonstrably restricts requested TVO in the Sport upper band. |
| 0x0A342 / 0x0A382 | Target query includes U16[FFFF85DA]; RPM-compatible axes 0x0DFFA / 0x0DFF2 end at 6,400 rpm. Selector FFFF85FB.bit7 chooses the distinct maps. | Reader, selector and result staging are proven; physical control function and actuator endpoint are not. | **Hold.** Do not label as intake-cam/VTC angles or extend/tune for top-end VE until the consumer/output role is established. |
| 0x0A272 | 0x0E006 helper ×4 against U16[FFFF85DA]; stored breakpoints end at 120 (6,000 rpm). | RPM-indexed lookup, but first consequential consumer remains unestablished. | **Hold.** Do not extend an unidentified result. |

The 25-rpm/count byte query used by 0x0E424, 0x0EBE8, and the TVO schedules saturates at 255 × 25 = 6,375 rpm. It cannot distinguish 6,375 from 7,000 rpm. The correct current behavior is therefore a deliberate top-cell carry, not a fictional 7,000-rpm breakpoint.

### 3.3 Do not extend until the query/function is resolved

| Surface / family | Why it is not a 7,000 rpm extension candidate now |
|---|---|
| 0x0A652, 0x0AC12, 0x0AB72, 0x0A0E2 | Depend on FFFF85A4; although some definitions show provisional ×50 displays, the known producer / PID arithmetic implies an incompatible floor-bucket or fixed/sentinel interpretation on the inspected path. The discrepancy is unresolved. Keep the axis/query raw or explicitly provisional; do not extend to 7,000 based on the displayed title. 0x0A652 remains a warm enrichment candidate, and 0x0AC12 remains an ignition threshold/clamp input, but their physical RPM grid is not confirmed. |
| 0x0B012 / 0x0B112 / 0x0B212 | Rotational-roughness / misfire threshold family, not knock retard. The FFFF85A4 query ambiguity remains; do not widen thresholds for the light flywheel without evidence of false misfire detection. |
| 0x0AB22 | RPM-indexed rich-operation / fuel-correction hysteresis contour (129/130), not a continuous AFR target. The stock path's processed output is neutralized at raw 128 in the relevant stage. Do not treat it as the main WOT fuel table or extend it solely to cover 7,000. |
| 0x14EE2 / axis 0x14EDA | Latest A/F-controller evidence places this curve in the sub_55518 A/F / STFT arbitration path, not as a knock retard table. Its exact breakpoint conversion / end value is inconsistent across current XML, inventory and older callsite notes; resolve before axis edits. The current V24 title/category should not be treated as authoritative. |
| 0x10AF4 / 0x10B14 P0101 ceiling pair | Partial target paths in the P0101 / MAF-rationality family; not established as a simple RPM-axis surface in the current V24 structure. Preserve rationality and adjust only if logs prove real operating-envelope false trips. No blanket percentage increase or axis extension. |
| 0x0FEE0 | Not an RPM-axis candidate. It conditions the target-TVO / throttle feedback software path. Physical MAF pin identity and voltage-to-airflow units are not proven; keep it distinct from the 16×16 main fuel-compensation map 0x0A552. |
| 0x0F072 / 0x0F082 | Fixed raw 16-point query grids feed FFFF28F4 and then shared FFFF134E temperature-query correction support. Their physical meaning is unresolved; this is not proof of a fuel quantity, injector PW, or direct 7,000-rpm WOT target. |
| 0x10984 | Retard-monitor model curve, not by itself the active base-spark map. Keep separate from timing control unless its downstream role is shown to affect the normal spark command. |

## 4. Sport Stage-2 / Stage-1 implications

- Keep the Stage-2 mirror as a Sport calibration-development tool. The warm ignition map(s), active spark ceiling, main fuel-compensation map, throttle/QH0 model and target-conditioning path should be ranked by observed control leverage and ability to log the result. Do not fill descriptor capacity or preserve the legacy 19-slot draft for its own sake.
- 0x0FEE0 may remain a high-value live candidate for **throttle-target conditioning** if its target/feedback effect is observable; do not classify it as a proven MAF transfer / g/s map.
- 0x0A552 is a main fuel-compensation lever with a broader effect than a WOT lambda table. 0x0AB22 is a separate hysteresis contour and should be conditional rather than a primary AFR dial.
- Paired 0x0CD56 / 0x11FC4 forward/inverse throttle-air-charge / torque surfaces remain synchronized if live-edited. Avoid blanket 1:1 pedal mapping or arbitrary torque caps.
- Keep MAF/ETC rationality, knock response, temperature compensation, A/F control and true misfire detection active. Alter thresholds only after a measured mismatch is demonstrated. Catless configuration does not justify deleting cold-engine temperature behavior or unrelated protections.
- Stage 1 remains a one-shot, safe Sport baseline for the intended fuel and temperature envelope. Stage 2 live values are RAM-volatile; use the separately documented host profile save/restore workflow, and do not treat a live edit as a persistent Flash commit.

## 5. Remaining closure sequence

1. **Find the actual high-side 7,000 rpm soft-throttle path.** Reuse the known RPM producer/snapshot and ETC target/output register evidence. Join the comparison polarity, hysteresis, mode gate, target result, downstream controller and throttle-command endpoint. Stop at an explicit unresolved post-comparison output boundary if the static target evidence cannot close it; do not repurpose 0x102E6, 0x0F0B2 or 0x0F3D6/0x0F3DE.
2. **Design the two required 7,000 rpm re-grids** for 0x0E4BC and 0x0E291 together with their spark/fuel cells. Preserve target helper conventions, monotonic axes, cell interpolation and the current 6,400 rpm region as far as the 16-point point budget allows.
3. **Check upper-band support controls** 0x0A0F2, 0x0E424, 0x0EBE8, 0x0F3D6/0x0F3DE for correct top-cell behavior through 7,000 rpm.
4. Reconcile the 0x14EE2 A/F arbitration axis and correct its V24 label in the next XML integration; do not tune it as knock control.
5. Complete measured Sport edit-effect ranking and Stage-2 descriptor allocation after the control dependencies and persistence restore workflow are settled.

## 6. Evidence and boundary

Primary evidence reused:
- CONTROL/WO90228.md (hard rev cut, 0x102E6 / ETC threshold adjudication; reviewed SHA 1ca83c9540eeb64fdc07c24ba5e2d29391a28de3).
- EVIDENCE/EL19A_WO90228_REV_LIMIT_IGNITION_FUEL_V14.md (hard injector-cut terminal path).
- EVIDENCE/EL19A_INFERRED_ETC_HARDWARE_JOIN_V1.md (QH0 / target-TVO / filtered TPS-target / feedback and physical output boundary; SHA fd7b0b5baa9f09fbdd16996412843992abdfb6db).
- EVIDENCE/EL19A_0x65XXX_0x6FXXX_ETC_BATCH_SOLVE_V1.md and .tsv (QH0, pedal, TVO and limiter schedule paths; report SHA cf78afb4f9906c5f31bfeeba0082b573eb0b3167, TSV SHA 38199a7cfa18bc5150c5fd255366b48524ae374f).
- CONTROL/WO70088.md (0x0A342 / 0x0A382 target selector/query/result staging; SHA 426ba3eaa17e6470fcd973d022872d2057f14b8b).
- CONTROL/WO90274.md (25-rpm/count producer FFFF85A9, ignition/timing-path details; SHA b8023336ff6bc481650e616f90b381c8b2fcb518).
- CONTROL/WO90390.md (current A/F/STFT, enrichment and calibration operating-model reconciliation; SHA 142889aa3f662cda656d91e69954c4c8e6a6fbcd).
- EVIDENCE/EL19A_TRANSIENT_PER_CHANNEL_FUEL_MERGE_V1_2026-12-31.md (per-channel fuel timer path; SHA 8530e70dbc61e06c3443b3b4bf87c39a5e4e38e9).
- EVIDENCE/EL19A_MR18_MR20_ETC_TORQUE_AIRFLOW_IVT_SIGNAL_PATH_V1.md (0x0FEE0 ETC target placement and physical MAF/input boundary; SHA 566cf286509862adf2303c3409d48addd8019a83).
- EVIDENCE/EL19A_AF_PI_CALIBRATION_INPUT_MAP_AND_CONTROLLER_RECONCILIATION_2026-12-29.md (0x14EE2 A/F / STFT arbitration classification).
- EVIDENCE/EL19A_WO90228_0F072_0F082_SINK_FOLLOWTHROUGH_V21.md (0x0F072/0x0F082 shared coefficient / temperature-query dependency; SHA 735d36f815ab87f509ae758338e3eb6f281c5ffa).
- EVIDENCE/EL19A_STAGE2_LIVE_CANDIDATE_RANKING_V1_2026-12-31.md (draft allocation ranking, not a frozen manifest; SHA f7ca24aad539596d64c747da26f17f3fbc6c6acb).
- EVIDENCE/EL19A_ONE_SHOT_STAGE1_STAGE2_LIVE_ALLOCATION_DECISION_2026-12-31.md and EVIDENCE/EL19A_STAGE2_RAM_RETENTION_AND_RESTORE_BOUNDARY_2026-12-31.md (one-shot Stage-1 and volatile live-mirror requirements).

**Limitations:** no live-vehicle log, dyno pull, bench capture, fuel-pressure/oil-pressure data, or measured soft-throttle transition was used here. This is target-path and definition-coverage analysis only. It does not select final cell values, guarantee mechanical suitability at 7,000 rpm, or identify a physical throttle-motor endpoint.

**Disposition:** first-pass static review complete; the 7,000 rpm soft-throttle path remains an explicit target-code blocker; two RPM-axis re-grids are prioritized for Stage-2 design. RECORD_ONLY.
