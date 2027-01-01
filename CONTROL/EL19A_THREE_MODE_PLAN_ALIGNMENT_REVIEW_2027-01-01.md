# EL19A Three-Mode Calibration Plan — Alignment Review

**Date:** 2027-01-01  
**Status:** Review and recommendations only; not a calibration approval, selector implementation, or modification of the existing three-mode strategy.  
**Reviewed documents:** `CONTROL/EL19A_THREE_MODE_CALIBRATION_STRATEGY.md`, `EL19A_STAGE1_STAGE2_LIVE_TUNING_WORKPLAN.md`, and the controlling `EVIDENCE/EL19A_SPORT_FIRST_7000RPM_PLAN_CORRECTION_2026-12-31.md`.  
**New objective authority:** `CONTROL/EL19A_MR18_USABLE_POWERBAND_AND_SHIFT_GOALS_2027-01-01.md`.

## 1. Executive assessment

The existing Normal / Sport / Ludicrous concept is directionally sound, especially its fuel separation, emphasis on Sport as the practical daily/performance mode, and requirement to retain independent ECU protections.

However, the implementation details in the Stage-1 / Stage-2 workplan are not fully aligned with the clarified vehicle objectives. The plan still contains older prescriptions that should not be implemented literally:

- My earlier review incorrectly treated the 7,100 rpm hard backup as conflicting with a 7,000 rpm absolute ceiling. The user's clarified intent is **7,000 rpm soft throttle-limiter ceiling / 7,100 rpm hard engine-speed backup**; neither is a shift target or expected sustained operating speed. The unnecessary element is 7,200 rpm operating-axis extension, not the 7,100 rpm hard backup.
- The linear / 1:1 pedal strategy is directionally intentional: it is a one-time-flash request for maximum direct driver authority, not an error to replace with an artificially soft or exponential map. Implementation must define the 1:1 relationship in the ECU's normalized demand domain and validate actual blade tracking, because equal pedal and blade-angle percentages do not imply equal airflow or torque.
- The plan does not yet define or diagnose the separate dynamic ETC path needed for crisp but stable blipping, neutral RPM control and repeatable throttle-plate tracking.
- The plan emphasizes mode-specific peak-output surfaces more than broad usable power, post-shift recovery and wheel-power crossover.
- The tested three-page switcher infrastructure is not proof of a real, safe, driver-operated three-position selector.
- The Stage-2 live pool does not currently mirror the accelerator-demand surfaces `0x0D456` / `0x0D656` and their associated mirror addresses; therefore it cannot simply be assumed that mode-specific pedal feel can be dialed independently on all three pages.

**Recommendation:** retain the three-mode concept, but rebase its content and validation around the two co-equal goals: (1) a gearing-compatible MR18 powerband and (2) precise electronic-throttle / driver-demand control. Sport remains the main development target. Do not freeze page contents or perform final flash implementation until the conflicts and selector / persistence gates below are resolved.

## 2. Core objectives the three-mode plan must serve

The clarified project objectives are:

1. **Usable powerband, not peak horsepower:** broad, useful output from approximately 4,500 rpm through the upper 6,000s. Peak power need not occur at 6,900–7,000 rpm.
2. **Shift recovery:** each upshift should return the engine to a productive region; choose shift points from the measured engine curve and gear-ratio crossover, not a fixed redline rule.
3. **Traction-manageable low gears:** first and second gear need fine, progressive torque control because wheel hop and torque steer currently make available torque difficult to use. Do not apply a blunt, arbitrary low-gear torque cap.
4. **Precise driver authority:** small pedal movements should produce small, repeatable changes; the driver should be able to feather / butterfly throttle, make consistent manual rev-match blips and hold partial RPM in neutral.
5. **Correct ETC diagnosis:** distinguish APP input, driver-demand calculation, torque arbitration / filtering, requested throttle target, actual throttle-plate tracking and the resulting engine response.
6. **Mechanical / fuel discipline:** implement 7,000 rpm soft throttle intervention and 7,100 rpm hard backup, neither as a shift target; retain OEM MR18DE springs and retainers, real knock / fueling / temperature / MAF / ETC protections, and each mode's intended fuel baseline.
7. **Cost discipline:** optimize the existing bolt-on MR18 before committing to the MR20 crank/rod conversion, high-compression pistons or camshaft work.

The EM1 is a functional powerband-and-gearing reference. It is not a requirement to imitate B16 VTEC or its 8,000 rpm operating range.

