# EL19A QH0/ETC selector, output-state and actuator-boundary reconciliation

**Date:** 2026-12-31  
**Disposition:** Bounded target-side software selector/output trace; RECORD_ONLY.  
**Target:** Stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned annotated LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## 1. Executive result

The stock target contains a well-defined pedal → torque/QH0 → inverse-model → target-TVO/airflow conditioning pipeline and a separate torque scheduler/output-state/monitor branch. The two branches must not be collapsed into one selector.

**Software closure reached:** the inputs, ROM-configuration selectors, active/dead branches, fixed-point state fields and downstream monitor/qualification consumers are now reconciled to the strongest instruction-anchored boundary in the pinned evidence.

**Not established:** a direct SH7058 throttle-motor command, motor PWM duty, H-bridge register, external controller command frame, throttle-blade angle, sensor-feedback loop, actuator polarity or physical connector/pin. Those remain explicit hardware/external-interface validation items. No physical unit is assigned to raw torque, QH0, ADNVPTD or TVO state.

## 2. The two branches are distinct

### 2.1 QH0 / torque inverse-model selector

The active high-level chain is:

```text
pedal progressivity and weighted demand
  -> forward QH0 / torque surfaces
  -> 0x0CD56 / 0x11FC4 centred torque model
  -> FFFF1D72 (clamped offset-binary torque state)
  -> sub_690C6 / sub_692B8 row inversion
  -> FFFF1614 / FFFF161A (0x0FEC0 inverse-vector domain)
  -> target-TVO / airflow-flow conditioning and limiting
```

Key state boundaries:

- `FFFF1640` is the query/setpoint used by the inverse `0x0CD56` row path. It is not an actual airflow, boost or blade measurement.
- Its live stock writer is PC `0x6E20C` in the limiter chain. The mutually exclusive writer at `0x6E1E6` is dead on stock because `ROM[0x8405]=0x0C` (bit 0 clear). The live result is a multi-stage clamp selected by that ROM flag; the base argument `r1` for some clamp edges is not resolved, so its physical source and unit remain unknown.
- `FFFF164C` is read by `sub_6B236`, passed through `sub_6AF84`, and written back. Stock `ROM[0x8CBE]=0x00` makes the limiter bypass return the original argument. It is therefore a static/default clamp reference in this configuration, not an active dynamic limit.
- `FFFF1D72` is a clamped signed/offset-binary copy of the `0x0CD56` map result, written by `sub_6B236` as `min(FFFF164C, map_result − 0x8000)`. It is not a mode selector or direct physical torque measurement.
- `sub_690C6` uses the `0x0E2C9` X-axis to obtain its row index; its `r14` role is an axis pointer followed by an interpolation index, not a state/mode number. The centred `+0x8000` treatment is an internal offset-binary convention. The `0x0FEC0` vector is dual-role: X breakpoints for the 16×16 map and monotonic inverse data used to produce the `FFFF1614/FFFF161A` words.

**ROM selector nuance:** stock `ROM[0x87C8]=0x00` (bit 7 clear) skips the row-wise `FFFF1D72)-based lookup branch that would otherwise write `FFFF1614` at PC `0x69170`; the paired `FFFF1640)-based row lookup writes `FFFF161A` at `0x69186`. However, `sub_690C6` also has a separate interior-axis interpolation path at `0x691A0–0x6925C), with vector lookups and stores at `0x69246` (`FFFF1614`) and `0x6925A` (`FFFF161A`). Therefore the static stock byte only suppresses that particular row-wise branch; it does **not** justify a global claim that `FFFF1614` is never written.

### 2.2 What consumes the inverse-model outputs

`sub_68C28` reads `FFFF161A` at `0x68E66) and `FFFF1614` at `0x68EEC). The reader is not connected by a literal direct call chain: the pinned call-graph inventory shows only its self-recursive call at `0x68C8C`; its actual entry is through computed/indirect dispatch, and the runtime task selection/cadence remains unresolved.

A branch-specific, byte-verified state result is known from the UNM_084 trace:

- `U8[FFFF1FFC] != 0` selects a ROM UWORD at `0x096B0`; EL19A's stored word is `0x0000).
- That branch stores zero to `FFFF1404` and then uses `FFFF161A` in an unsigned comparison which sets `FFFF1DD9.bit4`.
- When `FFFF1FFC == 0`, the routine follows a separate lookup/scaling path; UNM_084 is not read.

This closes a software-state/qualification edge, not a throttle actuator write. The producer/freshness of `FFFF1FFC`, operating conditions selecting the zero-word branch, and full runtime dispatch cadence remain open.

## 3. Separate torque scheduler output and monitor branch

The periodic scheduler's `loc_67388` arbitrates `FFFF1652`, `FFFF1658) and `FFFF3470) against bounds in the `FFFF2150) structure and writes:

- `U16[FFFF1642]` at the `FFFF1054+0x5EE` field;
- `U16[FFFF1644]` at `FFFF1054+0x5F0`.

This is **not** the same selector as the `FFFF1640` inverse-map query. The next processing task `loc_660CC`:

1. converts `FFFF1642` through `sub_6664A` into `FFFF14FA`;
2. shifts it into the two-stage IIR accumulator `FFFF1510/FFFF1538);
3. uses `sub_66B0E` to produce `FFFF150C);
4. calls `loc_66BB8) to write bounded state words `FFFF1D70` and `FFFF163C).

These outputs have verified downstream consumers, but those consumers are monitor/qualification logic:

- `0x045F88–0x045FA2` compares the difference between `FFFF14FA` and `FFFF150C` and updates a transition-state byte at `FFFF1054+0x104`.
- `0x06E0E2–0x06E15E` compares `FFFF1D70) and `FFFF163C), updates `FFFF34F1.bit7), applies `FFFF2150) bounds and stores a diagnostic/monitor value at `FFFF2B82).
- `0x0C0628–0x0C0648` compares `FFFF1642) against a monitor bound and compares `FFFF1640) with `FFFF1D70); it sets/clears a status bit at an indirect state byte.

The last comparison is where the distinct QH0 setpoint and scheduler-output branches meet. It is a selector/qualification condition, not evidence that `FFFF1642) is selected instead of `FFFF1640) and mirrored into `FFFF1D70/FFFF163C). That earlier shorthand interpretation is withdrawn.

## 4. Stock-disabled branches retained

Two relevant correction branches are disabled by the stock ROM bytes:

- `loc_6A1B0`: the `0x0D8D6/0x11FC4) correction path requires `ROM[0x08B51].bit5=1` and `ROM[0x08CD3].bit7=0`; stock values are `0x40` and `0x80), so the branch is disabled.
- `loc_6CCFE`: the `0x6CBC2/0x6CC22/0x6CC8C) QH0 correction path requires `ROM[0x08B52].bit4=1`; stock value is `0x00), so it returns immediately.

Do not count the disabled code paths as stock runtime torque/ETC corrections, and do not infer effect in a future modified ROM without reevaluating those guards.

## 5. Corrected MAF / throttle-feedback interpretation

The `0x0FEE0) path is not proof of a TPS feedback loop:

- `sub_36D80) builds `FFFF184C) from buffered ADC4-derived input.
- `sub_369D0) queries `0x0FEE0) and stages the result through `FFFF84A6) into clamped `FFFF1840).
- `sub_36A26) one-pole filters `FFFF1840) into `FFFF1810).
- The scheduler snapshot copies the previous filtered `FFFF1810) into `FFFF1820).
- `sub_36E02) computes a lead-lag/derivative MAF compensation from `x[n]` and `x[n-1]`.

Thus `FFFF1820` is the prior filtered MAF word, not proven actual throttle position; `FFFF1810` is filtered MAF-derived state, not proven blade-angle command. This path must not be described as the final ETC motor servo feedback/output loop.

## 6. Peripheral and physical actuator boundary

The ROM-wide static peripheral census found:

- no MMT, MTU, DAC or generic PWM register references corresponding to an ETC motor/H-bridge output;
- no external memory-mapped ASIC window accessed by the CPU;
- the SCI2 synchronous driver is an SPI EEPROM path, while SCI3/SCI4 references are boot initialization;
- the PFDR bit-12 toggle is a RAM/watchdog diagnostic pattern test, not a motor output;
- `ATUII_BFR7B` at `FFFFF592` is the only identified variable-duty PWM output channel, but its path is through `FFFF1D74` → post-loop snapshot `FFFF1D0A` → channel-7 service and is **not** proven to be ETC throttle actuation. Its physical pin function remains an inferred hardware join.

The target computes torque/QH0/TVO/ADNVPTD-related internal states. Any off-chip command or fault handoff may involve HCAN1, a discrete supervisor/relay, or an external throttle sub-controller, but the reviewed evidence has not identified a unique ETC command frame, port write, driver input, actuator polarity or physical connector. These are candidates for a separate hardware/interface validation, not target-proven endpoints.

## 7. Disposition and remaining discriminators

**Software selector/output result:** `TARGET_SELECTOR_AND_MONITOR_STATE_RECONCILED`. The distinct QH0 inverse-map selector, torque scheduler output, and monitor/qualification consumers are separated; all stock ROM guards are retained.

**Unresolved software edge:** indirect task dispatch into `sub_68C28` and the exact full set/cadence of runtime callers/consumers for its inverse-model results. A bounded index view shows self-recursion only, not a named scheduler entry.

**Hardware boundary:** final ETC controller/command/output sink remains **UNPROVEN**. No motor PWM, H-bridge register, direct actuator signal, blade angle, polarity or connector assignment is claimed.

Keep these values and boundaries parameterized: torque/QH0 units, ADNVPTD/TVO conversion to blade angle, motor/output polarity, feedback-sensor identity, task cadence and all off-chip command semantics.

RECORD_ONLY. No ROM, LST, A2L, XML/XDF, calibration values, build scripts, scanner/tooling, live ECU state or physical hardware was changed or tested.

## 2027-01-01 integrated APP-to-commanded-throttle closure

The complete software chain is recorded in `EVIDENCE/EL19A_APP_TO_COMMANDED_THROTTLE_FULL_CHAIN_TRACE_V1_2027-01-01.md`: APP sensor acquisition/arbitration, normalization, progressivity and ratio selection, `0x0D456/0x0D656) weighted demand maps with `0x10286), mirror task, driver/operating torque maps, stock `0x102E6) torque-arbitration input, QH0 PI output `FFFF1658), target filtering, software command values `FFFF33EC` and `FFFF33EA/FFFF33E2), actual TPS conversions and command/monitor discrepancy logic.

**Correction:** `sub_6B484` PC `0x6B49E` is not a decoder gap. Target bytes `C8 80` decode as `tst #h'80,r0`. `0x102E6` is read in stock torque arbitration but contains all `0xFFFF` no-cap values; it is not the 7,000-rpm soft limiter.

The physical motor/H-bridge/driver/PWM/GPIO/external-controller connection remains unproven. The independent high-side 7,000-rpm intervention remains open.
