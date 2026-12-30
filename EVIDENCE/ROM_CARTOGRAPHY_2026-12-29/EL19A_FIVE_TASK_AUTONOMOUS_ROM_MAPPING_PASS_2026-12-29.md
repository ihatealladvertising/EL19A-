# EL19A Five-Task Autonomous ROM-Mapping Pass

This pass completes five bounded mapping tasks across the diagnostic and calibration boundary. It advances the architecture while preserving explicit evidence limits.

## Task 1 — Formalize the Mode 06 descriptor schema

The descriptor area near `0x16750` is modeled as a structured row population. Each row may carry or indirectly reference:

- MID/TID identity;
- measured-value source;
- lower/upper limit or mask source;
- readiness/qualification status;
- response-format metadata.

The shared reader uses calculated row/field offsets. This makes the table a diagnostic dispatch contract rather than a simple calibration matrix.

## Task 2 — Close the Z15 DTC writer contract

The strongest supported persistence path is:

`monitor state → sub_ABD58 qualification → sub_71F74 shared writer → Z15 diagnostic record`

`sub_ABD58` is the architectural boundary between an observed monitor condition and a qualified stored fault. It combines static mask data, snapshot RAM, and runtime predicates. The DTC writer should therefore be analyzed as a record-format service, not as a monitor implementation.

## Task 3 — Classify representative monitor anchors

`sub_A6B30` is an ordered, state-gated child runner. `sub_A4664` is a representative predicate/state routine, while `sub_A58AE` is a larger multi-condition predicate chain. These anchors establish monitor orchestration and qualification structure, but they do not yet prove a physical subsystem identity for every child. The correct expansion method is to follow each child’s final RAM writes into `sub_ABD58` reads.

## Task 4 — Connect the diagnostic request/response path

The protocol-facing architecture is:

`Z21 HCAN1 receive/parser → payload staging → Z20 service-record dispatcher → Z22 Mode 01/06 formatter → Z20 transmit request → HCAN1 service`

Z19 remains a separate mailbox/overrun maintenance island. Z22 owns reporting semantics; Z20 owns service dispatch and transmit-request preparation; Z21 owns receive and payload staging.

## Task 5 — Perform a calibration-safety audit

### Strong calibration-facing candidates

- Z08 ignition surfaces with confirmed axes, query contract, and map-family selection logic.
- Z10 fuel correction objects where query axes, transforms, and downstream fuel-duration use are proven.
- Z11 channel shaping only after exact write expressions distinguish correction from routing or timer formatting.

### Diagnostic-only or diagnostic-first objects

- Mode 06 descriptor rows and their MID/TID metadata.
- DTC qualification masks and record fields.
- Mode 01/06 response-format constants.
- HCAN1 payload and service-dispatch structures.

### Mixed-use objects requiring consumer proof

- monitor thresholds that may feed both readiness reporting and engine-control fallback;
- snapshot RAM shared by DTC qualification and other state logic;
- Z17 routines with both state updates and diagnostic side effects.

## Resulting priority order

1. Trace one concrete descriptor row end-to-end.
2. Trace one `sub_A6B30` child into `sub_ABD58` and `sub_71F74`.
3. Close the DTC record field layout.
4. Close one Mode 06 response byte/scaling contract.
5. Return to Z11 exact channel writes and Timer11/fuel timer conversion.

The five tasks materially improve the architecture map, but they do not justify adding new tuneable tables to a calibration definition without exact query and consumer evidence.