## 3. Mode-by-mode alignment

### Normal — mostly aligned, but "calm" must not mean unresponsive

The existing strategy correctly defines Normal as predictable daily operation on ANCAP Súper 95, with a deterministic safe fallback and retained protections.

Recommended content:
- Smooth, progressive pedal response with good low-pedal resolution.
- Predictable throttle target and actual-plate tracking; no artificial delay or deadband just to make Normal feel slow.
- Conservative torque / ignition / thermal margins.
- Stable idle, neutral blipping and lift / reapplication behavior.
- No burble / popcorn behavior.

Normal can be less aggressive than Sport, but should still feel coherent and controllable. A sluggish or opaque pedal relationship is not a desirable safety feature.

### Sport — the primary development and validation mode

The current strategy correctly makes Sport the practical long-term daily/performance mode on ANCAP Súper 95 with ambient, heat-soak and fuel-batch margin. It should carry the direct / linear driver-authority objective, not an artificial response-softening layer.

Its content should be centered on:
- Broad usable MR18 power from approximately 4,500 rpm into the upper 6,000s, with no requirement for peak power at the limiter.
- Strong and repeatable post-shift recovery using the actual gearbox ratios.
- Accurate fuel / ignition / airflow calibration over the operating cells actually used during acceleration.
- Fine, progressive pedal response and prompt, predictable ETC behavior.
- Precise first / second-gear feathering, without blunt torque caps or abrupt torque steps.
- Repeatable neutral blips and partial-RPM control.
- Retaining all real ECU protections.

Sport's success metric should be repeatable wheel-power area across the actual acceleration range, gear-specific shift crossover, post-shift recovery, and driver control—not the largest single dyno number.

### Ludicrous — distinct output experiment, not permission to compromise control

The existing plan correctly separates Ludicrous onto ANCAP Premium 97 as a controlled experimental mode. Keep it distinct from Sport and require explicit mode selection / indication.

Recommended content:
- Explore additional measured output only where knock, fueling, temperature, airflow and mechanical margins support it.
- Retain the same fundamental pedal predictability and throttle safety. A more powerful mode must not become an unpredictable mode.
- Preserve the 7,000 rpm soft throttle-limiter ceiling / 7,100 rpm hard backup and the OEM-spring / retainer constraint.
- Do not use Ludicrous to compensate for incomplete Sport calibration.
- Keep burble / popcorn as a separate, optional, thermally reviewed event feature—not a core performance objective and not active in Normal or Sport.

## 4. Major alignment findings in the existing implementation workplan

### 4.1 RPM authority is stale and must follow the 2026-12-31 correction

The Stage-1 workplan's **7,000 rpm soft / 7,100 rpm hard** numbers match the user's clarified one-time-flash intent and should be retained as the desired calibration boundaries. My earlier review incorrectly called the 7,100 rpm hard backup a conflict.

The correct distinctions are:
- 7,000 rpm is the desired soft throttle-limiter ceiling. It should restrain acceleration before the backup hard limit is reached.
- 7,100 rpm is the hard engine-speed backup, not a normal operating target.
- Neither value prescribes a shift point; the driver chooses the shift from measured power, gearing and conditions. A momentary shift near 6,800 rpm is plausible as a hypothesis, not a command.
- A 7,200 rpm operating axis is not justified simply because the hard limiter is 7,100 rpm. Target-proven maps should cover the soft operating range and extend to the 7,100 guard boundary only where runtime queries can reach it before hard intervention.
- The actual high-side soft-throttle control path is not yet proven; `0x0F3D6` / `0x0F3DE` remain RPM-indexed target-TVO upper-opening schedules, not a proven rev limiter.

The 7,000 / 7,100 settings are calibration boundaries, not proof that every current component is validated for repeated operation at those speeds. The soft limiter must use sufficient anticipation / taper and hysteresis to keep normal pulls away from the hard cut; verify transient overshoot with the actual reduced-inertia engine. Maintain mechanical-condition checks and controlled validation.

### 4.2 Preserve the direct / broadly linear pedal authority objective, with correct physical interpretation

The user's stated intent **is** a direct, broadly linear / 1:1 pedal-to-throttle-demand calibration as a one-time-flash choice, removing factory artificial mediation so the driver has the greatest practical authority over input. Retain that objective rather than replacing it with an ECU-imposed soft / exponential response.

