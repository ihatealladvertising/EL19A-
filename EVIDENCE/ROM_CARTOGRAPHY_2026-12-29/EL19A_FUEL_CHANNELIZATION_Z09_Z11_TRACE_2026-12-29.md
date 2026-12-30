# EL19A fuel channelization trace — Z09/Z11 boundary

**Date:** 2026-12-29  
**Disposition:** RECORD_ONLY / bounded channelization trace  
**Target:** `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N

## 1. Result

The shared fuel state converges on a four-channel output structure at `FFFF1276+2×channel`. The channelized values are then consumed by `sub_4A876` and passed into `sub_28794`, which performs the ATU-II timer/channel service handoff.

```text
shared fuel pulsewidth/correction state
    → sub_4A784 channelization entry
    → per-channel words FFFF1276 + 2×channel
    → sub_4A876
    → sub_28794
    → ATU-II DCNT8A–D timer/channel service
```

This closes the principal architectural boundary between shared fuel corrections in Z10 and channelized actuator scheduling in Z09/Z11. It does not yet prove that every upstream correction is present in every channel word, nor does it close the raw timer-count-to-time conversion.

## 2. Channel register map

| Channel index | Destination word | Structural role | First consumer | Timer-facing service |
|---:|---|---|---|---|
| 0 | `FFFF1276` | channelized fuel-duration/pulsewidth state | `sub_4A876` | `sub_28794` → ATU-II DCNT8A |
| 1 | `FFFF1278` | channelized fuel-duration/pulsewidth state | `sub_4A876` | `sub_28794` → ATU-II DCNT8B |
| 2 | `FFFF127A` | channelized fuel-duration/pulsewidth state | `sub_4A876` | `sub_28794` → ATU-II DCNT8C |
| 3 | `FFFF127C` | channelized fuel-duration/pulsewidth state | `sub_4A876` | `sub_28794` → ATU-II DCNT8D |

The channel numbering follows the observed `+2×channel` word stride and the four-channel ATU-II service grouping. The register records the structural channel mapping; individual injector/cylinder physical pin identity remains outside this trace.

## 3. Shared versus channel-specific work

The following inputs are upstream shared-state candidates and should not be counted as channel-specific merely because they converge at the channel words:

- base fuel normalization and pulsewidth state;
- high-ECT enrichment and its `0x09272` slew / `0x0950A` cap;
- Q14 equivalence-ratio correction through `0x092F2`;
- cranking/after-start fade;
- injector latency/battery correction through `FFFF1D6E`;
- transient and wall-wetting corrections where their channel contract is not yet closed.

The channelization boundary is therefore best represented as:

```text
shared correction composition
    → channel-specific shaping or copy
    → FFFF1276+2×channel
    → timer service
```

No evidence in this bounded pass justifies assigning a separate ROM calibration table to each channel output.

## 4. Timer boundary

`sub_28794` is the first verified timer-facing consumer in the channel path. The service is associated with ATU-II `DCNT8A–D`, but the precise register writes, compare semantics, and count-to-time conversion should remain a follow-up task. The current trace establishes scheduling reachability, not injector electrical timing units.

## 5. Current confidence

- Four-channel word layout: **HIGH**
- Shared-state → channelized-state boundary: **MEDIUM_HIGH**
- First timer-facing consumer: **HIGH**
- Individual channel arithmetic: **MEDIUM / not fully decomposed**
- Physical cylinder/pin mapping: **UNRESOLVED**
- Raw count → time conversion: **UNRESOLVED**

## 6. Next bounded discriminators

1. Extract the exact write PCs and source expressions for `FFFF1276`, `FFFF1278`, `FFFF127A`, and `FFFF127C`.
2. Trace `sub_4A876` into `sub_28794` far enough to record the four timer-register writes.
3. Identify any per-channel correction or saturation after the shared `FFFF1C9A` state.
4. Close the timer period/count conversion without retroactively applying milliseconds to `FFFF1D6E`.

## 7. Non-changes

No ROM bytes, listing, calibration XML/XDF, axis/scaling, zone boundary, or work-order lifecycle was changed.
