# EL19A / MR18DE — usable powerband, gearing and NA development goals

**Date:** 2027-01-01  
**Status:** User-directed tuning and engine-development goals; planning record, not a calibration release or measured vehicle result.  
**Vehicle:** 2008 Nissan Versa 6MT, MR18DE, EL19A / FID 8CMCKRN5.  
**Purpose:** Preserve the clarified January 1, 2027 performance and control objectives: useful, repeatable acceleration across the gearbox, plus precise driver authority over electronic throttle response. Peak horsepower and redline are secondary to controllability, shift recovery and a broad useful powerband.

> **Controlling objective:** Develop the broadest, most usable MR18 powerband that works with the Versa's gear spacing, while giving the driver precise, immediate and predictable control of the electronic throttle. The EM1 Civic Si is a reference for how a well-matched engine powerband and transmission keep the engine in its useful range after shifts—not a requirement to reproduce a B16's VTEC behavior or make peak power at 6,900–7,000 rpm.

## 1. The actual performance problem

The driver's EM1 comparison is about powerband-to-gearing compatibility. The B16's useful upper-rpm range and the EM1's gear spacing meant that a shift generally returned the engine to a useful operating region. The desired result is the same functional quality in the Versa, despite the MR18's different architecture and power characteristics.

The current Versa has three related complaints:

1. **First gear:** wheel hop and torque steer make the available low-gear torque difficult to use.
2. **Second gear:** wheel hop / torque steer can still occur, while the engine is transitioning through its useful midrange.
3. **Middle and upper gears:** the engine has an acceptable midrange, but useful power falls away too early relative to the driver's preferred shift point. The next gear therefore does not receive the same strong post-shift recovery that made the EM1 feel well matched.

This is not a request to maximize low-rpm torque, achieve a particular peak-horsepower number, or make power all the way to redline. The priority is to make more of the existing power accessible and useful.

## 2. Current vehicle hardware — user-confirmed

The engine currently being tuned is an MR18DE with the following hardware, as directly reported by the user:

- Nissan/Renault M4R 2.0 intake manifold.
- Pod intake.
- Full catless header and exhaust.
- Lightweight crank pulley.
- Single-mass, mid-weight flywheel.

These are already-installed parts and must not be counted again as future bolt-on upgrades. The M4R manifold is an intake-manifold component fitted to the current MR18 application; it does **not** mean the current engine is an M4R/MR20.

The pulley and flywheel reduce rotating inertia and can improve transient engine response. They do not create a matching increase in steady-state engine horsepower. Dyno sweep behavior can be influenced by test method and rotating inertia, so response gains must not be mislabeled as additional engine output.

No measured dyno result for the user's own Versa has been supplied in this discussion. All dyno charts in the repository's up/ folder are comparative examples, not this vehicle's results.

## 3. Meaning of the EM1 benchmark

For the comparison used in this discussion:

- Versa working curb-weight assumption: approximately 2,700 lb (actual trim / equipment value should be confirmed).
- EM1 Civic Si working curb-weight assumption: approximately 2,601 lb.
- EM1 rated engine output used: approximately 160 hp.

At those assumptions, a 2,700 lb Versa would need about 166 crank hp to equal the EM1's rated power-to-weight ratio. Using the previously discussed Versa weight range of approximately 2,693–2,718 lb gives roughly 166–167 hp.

This is a reference calculation, not the actual tuning requirement. Exact vehicle weights, trim, fuel load, driver, tire size, dyno type, correction standard and drivetrain losses can change comparisons. A blanket 18% engine-to-wheel conversion is only a planning approximation and must not be treated as a measured Versa loss.

**The more important benchmark is curve shape and post-shift recovery.** A Versa that makes less than 166 hp but maintains useful power over the actual acceleration range can be much more satisfying and quicker in practice than a higher-peak engine with a narrow powerband or poor traction.

## 4. Reference dyno material under up/

