# EL19A Z17 representative child trace — `sub_A4664`

**Date:** 2027-01-02  
**Workstream:** WO90394 / Master Function Atlas / Z17 diagnostic architecture  
**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## Scope

This is a bounded representative-child trace only. It does not close the Z17 child-to-DTC/slot map, Mode 06 descriptor rows, or DTC record field ownership.

## Representative child: `sub_A4664` (`0x0A4664`)

- GBR base: `FFFF34B3`.
- Reads state from `FFFF34B3`-relative fields, including `FFFF34E8`, `FFFF34FC`, `FFFF3536`, and `FFFF354B`.
- Uses snapshot RAM input `FFFF9860`.
- Uses RAM objects `FFFF84B4`, `FFFF84D4`, `FFFFA324`, `FFFFA378`, `FFFFB4A8`, `FFFFB608`, `FFFF2150`, and `FFFF3628`/`FFFF3A98`/`FFFF371E` in the observed path.
- Calls in the inspected body:
  - `sub_71F74`
  - `sub_9807C`
  - `sub_21BE4`
  - `sub_22434`
  - `sub_22494`
  - `sub_22F80`
  - `sub_22F28`
  - `sub_A6E1C`
  - `sub_A091A`
  - `sub_A0690`
  - `sub_A24EA`

## Boundary

`sub_A4664` is a representative predicate/state routine with multiple outgoing calls and RAM interactions. The exact family assignment, final RAM writes that qualify it into `sub_ABD58`, the corresponding `sub_71F74` record fields, and any DTC slot remain unresolved. No Mode 06 descriptor row was closed by this pass.

No ROM, calibration, A2L, XML/XDF, tool, ECU, or hardware artifact was changed.
