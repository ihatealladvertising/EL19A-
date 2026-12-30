# EL19A ROM cartography V3 — calibration-linked pathways

**Date:** 2026-12-29  
**Disposition:** RECORD_ONLY / cartography refinement  
**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N, 1 MiB  
**Authority:** Existing V2 zone map and the cited pathway/reader evidence; no ROM, listing, calibration definition, or zone boundary was changed.

## 1. Purpose

This pass connects established calibration-table findings to the existing functional-zone map. It distinguishes three classes of ROM object:

- **CONTROL:** a table or scalar participates in a normal engine-control calculation;
- **MONITOR:** a table or scalar participates in qualification, threshold, or diagnostic state;
- **REPORTING:** an object is used to construct or transport a diagnostic/service response.

The classification is about the observed software path. It does not by itself prove physical units, sensor identity, actuator pinout, or a complete tuning effect.

## 2. Atlas model

The working relationship is:

```text
ROM object → reader/query → arithmetic or state transform → RAM/state handoff → consumer or endpoint
```

An object is promoted to a calibration-linked pathway only when the repository contains a target-side address/reference and a bounded reader or consumer relationship. Donor names and shape similarity remain cross-checks, not target proof.

## 3. Established calibration-linked pathways

| Path ID | Class | Zone(s) | ROM object(s) | Reader / transform | RAM or endpoint | Current interpretation | Evidence grade |
|---|---|---|---|---|---|---|---|
| CP-IGN-01 | CONTROL | Z08 → Z01/Z02 | `0x09B2E`, `0x09C2E`, `0x09DAE` | `loc_472DC` selects cold or warm map; common 16×16 interpolation masks payload to 7 bits; coolant blend stages result | `FFFF1324/1325` → `FFFF1D13` → `FFFF14BC` → `FFFF1992` → Timer11 path | Three-map ignition correction family; bit 7 is status/selector, not numeric magnitude | HIGH |
| CP-IGN-02 | CONTROL | Z08 | `0x0A0F2` | Conditional lookup queried by `FFFF85D1` and `2×FFFF84A4`; centered result bounds `FFFF1088` | `FFFF1088` → state-dependent correction at `FFFF1992` | Conditional ceiling on one ignition-correction component; not a total advance ceiling | HIGH |
| CP-IGN-03 | CONTROL | Z07/Z08 | `0x09C2E`, `0x09DAE` | Independent paired lookup computes masked high/regular differential | `FFFF1C79` → bounded correction logic | Separate knock-control differential branch; stock equality does not erase structural activity | HIGH |
| CP-FUEL-01 | CONTROL | Z05 → Z09/Z10 | `0x0FEE0` | Z05 tail initiates transfer-curve lookup consumed by Z06/fuel conditioning | Fuel-duration and correction state; downstream timer handoff | Transfer-curve family is structurally linked to fuel/air conditioning, but exact physical label remains bounded | MEDIUM |
| CP-FUEL-02 | CONTROL | Z10 | `0x09272`, `0x092F2`, `0x0950A`, `0x09276` | High-ECT enrichment, target-AFR, combined fuel/ECT, and cranking-fade candidates occur in bounded Z10 windows | Z10 enrichment/cranking state → Z09/Z11 fuel calculation | Fuel-control cohort; keep enrichment, cranking, and battery/injector-latency candidates separate | MEDIUM |
| CP-ETC-01 | CONTROL | Z14 | `0x0C756`, `0x0C956`, `0x0CB56`, `0x0CD56` | Torque-to-throttle surface family is referenced by Z14 ETC stages | Throttle target/progressivity and ETC state | ETC torque/throttle family; output pin or motor-drive semantics are not inferred | MEDIUM_HIGH |
| CP-ETC-02 | CONTROL | Z07/Z14 | `0x0EDC8`, `0x0EDD8`, `0x0EE08`, `0x0EE28`, `0x0EFC4`, `0x0EFDC` | Idle/start-up coolant and idle-air feedback curves are queried in Z07 windows with Z03 timer/ADC support | Idle-air feedback/state | Idle and start-up control cohort; coolant units and physical input remain open | MEDIUM |
| CP-STATE-01 | CONTROL | Z14 → Z13 | no new ROM object asserted | `sub_644B2` copies U16 source at caller-provided `r3+0x784` to `FFFF8E22`; `sub_5FA70` reads it and stages `FFFF2150+0x784` | `FFFF8E22` → `FFFF2150+0x784` → Z13 arithmetic/lookups | Shared state-record edge; source identity and physical meaning remain unresolved | HIGH mechanics / LOW semantics |
| CP-DTC-01 | MONITOR | Z15 → Z22 | descriptor/static-mask families, including `0x12844` references | Slot-specific writer and gate paths update DTC records; Mode $06 descriptors/report results are downstream formatting structures | `FFFFA074 + 3×slot` and reporting builders | Keep monitor thresholds/qualification separate from normal control tables | HIGH mechanics |
| CP-DIAG-01 | REPORTING | Z20 → Z22 | descriptor roots around `0x163B0`; separate lookup `0x165F0` | Callback/service records and Z21 parser staging; `0x165F0` index/consumer is not closed | `FFFF3BA4` / `FFFF3DBC` and Mode 01/06 builders | Service/diagnostic transport layer; proposed complete service-code map remains unverified | MEDIUM mechanics / LOW semantics |

