# EL19A Z07–Z11 Engine-Control Consumer Graph

This graph connects the already mapped engine-control zones from feedback state through ignition and fuel shaping to channelized timer handoff. It is a structural map: physical names remain provisional where the target ROM does not independently prove them.

## Executive path

```text
Z07 feedback/state routines
        │
        ├── operating-state and correction states ──► Z08 ignition calculations
        │                                             │
        │                                             └── spark result / limits
        │
        └── temperature, load, idle, start-up states ─► Z10 fuel shaping
                                                      │
                                                      └── common duration corrections
                                                               │
                                                               ▼
                                                        Z11 channel shaping
                                                               │
                                                               ▼
                                                        Z09 timer handoff
```

## Pathway register

| ID | Source | Producer / zone | Transformation | Consumer / destination | Status |
|---|---|---|---|---|---|
| EC-01 | Knock and related feedback state | Z07 | State update and gating; exact correction polarity remains to be confirmed | Z08 ignition calculation corridor | Structural path supported; physical semantics provisional |
| EC-02 | Idle/start-up state | Z07 | Operating-mode qualification and state-dependent correction | Z08 and Z10 mode gates | Structural path supported |
| EC-03 | Coolant-derived state | Z07/Z10 | Temperature-dependent correction or enrichment selection | Z10 fuel shaping | Structural path supported; exact table identity requires query tracing |
| EC-04 | Load/airflow-conditioned state | Z06/Z10 | Scaling, interpolation, correction, or limit operation | Z08 ignition and Z10 fuel shaping | Cross-zone relationship supported; sensor label remains provisional |
| EC-05 | Ignition axes and correction inputs | Z08 | Table query, scaling, clamp/interpolation, and spark correction/limiting | Final ignition result within Z08 | Strong function evidence; individual table semantics need query contracts |
| EC-06 | Cranking enrichment state | Z10 | Start-up-specific duration correction and gating | Z11 per-channel fuel shaping | Strong structural evidence |
| EC-07 | Coolant/enrichment correction | Z10 | Common fuel-duration shaping, likely mode/temperature gated | Z11 common input path | Strong structural evidence; coefficient roles need operand-level confirmation |
| EC-08 | Latency/dead-time correction | Z10 | Additive or bounded duration adjustment | Z11 and/or Z09 handoff | Structural path supported; exact insertion point to verify |
| EC-09 | Common shaped fuel duration | Z10 | Shared correction result distributed to channels | Z11 channel-specific stage | Strong structural evidence |
| EC-10 | Channel identity / per-channel state | Z11 | Channel-specific shaping and selection | Z09 four-channel timer handoff | Strong structural evidence |
| EC-11 | Final per-channel duration | Z11 | Final arithmetic/limits before output transfer | Z09 channelized timer/output bridge | Strong structural evidence |
| EC-12 | Channelized duration/timing values | Z09 | Timer register preparation and handoff | Hardware-facing output service | Strong structural evidence |

## Calibration-facing interpretation

The most important architectural distinction is between three kinds of values:

1. **Common engine corrections**: states and corrections produced before channelization, primarily in Z07 and Z10.
2. **Ignition-specific results**: Z08 outputs that require their own axis and limit analysis and should not be merged with fuel duration logic.
3. **Channel-specific results**: Z11 values that may reflect cylinder/channel routing or per-channel compensation rather than independent global calibration tables.

This means a ROM candidate should not be promoted to a tuneable table merely because it is referenced in Z10 or Z11. It must also be shown to have a stable query contract, meaningful axes, and a downstream effect on the final duration or ignition result.

## Highest-payoff follow-up traces

### 1. Trace Z07 state writers into Z08/Z10 readers

For each state written in Z07, record the first consumer, gating condition, arithmetic operation, and whether the state is retained across cycles. This will separate transient feedback, mode flags, and persistent corrections.

### 2. Recover Z08 table query contracts

For each ignition lookup, capture source axes, scaling, interpolation/clamping, output units or scale, and final use. The key question is whether a ROM object is a base ignition table, a correction surface, a limit, or a fallback value.

### 3. Separate Z10 common corrections from Z11 channel shaping

The highest-value fuel trace is the exact boundary where a shared duration becomes channelized. Any correction applied before that boundary is a candidate for global calibration; any correction after it may be channel-specific, routing-related, or actuator compensation.

### 4. Close the Z11 → Z09 output contract

Confirm the final value representation, clamping, timer conversion, and channel order at the handoff. This is the last step needed to connect a candidate fuel table to a hardware-facing event.

## Current confidence and limits

The zone-level and direction-of-flow conclusions are strong. The main unresolved questions are the exact RAM addresses at each state edge, the operand-level polarity of individual corrections, and the physical identity of several conditioned signals. Those should be resolved by writer/reader tracing rather than by naming routines from neighboring subsystem terminology.