The user clarified that the dyno examples in up/ should be treated as MR18 results unless a chart or accompanying material explicitly identifies an MR20/M4R engine. This rule governs interpretation of that folder. They are examples only, never the user's own car or its measured output.

### 4.1 Nissan Tiida dyno — August 17, 2020

[Original Tiida DynoTech chart](../up/117598961_2654566958115510_8865190763545588100_n.jpg)

Visible report values:

- Reported maximum engine power: 147.24 hp at 5,310 rpm.
- Reported maximum wheel power: 134.51 hp at 5,150 rpm.
- Reported maximum engine torque: 21.32 kg·m at 4,820 rpm.
- The chart shows a broad power region through the upper 5,000s and into approximately the low 6,000s, rather than an immediate collapse after the peak.

This is the strongest quantitative MR18 reference in the reviewed set. The sheet labels the vehicle as a Nissan Tiida but does not visibly state the engine code; the MR18 classification follows the user's folder-level identification rule. Treat all figures as values reported by that particular dyno sheet, not as a standardized universal output for every MR18.

The sheet's separate maximum-loss field and the difference between its listed engine / wheel peaks do not form a clean single drivetrain-loss percentage. Do not use this sheet to establish a universal crank-to-wheel conversion.

### 4.2 EFI Performance chart — June 27, 2025

[Original June 27, 2025 chart](../up/img_1_1763767548210.jpg)

The visible right-side summary reports approximately 145.28 hp engine power and 129.89 hp wheel power. A graph cursor / annotation shows 142.11 at 5,140 rpm and approximately 130.77 at 5,140 rpm on the second trace. The photograph is cropped and the visible summary / cursor values are not a perfectly self-consistent peak record. Preserve them as reported chart annotations; do not silently select one pair as definitive.

The useful qualitative point is the broad upper-midrange power plateau. Vehicle identity is partly cropped. Under the user's folder rule it is an MR18 example unless explicitly marked otherwise.

### 4.3 Nissan Cube 1.8S bolt-on comparison

[Original Cube MR18 bolt-on comparison](../up/impp_1009_13_o2010_nissan_cube18sdyno_5.jpg)

The chart compares baseline and intake / exhaust / pulley configurations. The visible legend includes a Weapon-R intake kit, DC Sports exhaust-system configurations and an N1 crank pulley. The graphic advertises peak gains over baseline of approximately +10.6 hp and +9.1 torque units, and shows test traces over approximately 3,000–6,500 rpm.

This supports the proposition that intake / exhaust / pulley packages can make a meaningful difference to the MR18's usable curve. It does not isolate each part's individual contribution, nor prove that the user's current M4R manifold / header / exhaust combination will reproduce the same gains.

### 4.4 EFI Performance chart — August 3, 2026

[Original August 3, 2026 chart](../up/img_1_1785861022752.jpg)

The photograph has incomplete / cropped axes and summary values. It offers qualitative curve-shape context only. Do not extract a horsepower or RPM claim from it without the complete original dyno report.

### 4.5 What the reference dynos establish—and what they do not

The MR18 examples support the view that reported outputs in the mid-140 crank-horsepower range exist and that some tested engines retain a reasonably broad power plateau into the low 6,000 rpm region.

They do **not** establish:
- The user's current output.
- The exact modifications on each reference vehicle unless documented with that chart.
- A guaranteed 145–150 hp result for the user's setup.
- Power retention to 6,800–6,900 rpm.
- A universal drivetrain-loss percentage.
- That a given MR18 will safely operate at any particular speed solely because another example's dyno sweep reached it.

The earlier 135–140 crank-hp figure should therefore be treated as a conservative planning estimate, not a hard MR18 bolt-on ceiling. The example charts make approximately 145–147 reported crank hp a credible reference region to investigate, but not a prediction for this Versa. Approximately 150 hp is an experimental target, not a promised result.

## 5. RPM and shift-headroom objective — important clarification

