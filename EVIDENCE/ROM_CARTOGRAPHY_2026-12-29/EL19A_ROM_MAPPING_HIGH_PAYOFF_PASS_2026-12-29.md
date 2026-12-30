# EL19A high-payoff ROM mapping pass

**Date:** 2026-12-29  
**Disposition:** RECORD_ONLY / bounded pathway closure  
**Target:** `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**Scope:** ignition query/endpoint closure, Z14→Z13 state handoff, and Z10 fuel-cohort separation.

## 1. Ignition maps: query and endpoint closure

The three 16×16 UBYTE surfaces share the target-supported operating axes:

- X axis: ROM `0x0E4AC`, 16 points; queried from the transformed load snapshot path associated with `FFFF849A` / `FFFF84A4`.
- Y axis: ROM `0x0E4BC`, 16 points; stored UBYTE values are used with the established ×4 reader shift.
- Map selection: `loc_472DC`; the cold map can be selected alone or blended with the warm map; warm selection distinguishes `0x09C2E` and `0x09DAE` through `FFFF1D7D.bit7`.
- Lookup payload: low seven bits of the sampled UBYTE. Bit 7 is carried as a separate state/selector marker and is not part of the interpolated numeric payload.

The bounded normal path is:

```text
0x09B2E / 0x09C2E / 0x09DAE
    → loc_472DC / 0x23254 interpolation
    → FFFF1324/FFFF1325
    → sub_4410E low-7-bit correction → FFFF1D13
    → sub_44E74 / sub_45114 → FFFF14BC / FFFF1D4C
    → block copy FFFF1D12 → FFFF1CA8
    → copied state FFFF1CE2
    → bounded correction at FFFF1088
    → state-dependent composition at FFFF1992
    → FFFF85CB / Timer11 scheduling path
```

The `0x0A0F2` lookup is a conditional ceiling on the `FFFF1088` component. It is queried with `FFFF85D1` and `min(2 × FFFF84A4, 255)`, centered around `0x80`; it must not be represented as the total ignition advance limit. The target evidence still does not prove the physical degree conversion of the three map payloads, so they remain raw/provisional in calibration definitions.

## 2. Z14 → Z13 state handoff

The immediate transfer is closed at the instruction level:

```text
Z14 sub_644B2
    U16[r3 + 0x784] → U16[FFFF8E22]

Z13 sub_5FA70
    U16[FFFF8E22] → U16[FFFF2150 + 0x784]
    → subsequent bounded arithmetic and lookup work
```

This proves a shared state-record edge and prevents the `FFFF8E22` read from being treated as an isolated Z13 input. The caller-provided `r3` base and the physical meaning of `r3+0x784` remain open. No VVT/VTC or sensor label is assigned.

## 3. Z10 fuel cohort separation

The previous mixed Z10 cohort can now be split into four distinct pathway classes.

### 3.1 High-ECT enrichment path — `0x0EA90` / `0x0E062` / `0x0E066`

This is the strongest fuel-control pathway currently available:

```text
ECT query FFFF84B8 → 0x0EA90 high-ECT enrichment curve
    × 0x09B1E 4×4 load/RPM weighting map
    → slew limit 0x09272
    → ceiling 0x0950A
    → FFFF12FA
    → FFFF1C9E → FFFF1C9A
    → sub_5425C final fuel pulsewidth
```

The weighting-map axes are target-backed: RPM query `FFFF85A4` against `0x0E062`, and load query `FFFF849A` against `0x0E066`. `0x09272` is a UWORD step limit, not an enrichment magnitude. `0x0950A` is a Q14-style combined enrichment ceiling offset, not a generic fuel scalar.

### 3.2 Base target-equivalence fallback — `0x092F2`

`0x092F2` is a target-verified Q14 unity constant (`0x4000 = 1.0000`) used in the `FFFF1C9C` branch before multiplication into `FFFF1C9A` and final pulsewidth. It belongs to the fuel-equivalence-ratio/fallback branch, not the high-ECT table itself.

### 3.3 Cranking fade — `0x09276`

`0x09276` is read in the cranking path and decrements the cranking fade accumulator at `FFFF1054+0x2CC` by the established per-cycle step. It must remain separate from warm-running enrichment and injector latency.

### 3.4 Injector latency / battery correction — `0x08578` and `0x08E64`

These two scalars form a closed pulsewidth-shaping path:

```text
battery snapshot FFFF852A / FFFF84D4+0x56
    + 0x08578 voltage-slope factor
    + 0x08E64 14.0 V base latency
    → FFFF1D6E
    → injector pulsewidth adders at 0x47946 / 0x479B6
    → FFFF1598 and related snapshots
```

The coefficients are target-read and the formula is closed, but the final timer-count-to-time conversion remains unresolved. These are injector-latency controls, not fuel-map enrichment controls.

## 4. Highest-value remaining discriminators

1. Record the exact X/Y query transforms for the ignition surfaces in the pathway register, including the query instruction windows and the load snapshot shift.
2. Follow the caller setup for `sub_644B2` until the source at `r3+0x784` is identified structurally.
3. Trace `FFFF1C9C` upstream and downstream to distinguish the Q14 fallback branch from any normal target-equivalence correction.
4. Close the injector latency timebase by locating the pulsewidth/timer conversion constant used after `FFFF1D6E`.

## 5. Non-changes

No calibration XML/XDF, ROM byte, listing, axis definition, zone boundary, or work-order status was changed. The conclusions above refine the pathway atlas and retain raw/provisional status where physical units remain unproven.
