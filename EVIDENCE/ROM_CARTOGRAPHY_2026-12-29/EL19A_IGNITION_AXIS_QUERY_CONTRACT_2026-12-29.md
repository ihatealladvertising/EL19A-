# EL19A ignition axis/query contract

**Date:** 2026-12-29  
**Disposition:** RECORD_ONLY / calibration-path refinement  
**Target:** `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**Scope:** `0x09B2E`, `0x09C2E`, and `0x09DAE` 16×16 ignition surfaces.

## 1. Result

The ignition family has a target-backed shared axis contract and a bounded reader/consumer path. The three surfaces are distinct 256-byte UBYTE objects, but they share the same axis vectors and common lookup machinery.

| Field | Established contract |
|---|---|
| Map objects | `0x09B2E`, `0x09C2E`, `0x09DAE` |
| Geometry | 16×16, UBYTE, big-endian/not applicable at byte width |
| X axis vector | ROM `0x0E4AC`, 16 points |
| Y axis vector | ROM `0x0E4BC`, 16 points |
| X query family | Transformed load snapshot path associated with `FFFF849A` / `FFFF84A4` |
| Y query family | Runtime speed/load-domain query using the target reader’s ×4 shift contract |
| Selector | `loc_472DC`; warm map selection uses `FFFF1D7D.bit7`; cold map is blended or selected under coolant conditions |
| Cell reader | Common four-corner interpolation at `0x23254` |
| Payload | Low seven bits of sampled UBYTE |
| Status | Bit 7 is propagated separately and is not part of the numeric interpolation |
| Downstream | `FFFF1324/1325` → `FFFF1D13` / correction state → `FFFF1992` → `FFFF85CB` / Timer11 path |

## 2. Query and selection flow

```text
load / runtime state
    → transformed query values
    → shared axis vectors 0x0E4AC / 0x0E4BC
    → loc_472DC map selection and coolant blend
    → 0x23254 four-corner reader
    → low-7-bit numeric result + separate bit-7 state
    → FFFF1324 / FFFF1325
```

The warm branch selects between `0x09C2E` and `0x09DAE` using `FFFF1D7D.bit7`. The cold surface at `0x09B2E` participates in the cold/warm transition according to the coolant thresholds at ROM `0x8F09/0x8F0A`. This establishes a map-family selection and blend mechanism; it does not independently prove the physical fuel-grade labels of the two warm surfaces.

## 3. Cell and payload mechanics

The common reader operates on four neighboring UBYTE corners. Each corner contributes its low seven bits to the numeric interpolation. The `0x80` marker is handled as a separate flag path from the reference corner and is preserved by the map caller during the coolant blend.

Therefore the calibration object should remain raw UBYTE for the numeric payload. The evidence does not justify treating the stored byte as a signed degree value or applying an unconditional `x-64` conversion. The separate status bit must not be folded into the numeric magnitude.

## 4. Axis orientation status

The axis vectors and query families are established. The reader’s four-corner operation is established. The remaining orientation item is narrower: the exact low/high index ordering as presented by the calibration editor must be retained with the stored vector ordering from `0x0E4AC` and `0x0E4BC`, rather than inferred from a donor display convention.

Recommended editor representation at this stage:

- X: the 16 values stored at `0x0E4AC`, in target storage order;
- Y: the 16 values stored at `0x0E4BC`, in target storage order, preserving the ×4 reader contract;
- map payload: raw UBYTE, target storage order;
- conversion: none beyond the already established axis/query transforms;
- status-bit behavior: documented in the description, not embedded in the numeric scaling.

## 5. Endpoint path

The selected map result does not directly equal final spark advance. The bounded normal path is:

```text
map result → FFFF1324
    → low7 mask and correction against FFFF85A5
    → FFFF1D13
    → FFFF14BC / FFFF1D4C state selection
    → FFFF1CE2 through block-copy alias
    → FFFF1088 bounded correction
    → FFFF1992 state-dependent composition
    → FFFF85CB and Timer11 scheduling
```

The conditional `0x0A0F2` lookup bounds the `FFFF1088` component. It is not a universal ceiling on total ignition advance. The final timer-coordinate conversion remains a separate endpoint question.

## 6. Open questions and next discriminator

- Confirm the exact instruction window that computes each runtime query index and its clamp behavior.
- Confirm the editor-facing row/column orientation against stored vector order, not donor conventions.
- Close the final `FFFF1992` to Timer11 conversion constant and unit/timebase.
- Keep physical spark-degree scaling unpromoted until target arithmetic proves it.

## 7. Non-changes

No ROM bytes, calibration XML/XDF, axis payload, zone boundary, or work-order lifecycle was changed. This report refines the pathway contract only.
