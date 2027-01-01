# EL19A VVT investigation — ICR0A capture discriminator (2026-12-31)

## Scope and pinned source identity

Bounded continuation of OPEN `WO90375`. This note reuses the pinned stock target and existing capture traces; it does not repeat the timer/interrupt census or claim global capture-source completeness.

- ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N.
- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Annotated LST: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`.
- LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

Primary reused evidence:
- `EVIDENCE/EL19A_QUERY_RAM_PRODUCER_TRACE_V8.md`
- `EVIDENCE/EL19A_CAPTURE_SAMPLE_FRESHNESS_V12.md`
- `EVIDENCE/EL19A_ATU2_TIMER_WRITER_CENSUS_V9.md`
- `EVIDENCE/EL19A_ATU_IPR_LIFECYCLE_V15.md`
- `CONTROL/WO90228.md` (Checkpoint V8 PID-0C scale)
- `EVIDENCE/EL19A_DTC_SIGNAL_ACTUATOR_ENDPOINT_PATHS_V1.tsv`
- `EVIDENCE/EL19A_DTC_SCALAR_ENDPOINTS_V1.tsv`

## 1. ICR0A input-capture configuration

The target configures ATU-II channel 0 as follows:

| PC | Target register / operand | Value or effect |
|---|---|---|
| `0x243BA` | TCNT0 | Counter initialized to zero. |
| `0x243CA` | TIOR0 (`FFFFF42A`) | `0x02`: falling-edge capture to ICR0A. |
| `0x243D6` | TIER0 (`FFFFF42E`) | `0x0001`: ICF0A interrupt enabled. |
| `0x028E8`, `0x0B8708` | PSCR1 (`FFFFF404`) | `0x1F`: Pφ/32 divider. |
| `0x02996`, `0x0B870C` | TSTR1 | `0x0B`: STR0 set; TCNT0 starts. |
| `0x0246CC` | TSTR1 | `0x73`: also leaves STR0 set. |
| `0x02598` | PAIOR | `0x7E7E`: PA0 direction bit is clear (input). |

The SH7058 hardware manual maps PA0 to TI0A, the channel-0 capture input. Thus a falling edge presented to the MCU's PA0/TI0A input latches the channel-0 counter into ICR0A.

This establishes the MCU-side capture configuration only. The runtime φ clock frequency, fitted MCU package, ECU PCB net and vehicle-harness source are not established by these instructions. Pφ/32 alone is not a time-unit conversion.

## 2. Captured signal is used in an engine-speed calculation

The active `INT_ATU02_ICI0A` handler contains the following path:

1. At `0x268B2`, read the 32-bit ICR0A register at `FFFFF434`.
2. At `0x268BA`, store that captured value to `FFFF14E0`.
3. At `0x268E0`, call `sub_2088C`, which invokes `sub_257AC` and `sub_25804`.

The `sub_257AC` branch subtracts the previous sample `FFFF8650` from current `FFFF14E0`, applies unsigned-wrap correction, shifts right five, and writes the result to `FFFF85E4`. Its `FFFF1E64.bit0` early-return gate and `FFFF20C4` invalid-marker path remain material.

When `FFFF99E9.bit3` permits the calculation, `sub_34476` uses `sub_21BE4` to calculate `0x02DC6C00` (48,000,000) divided by `FFFF85E4`, clamps the result to UWORD, and stores it at `FFFF8596`. If the gate is clear, it stores the invalid sentinel.

The downstream RPM chain transforms `FFFF8596` into `FFFF85DA`. The target OBD Mode 01 PID 0C handler multiplies `FFFF85DA` by 50 in SAE 0.25-RPM/LSB response encoding. This independently establishes `FFFF85DA` as 12.5 engine-RPM per count (and the periodic `FFFF85B2` mirror inherits that domain). See `CONTROL/WO90228.md`, Checkpoint V8.

**Interpretation:** ICR0A is not merely an unidentified timer event: its delta feeds the target's engine-speed calculation. Functionally, this is strongly consistent with the crankshaft POS / CKP speed pickup. It is not yet a physical identification of the external sensor, because the PCB connection from PA0/TI0A to the ECM harness has not been traced. Do not label the signal CKP/POS as a proven pin mapping yet.

## 3. The second delta path does not establish cam-phase feedback

`sub_25804` uses the same current sample `FFFF14E0` but a separate previous-sample cell `FFFF8654`. It computes a shifted delta into `FFFF1C64`, with its own validity gate and invalid marker.

That value then enters `loc_347C4`, is normalized using ROM byte `0x8A0A` and constant `0x00B71B00`, and is written into `FFFF1990+0x2D0` and `FFFF85EA`. The periodic snapshot produces `FFFF85C2`; `sub_3964C` floors it and writes `FFFF196C`. Five indirect lookup callsites use `FFFF196C` as a Y query, including table `0x11FC4` with axes `0x128AE` / `0x129EE`.

No demonstrated cam-angle target, measured phase, phase-error calculation or phaser command appears in this downstream path. Its exact physical quantity remains unresolved.

There is also an interrupt-freshness caveat: `INT_ATU12_IMI1AE` calls `sub_2088C` without the explicit fresh ICR0A-to-`FFFF14E0` store found in `INT_ATU02_ICI0A`. The configured priority lifecycle allows the priority-10 INT_ATU12 handler to preempt priority-8 INT_ATU02 under one mode; actual interleaving and runtime priority state are not globally proven. This does not change the lineage, but it limits assumptions about sample freshness and same-event pairing.

## 4. P0335/P0340 diagnostics are a separate lead, not yet a sensor-pin join

The DTC crosswalk assigns the cam/crank monitor families to separate slots:

- P0340: slots 56–58 (`FFFFA11C`, `FFFFA11F`, `FFFFA122`).
- P0335: slots 59–61 (`FFFFA125`, `FFFFA128`, `FFFFA12B`).

The trip paths include `sub_84FB2`, `sub_85190` and `sub_8531E`, with threshold/status checks and calls to `sub_71F74`. The bounded monitor code inspected here works from monitor counters, snapshot fields and state flags (including `FFFF2150+0xAAE), `FFFF859F` and copied `FFFF85xx` fields); it does not directly read `FFFF14E0`, `FFFF85E4` or `FFFF1C64` at the inspected trip points.