Implementation nuance: establish what the map's output actually represents. A 1:1 relationship in normalized driver-demand units may be appropriate; exact equality between raw APP percentage and physical blade-angle degrees is not necessarily equal airflow or torque because throttle effective area is nonlinear near closed throttle. Keep the map as direct and predictable as target semantics allow, with only measured shaping where required for stability or disproportionate near-closed response. Do not add arbitrary tip-in delay, dead zones or rate limiting. Validate APP1/APP2, requested demand, requested throttle, actual plate tracking and RPM response separately. Preserve actuator feedback, plausibility and protection logic.

### 4.3 The ETC dynamic-response path is not yet represented by the current surface list

The Stage-2 pool contains the paired throttle-related surfaces `0x0CD56` / `0x11FC4` and the operating/torque map `0x0D8D6`. These are relevant to requested throttle / torque behavior.

However, the listed 19-descriptor pool does not include the accelerator-demand surfaces `0x0D456` / `0x0D656` and related mirrors `0x121C4` / `0x123C4`. It also does not establish that the full dynamic target-filter / actuator-tracking path is represented. The present three-page pool therefore cannot be assumed to provide independently adjustable pedal feel or response dynamics in every mode.

Before allocation is frozen, decide:
- Should the pedal-demand curve be shared identically across all modes for consistent driver ergonomics, or should some mode-specific demand shaping be available?
- If mode-specific behavior is required, do the necessary pedal-demand objects need Stage-2 mirror slots?
- Which actual ETC filter / rate / target / feedback controls are valid calibration objects, and which are fixed algorithmic behavior?

Do not add descriptors until their target address, geometry, runtime use, paired relationships and practical effect are established.

### 4.4 The ShiftPower box is a temporary diagnostic / workaround, not a required final component

The user currently reports a ShiftPower box setting of approximately 3–4% gain with a Dynamic / Exponential curve. It is being used to work around the factory pedal / ETC feel and improve blipping / pedal modulation.

It may or may not remain in the final car. The EL19A calibration must not assume it is installed.

Recommended validation:
1. Establish the ECU's response with the ShiftPower bypassed / absent where practical.
2. Record APP sensor tracks, ECU-requested throttle, actual throttle plate, RPM and related operating states.
3. Repeat the same controlled test with the current ShiftPower setting if comparison is useful.
4. Identify whether delay is in the pedal signal, driver-demand logic, torque arbitration, target filtering, actuator tracking or engine response.
5. Make ECU changes only at the layer demonstrated to be responsible.

The box changes the pedal signal presented to the ECU; it does not directly operate the throttle plate or remove internal ECU mediation.

### 4.5 The present plan recognizes low-gear torque control, but the implementation is too prescriptive

The Stage-2 draft calls for smooth 1,500–3,500 rpm short-gear torque delivery and expands the upper band. The direction is reasonable, but that fixed band and its effect must be justified by the actual wheel-torque / vehicle-speed behavior.

The driver wants enough precision to meter torque, not an arbitrary low-gear torque reduction. ECU tuning should be evaluated alongside tires, alignment, suspension compliance, engine / transmission mounts, axle geometry and differential behavior. No traction-control system is present to rescue an overly abrupt calibration.

Do not claim gear-specific map behavior unless the gear-state signal and selection path have been demonstrated in the target.

### 4.6 Neutral blipping and RPM holding need explicit treatment

The current strategy mentions idle, dashpot, rev-hang and flywheel stability, but does not define the driver's neutral-throttle objective.

Add neutral behavior as a measured ETC / idle-control case:
- Repeatable small throttle blips.
- Ability to raise and hold a chosen partial RPM with small pedal corrections.
- Predictable return to idle.
- Stable idle recovery after blips and clutch events.

Do not implement a blanket instruction to eliminate or strip dashpot behavior. Identify the idle / deceleration state, throttle target, actual plate, fuel / spark intervention and underspeed recovery first. Stability and predictable control are more important than the shortest possible throttle closure.

### 4.7 Correct misleading or superseded calibration labels / assumptions before mode allocation

The Stage-2 table and related text describe `0x0A342` / `0x0A382` as VTC / intake cam maps. The user has explicitly established the working labels:
- `0x0A342`: **Paired Correction Response Surface A**
- `0x0A382`: **Paired Correction Response Surface B**

These labels supersede the previous VTC labels. Do not assign them as cam-angle / VTC mode controls without separate target proof.

