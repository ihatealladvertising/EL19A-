# EL19A fuel corridor refinement — Z09 to Z11

**Date:** 2026-12-29  
**Disposition:** RECORD_ONLY / structural and pathway overlay  
**Target:** `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**Zone boundaries preserved:** Z09 `0x04A784–0x04B498`; Z10 `0x04B498–0x052B6E`; Z11 `0x052B6E–0x05D2AC`.

## 1. Refined corridor model

The corridor is best represented as five connected but distinct pathways:

```text
base air/fuel calculation
    → Z09 four-channel duration generation
    → Z10 corrections and pulsewidth shaping
    → Z11 per-channel baseline/delta shaping
    → Z09/Z11 timer-channel handoff
```

The high-ECT, cranking, injector-latency, and transient paths must not be merged merely because they converge on fuel pulsewidth state.

## 2. Refined zone overlay

### Z09 — four-channel duration and timer handoff

Z09 is the compact endpoint-oriented section. Its established role is four-channel fuel-duration calculation and handoff into ATU-II timer/channel machinery. The `sub_4A784 → sub_4A876 → sub_28794` path stages channel-specific values at `FFFF1276+2×channel` before the timer service.

This zone should be treated as the pulsewidth-to-channel boundary, not as the owner of every upstream fuel correction.

### Z10 — correction, enrichment, cranking, and injector latency

Z10 contains several distinct correction families:

- **High-ECT enrichment:** `0x0EA90` multiplied by the `0x09B1E` load/RPM weighting map, then smoothed by `0x09272` and capped by `0x0950A` before `FFFF12FA → FFFF1C9E → FFFF1C9A`.
- **Equivalence-ratio fallback:** `0x092F2` is a Q14 unity constant in the `FFFF1C9C` branch; it is not the enrichment curve itself.
- **Cranking fade:** `0x09276` decrements the cranking fade accumulator at `FFFF1054+0x2CC` in a separate after-start path.
- **Injector latency:** `0x08578` and `0x08E64` form the voltage-dependent latency word at `FFFF1D6E`.

### Z11 — per-channel shaping and final timer-facing state

Z11 should remain a separate shaping layer. It contains per-channel baseline/delta generation and mixed timer/channel logic. The corridor register records Z11 as the first zone where shared fuel state becomes channel-specific, but does not infer a physical injector electrical model beyond the observed software writes and timer handoff.

## 3. Pathway details

### FC-FUEL-01 — base fuel duration

The base fuel path produces a pulsewidth quantity that is subsequently adjusted by correction and shaping stages. The target-proven K constant at `0x08B83` participates in forward MAF→TP and reverse TP→airmass calculations, while `0x094EE` and `0x08A0A` are paired constants in those formulas. These are upstream air/fuel normalization objects and should not be confused with high-ECT enrichment.

### FC-ECT-01 — high-ECT enrichment

```text
ECT query FFFF84B8
    → 0x0EA90 high-ECT enrichment curve
    × 0x09B1E 4×4 load/RPM weight map
    → slew limit 0x09272
    → cap 0x0950A
    → FFFF12FA
    → FFFF1C9E → FFFF1C9A
    → sub_5425C final fuel PW
```

The weighting-map axes are target-backed: RPM query `FFFF85A4` against `0x0E062`, load query `FFFF849A` against `0x0E066`. `0x09272` is a UWORD step limit; `0x0950A` is a Q14-style cap offset.

### FC-Q14-01 — equivalence-ratio fallback

`0x092F2 = 0x4000` is a target-verified Q14 unity constant used to form the `FFFF1C9C` factor before the `FFFF1C9E × FFFF1C9C → FFFF1C9A` stage. Its pathway is distinct from the high-ECT enrichment curve.

### FC-CRANK-01 — cranking fade

`0x09276` is read by the cranking/after-start branch and subtracts the established per-cycle step from `FFFF1054+0x2CC`. It belongs to startup fuel lifecycle, not normal warm-running enrichment.

### FC-INJ-01 — injector latency and battery compensation

```text
FFFF84D4+0x56 / FFFF852A battery snapshot
    → voltage delta against 175 (14.0 V at 0.08 V/LSB)
    × 0x08578 slope
    + 0x08E64 base latency
    → FFFF1D6E
    → pulsewidth adders at 0x47946 / 0x479B6
    → FFFF1598 and related snapshots
```

The formula is target-closed, but the conversion from raw timer counts to milliseconds remains open.

### FC-CH-01 — per-channel shaping

Z11 and the Z09/Z11 boundary apply per-channel shaping and place channel-specific values into `FFFF1276+2×channel` before `sub_28794` and ATU-II timer service. This is the proper location for future cylinder/channel differentiation work.

## 4. Architectural conclusions

1. Z09 is an endpoint/timer-handoff zone, not the owner of the entire fuel strategy.
2. Z10 is heterogeneous and should be split by pathway, not by proximity alone.
3. Z11 is the channelization/shaping layer.
4. Injector latency is a pulsewidth adder path, not an enrichment table.
5. Structural convergence on `FFFF1C9A` does not make the upstream tables interchangeable.

## 5. Next bounded discriminators

- Trace `FFFF1C9A` into `sub_5425C` and separate shared pulsewidth from per-channel additions.
- Close the raw timer-count timebase after `FFFF1D6E`.
- Record the exact four channel writes at `FFFF1276+2×channel` and their timer consumers.
- Keep transient wall-wetting tables separate from FC-ECT-01 until their query and consumer contracts are closed.

## 6. Non-changes

No ROM bytes, listing, calibration XML/XDF, axis/scaling, zone boundary, or work-order lifecycle was changed. The overlay refines the cartography only.
