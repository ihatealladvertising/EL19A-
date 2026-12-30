# EL19A Z15–Z17–Z22 Diagnostic Consumer Graph

This graph connects distributed monitor routines to DTC persistence and diagnostic reporting. It separates monitor execution, qualification, record writing, and response formatting so that diagnostic structures are not mistaken for engine-control calibrations.

## Executive path

```text
Z16/Z17 monitor routines
        │
        ├── monitor state / thresholds / readiness bits
        │                 │
        │                 ▼
        │          Z17 qualification logic
        │             sub_ABD58
        │                 │
        │                 ▼
        │             Z15 DTC writer
        │                 │
        │                 ▼
        │          stored diagnostic records
        │
        └── Mode 06 descriptor/result state ─────────► Z22 reporting
                                                       │
                                                       ├── Mode 01 PID response
                                                       └── Mode 06 test response
```

## Pathway register

| ID | Source | Producer / gate | Consumer | Role | Confidence |
|---|---|---|---|---|---|
| DG-01 | Distributed monitor conditions | Z16/Z17 monitor families | Z17 ordered runner `sub_A6B30` | Executes state-gated monitor work | Medium-high |
| DG-02 | Monitor result and runtime predicates | `sub_ABD58` in Z17 | Z15 shared DTC writer `sub_71F74` | Qualifies whether a fault/status record is written | High structural |
| DG-03 | Static masks and snapshot RAM | Z17 qualification path | `sub_ABD58` | Combines persistent configuration with runtime evidence | High structural |
| DG-04 | DTC qualification result | Z17 → Z15 | Z15 record store | Persists diagnostic status/record fields | High |
| DG-05 | Mode 06 descriptor rows | Z17/Z22 descriptor layer | Mode 06 response builder | Selects monitor ID/test ID and values/limits | High structural |
| DG-06 | Mode 01 PID source state | Z22 service layer | Mode 01 formatter | Converts selected runtime state into protocol response | High role |
| DG-07 | Mode 06 measured value, limits, status | Z17 monitor state | Z22 Mode 06 formatter | Builds test-result response | Medium-high |
| DG-08 | HCAN1 receive/request payload | Z21 → Z20/Z22 | Diagnostic dispatcher | Selects service and response path | High |
| DG-09 | Diagnostic response buffer | Z22 → Z20 | HCAN1 transmit request | Sends formatted response | High |

## Z17 decomposition

Z17 should be treated as an internal diagnostic architecture, not a residual mixed zone:

1. **SCI2 sequence control** around `sub_9908A`, including R22 selection and the Z12 transaction helper.
2. **DTC qualification** around `sub_ABD58`, combining static masks, snapshot RAM, and runtime predicates before the Z15 writer.
3. **Ordered monitor orchestration** around `sub_A6B30`, which gates and executes monitor/state routines.
4. **Mode 06 descriptor families**, including descriptor rows in the `0x16750` neighborhood and associated RAM/ROM threshold structures.
5. **Residual monitor districts**, which should be grouped by actual RAM outputs and consumers rather than by address proximity.

## Descriptor-driven Mode 06 interpretation

The descriptor layer is important because many monitor values are accessed indirectly through row bases and calculated offsets. The mapping should therefore preserve the distinction between:

- descriptor metadata such as MID/TID and readiness/qualification fields;
- RAM locations holding current measured values or status;
- ROM constants holding lower/upper limits or masks;
- the shared reader/writer logic that formats the result.

An indirect reference to a RAM base or threshold block is evidence of a diagnostic data contract, not automatically evidence of a tuneable engine calibration.

## High-value next discriminators

1. Trace representative Z16/Z17 monitor writers into the exact fields consumed by `sub_ABD58`.
2. Close the DTC record layout written by `sub_71F74`, including status, counter, and snapshot fields.
3. Tie each Mode 06 descriptor row to its measured-value RAM source, lower/upper limit source, and response slot.
4. Confirm the Z22 response formatter’s byte order and scaling independently of monitor semantics.

## Architectural conclusion

The diagnostic architecture is now best represented as two related but distinct paths:

- **fault persistence:** monitor → qualification → DTC writer → stored record;
- **external reporting:** monitor/descriptor state → Mode 01/06 formatter → HCAN1 response.

The paths may share state and descriptors, but a value being reported in Mode 06 does not by itself make its ROM limit a user-tuneable calibration.
