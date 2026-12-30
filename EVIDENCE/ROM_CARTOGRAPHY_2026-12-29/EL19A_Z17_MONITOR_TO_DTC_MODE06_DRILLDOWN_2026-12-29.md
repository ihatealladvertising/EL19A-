# EL19A Z17 Monitor → DTC / Mode 06 Drill-Down

This drill-down identifies the strongest shared diagnostic choke points and separates monitor production from DTC qualification and Mode 06 reporting.

## Shared architecture

```text
representative monitor families in Z16/Z17
    ├── state/predicate outputs
    │       └── ordered execution via sub_A6B30
    │
    ├── qualification inputs
    │       ├── snapshot RAM, including FFFF9860 family
    │       ├── static mask data near 0x12844
    │       └── runtime predicates
    │                 ▼
    │             sub_ABD58
    │                 ▼
    │             sub_71F74 in Z15
    │                 ▼
    │             DTC record persistence
    │
    └── measured/status values
            └── descriptor rows near 0x16750
                    ▼
                Mode 06 response builder in Z22
```

## Representative anchors

| Anchor | Zone | Evidence role | Interpretation |
|---|---|---|---|
| `sub_A6B30` | Z17 | ordered child-runner | state-gated monitor orchestration |
| `sub_ABD58` | Z17 | qualification junction | combines masks, snapshot state, and runtime conditions |
| `sub_71F74` | Z15 | shared writer | persists qualified diagnostic records |
| `sub_A4664` | Z17 | individual monitor example | representative predicate/state routine; exact family assignment remains bounded |
| `sub_A58AE` | Z17 | large predicate chain | representative multi-condition monitor logic |
| `FFFF9860` family | Z17 | snapshot RAM input | runtime evidence consumed by qualification |
| `0x12844` | ROM data | static mask source | qualification/configuration mask structure |
| `0x16750` neighborhood | Z17/Z22 data layer | descriptor rows | MID/TID and measured/limit/status indirection |

## DTC path contract

The strongest supported contract is:

`monitor predicate/state → sub_ABD58 → sub_71F74 → Z15 diagnostic record`

The important boundary is `sub_ABD58`: monitor routines do not directly prove record persistence merely because they set a status bit. Qualification combines static and dynamic evidence before the shared writer is called. This is the correct location to distinguish “monitor observed condition” from “DTC accepted for storage.”

## Mode 06 path contract

Mode 06 is a separate consumer of monitor-related state:

`monitor measured/status state → descriptor row → Mode 06 response formatting`

Descriptor rows near `0x16750` should be modeled as records containing identifiers and indirect references to measured values, limits, masks, or status fields. Dynamic row/offset access explains why direct static references to every monitor source are incomplete.

## What can be concluded now

- Z17 monitor work is orchestrated rather than executed as an unstructured flat list.
- DTC persistence has a shared qualification junction and a shared writer.
- Mode 06 reporting is descriptor-driven and can reuse monitor state without being identical to the DTC path.
- Static masks and ROM limits belong to diagnostic contracts unless an independent engine-control consumer is demonstrated.

## Next exact discriminator

The highest-value next trace is one representative child from `sub_A6B30`—preferably `sub_A4664` or the `sub_A58AE` predicate chain—through its final RAM writes, into the corresponding `sub_ABD58` field reads, and then through the record fields written by `sub_71F74`. In parallel, select one descriptor row near `0x16750` and close its MID/TID, measured-value source, limit source, status bit, and Mode 06 response position.