The Stage-2 text also labels `0x0FEE0` as a direct MAF curve and specifies generic numeric AFR targets. The latest Sport-first target correction treats `0x0FEE0` as an ADC4-conditioned operating / airflow lookup whose direct connector and g/s conversion are not established. It also warns that `0x0F692` and `0x09106` are conditional A/F feedback target / clamp paths, not guaranteed WOT targets. Do not use the old fixed AFR numbers as calibration commands; calibrate from measured lambda, knock, load, temperature, fuel delivery and target-path evidence.

### 4.8 Three-page memory infrastructure is not a completed three-position selector

The repository's Stage-2 patcher work reports a verified three-page map-switcher implementation and test coverage. That establishes software support for three calibration pages and a diagnostic/service command path; it does not prove:
- A physical driver selector exists.
- A three-state input has been selected and debounced.
- State survives / safely defaults through reset and faults.
- The driver can verify which map is active.
- Page changes are safe under engine load.
- All surfaces necessary for coherent modes are included in the page mirror.

The existing three-mode strategy correctly marks selector feasibility as unresolved. Preserve that gate. Do not conflate `--map-count 3` verification or an `A2` page-switch command with a completed driver-operated mode selector.

### 4.9 Cold-boot / fallback policy conflicts across the current documents

The Three-Mode Strategy requires Normal as deterministic fallback after reset, invalid state or selector fault.

The Stage-1 / Stage-2 workplan says Page 1 is always loaded on cold boot and labels Page 1 Sport.

Those statements conflict. Resolve them before freezing or flashing the page layout. A sensible fail-safe policy is Normal on cold boot / invalid selector / detected selector fault, with explicit driver selection of Sport or Ludicrous, but the actual page numbering / bootstrap implementation must be deliberately chosen and documented. Sport-first development priority does not automatically mean Sport must be the fail-safe startup mode.

### 4.10 Stage-1 shared surfaces limit what the three pages can change

The workplan states that Stage-1 Flash-only surfaces are shared across the three map pages, while the Stage-2 RAM mirror contains the 19 descriptors / 22 surfaces listed in its live pool.

Therefore the three maps are not three completely independent ECU calibrations. They are page variants over a defined subset of surfaces, with common Stage-1 content elsewhere.

Any behavior that must differ among Normal, Sport and Ludicrous must either:
- Be included in the page-mirrored surface set with valid target semantics and sufficient footprint; or
- Be deliberately shared because different behavior is not required.

Do not promise three independent pedal curves, ignition/fuel maps or throttle strategies unless the actual page contents and all required surface dependencies support them.

### 4.11 Fuel and protection philosophy is broadly aligned, with old fixed targets removed

The Normal / Sport ANCAP Súper 95 and Ludicrous Premium 97 separation is consistent with the user's programme. The warning that Premium 97 does not remove knock, temperature or fuel-delivery constraints is also correct.

Retain common independent protections across all pages:
- Knock / combustion response.
- Fuel delivery and lambda safety.
- Coolant / intake / exhaust temperature limits.
- MAF / airflow plausibility.
- ETC plausibility and diagnostic action.
- Common RPM strategy: 7,000 rpm soft throttle-limiter ceiling / 7,100 rpm hard backup, with no mode able to raise or bypass either boundary.

A mode must not suppress a real protection to obtain more output. The old fixed AFR targets and blanket limit increases in the Stage-1 / Stage-2 workplan are not approved by this review.

## 5. Recommended revised mode content

| Attribute | Normal | Sport | Ludicrous |
|---|---|---|---|
| Fuel | ANCAP Súper 95 | ANCAP Súper 95 | ANCAP Premium 97 minimum |
| Purpose | Calm, predictable daily | Practical daily/performance; main development target | Controlled maximum-output experiment |
| Pedal feel | Shared direct / broadly linear driver-input mapping; calm output without dulling pedal authority | Same direct mapping; broad output and fine modulation | Same direct mapping; higher available output without snap or unpredictable response |
| Low gears | Easy modulation, conservative torque progression | Precise feathering; no blunt arbitrary cap | Experimental output but still controllable; traction remains a limit |
| Powerband | Safe, cohesive everyday curve | Broad 4,500 rpm to upper-6,000s useful band; shift-crossover optimized | Explore measured added output within the common 7,000 rpm soft / 7,100 rpm hard boundaries |
| Neutral / blips | Stable, predictable | Repeatable blips and partial-RPM hold | No special behavior required for power objective |
| Protections | Full | Full | Full |
| Burble / popcorn | Off | Off | Optional, separate, brief, thermally validated event feature |
| RPM boundary | 7,000 soft / 7,100 hard | 7,000 soft / 7,100 hard | 7,000 soft / 7,100 hard |