The driver does **not** require the MR18 to make peak power at 6,800–7,000 rpm, or even to continue making increasing power there. The 6,800–6,900 rpm figure is potential shift headroom, not an expected cruise speed, sustained operating point or prescribed shift RPM. The user expects an actual shift might momentarily approach approximately 6,800 rpm if the measured power curve and gear crossover justify it.

The intended one-time-flash RPM boundaries are:

- **7,000 rpm soft throttle-limiter ceiling:** the ECU should begin limiting throttle / engine acceleration at this threshold so the driver has a defined upper operating window and does not routinely run into the hard limiter.
- **7,100 rpm hard engine-speed limiter:** retained as a backup intervention if transient overshoot carries speed beyond the soft ceiling. It is not a target operating speed.
- Neither value is a prescribed shift point. The driver chooses shift RPM from measured power, gear-ratio crossover, traction and conditions.
- The one-time flash should avoid an unnecessarily low ceiling that makes the upper useful band inaccessible. A high, but bounded, setting is preferred so the driver—not an overly conservative calibration—can determine the optimum shift point.
- The 7,000 rpm soft strategy must have adequate anticipation / taper, control authority and hysteresis to prevent routine overshoot into the 7,100 rpm hard intervention. A nominal 100 rpm separation does not itself guarantee this: engine acceleration, rotating inertia, throttle-target delay and actual actuator tracking must be tested. The hard cut should remain an exceptional backup, not the normal way the soft limiter controls speed.
- No operation above the 7,100 rpm hard boundary is authorized. Actual operation near the soft / hard boundaries still requires mechanical-condition assessment and controlled validation with the OEM valvetrain and rotating assembly.

The required soft-throttle intervention path remains a target-side implementation item: the existence of desired 7,000 / 7,100 thresholds does not prove that a particular stock ROM table already implements them. Preserve real hard-limit and ETC protections. RPM-axis coverage should support the actually reachable calibrated range; consider coverage through the 7,000 rpm soft region and, only where runtime queries can sample it before hard intervention, the 7,100 rpm guard boundary. A 7,200 rpm operating axis is not justified merely by the 7,100 rpm hard limit.

The desired result is power retention far enough beyond the current premature fall-off that the driver can select a useful shift point. It is acceptable—and likely—to have horsepower peak well before 6,800 rpm, provided the power curve does not collapse too early and post-shift engine speed lands in useful territory.

## 6. Target powerband behavior

Prioritize the **area under the usable wheel-power curve across the actual acceleration range**, not a single peak figure.

Desired characteristics:

- **Low RPM / first gear:** progressive, predictable torque delivery. Avoid an abrupt torque surge that aggravates wheel hop and torque steer. Do not remove all low-rpm torque or make the engine unresponsive.
- **Second gear:** smooth torque progression and a strong recovery as the engine enters the useful midrange.
- **Midrange:** retain the existing useful torque rather than trading it away for a narrow high-rpm peak.
- **Upper midrange:** prevent the early power fall-off that currently makes the engine feel finished before the preferred shift point.
- **Upper RPM:** provide enough usable headroom for shifts to be chosen from the gear crossover. Power need not continue rising to the 7,000 rpm ceiling.

The EM1's broad, gearing-compatible power delivery is the functional reference. The target is not to reproduce VTEC, a specific B16 cam profile, or an identical RPM curve.

## 7. Calibration priorities for the current, unopened MR18

The current engine already has an upgraded intake manifold, pod intake, header and exhaust. Do not assume another generic intake / exhaust package is the next step.

Priorities, in order:

1. **Establish the real baseline.** Obtain a repeatable full-load dyno curve for this Versa, with the dyno's correction standard, gear used, test conditions, tire size, engine / wheel convention and complete RPM range recorded.
2. **Verify engine health before chasing power.** Check compression / leakdown, valve clearance, timing-chain condition, cam timing / VVT operation, fuel delivery and sensor plausibility.
3. **Complete airflow and load calibration for the installed hardware.** Confirm MAF measurement / scaling and rationality under the modified pod intake and M4R manifold. Do not arbitrarily raise limits or suppress diagnostics to hide a mismatch.
4. **Optimize the existing intake VVT strategy.** Evaluate commanded versus actual cam position and its effect on torque / power through the midrange and upper band. VVT changes cam phase; it does not add physical duration or lift.
5. **Optimize combustion and fueling by measured response.** Use lambda, knock evidence, intake / coolant temperatures, ignition advance, fuel delivery and repeatability. Retain real knock, temperature, fueling, MAF and ETC protections.
6. **Shape low-gear torque delivery.** Investigate progressive pedal / throttle response and the actual torque-demand chain so first and second gear are more controllable. Do not impose an arbitrary blanket low-gear torque cap or assume ECU changes alone can cure mechanical wheel hop.
7. **Test the useful upper band.** Compare torque and wheel power through the existing midrange and the upper range, extending test RPM only within the established mechanical boundary and after condition checks.
8. **Calculate shift crossovers.** Use the actual transmission code / gear ratios, final drive, tire rolling circumference and measured engine curve. For each shift, calculate post-shift RPM and compare wheel power available before and after the shift. Do not reuse an unverified generic ratio table.

Useful logs for dyno / controlled validation include RPM, wheel torque / power, commanded and actual intake-cam position, throttle target and actual throttle, MAF, lambda, ignition advance and knock correction, injector / fuel-delivery margin, intake-air temperature and coolant temperature. Record fuel grade and heat-soak conditions with each run.

Wheel hop and torque steer also require chassis / driveline assessment: tires, alignment, suspension compliance, engine / transmission mounts, axle geometry and differential behavior can matter. ECU tuning can improve torque delivery but cannot repair a mechanical traction problem.

## 8. Internal engine options and cost constraints

The current decision is to complete and understand the existing naturally aspirated MR18 before committing to expensive internal work.

### 8.1 MR20 crankshaft and connecting rods

The discussed MR20 conversion uses the 84 mm bore with a 90.1 mm stroke, increasing displacement from approximately 1,797 cc to 1,997 cc—about 11.1%. A matched crank / rod package is expected to cost well over US$1,000 before machine work and installation.

This is a plausible future torque / displacement route, not part of the present engine. Compatibility must be verified by measurement: crank journals and widths, rod dimensions, piston compression height, deck clearance, bearing selection, oiling, block clearance and rotating assembly balance.

The simple displacement ratio is not a guaranteed 11.1% power gain. It is a first-order comparison assuming comparable volumetric efficiency and operating conditions.

### 8.2 High-compression pistons

The user supplied an aftermarket MR20DE listing for kit EKD513MPX, advertising Wiseco 84 / 84.5 / 85 mm pistons and 8.5:1 or 11:1 compression choices, plus gasket / bearing components. The cited listing was approximately US$999, and the user's actual acquisition / installed cost expectation is over US$1,000 before installation.

