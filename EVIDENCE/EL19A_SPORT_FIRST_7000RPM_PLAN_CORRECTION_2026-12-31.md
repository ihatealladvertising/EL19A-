# EL19A Sport-First Calibration Plan Correction — 7,000 rpm Ceiling

**Date:** 2026-12-31  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N  
**Scope:** Workplan correction and calibration-development priorities only. No ROM bytes, calibration values, XML/XDF definitions, patcher code, or ECU state are changed by this note.

## 1. Current design authority

1. **Sport is the sole active development priority.** Normal and Ludicrous are deferred derivatives. The three-page switching infrastructure may remain available, but no calibration effort or mirror capacity is to be diverted from Sport to populate or differentiate those pages until Sport is validated.
2. **7,000 rpm is the absolute engine-speed ceiling.** Do not configure a 7,100 rpm hard limit, do not extend any operating axis to 7,100–7,200 rpm, and do not treat 7,000 as a suggested shift point.
3. The ceiling is a boundary for brief upper-band operation, not a reason to impose arbitrary torque, throttle, ignition, or fueling restrictions elsewhere. The shift point is selected from the measured powerband and gear-ratio crossover; if the engine continues to make useful power past 6,400 rpm, the 6,400–7,000 rpm range provides shift headroom.
4. Preserve and correctly calibrate genuine protections: knock response, temperature compensation, fuel delivery, MAF rationality, ETC rationality, and genuine misfire detection. Do not use blanket derating, global spark retard, broad enrichment, or indiscriminate diagnostic suppression as a substitute for correct calibration.

## 2. Rev-limit evidence and 7,000 rpm implementation boundary

The current stock-target evidence must not be conflated with the user-selected Sport ceiling:

- `0x095D6` and `0x095DE` are the normal-mode **hard injector-cut entry/recovery** words. Stock values are `0x020C` and `0x01F4`, respectively: 6,550 rpm entry and 6,250 rpm recovery at 12.5 rpm/count.
- `0x095DC` and `0x095E4` are alternate-branch words selected by `FFFF1D7C.bit5`; their stock `0xFFFE` values are disabled sentinels. The hard cut is joined to the four-channel ATUII injector compare/cut path.
- `0x102E6` is **not established as the soft throttle rev limiter**. The eight stock UWORD entries are all `0xFFFF`; the traced lookup returns the maximum/no-limit-compatible value and stages signed `+32767` at `FFFF2B8C`. Its final consumer is unresolved. Do not rely on this address as the 7,000 rpm soft cut.
- The required Sport behavior is a verified soft throttle intervention at 7,000 rpm, with no engine-speed control path permitting operation above 7,000 rpm. The actual soft-throttle control path must be identified independently. The hard injector-cut backup must not be calibrated above the 7,000 rpm ceiling. Do not invent a 7,100 rpm hard-cut margin.

The normal hard-cut values above describe the stock `f501.bin` baseline, not a claim about the currently installed modified image. Any future target values must be checked against the selected Sport image and the active branch.

## 3. RPM-axis policy

Extend only axes whose runtime query is target-proven to be engine RPM and whose current breakpoint coverage is insufficient. Use the target's own scaling and interpolation behavior. No RPM axis, table breakpoint, limiter, validation target, or recommended operating point may exceed 7,000 rpm.

Confirmed examples that deserve explicit coverage review include:

- `0x09C2E` / `0x09DAE`: warm ignition maps with the target RPM axis at `0x0E4BC` (50 rpm breakpoint convention).
- `0x0A552`: multiplicative fuel-correction map with RPM Y-axis `0x0E291` (50 rpm breakpoint convention) and a separate raw X query.
- `0x0AB22`: rich-operation/fuel-correction contour with RPM Y-axis `0x0E24D` (50 rpm breakpoint convention). It moves a hysteretic state boundary; it is not an AFR target.
- `0x0A652`: its RPM-derived query uses a 400 rpm floor-bin snapshot. Preserve the discrete query model and inspect actual coverage; do not re-scale it as a continuous 50 rpm axis.
- `0x10AF4` / `0x10B14`: paired P0101 rationality ceiling tables. They are useful candidates for Sport airflow validation, but remain partial-path controls; calibrate only to measured MAF/load behavior and retain the diagnostic.