This is not proof that the DTC subsystem is independent of the capture path: its monitor inputs may be populated upstream through indirect state. The source-side relationship still needs to be established. The separate P0340 and P0335 populations make this the best software discriminator for locating a distinct PHASE input after the speed/capture path has been bounded.

## 5. External MR18DE connector reference and the missing physical join

MR18DE service information distinguishes:
- POS / crankshaft-position signal at ECM terminal 61;
- PHASE / camshaft-position signal at ECM terminal 65;
- intake VTC solenoid command at ECM terminal 73.

These are external harness reference points, not EL19A MCU address or pin assignments. The target MCU-side candidates currently established are:
- PA0/TI0A input capture: likely speed/POS function from its target RPM calculation.
- PB5/TO7B: configured and driven as a real Channel 7B PWM output in the separate BFR7B trace; not connected to the A342/A382 outputs by current operand-level evidence.

No board schematic or PCB continuity evidence presently maps MCU PA0/TI0A to ECM terminal 61 or 65, or PB5/TO7B to terminal 73. The actual fitted package and board revision are also unverified. Therefore the external terminal references cannot be used to assign either internal MCU signal yet.

## 6. Result and next bounded action

**Result:** the ICR0A path is an engine-speed-producing capture path and is a strong crank/POS candidate. It is not currently the demonstrated intake-cam PHASE feedback path. Neither `FFFF85E4` nor `FFFF1C64` has been shown to feed a closed-loop cam-position controller. This narrows the VVT search rather than closing it.

**Next software step:** trace the upstream producers of the P0340-specific monitor inputs and compare them against the P0335-specific inputs, starting from the slot-56/57/58 trip branches and their first consequential state fields. Resolve whether a separate GPIO/interrupt/capture edge updates the PHASE monitor. Do not repeat the ICR0A arithmetic or the already-closed `FFFF857A` producer trace.

**Next physical discriminator:** obtain the exact ECU hardware part/board number or a schematic/clear PCB view sufficient to follow MCU PA0/TI0A, PB5/TO7B, and the external connector nets. The service-manual terminal numbers alone do not bridge those nets.

## Change boundary

Record-only evidence. No ROM, LST, A2L, XML/XDF, calibration value, scanner/tool, closed work order, or WO90375 metadata was modified. WO90375 remains OPEN.
