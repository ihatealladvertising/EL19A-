# EL19A KEY-15 Functional Closeout V1

## Closure convention

`EXACT` means target arithmetic/reader behavior is established. `PARAMETERIZED` means the target equation is known but a clock, sensor, or physical conversion remains assumed. `INFERRED` means the hardware/system join is the strongest constrained interpretation, not a direct proof.

## 1. 0x095D6 scalar area

`0x095D6–0x095E5` is a contiguous eight-UWORD storage area, not one semantic 16-byte object. Proven fields:

| Address | Stock raw | Function | Class | Status |
|---|---:|---|---|---|
| `0x095D6` | `0x020C` | normal hard-rev entry threshold = 6,550 RPM | threshold | `EXACT` |
| `0x095D8` | `0x0170` | neighboring field; no independent reader promoted | unknown/structural | `UNRESOLVED` |
| `0x095DA` | `0x0170` | neighboring field; no independent reader promoted | unknown/structural | `UNRESOLVED` |
| `0x095DC` | `0xFFFE` | alternate hard-rev entry threshold, gated by `FFFF1D7C.bit5` | threshold/sentinel | `EXACT` |
| `0x095DE` | `0x01F4` | normal hard-rev recovery threshold = 6,250 RPM | threshold | `EXACT` |
| `0x095E0` | `0x0170` | neighboring field; no independent reader promoted | unknown/structural | `UNRESOLVED` |
| `0x095E2` | `0x0170` | neighboring field; no independent reader promoted | unknown/structural | `UNRESOLVED` |
| `0x095E4` | `0xFFFE` | alternate hard-rev recovery threshold, gated by `FFFF1D7C.bit5` | threshold/sentinel | `EXACT` |

Normal entry/recovery joins `sub_48024 → sub_48876 → FFFF1C70 → sub_4A912 → FFFF100E → sub_4A876 → sub_28794 → DCNT8A–D`. No gain, timer, or lookup role is assigned to the repeated `0x0170` neighbors.

## 2. QH0/ETC unified model

The target-backed model is:

`0x0CD56/0x11FC4 forward torque surfaces → FFFF1D72 torque state → sub_6B484 inverse solve → FFFF1614/FFFF161A in 0x0FEC0 airflow/ADNVPTD domain → TVO/airflow conditioning → FFFF1840 → sub_36A26 → FFFF1810 → compare with FFFF1820`.

`0x0D856` is an auxiliary 8×8 UWORD gated correction surface in `sub_6B160`, queried by `0x104AC/0x104BC` and clamped at `0xA000`. `0x09746` is a seven-UWORD QH0 transient/slew block consumed by the same control family. `0x0D8D6` remains the operating engine-torque map feeding the broader torque model.

Directional sensitivity is constrained but not absolute: increasing a forward-map result tends to increase the internal torque/QH0 demand; inverse-map behavior must be evaluated through the row solve, clamps, `0x0D856`, and TVO ceilings. The final motor/PWM command remains `PARAMETERIZED/INFERRED` after the `FFFF1810` versus `FFFF1820` comparison.

## 3. Airflow/fuel unified model

The base operating path is:

`0x0FEE0 query(q=FFFF184C<<4) → FFFF1810/FFFF1840 conditioning → FFFF183C/FFFF84AC path → sub_37424`

with `0x094EE` applied as the proven Q15 gain `27891/32768 ≈ 0.85117`, and `0x097F4` acting as a load-normalizer/reference term in the same base-pulsewidth operating model. `0x0A552` is a separate 16×16 UBYTE correction path through `FFFF18DC → sub_37424 → FFFF84AC`.

The exact target-relative equation and coupling are closed; physical MAF voltage, g/s, fuel mass, and injector milliseconds remain parameterized.

## 4. 0x09796 consumer split

`0x09796` is not one physical parameter. Its consumers are separated as:

- shared-reference/floor contribution in airflow/fuel construction;
- ADC0-derived timer-offset calculation in `sub_4D33C`;
- multiplier/inverse uses in other correction branches.

Each consumer must be edited and predicted independently. No global dead-time or minimum-pulsewidth label is promoted.

## 5. Per-channel fuel

`0x0F050` is a four-byte Q7 weight vector. `sub_478D4` creates a shared channel reference; `sub_47988` applies each weight to channels 0–3 before `FFFF1276+2×channel`, `sub_28794`, and `DCNT8A–D`. `0x09746` contributes QH0 transient/slew state upstream and is not merged with the O2 PI controller.

Channel order is exact at the ECU software level, but cylinder identity is a permutation set. `FFFF100E` supplies firing-mask/cut participation; it does not by itself prove connector-to-cylinder order. Physical channel mapping is therefore `INFERRED_HARDWARE_JOIN`.

## 6. Ignition phase

Timer11/APC is the spark-event scheduler: map/correction state reaches `FFFF85CB`, then `sub_27720`/ATU-II Timer11. Timer1A and Port-D state form a separate dwell/coil-control candidate path. The PULS mask ring is `PULS0 → PULS2 → PULS3 → PULS1 → PULS0`, but PULS-to-cylinder assignment remains a permutation set.

The bounded phase model is:

`timing command → tooth/time conversion → Timer11 compare event → inferred spark edge`,

with a separate Timer1A/driver event for dwell or coil charge. Absolute tooth offset and edge assignment remain parameterized.

## 7. Idle

`0x0EDF0` is an ECT-indexed idle-speed target curve. It must remain separate from ETC throttle-angle scaling. The target curve role and internal target representation are established; the remaining join is the idle controller’s correction/state consumer and its actuator interpretation.

## Closeout result

The KEY-15 set is functionally closed at the target-relative level. Remaining values fall into three bounded categories:

1. `EXACT`: raw fields, readers, fixed-point equations, branch gates, and timer/register destinations;
2. `PARAMETERIZED`: EXTAL, sensor/engineering conversions, tooth phase, and timer edge timing;
3. `INFERRED_HARDWARE_JOIN`: cylinder/channel wiring, coil/injector polarity, ETC motor output, and idle actuator interpretation.

No remaining item should be described as an undifferentiated “unknown calibration.”
