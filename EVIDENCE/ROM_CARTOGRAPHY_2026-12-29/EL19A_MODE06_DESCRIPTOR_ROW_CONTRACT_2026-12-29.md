# EL19A Mode 06 Descriptor Row Contract

This pass isolates the descriptor-driven portion of the diagnostic architecture. It establishes the row-level contract and the shared reader boundary while leaving individual MID/TID physical monitor identities bounded until a complete row-to-writer trace is available.

## Descriptor path

```text
Mode 06 request
    → descriptor row selection near 0x16750
    → shared descriptor reader / row-offset logic
    → measured-value RAM source
    → lower/upper limit or mask source
    → status/qualification field
    → Z22 Mode 06 response formatter
```

## Row contract

The descriptor rows should be treated as structured records, not as flat calibration arrays. The supported contract includes:

- monitor identifier fields such as MID/TID;
- indirect references or offsets for current measured values;
- lower/upper limit or threshold references;
- readiness/qualification or status-bit metadata;
- response-format selection used by the Mode 06 service.

The shared reader uses calculated row/field offsets, which explains why individual monitor sources may not appear as direct ROM cross-references. The row table is a diagnostic dispatch/data contract.

## Relationship to Z17 and Z15

The descriptor reader consumes monitor-related state but is not identical to DTC qualification:

```text
monitor state ───────────────► descriptor row ───► Mode 06 response
       │
       └──────────────────────► sub_ABD58 ───────► sub_71F74 / Z15 DTC record
```

Shared state is expected; shared semantics are not assumed. A value’s presence in a Mode 06 row does not prove that its limit is an engine calibration or that it is written by the same routine that qualifies the DTC.

## Current closure

- The Mode 06 layer is descriptor-driven.
- Row selection and field access are indirect and offset-based.
- The response layer is downstream of monitor state, not a direct view of ROM constants.
- DTC qualification and Mode 06 response are parallel consumers with a shared monitor-state origin.

## Next exact row trace

Select one row near `0x16750` and record, without physical relabeling:

1. MID/TID bytes;
2. measured-value RAM address or computed base/offset;
3. lower and upper limit sources;
4. readiness/status bit source;
5. the monitor writer that populates the measured value;
6. the Z22 response position and byte/scaling format;
7. whether the same state participates in `sub_ABD58` qualification.

That single row will provide the strongest template for expanding the entire descriptor population.