This matrix is an objective definition, not proposed cell values. Mode-specific response must be implemented only where the target state and calibration surfaces are established.

**Recommended default:** use the same direct / broadly linear pedal transfer across Normal, Sport and Ludicrous initially, preserving consistent driver muscle memory. Let modes differ primarily in their calibrated output / torque / ignition / fueling envelopes, not by making the pedal artificially dull in Normal or needlessly twitchy in Ludicrous. Add mode-specific pedal curves only if the driver deliberately requests distinct pedal character after testing.

## 6. Recommended implementation / validation sequence

1. **Correct stale project-plan prescriptions:** retain 7,000 rpm soft / 7,100 rpm hard; remove unjustified 7,200 rpm operating-axis extension, arbitrary airflow-ceiling percentage increases and fixed AFR targets. Preserve direct / broadly linear pedal authority, implementing it in the correctly identified normalized demand domain.
2. **Establish the stock ECU baseline:** repeatable dyno curve for the user's Versa, with gear ratios / tire data and test conditions recorded. Do not substitute the reference dynos under `up/` for the user's data.
3. **Characterize ETC with ShiftPower bypassed:** record APP1 / APP2, driver demand if observable, requested throttle, actual throttle, RPM, load, lambda, ignition, fuel and idle/decel states. Compare the present ShiftPower setting only as a controlled A/B test.
4. **Resolve pedal-demand versus ETC dynamic layers:** establish which maps control demand progression and which controls throttle target / filtering / tracking. Implement the intended direct / broadly linear pedal-demand relationship without artificial softening, then validate physical throttle tracking and actual torque response.
5. **Tune Sport's usable powerband:** focus on broad midrange and upper-midrange power retention, VVT only where target semantics are confirmed, and actual post-shift recovery.
6. **Resolve low-gear controllability:** evaluate throttle-demand shaping and chassis/driveline causes separately; avoid blunt torque caps.
7. **Define page content:** decide which surfaces should be common and which need mode-specific variants. Add pedal-demand / ETC descriptors only if evidence shows they must vary by mode and the live mirror has a justified footprint.
8. **Resolve selector / default / persistence gates:** confirm physical selector, three-state path, page-to-mode association, readback, safe transition, Normal fallback, cold-boot behavior and host-side profile restore for RAM-only edits.
9. **Validate Normal, Sport and Ludicrous independently** using their intended fuel, temperature and duty-cycle envelopes. Keep Ludicrous controlled and separate; validate any burble feature independently.

## 7. Decisions and gates

### Accepted direction

- Keep the Normal / Sport / Ludicrous concept.
- Sport remains the main calibration-development priority and practical performance/daily mode.
- Use powerband shape, shift recovery and driver authority—not peak horsepower—as the principal success measures.
- Treat ShiftPower as a temporary workaround / comparison tool, not a required final component.
- Preserve the 7,000 rpm soft throttle-limiter ceiling / 7,100 rpm hard backup, OEM valve springs / retainers and real ECU protections.

### Must resolve before final map freeze

1. Cold-boot / fault fallback: Normal versus the existing Page-1-Sport workplan.
2. Whether pedal-demand surfaces are common across modes or require Stage-2 mirror capacity.
3. Exact ETC target/filter/actual tracking path and which elements are tunable.
4. Actual three-state selector input, readback, safe switching and page persistence / restoration.
5. Exact gear ratios / final drive / tire rolling radius and the user's measured dyno curve for final shift crossovers.
6. Whether Ludicrous burble / popcorn remains in scope after the core driveability and powerband goals are validated.

## 8. Scope and non-claims

This is a plan-alignment review only. It does not:
- Change the existing Three-Mode Strategy or Stage-1 / Stage-2 workplan.
- Approve any ROM patch, calibration value, live descriptor or map-page payload.
- Prove physical selector availability or three-mode state propagation.
- Prove the ECU can achieve a specific pedal-to-throttle response time.
- Claim the user's Versa has any of the reference dyno outputs.
- Authorize any engine-speed operation above the 7,100 rpm hard backup or treat the soft / hard thresholds as shift targets.
- Approve disabling, suppressing or weakening engine / ETC protections.

