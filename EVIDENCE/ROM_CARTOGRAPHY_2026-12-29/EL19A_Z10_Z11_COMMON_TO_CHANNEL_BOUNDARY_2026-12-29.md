# EL19A Z10→Z11 Common-to-Channel Boundary

This drill-down closes the highest-value structural boundary in the fuel corridor without assigning unsupported physical meanings to the channel words.

## Closed pathway

```text
Z10 common fuel correction composition
    → shared pulsewidth/correction state
    → Z11 channel-specific shaping or copy
    → FFFF1276 + 2×channel
    → sub_4A876
    → sub_28794
    → ATU-II DCNT8A–D timer/channel service
```

## Channel contract

| Channel index | Software destination | First consumer | Timer association | Interpretation |
|---:|---|---|---|---|
| 0 | `FFFF1276` | `sub_4A876` | DCNT8A | Channelized duration/pulsewidth state |
| 1 | `FFFF1278` | `sub_4A876` | DCNT8B | Channelized duration/pulsewidth state |
| 2 | `FFFF127A` | `sub_4A876` | DCNT8C | Channelized duration/pulsewidth state |
| 3 | `FFFF127C` | `sub_4A876` | DCNT8D | Channelized duration/pulsewidth state |

The `+2×channel` stride and four-channel timer grouping are directly supported. Individual cylinder or physical pin identity is not yet established.

## What is common before channelization

The following are upstream shared-state candidates and should not be treated as four independent maps merely because they eventually reach four channel words:

- base fuel normalization and pulsewidth state;
- high-ECT enrichment through `0x0EA90`, weighted by the `0x09B1E` load/RPM map;
- the `0x09272` slew and `0x0950A` cap stages;
- Q14 equivalence-ratio fallback through `0x092F2`;
- cranking/after-start fade using `0x09276`;
- injector latency/battery compensation through `FFFF1D6E`;
- transient or wall-wetting corrections until their channel contract is independently closed.

The key shared state identified in the existing corridor trace is `FFFF1C9A`; its presence before the channelized words does not prove that every upstream correction is applied identically in every channel.

## What becomes channel-specific

Z11 is the first mapped layer where the common fuel state is converted into channel-specific baseline/delta values or copied into the four-word output structure. The evidence supports channelization and timer reachability, but not yet a separate physical calibration table per channel.

## Timer-facing boundary

`sub_4A876` is the first verified consumer of the channel words. It passes the values into `sub_28794`, which performs the ATU-II channel/timer service associated with DCNT8A–D. This closes software scheduling reachability but not the raw timer-count-to-time conversion or electrical injector timing interpretation.

## Calibration consequence

Candidate tables upstream of the Z10→Z11 boundary should initially be classified as global/common corrections. Candidate objects downstream of that boundary should remain provisional until their write expressions show whether they are:

1. channel-specific corrections,
2. channel routing/copy logic,
3. saturation or safety handling, or
4. timer-format conversion.

This prevents four output words from being mistaken for four independently tuneable fuel maps.

## Remaining discriminators

The next exact trace should capture the write PCs and source expressions for `FFFF1276`, `FFFF1278`, `FFFF127A`, and `FFFF127C`, then follow `sub_4A876` into `sub_28794` far enough to record the timer-register writes. Until that is done, the architectural boundary is closed but the per-channel arithmetic and physical channel mapping remain unresolved.