[Import Performance Parts MR20DE kit listing](https://importperformanceparts.net/)

The 11:1 value is the advertised compression ratio for the intended MR20 application. It is **not** an additional one-point increase that can simply be added to the MR18's 9.9:1 ratio or to a stroker calculation. Actual assembled compression must be calculated from measured chamber volume, piston crown / dish volume, deck clearance, gasket bore and compressed thickness, and the actual head / block combination. Confirm application and dimensional compatibility with the piston supplier before purchase.

### 8.3 Camshaft regrinds

Cam regrinds were discussed as a possible later route to improve upper-RPM cylinder filling, but they are more expensive and are not part of the present budget. The Crower F24120 MR16DDT forum example is not a proven MR18 specification and must not be copied without the MR18 cam core, lobe geometry, VVT range and valvetrain being evaluated.

A regrind may reduce the base circle and require lash adjustment / shim or lash-cap work. It can introduce cam hardening / break-in requirements and additional maintenance. The MR18 cam grinder must document the actual profile, base-circle change, valve clearance, lift, ramps and compatibility before any decision.

### 8.4 Non-negotiable valvetrain constraint

Aftermarket valve springs and retainers are excluded from this build. The user considers their added wear, friction and maintenance burden unjustified.

- Retain OEM MR18DE springs and retainers.
- Replace worn or out-of-spec parts with OEM-specification components as required; retaining OEM parts does not mean using worn parts.
- Do not design around higher spring pressures, titanium retainers or a high-maintenance racing valvetrain.
- Any future cam regrind must be demonstrated compatible with the measured OEM MR18 spring loads, installed height, coil-bind margin, retainer / bucket geometry, valve seating behavior and intended RPM.
- The MR16DDT Juke forum data is not directly transferable: the MR16DDT and MR18DE spring specifications differ, especially on the exhaust side.
- No cam regrind is required merely to make the current tuning plan worthwhile.

Relevant community discussions supplied in the conversation:
- [JukeForums — Cylinder Head, Valve and Spring](https://www.jukeforums.com/threads/cylinder-head-valve-and-spring.221185/)
- The discussion describes a Crower MR16DDT street regrind, reduced base circle / lash adjustment, spring load trade-offs, and increased cam / timing-chain wear from stronger springs. These are reference observations, not MR18 fitment or durability validation.

## 9. Project phasing and spending discipline

### Phase A — current MR18, no internal modifications

Complete the existing hardware and ECU calibration. Establish the real torque / power curve and tune for usable output, low-gear controllability, and better shift recovery. This is the immediate priority and the best-value work.

A provisional research region of approximately 145–147 reported crank hp exists in the MR18 example dynos. It is not a promise that this car makes or will make that output. Approximately 150 crank hp may be investigated as a stretch result only if supported by repeatable measured data and safe operating margins.

### Phase B — gearing and traction

Use actual gear ratios and measured dyno data to select shift points. Assess the chassis / driveline causes of wheel hop and torque steer alongside the torque-delivery calibration. Preserve practical Sport drivability; do not sacrifice the entire midrange to chase a headline number.

### Phase C — internal engine work, only after Phase A is complete

Revisit the MR20 crank / rod conversion and high-compression pistons only after the completed MR18 calibration establishes the remaining performance gap and the cost / reliability case is compelling. Camshaft work is a later, optional decision, and only within the OEM spring / retainer constraint.

## 10. Alignment with the EL19A three-mode programme

This engine objective sits underneath the existing three-mode strategy in [EL19A Three-Mode Calibration Strategy](EL19A_THREE_MODE_CALIBRATION_STRATEGY.md):

- **Normal:** predictable daily driving.
- **Sport:** practical, repeatable performance and the primary calibration-development priority; retain ordinary ANCAP Súper 95 fuel and environmental margins.
- **Ludicrous:** separate experimental maximum-output mode for controlled testing / selected events, with ANCAP Premium 97 as its minimum intended fuel.

The current usable-power / gearing goal is especially relevant to Sport. The intended 7,000 rpm soft / 7,100 rpm hard boundaries apply across all modes; no mode may override the hard limit, OEM-valvetrain constraint, fuel-delivery limits or genuine engine protections.

## 11. Settled decisions and open questions

### Settled decisions

- The comparison dynos under up/ are MR18 examples unless explicitly identified as MR20/M4R; they are not this Versa's dyno results.
- The current hardware includes the M4R 2.0 intake manifold, pod intake, full catless header / exhaust, lightweight crank pulley and single-mass mid-weight flywheel.
- 6,800–6,900 rpm is considered possible shift headroom, not a requirement to make peak power or keep increasing power there.
- 7,000 rpm is the intended soft throttle-limiter ceiling and 7,100 rpm the hard backup limiter; neither is a prescribed shift point.
- Useful powerband shape, post-shift recovery and controlled low-gear torque delivery outrank peak horsepower.
- Aftermarket valve springs and retainers are excluded.
- Expensive MR20 stroker / piston / cam work is deferred until the existing MR18 is fully measured and calibrated.

### Open questions requiring evidence

1. What is the user's own repeatable engine / wheel torque and power curve?
2. Where does its actual power peak, and how quickly does it fall after that point?
3. Does the existing M4R intake manifold improve upper-midrange airflow on this exact MR18 installation?
4. How much headroom remains in the current MAF, injector / fuel-delivery, throttle and ignition calibration?
5. What are the exact installed gearbox ratios, final drive and tire rolling circumference?
6. Which shift points maximize wheel power / acceleration without exceeding 7,000 rpm?
7. Are first / second gear wheel hop and torque steer principally calibration-sensitive, or dominated by tire / suspension / mount / axle / differential behavior?
8. Can useful power be carried farther into the upper band with the stock camshafts and OEM valvetrain, using intake VVT and calibration alone?

**Success criterion:** The completed current-MR18 tune should deliver predictable first- and second-gear torque, strong midrange, a less abrupt upper-band power decline, and shift recovery that repeatedly places the engine in its useful range. Peak horsepower is a secondary metric. No particular output or 6,900 rpm power retention is assumed until measured.


## 12. Electronic throttle, pedal feel and driver authority — co-equal objective

The engine powerband and the driver's ability to meter it are two coordinated but independently measurable development tracks. A strong power curve is not sufficient if the factory electronic-throttle strategy makes the available torque difficult to request, feather or modulate.

The user reports that the current factory ETC implementation feels sluggish and artificially mediated. It is difficult to manage throttle precisely, hold a particular RPM band while driving, and especially difficult to blip or hold RPM in neutral. The desired behavior is a direct, communicative relationship between the driver's foot and engine response.

### Desired pedal / ETC behavior

- **Fine low-pedal resolution:** very small pedal movements must produce small, repeatable changes in requested engine output; avoid a dead region followed by a sudden step.
- **Progressive, predictable response:** a smooth monotonic progression through the pedal range, with sufficient resolution to feather or "butterfly" torque in first and second gear.
- **Useful transient response:** minimize unnecessary delay between pedal movement, ECU demand, throttle target and actual throttle-plate movement, without creating overshoot, jerkiness or instability.
- **Full permitted authority:** provide predictable access to the available throttle / engine output at high pedal demand, subject to real airflow, torque, temperature, knock, fuel and ETC protections.
- **Predictable closure and reapplication:** make lift, shift transitions and throttle reapplication easy to coordinate; do not indiscriminately remove idle/dashpot functions that are needed for stable operation.
- **Neutral control:** make small blips and steady partial-RPM holds in neutral repeatable, while recognizing that idle-state / no-load arbitration can differ from loaded operation.

The user's intended one-time-flash direction is a **direct, broadly linear / 1:1 pedal-to-throttle-demand relationship**, avoiding factory artificial softening, dead zones, delay or unnecessary nonlinear mediation that makes the driver fight the pedal. The purpose is maximum predictable driver authority: the driver should be able to feather / butterfly the input, make a quick manual blip and choose how much torque to request.

Technical qualification: do not assume equal raw sensor-voltage percentages or equal pedal-angle / blade-angle degrees produce equal airflow or torque. The throttle plate's effective flow area is nonlinear near closed throttle, and the ECU may express driver demand in torque/load rather than physical blade angle. Therefore implement the closest defensible direct / linear relationship in the target's normalized demand domain, with only the minimum measured shaping needed to prevent a disproportionate near-closed response or instability. Do not add a conservative exponential response simply because it is conventional. Validate APP1/APP2, driver demand, requested throttle, actual plate position and RPM response. Preserve ETC position feedback, plausibility checks and independent protection paths.

### Separate the signal and control stages

Diagnosis must distinguish:

1. Accelerator-pedal sensor signals as received by the ECU.
2. Driver-demand / requested-torque calculation.
3. Torque arbitration and any filtering / rate limitation.
4. Requested throttle target.
5. Actual throttle-plate position and actuator tracking.
6. Resulting airflow, fueling, ignition torque and RPM response.
7. Idle / dashpot / deceleration state that may alter neutral or lift behavior.

A pedal-map change cannot solve a slow requested-throttle filter or actuator-tracking problem. Conversely, a prompt actuator cannot compensate for poor low-pedal demand resolution. Record APP sensor tracks, requested throttle, actual throttle, RPM, load / airflow, lambda, ignition, injection and relevant idle/deceleration state together before selecting which calibration layer to change.

### EL19A surfaces to investigate, not blindly alter

- Accelerator-demand family: `0x0D456`, `0x0D656`, and associated mirrors `0x121C4`, `0x123C4`.
- Related demand/blend and torque model context: `0x0D8D6` and the paired forward/inverse throttle-related surfaces `0x0CD56` / `0x11FC4`.
- Throttle opening limits, QH0 / airflow arbitration and ETC target/feedback/filter paths must be understood as separate layers. Existing project work identifies some internal surfaces, but the complete requested-versus-actual dynamic response path is not yet closed.

Preserve paired-table consistency and all ETC plausibility / diagnostic protections. Do not arbitrarily raise throttle / airflow ceilings or suppress P0101 / P2101 to mask a model mismatch. Do not impose blanket first-gear torque caps as a substitute for precise pedal control.

### ShiftPower external throttle box — temporary workaround, not a design requirement

The user currently uses a ShiftPower throttle-response box as a workaround for the factory pedal / ETC feel. Its reported setting is approximately 3–4% gain with a Dynamic / Exponential response curve. The intent is to make manual throttle blips / rev matching and pedal modulation more achievable.

This box modifies the pedal signal presented to the ECU; it does not directly command the throttle plate and does not remove the ECU's internal demand arbitration, throttle filtering or actuator control. It is a current experimental workaround, not a required final vehicle component and not a source of additional engine horsepower.

Do not design the final EL19A pedal calibration on the assumption that the ShiftPower will remain installed. Establish a clean ECU baseline with the box bypassed / absent where practical, then compare repeatable behavior with the current ShiftPower setting if useful. Its eventual retention is an open decision to be made from response, drivability, sensor-correlation and safety evidence.

## 13. How the engine and ETC tracks combine

The engine objective is a broad useful powerband from approximately 4,500 rpm through the upper 6,000s, with enough upper-rpm headroom to choose shifts from actual power crossover. The engine does not need to make peak power at 6,900–7,000 rpm. The intended limits are 7,000 rpm soft throttle intervention and 7,100 rpm hard backup, neither of which is a shift target or expected sustained operating point.

The ETC objective is to let the driver access that powerband accurately: strong, predictable midrange demand; fine low-pedal authority for traction-limited first / second gear; prompt and repeatable blips; and stable partial-RPM control in neutral.

Success is therefore measured across two independent dimensions:

- **Powerband / gearing:** wheel-power area across the acceleration range, pre-shift versus post-shift power, post-shift RPM recovery, and repeatability.
- **Driver authority / ETC:** APP-to-requested-output relationship, request-to-throttle-target delay, throttle-target-to-actual-plate tracking, pedal resolution, blip repeatability, and neutral RPM-hold stability.

The ShiftPower box may be retained only if testing demonstrates a meaningful advantage; it is not part of the required ECU design.

See [EL19A Three-Mode Plan Alignment Review](EL19A_THREE_MODE_PLAN_ALIGNMENT_REVIEW_2027-01-01.md) for the review of the existing Normal / Sport / Ludicrous strategy against these combined objectives.