## 4. Cartography consequences

### 4.1 Control and diagnostic surfaces must remain separate

The DTC atlas, Mode $06 descriptor tables, and reporting builders are now represented as downstream monitor/reporting pathways. Their presence near calibration-like objects does not make them engine-control tables. Conversely, a control table that contributes to a monitor-side state variable should retain its control classification unless the target path shows that it is only a qualification threshold.

### 4.2 Register aliases are part of the map

Direct-reader searches are insufficient when a value remains live in a register or crosses a block-copy boundary. The ignition path demonstrates both cases: `FFFF1324` continues through a retained masked value into `FFFF1D13`, and `FFFF1D4C` reaches the ATU working block through the copy from `FFFF1D12` to `FFFF1CA8`.

### 4.3 Unknown physical meaning does not erase a structural edge

The `FFFF8E22` transfer is a high-confidence producer/consumer edge even though the source behind `r3+0x784` is not identified. It belongs in the atlas with an explicit semantic uncertainty rather than being omitted or assigned a VVT/VTC label.

## 5. Deliberately unclosed edges

- The exact axis/query contracts for Z10 candidates `0x08578` and `0x08E64` remain open.
- The physical identity and units of the Z14 `FFFF84EA` chain remain open.
- Z15–Z17 writer associations do not yet reconstruct every slot’s complete trigger, trip, and clear gates.
- The Z21 parser’s index into `0x165F0` and its downstream consumer remain separate from the `0x163A4/0x163B0` callback structure.
- The source setup for `sub_644B2`’s `r3+0x784` field remains the next high-value discriminator for the Z13/Z14 state path.

## 6. Next bounded work package

1. Build the exact query/axis records for CP-IGN-01 and CP-FUEL-01 from the target listing and current calibration register.
2. Trace the `r3+0x784` source setup into `sub_644B2`, without assigning a physical signal name.
3. Split Z10 enrichment, cranking, and injector-latency candidates into separate pathway rows.
4. Add slot-specific monitor rows only where a writer and gate are both bounded; leave writer-only rows explicitly incomplete.
5. Resolve the Z21 `0x165F0` lookup consumer as a reporting pathway, not a calibration control.

## 7. Non-changes

No ROM bytes, disassembly/listing, calibration XML/XDF, axis/scaling, zone boundary, or work-order lifecycle was changed. This document is a cartography overlay and should not be treated as release validation.
