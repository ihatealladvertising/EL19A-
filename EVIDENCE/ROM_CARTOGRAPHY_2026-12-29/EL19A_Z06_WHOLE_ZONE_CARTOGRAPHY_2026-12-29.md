# EL19A whole-zone cartography — Z06

**Date:** 2026-12-29  
**Disposition:** RECORD_ONLY / whole-zone architectural overlay  
**Target:** `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**Zone:** Z06 `0x036A26–0x03B2B0`, end-exclusive  
**Boundary:** preserved.

## 1. Zone result

Z06 is an airflow/throttle-conditioning and feedback-state zone with four working clusters:

```text
Z06
├─ Z06-A  ADC-derived input acquisition and conditioning
├─ Z06-B  transfer-curve and first-order lag
├─ Z06-C  throttle/airflow feedback state
└─ Z06-D  cross-zone helper and correction edges
```

Z06 is a control-conditioning zone, not a single MAF or throttle algorithm. Physical signal labels must be assigned from caller-side and consumer-side dataflow, not from curve shape or zone proximity.

## 2. Cluster A — ADC-derived input acquisition

Z06 contains multiple calls to the shared Z04 ADC helper `sub_2AA64` at `0x39D2C`, `0x39D3E`, `0x39DC6`, and `0x39E0C`. These calls establish a cross-zone acquisition dependency, but each callsite requires its own selector, returned-sample transform, and destination trace.

The correct Z06 representation is:

```text
ADC selector/callsite
    → sub_2AA64 acquisition
    → caller-specific scaling/filtering
    → Z06 airflow/throttle state
```

No MAF, TPS, pressure, or other physical input is assigned solely from the helper call.

## 3. Cluster B — transfer curve and first-order lag

The Z05 tail initiates a transfer-curve path through `0x0FEE0`. The bounded control chain is:

```text
FFFF184C from upstream state
    → sub_369D0 query preparation
    → sub_22E98(0x0FEE0)
    → FFFF84A6
    → clamp to FFFF1840
    → sub_36A26 first-order lag
    → FFFF1810
    → compare against actual-throttle state FFFF1820
```

The first-order lag includes weighted blending and ±1 hysteresis-style rounding toward the target. This establishes a target/actual conditioning pathway. The curve’s physical units and whether the target state is throttle angle, airflow, or another internal coordinate remain query-domain questions.

## 4. Cluster C — throttle/airflow feedback state

Z06 maintains intermediate state used to compare a conditioned target against actual throttle/airflow-related state. The map should distinguish:

- upstream ADC samples;
- transfer-curve result;
- clamped target state;
- lagged target state;
- actual-state comparison;
- downstream correction or feedback consumer.

Convergence on a throttle-related state field does not prove that every upstream curve is a throttle-angle calibration object.

## 5. Cluster D — cross-zone helper and correction edges

Z06 receives the `0x0FEE0` bridge from Z05 and calls the shared ADC helper in Z04. It may also feed downstream Z07–Z10 correction paths. These edges should be recorded as dataflow relationships, not zone ownership changes.

## 6. Zone-level conclusions

- Z06 is an airflow/throttle conditioning and feedback-state zone.
- `sub_2AA64` calls are reusable acquisition edges with caller-specific semantics.
- `0x0FEE0 → FFFF1840 → sub_36A26 → FFFF1810` is the strongest internal control path.
- The lagged target versus actual-state comparison is structurally established.
- Physical units and sensor/actuator identity remain unresolved where query arithmetic does not close them.

## 7. Highest-value Z06 drill-down

The next focused pass should close the `0x0FEE0` pathway:

1. identify the exact query source and transform at `sub_369D0`;
2. record the curve return and clamp arithmetic;
3. trace all readers of `FFFF1810` and `FFFF1820`;
4. classify the first consequential consumer;
5. separately extract selector and return destinations for the four `sub_2AA64` callsites;
6. preserve MAF/TPS/throttle/airflow labels as unresolved until joined by target evidence.

## 8. Non-changes

No ROM bytes, listing, calibration XML/XDF, axes/scalings, zone boundaries, or work-order lifecycle was changed.
