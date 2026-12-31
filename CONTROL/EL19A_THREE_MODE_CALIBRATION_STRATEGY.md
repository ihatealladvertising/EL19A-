# EL19A Three-Mode Calibration Strategy

**Date:** 2026-12-30  
**Status:** User-directed programme strategy; planning record only  
**Target:** 2008 Nissan Versa / MR18DE MT, EL19A / SH7058, FID `8CMCKRN5`, stock reference `VERSA f501.bin`

## 1. Programme objective

Develop three genuinely distinct, driver-selectable calibration modes:

1. **Normal** — conservative, predictable everyday operation.
2. **Sport** — the practical performance/daily mode, designed for long-term use on ordinary ANCAP Súper 95 with explicit margins for fuel-quality variation, intake-air temperature, heat soak and ambient conditions.
3. **Ludicrous** — a separate experimental maximum-output mode for controlled testing and selected track events. It requires ANCAP Premium 97 as the minimum intended fuel, and may include a mode-exclusive burble/popcorn feature for testing/event use.

The mode names describe separate calibration strategies, not merely different pedal multipliers. A complete mode change must select a coherent set of relevant calibration behaviours.

## 2. Fuel assumptions

Use the following local fuel baselines:

- **Normal and Sport:** ANCAP Súper 95, specified at 95 RON / 85 MON / octane index 90 (approximately 90 AKI).
- **Ludicrous:** ANCAP Premium 97, specified at 97 RON / 85 MON / octane index 91 (approximately 91 AKI).

Official ANCAP references:
- https://www.ancap.com.uy/1636/1/super-95.html
- https://www.ancap.com.uy/1637/6/premium-97.html

Premium 97 is a required operating condition for Ludicrous, not a guarantee of knock margin. Do not tune Sport around Premium 97 or assume that Premium eliminates the effects of high intake temperature, heat soak, fuel-batch variation or other adverse conditions.

## 3. Mode definitions and calibration intent

### Normal

- Conservative baseline for routine driving, smoothness and predictable behaviour.
- Intended to operate on ANCAP Súper 95.
- Preserve safe starting, warm-up, idle, low-speed drivability, closed-loop operation and established protection strategies.
- Default/fallback mode after reset, invalid selector state or detected mode-selection fault.

### Sport

- The practical long-term performance calibration, also intended for ANCAP Súper 95.
- Improve response and useful engine output without consuming the margins needed for ordinary fuel variation, hot intake air, heat soak and changing ambient conditions.
- Prioritise repeatable torque, drivability and thermal/mechanical durability over a one-run peak result.
- Do not require ideal weather, a freshly filled tank from a known batch, or Premium fuel to remain within the intended operating envelope.

### Ludicrous

- Separate experimental calibration for maximum **measured** output during controlled testing and selected track events.
- ANCAP Premium 97 is the minimum intended fuel.
- Explore ignition advance toward the best measured torque/power point, subject to knock, lambda/fueling, temperature and mechanical limits. The objective is not to maximise the numeric advance value for its own sake: timing beyond MBT or into knock is not a horsepower gain.
- Burble/popcorn behaviour is exclusive to this mode and intended for short, controlled testing/event use. It must not bleed into Normal or Sport.
- Treat this mode as event-only and experimental, not as a durable daily calibration. Require explicit mode selection and clear indication of the active mode.

## 4. Selector and firmware feasibility: unresolved gate

The existence of three stock ignition-related tables does **not** establish a three-mode driver switch. In particular:

- The current target analysis identifies a warm Regular/High-Octane selection controlled through `FFFF1D7D.bit7`. This is a binary selector, not proof of a three-state mode interface.
- The cold ignition branch is a temperature strategy, not evidence of a third driver-selectable mode.
- The stock Regular and High-Octane payloads have been reported byte-identical; their presence must not be mistaken for three already-distinct user maps.
- No hardware selector, three-state RAM variable, state producer, or complete propagation path for Normal/Sport/Ludicrous is established by this plan.

Before implementation, identify and prove a suitable selector input and trace its state from the physical/input layer through debouncing, latching, reset/default handling and all relevant calibration consumers. Do not commandeer the cold branch or repurpose an existing bit based on its name alone.

Required selector properties:
- Three unambiguous, mutually exclusive states.
- Deterministic Normal fallback on reset, invalid state or selector fault.
- No transient mixture of tables from different modes.
- A reliable indication/readback of the mode actually active in the ECU.
- Mode changes only at a proven safe transition point (preferably closed throttle / low load); otherwise make selection key-cycle-latched rather than permitting an unsafe live transition.