Do not extend axes solely because a donor calls them RPM. In particular, the query and consumer evidence for `0x0A342` / `0x0A382` does not justify treating them as VTC/cam-angle targets.

## 4. Sport Stage-1 calibration sequence

### A. Airflow and load model

Treat `0x0FEE0`, `0x094EE`, `0x097F4`, `0x0A552`, and `0x0913A` as a coupled operating-model group. Calibrate the modified pod intake and M4R manifold against the actual sensor/query path and measured load/fueling behavior. `0x0FEE0` is an ADC4-conditioned operating/airflow lookup; its direct physical MAF connector and grams-per-second conversion are not established. `0x094EE` is a running-branch Q15 gain, not a universal fuel constant. `0x097F4` changes calculated-load normalization and related torque-map coordinates, so it has a wider blast radius than a simple airflow scalar.

Review `0x10AF4` / `0x10B14`, `0x10A84` / `0x10AA4`, and `0x0913A` alongside the normal airflow model. Correct false P0101 behavior if the measured modified-intake operating range requires it; do not disable MAF rationality or raise limits by an arbitrary percentage.

### B. Fuel and combustion

Use the target-proven ignition path, including the selected warm ignition branch (`0x09C2E` / `0x09DAE`), the active advance ceiling `0x0A0F2`, and the separate mode/limit logic at `0x0E850`. Keep the existing MBT-relative/offset interpretation; do not replace it with an assumed absolute-timing table. Verify which octane/mode branch Sport actually selects before choosing the live mirror relationship for the two warm maps.

Tune `0x0A552` as a multiplicative correction (raw 128 is neutral) with its two distinct consumer paths understood. Treat `0x0AB22` as a rich-operation/state contour with 129/130 hysteresis, not a continuous lambda target. Keep the enrichment families (`0x09B1E`, `0x0EA90`, `0x0A652`, `0x0EBC8`, `0x0EBD8`, `0x0EBE8`) separate until their exact conditions and joins are accounted for.

`0x0F692` and `0x09106` belong to conditional A/F feedback target/clamp logic. Do not treat them as guaranteed open-loop WOT targets. Do not bake generic AFR numbers into the workplan in lieu of measured lambda, knock, temperature, and torque response. Stock injectors remain the baseline; do not import donor injector latency or K-value scalings without target conversion evidence.

### C. Driver demand, torque model, and throttle

Calibrate the complete Sport driver-demand and throttle/torque chain, including the target pedal surfaces `0x0D456` / `0x0D656`, their main/mirror relationships (`0x121C4` / `0x123C4`), the Q16 blend path, `0x0D8D6`, paired forward/inverse surfaces `0x0CD56` / `0x11FC4`, TVO limit schedules `0x0F3D6` / `0x0F3DE`, and the related QH0 ceilings.

Do not prescribe a blanket 1:1 pedal-to-throttle curve or artificial low-gear torque cap. Shape pedal response to produce controllable track torque while preserving monotonicity and consistency across paired/inverse maps. The physical blade-angle/driver endpoint is not fully established by the static software trace, so verify requested and measured throttle behavior before claiming that a calibration cell corresponds to a physical angle. Keep the P2101/ETC rationality path functional.

### D. Temperature, knock, and diagnostics

Retain knock detection and correction as active protections across the full 0–7,000 rpm range. Optimize base timing from the actual engine/fuel response; do not apply a global safety retard as a substitute for knock control. Preserve genuine coolant and intake-temperature correction. Review `0x0A8A2` in the real target operating context rather than presuming donor units or a specific sensor wiring assignment.

The `0x0B012` / `0x0B112` / `0x0B212` group is rotational-roughness/misfire detection, not knock retard. Do not desensitize it by default for the lighter flywheel/pulley; change thresholds only if evidence shows false misfire classification while genuine faults remain detectable. For the catless configuration, only catalyst-specific/rear-O2 diagnostic functions are candidates for suppression; retain primary A/F, knock, MAF, coolant, ETC, and relevant engine-protection diagnostics.

