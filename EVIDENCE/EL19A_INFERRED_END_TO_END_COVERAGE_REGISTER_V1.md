# EL19A Inferred End-to-End Coverage Register V1

## Closure model

Physical testing is out of scope. The project therefore reports each chain at its strongest defensible inference level:

`EXACT_TARGET` → `TARGET_TIMER_DOMAIN` → `INFERRED_HARDWARE_JOIN` → `INFERRED_ENGINEERING_UNIT` → `UNRESOLVED`

An inference is not promoted to exact behavior merely because it is architecturally likely.

## Chain coverage

| Chain | Exact target closure | Inferred join | Main remaining uncertainty | Current level |
|---|---|---|---|---|
| Airflow/load | lookup readers, correction factors, load producers, OBD load sinks | internal airflow/MAF conditioning to engine-load behavior | physical MAF net, sensor voltage reference, final physical units | `INFERRED_ENGINEERING_UNIT` |
| Fuel/A/F | permissions, PI/STFT/LTFT state, arbitration, per-channel staging | fuel state to four Timer8 injector compares | EXTAL, output polarity, channel-cylinder mapping, delivered-fuel conversion | `INFERRED_HARDWARE_JOIN` |
| Ignition | three-map selection, correction/limits, `FFFF1992`, `FFFF85CB`, Timer11 scheduler, Timer5→Timer11 compare handoff, PULS mask sequence | Timer11/APC to crank-synchronous coil event | tooth phase, SOE/ROE edge, coil channel/cylinder mapping, absolute spark angle | `INFERRED_HARDWARE_JOIN` |
| QH0/ETC | map/vector readers, `FFFF1D72` torque state, and `sub_6B484` inverse solve to `FFFF1614/FFFF161A` airflow/ADNVPTD domain | inverse torque/QH0 model to downstream throttle target/control | backend opcode, final output register, motor polarity, TPS feedback sign | `INFERRED_HARDWARE_JOIN` |
| Idle | ECT-indexed target and related control surfaces | target to idle-air/throttle response | actuator endpoint and physical airflow conversion | `INFERRED_HARDWARE_JOIN` |
| O2/closed loop | permission, PI, STFT/LTFT, arbitration | correction state to injector/fuel response | sensor physical identity and final fuel-delivery gain | `INFERRED_ENGINEERING_UNIT` |
| Diagnostics | several calculated PID endpoints and source paths | reported values to underlying physical quantities | diagnostic scaling where target conversion is incomplete | `TARGET_TIMER_DOMAIN` / `INFERRED_ENGINEERING_UNIT` |

## Physical-test-required gaps converted to inference tasks

### Ignition

Recover Timer11 compare/control writes, tooth/time constants, and Port-L function selection. If one phase constant remains ambiguous, report a bounded family of spark-angle equations rather than selecting an arbitrary tooth.

### Injector

Recover Timer8 output mode and port mux, bound EXTAL from ROM timing references, and rank channel-to-cylinder permutations using channel stride, cut masks, and firing-order state. Keep duration parameterized as `floor(value×25/8)×32/f_EXTAL` until the clock hypothesis is chosen.

### ETC

Resolve `0xC880` at `0x6B49E`, indirect dispatch, motor/PWM register writes, and feedback polarity. Use the paired forward/inverse maps to constrain command direction, but retain `DIRECTIONAL_ONLY` until the output sign is established.

### Sensors and units

Use target ADC readers, NTC equations, serial/watchdog timing, and cross-ROM peripheral conventions to infer sensor identity and scale. Preserve raw values and alternative hypotheses when the connector-to-MCU bridge is not explicit.

## Reporting rule

Every promoted calibration row should carry four independent fields:

1. `runtime_status`: exact reader/consumer classification;
2. `equation_status`: exact, parameterized, or inferred equation;
3. `hardware_join_status`: target timer, inferred actuator, or unresolved;
4. `unit_confidence`: target-proven, engineering inference, or raw-only.

This prevents a table from being called fully solved merely because its software reader is known.

## Natural stopping point

The ROM-only project can continue until the Timer11, Timer8, and ETC backend/peripheral joins are exhausted. At that point the remaining uncertainty should be expressed as explicit alternative hypotheses and parameter ranges—not as an unqualified physical-test blocker.

## Scalar correction

`0x095D6` is now closed as the normal hard-rev entry threshold (6,550 RPM at 12.5 RPM/count), paired with `0x095DE` recovery (6,250 RPM). Alternate gated entry/recovery thresholds are `0x095DC`/`0x095E4`, both stock-disabled at `0xFFFE`. The surrounding 16-byte extent is a structural grouping, not a single live-tunable block. Its entry path joins the proven four-channel injector cut chain.

## KEY-15 extent correction

`0x0D856` is a separate 128-byte `8×8 UWORD` QH0/torque correction map. Its two associated 16-byte axis vectors are `0x104AC` and `0x104BC`; those axis extents must not be mistaken for the map extent. The `0x095D6–0x095E5` 16-byte scalar area is unrelated and belongs to the hard-rev limiter/injector-cut region. The corrected KEY-15 representation should retain these as separate objects:

`0x0D856 [8×8 UWORD, 128 bytes] + 0x104AC [8×1 UWORD, 16 bytes] + 0x104BC [8×1 UWORD, 16 bytes]`

versus:

`0x095D6–0x095E5 [8 contiguous UWORD scalar slots, 16 bytes]`.