## 5. Coherent mode coverage

The eventual mode architecture must be assessed across the calibration groups that materially affect the requested behaviour, rather than changing ignition alone:

- Ignition selection and its branch-specific corrections/bounds.
- Main fuel compensation and any mode-relevant enrichment/fuel-correction paths.
- Torque/air-charge and QH0/ETC demand/flow paths.
- APS-to-pedal-demand progression and throttle-target behaviour.
- Idle, dashpot, overrun and deceleration behaviour where deliberately mode-dependent.
- Mode-exclusive burble/popcorn control in Ludicrous.
- Any mode-specific RPM strategy, only after separate mechanical and target-side validation.

Not every group needs three copies of every table. Use shared tables where behaviour should remain invariant, and mode-specific overlays only where a defensible operating relationship and safe state selection are established. Keep paired tables and coupled control surfaces consistent.

## 6. Shared safety layer and operating constraints

The mode switch must not disable or bypass the ECU's independent protections merely to make Ludicrous more aggressive. Preserve and validate, as applicable:

- Knock/combustion protection and timing bounds.
- Fueling and injector constraints, lambda safety and fuel-pressure adequacy.
- Coolant/intake/exhaust-temperature protection and heat management.
- ETC plausibility, throttle safety limits and diagnostic monitoring.
- Mechanical speed/load limits and any required torque/fuel cut protections.

The current knock-event-to-retard path is not fully established in the target evidence. Do not assume the stock knock strategy is a proven safety backstop until that path is closed; use appropriate independent instrumentation and conservative test procedures.

Burble/popcorn calibration requires a separate thermal review. A catless exhaust removes catalyst exposure but does not remove exhaust-valve, manifold, port, sensor or general thermal loading. Keep the feature mode-exclusive, brief and subject to temperature/operating-condition gates; do not use repeated prolonged overrun events as a substitute for measured validation.

The desired higher RPM range is a separate mechanical feasibility decision, not automatically authorised by this three-mode strategy. Stock valve springs and wrist pins remain constraints until independently assessed. A mode label cannot make an unvalidated RPM limit mechanically safe.

## 7. Validation approach

1. Establish and retain a known-good Normal baseline.
2. Calibrate Sport on the intended Súper 95 fuel baseline, including hot-IAT/heat-soak and repeatability margin checks.
3. Validate Ludicrous separately on Premium 97 under controlled conditions, measuring torque/power rather than inferring benefit from timing values alone.
4. Instrument relevant tests for RPM, load, APS, target and actual throttle, lambda/AFR, intake and coolant temperature, fuel pressure where available, and ignition/knock evidence. Keep test conditions and fuel identity with each result.
5. Validate mode transitions, reset/fault fallback, mode indication and the absence of cross-mode table mixing before any road use.
6. Validate burble/popcorn independently, with short controlled runs and thermal monitoring.

No calibration should be promoted from a test result until the change is repeatable and the associated operating conditions and safety margins are recorded.

## 8. Implementation sequence

1. **Selector feasibility:** locate a real selector input and prove its complete target-side state path.
2. **Mode propagation:** trace how the state can select or gate ignition, fuel, torque/ETC and intended overrun behaviour.
3. **Architecture:** define the exact map/overlay allocation, state defaults, transition rules and readback/indication.
4. **Calibration:** populate Normal, Sport and Ludicrous only after the selection architecture is proven; retain shared protections.
5. **Validation:** test each mode against its own fuel and operating envelope, with Ludicrous isolated to controlled testing/event use.

## 9. Scope and non-claims

This document records the programme objective and engineering constraints only. It does **not**:

- Prove that a three-position selector exists in the stock ECU or vehicle wiring.
- Assign Normal/Sport/Ludicrous to the current Regular/High-Octane/Cold ignition tables.
- Authorise any ROM patch, calibration payload change, checksum change, flash operation or live-ECU action.
- Set final ignition, fuel, boost/torque, throttle, burble or RPM values.
- Declare Ludicrous or any higher RPM limit mechanically safe.
- Replace target-side tracing, instrumentation, dyno/track validation or local legal/safety requirements.

The current canonical calibration-definition status is unchanged: V23 remains the canonical working pair and V24 remains a noncanonical preview subject to its separate release gates.