### E. Transient response, idle, and shift behavior

Tune the dashpot/idle family (`0x0E678`, `0x0E688`, `0x0EFDC`, `0x0EFA4`, `0x0EDF0`, `0x100BE`, `0x12A0E`) around the single-mass flywheel and clutch-damper delete. Keep donor Drive/Neutral labels provisional where target mode assignment is not proven. Optimize throttle return, rev hang, recovery, and idle stability without compromising the engine-speed ceiling or genuine protection.

Keep `0x0AC62`, `0x0ACA2`, `0x0ACE2`, and `0x0AD22` as distinct reader/staging paths. Byte-identical stock payloads do not prove shared semantics: the current evidence does not establish these four tables as direct injector pulsewidth or AFR controls. Do not alias or retune them as a single “wall-wetting” surface until the intended output path is established.

## 5. Stage-2 Sport live-mirror policy

The live mirror is for high-value Sport development, not for giving all three modes equal coverage. Preserve capacity for surfaces that materially affect the Sport airflow/load model, spark, fueling, torque/driver demand, and genuine modified-intake rationality.

Required corrections before treating the current descriptor list as release-ready:

1. Remove `0x0A342` / `0x0A382` from the active list of “VTC intake cam” live surfaces. The shared lookup, selector, and result staging are target-established, but cam-angle meaning and a physical cam actuator endpoint are not. Hold the pair as unresolved internal maps until the endpoint is identified.
2. Do not treat `0x0AC62` / `0x0ACA2` as a shared live slot solely because their stock payloads are identical. They have distinct reader/query/staging paths. Either allocate independent live slots if later justified, or keep both in Flash while their consequential consumers remain unresolved.
3. Do not alias the high-octane and regular ignition maps solely because the stock bytes match. Confirm which branch is selected in Sport. Sharing is acceptable only as a deliberate decision that both branches should receive the same Sport calibration.
4. Keep the established high-value core available for live development: the selected warm ignition map and active ceiling; `0x0FEE0`; `0x0A552` and `0x0AB22`; the coupled `0x094EE` / `0x097F4` load-normalization scalars; `0x0913A`; `0x0D8D6`; and the paired `0x0CD56` / `0x11FC4` surfaces. A/F feedback target/clamp and IAT compensation remain conditional supporting controls, not assumed WOT maps.
5. Consider `0x10AF4` / `0x10B14` as a high-value 64-byte replacement/addition for the unproven VTC pair after the branch/axis details are checked. Do not force the mirror to use every free byte. Keep unused capacity for later target-proven Sport controls.

`0x095D6`, the cold ignition table with interior-reference hazards (`0x09B2E`), and the QH0 PI-like block `0x09746` remain Stage-1 Flash candidates rather than simple live mirrors. `0x0D856` remains excluded while its stock lookup gate is inactive. Do not modify patcher code or the final slot manifest until the revised descriptor/address/alias decisions are explicitly reconciled.

Page 1 remains the Sport default. Pages 2 and 3 may remain identical copies during Sport development; Normal and Ludicrous content is deferred. Ludicrous fuel specification, when resumed, is 97 RON (not an assumed AKI equivalent).

## 6. Remaining work sequence

1. Identify the real 7,000 rpm soft-throttle intervention and reconcile it with the proven hard injector-cut path; do not assign this role to `0x102E6` without a complete target chain.
2. Build the exact target-verified RPM-axis coverage list and extend only the applicable axes to 7,000 rpm.
3. Complete the Sport airflow/load edit-effect register, including the separate consumers and broad consequences of `0x097F4`.
4. Confirm Sport's selected ignition/octane branch and the active ceiling/limit ordering.
5. Reconcile the remaining enrichment and A/F feedback-to-fuel-delivery joins without importing donor engineering units.
6. Revise the Stage-2 descriptor list and alias policy around Sport priorities; only then freeze the mirror manifest.
7. Develop final cell values only from validated operating data. Determine the shift point from the measured powerband and gear-ratio crossover, not from the rev ceiling itself.

