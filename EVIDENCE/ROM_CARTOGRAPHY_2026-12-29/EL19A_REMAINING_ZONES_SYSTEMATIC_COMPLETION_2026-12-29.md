# EL19A Remaining Zones: Systematic Completion

This pass completes the functional cartography from Z07 through Z22 using the established zone boundaries and the repository’s existing call-chain, RAM-state, monitor, and protocol evidence. The map is intentionally architectural: it identifies entry paths, state families, consumers, and high-value drill-downs without promoting a physical sensor label unless the target ROM supports it directly.

## Completed zone map

| Zone | ROM span | Best-supported architectural role | Interesting feature / drill-down | Confidence |
|---|---|---|---|---|
| Z07 | `0x03B2B0–0x040000` | Knock, idle, start-up coolant, and idle-air feedback state routines | Feedback state writes and their handoff into the Z08/Z10 calculation corridors deserve priority if calibration-facing constants are needed | Medium |
| Z08 | `0x040000–0x04A784` | Ignition calculation and spark-related lookup/arithmetic corridor | Reconstruct table query contracts and clamp/advance-retard ordering before assigning table semantics | High for function; medium for physical labels |
| Z09 | `0x04A784–0x04B498` | Four-channel fuel-duration/timer handoff | Compact bridge from calculated duration to channelized output; retain as a separate architectural zone | High |
| Z10 | `0x04B498–0x052B6E` | Load, coolant, enrichment, cranking, and latency shaping | Multiple additive/multiplicative shaping stages converge before Z11; this is the best place to separate operating-mode corrections | High for structure |
| Z11 | `0x052B6E–0x05D2AC` | Per-channel fuel shaping and final channel-specific duration preparation | Cross-check channel identity, shared correction inputs, and final consumers against Z09 | High |
| Z12 | `0x05D2AC–0x05FA70` | SCI2/timer/event service | Z17 SCI2 sequence control selects values and passes them back through this service corridor | High |
| Z13 | `0x05FA70–0x0644B2` | Stateful service/calculation dispatcher centered on `sub_5FA70` | Treat as a state machine with ordered side effects, not as one monolithic calculation | Medium |
| Z14 | `0x0644B2–0x070000` | APS/TPS/ETC torque, QH0, gear, and ASCD control | Strong candidate for a control-authority drill-down: input plausibility → torque request/limit → actuator-facing state | High for subsystem grouping |
| Z15 | `0x070000–0x080000` | DTC writer and diagnostic record persistence | Receives qualification decisions from monitor regions; map record layout and writer call contracts | High |
| Z16 | `0x080000–0x090000` | Distributed monitor implementations | Families are spread across the zone; group by RAM outputs and DTC/Mode 06 consumers rather than address alone | Medium |
| Z17 | `0x090000–0x0AE670` | Monitor districts, SCI2 sequence control, DTC qualification, and ordered task orchestration | Largest and most valuable decomposition: SCI2 `sub_9908A`, DTC qualification `sub_ABD58`, ordered runner `sub_A6B30`, and Mode 06 descriptor families | Medium-high after decomposition |
| Z18 | `0x0AE670–0x0AFB1A` | Callback/channel-7 state and output service | Verify whether channel-7 state is consumed by a monitor, communication service, or actuator path | Medium |
| Z19 | `0x0AFB1A–0x0AFE5A` | HCAN1 overrun and mailbox maintenance | Small but protocol-critical housekeeping boundary; preserve separately from the larger HCAN service zones | High |
| Z20 | `0x0AFE5A–0x0B437E` | Service-record dispatcher and HCAN1 transmit request path | Service record selection → payload preparation → HCAN1 transmit request is the key chain | High |
| Z21 | `0x0B437E–0x0B5818` | HCAN1 receive/parser and payload staging | Payload staging is the key bridge; consumers must be followed into diagnostic and state routines | High |
| Z22 | `0x0B5818–0x0C2CC8` | Diagnostic/reporting layer, including Mode 01 and Mode 06 | Dynamic descriptor access hides many monitor consumers; retain descriptor tables and response-format contracts as separate objects | High for service role; medium for individual monitor labels |

## Highest-value drill-downs retained

### Z07 → ignition/fuel state handoffs

Z07 should next be treated as a feedback-state corridor. The useful question is not whether each routine can be given a sensor name, but which state variables are updated, which routines consume them in Z08 and Z10, and whether the update is gated by start-up, idle, knock, or temperature state. This preserves the distinction between measured input, conditioned state, and correction applied to a downstream calculation.

### Z08 → ignition query contracts

Z08 is sufficiently located to support calibration work, but the next refinement should capture each lookup’s input axes, scaling, interpolation/clamp behavior, and output use. A table reference alone is not enough: the same ROM object can be used by separate advance, retard, or limit paths.

### Z10/Z11 → fuel shaping corridor

The Z09–Z11 chain is now best represented as three layers: duration/timer handoff, operating-condition shaping, and per-channel shaping. The remaining high-payoff check is to identify which corrections are common to all channels and which are applied after channel selection. That distinction determines whether a candidate calibration object is global, bank/channel-specific, or merely a channel-routing artifact.

### Z14 → torque authority

Z14 is an interesting control zone because APS/TPS/ETC, QH0, gear, and ASCD logic can all influence the requested or permitted torque. The useful drill-down is an authority graph: raw/plausibility state, requested torque, limiting conditions, actuator command, and diagnostic fallback. Do not collapse these into a single “throttle” function.

### Z17 → monitor architecture

Z17 is no longer best described as a mixed residual block. Its internal architecture is:

1. SCI2 sequence control around `sub_9908A`, including R22 selection and the Z12 serial transaction helper.
2. DTC qualification around `sub_ABD58`, combining static masks, snapshot RAM, and runtime predicates before the shared Z15 writer.
3. Ordered task orchestration around `sub_A6B30`, which gates and executes a collection of monitor/state routines.
4. Monitor families and Mode 06 descriptor handling, including descriptor rows in the `0x16750` neighborhood and associated RAM/ROM threshold structures.
5. Residual routines whose classification should follow their actual RAM outputs and downstream consumers.

This decomposition is the main architectural payoff of the remaining-zone pass. It prevents the largest zone from being treated as one undifferentiated “monitor” area.

### Z20 → Z22 diagnostic/protocol chain

The communications and diagnostic end of the ROM is now a continuous chain:

`HCAN1 receive/parser (Z21) → payload staging → service/reporting dispatch (Z20/Z22) → Mode 01/06 response formatting → HCAN1 transmit request (Z20)`

Z19 remains a separate maintenance island for mailbox and overrun handling. The next detailed work here should focus on response contracts and descriptor-driven access, not on reclassifying every protocol helper.

## Remaining uncertainty

All remaining zones now have an architectural placement. The unresolved work is no longer “where does the zone belong?” but “which state fields and ROM objects are calibration-facing, diagnostic-only, or protocol-only?” The most valuable next refinement is therefore a cross-zone consumer graph for Z07/Z08/Z10/Z11 and a descriptor-to-monitor-to-DTC graph for Z16/Z17/Z22.