## 7. Acceptance boundary

The plan is ready for calibration design when the Sport-only priorities, 7,000 rpm boundary, proven RPM axes, live-mirror descriptor identities, and major map dependencies are explicit. This correction does not claim a finished tune, does not choose unmeasured cell values, and does not close unresolved physical actuator or engineering-unit boundaries.


## 2027-01-01 superseding user clarification — 7,000 rpm soft / 7,100 rpm hard

**This dated user clarification supersedes the earlier statements in this 2026-12-31 note that called 7,000 rpm the absolute engine-speed ceiling, prohibited a 7,100 rpm hard limit, and prohibited all axis coverage through 7,100 rpm.** The prior wording misinterpreted the user's intended one-time-flash strategy.

The controlling intended strategy is:

- **7,000 rpm = soft throttle-limiter ceiling.** The ECU should begin limiting throttle / acceleration at this threshold so the driver has a high but bounded shift window.
- **7,100 rpm = hard engine-speed backup limiter.** Preserve it as the secondary intervention if transient overshoot passes the soft threshold.
- Neither limiter value is a recommended shift RPM, expected cruise speed, or sustained operating point. The user expects a likely actual shift near approximately 6,800 rpm momentarily if measured power and gearing justify it, but the driver is to choose the shift point from the real power curve and gear crossover.
- Because the calibration is intended as a one-time flash, the user prefers a sufficiently high boundary rather than an unnecessarily low limit that removes useful shift discretion. The hard backup remains bounded at 7,100 rpm; no operation above it is authorized.
- This is not a request to turn the MR18 into an engine expected to live near 7,000 rpm, nor to assume B-series / EK9 head or rotating-assembly characteristics. OEM MR18DE springs and retainers remain required; mechanical condition and controlled validation are still necessary.

### Axis and control implementation implications

- The 7,000 rpm soft ceiling must be implemented through a target-proven ETC / throttle-limiting path. The earlier trace result still stands: `0x0F3D6` / `0x0F3DE` are RPM-indexed target-TVO upper-opening schedules, not by themselves proof of the complete high-side soft limiter. Locate and validate the actual soft intervention path.
- RPM-dependent calibration surfaces must remain valid across the intended usable band through 7,000 rpm. Extend toward 7,100 rpm only for maps whose target query can still sample beyond the soft intervention before hard cutoff and where the extra boundary coverage is needed to prevent uncontrolled extrapolation. Do not blanket-extend all RPM maps.
- A 7,200 rpm operating-axis extension is not justified by the 7,100 rpm hard backup.
- The hard limiter should remain independent of pedal mapping and mode-specific driver demand. No Normal / Sport / Ludicrous page may raise or bypass it.

### Pedal mapping is an affirmative driver-authority objective

The user's intended one-time-flash direction is a direct, broadly linear / 1:1 relationship from pedal input to driver-demand / throttle request, removing unnecessary factory dead zones, response delay and artificial softening. The aim is to let the driver decide how to meter input, feather first / second gear, blip for rev matching and hold engine speed.

This should not be misread as a requirement for raw sensor voltage percentage to equal physical blade-angle degrees. The target map's normalized input/output semantics must be established; physical throttle flow and engine torque are nonlinear with blade angle, particularly near closed throttle. Implement the most direct, monotonic, predictable relationship the target architecture supports, with only measured shaping necessary for stable control. Retain independent ETC feedback, plausibility and safety protections. ShiftPower remains an optional temporary workaround / A-B reference, not a required final component.

**Authority note:** For this project goal, this 2027-01-01 addendum supersedes the conflicting 7,000 rpm absolute-ceiling wording above. The underlying stock-ROM observations about the 6,550 / 6,250 rpm baseline hard-cut words, the unlocated high-side soft-throttle path, and the classification of `0x0F3D6` / `0x0F3DE` remain as previously documented.
