# EL19A three-map ignition input → final timing correction path — 2026-12-28

**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N, 1 MiB, big-endian  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned annotated listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Disposition:** RECORD_ONLY / instruction-level dataflow correction. No ROM, A2L, XML/XDF, calibration payload, axes/scalings, or work-order lifecycle changed. WO90274 remains IN_PROGRESS.

## 1. Correction to the earlier negative conclusion

The earlier consumer-first result was correct only for the *RAM bytes written by* `sub_4410E`: `FFFF108D` and `FFFF108F` have no later direct readers, while `FFFF108E` and `FFFF1D4C` also participate in the separate torque/MBT-conversion and feedback subsystem.

It was incorrect to infer from that result that the three map values never reach final timing. `sub_4410E` retains the masked `FFFF1324` value in a register and uses that register directly to calculate `FFFF1D13`. The RAM byte `FFFF108D` need not have a reader for the original value to continue through the function.

The target listing now establishes a conditional numeric path from the three common ignition surfaces to `FFFF1992`, `FFFF85CB`, and the ATU-II Timer11 scheduler. This supersedes the earlier open-edge conclusion for `FFFF1D13 / FFFF1D4C` in the reviewed normal branch.

## 2. Three-map selection, interpolation, and the two roles of bit 7

`loc_472DC` selects and queries the common 16×16 UBYTE surfaces:

| ROM surface | Working identity |
|---|---|
| `0x09B2E` | Cold ignition trim |
| `0x09C2E` | High-octane ignition trim |
| `0x09DAE` | Regular-fuel ignition trim |

The warm high/regular pointer selection reads `FFFF1D7D.bit7`: set selects `0x09DAE`; clear selects `0x09C2E`. Coolant thresholds are read from ROM `0x8F09/0x8F0A`; the cold surface can be selected alone or blended with the warm surface over the intervening range. The lookup results are staged at `FFFF1324` and `FFFF1325` (base `FFFF1054` + `0x2D0/0x2D1`).

The generic four-corner reader at `0x23254` masks the sampled UBYTE corner values with `0x7F` before interpolation, then separately propagates the `0x80` marker from its reference corner. The three-map caller also preserves/combines this flag during the coolant blend. Therefore:

- The **low seven bits** are the numeric lookup payload.
- **Bit 7** is a separate status/selector signal; it is not part of the interpolated numeric magnitude.

The same staged `FFFF1324.bit7` is consumed by the independent Knock Control callback `loc_42994`, which updates `FFFF1DF3.bit7` and downstream `FFFF1E74.bit7` / `FFFF10F8` selection state. Do not treat that status route as a numeric +1 advance contribution.

## 3. Numeric low-seven-bit path: FFFF1324 → FFFF1D13

At `sub_4410E`:

```
m = U8[FFFF1324] & 0x7F
d = U8[FFFF85A5]
FFFF1D13 = max(m - d, 0)
```

The instructions load the `0x2D0` staging byte, mask `0x7F`, retain the result in a register, and later subtract `U8[FFFF859C+9]` (effective address `FFFF85A5`). A negative result is replaced with zero before the byte is stored at `FFFF1D13`.

`FFFF108D` receives the same masked value, but its lack of later direct readers does not break this path: the calculation of `FFFF1D13` uses the retained register value, not a reload from `FFFF108D`. `FFFF108F` and `FFFF108E` are separate `FFFF1325`-derived outputs and are not the numeric input used by this timing route.

## 4. Mode-dependent correction and copy into the ATU working block

`sub_44E74` tests `FFFF860B.bit3`.

**Normal branch — bit 3 clear.** It reads `FFFF1D13`, `FFFF1D3B`, `FFFF1D1A`, UBYTE `FFFF108C`, UBYTE `FFFF1301`, and UBYTE `FFFF16DA`, then forms and signed-clamps the intermediate written to `FFFF14BC`:

```
R = clamp(
      S8[FFFF1D3B] + U8[FFFF1D13]
      - U8[FFFF1D1A] - 0x40
      - U8[FFFF108C] - U8[FFFF1301]
      + U8[FFFF16DA] - 0x40,
      -128, +127)
FFFF14BC = R
```

**Alternate branch — bit 3 set.** It bypasses `FFFF1D13` and instead uses `FFFF1D38`, `FFFF1D1A`, UBYTE `FFFF1196`, and `FFFF16DA` to form a separate bounded value at `FFFF14BC`. This is not the normal three-map contribution.

`sub_45114` then selects between `FFFF14BC` and the adjacent `FFFF14BD` state. The selection also checks `FFFF99F0.bit6` and `FFFF1000+0x1F`; therefore it is not valid to assume every computed `FFFF14BC` value is always selected. In the normal bit-3-clear route, `FFFF14BC` is the selected result except for the explicit alternate stage/state cases.

At `0x21222–0x21236`, `sub_20DCE` calls the block-copy helper with source `FFFF1D12`, destination `FFFF1CA8`, and length `0x6A`. Because `FFFF1D4C = FFFF1D12+0x3A`, the copy places that selected byte at:

```
FFFF1D4C → copy_longwords_by_size → FFFF1CA8+0x3A = FFFF1CE2
```

This is the missing copy/alias edge that the earlier direct-reader search did not follow.

## 5. Bounded correction: FFFF1CE2 → FFFF1088

The ATU correction routine enters at `0x46BC8` (`calculate_bounded_correction_1088`). It consumes the copied `FFFF1CE2` state in its conditional slew/ramp and bound logic, alongside the independent `FFFF1C79` clamp generated by Knock Control.

The `0x0A0F2` lookup is a separate conditional ceiling on the working `FFFF1088` correction:

- The ROM option `ROM[0x08CD3].bit7` and runtime `FFFF1E68.bit7` must both be set for the lookup call.
- X query is `U8[FFFF85D1]` (effective `FFFF85C4+0x0D`), **not** `FFFF849A`.
- The other query is `min(2 × U8[FFFF84A4], 255)`.
- The result is centered by subtracting `0x80`; the working correction is bounded by the signed result. This is a ceiling on the `FFFF1088` correction component, not proof of an absolute total-engine-advance ceiling.
- The optional `0x0E850` lookup-derived minimum is behind additional independent state gates; it is not an unconditional second ceiling.

The independent paired high/regular lookup in `loc_42994` must also remain distinct. It looks up `0x09C2E` and `0x09DAE` separately, masks each result to seven bits, computes their difference in fixed-point form against `S16[FFFF10F8]`, and emits a signed-adjusted byte at `FFFF1C79`. `calculate_bounded_correction_1088` reads `FFFF1C79` at `0x46BF6` as another clamp input. A supplied stock-table comparison reports the two ROM surfaces are byte-identical in `f501.bin`, so that *differential* is zero in stock even though the branch is structurally active. This does not make the common selected map payload zero.

## 6. State-dependent composition and the FFFF9BC0.bit2 polarity correction

The state calculation begins at `0x46E3E` (`calculate_state_dependent_correction_1992`). It adds the bounded `FFFF1088` correction and signed `FFFFB374[0]` input. The `FFFFB374` addition is in the branch delay slot at `0x46E82`, so it executes on both `FFFF9BC0.bit2` outcomes.

The optional signed `FFFF9B22` term is included on the **bit-2-set** fall-through path, after sign extension and clamping to `[-10, 0]`. When `FFFF9BC0.bit2` is clear, the branch skips that optional block. This is the polarity established by REC-000092 and is repeated here to prevent the opposite reading.

The routine then applies state/temperature-selected slew limits, global bounds `[-12, +127]` (ROM bytes `0x8221=0xF4`, `0x8220=0x7F`), and a further conditional bound involving `FFFF1CE2 - FFFF85DF` plus selected correction terms. It writes `FFFF1992` at `0x470B6`. This remains a state-dependent, rate-limited and bounded sum, not an unconditional map-to-output copy.

## 7. Final command coordinate, PID 0E, and Timer11

In the ordinary branch, `sub_470CC` forms:

```
FFFF85CB = 112 - S8[FFFF1992]
```

Conditional ROM/state branches can add offsets and clamps; the separate `FFFF1E64.bit0` path applies the `0x8435` offset and `0x86F1` ceiling, while `FFFF3628+0x0A.bit3` applies its fixed command override. These overrides must be excluded when testing the unmodified normal-branch sensitivity.

At the Mode 01 PID `0x0E` handler, the code derives the response from `ROM[0x0841D]=112` minus `FFFF85CB`, doubles the signed result for SAE's half-degree-per-bit encoding, clamps the signed byte range, and applies the response bias. Decoded PID advance is therefore:

```
PID_0E_degrees_BTDC =
    clamp(112 - U8[FFFF85CB], -64, +63)
```

Consequently, in the ordinary `sub_470CC` branch and absent overrides:

```
+1 in S8[FFFF1992]
→ -1 in FFFF85CB
→ +1 degree in the decoded PID-0E command coordinate
```

`sub_27720` converts the timing command through the ATU-II scheduling calculation, including the `sub_25D36` tooth/time conversion, and reaches Timer11 programming. The PID/command coordinate establishes the software polarity and display scale; it does **not**, by itself, identify the physical CKP reference tooth, cylinder phase, coil channel, or exact plug firing instant. Those hardware phase/output joins remain open in WO90274.

## 8. Calibration sensitivity and practical limits

A +1 change to the **interpolated low-seven-bit result** increases `FFFF1D13` by one only while `m > U8[FFFF85A5]`. In the normal `FFFF860B.bit3=0` branch it then enters the arithmetic at a +1 coefficient. That does not guarantee a +1 PID degree for every one-cell edit: bilinear interpolation, coolant blend/selection, the zero floor, selected `FFFF14BC/FFFF14BD` state, `FFFF1CE2` slew/bounds, `FFFF1C79`, the `0x0A0F2`/ `0x0E850` limits, the state-dependent terms and final output overrides can absorb or delay the change.

For any future controlled calibration comparison, preserve bit 7 as a separate flag and edit only the low-seven-bit numeric field; never allow an arithmetic carry across bit 7. Do not import donor `−0x40` or degrees scalings into the three tables: the target's own mask, subtractions, mode logic and downstream command mapping are the evidence. No calibration edit is recommended or performed by this record.

## 9. Evidence anchors and remaining work

- `loc_472DC`: map selector, coolant branches, blend logic, and `FFFF1324/1325` staging (`0x472DC–0x4762A`).
- `sub_22CB8 / loc_23254`: low-seven-bit interpolation and separately propagated marker (`0x23254–0x232C0`).
- `sub_4410E`: `FFFF1324 & 0x7F` to `FFFF1D13` via `FFFF85A5` (`0x4410E–0x4415A`).
- `sub_44E74 / sub_45114`: mode branch and selected `FFFF14BC/14BD → FFFF1D4C` (`0x44E74–0x44F00`, `0x45114–0x4515C`).
- `sub_20DCE`: `FFFF1D12 → FFFF1CA8` 0x6A-byte copy (`0x21222–0x21236`).
- `sub_46BC8 / sub_46E3E / sub_470CC`: bounded correction, state-dependent sum, output command (`0x46BC8–0x47182`).
- `loc_42994`: separate status-bit and paired high/regular differential paths (`0x42994–0x42C14`).
- `0xB90F2`: PID 0E signed/half-degree response encoding; `sub_27720`: ATU-II Timer11 scheduler.

**Next bounded work:** quantify which selector and runtime gates are reached for the user's installed `f501_MOD.bin`; compare the three-map low-seven-bit payloads and their bit-7 masks across stock/modified images; then calculate sensitivity with the exact interpolation, floors, and active ceilings. Keep physical CKP phase, dwell, coil-channel assignment, and plug phase as separate open tasks.

**Disposition:** numeric software path to final timing state is ESTABLISHED under the documented branches. Absolute physical spark phase and coil-output identity remain OPEN. No calibration/definition files changed.


## 10. Floor-input provenance and stock-versus-installed range check (2026-12-28)

The subtraction input `FFFF85A5` is not an independently identified coolant value. Its reviewed producer chain is:

```
ADC2 channel 0x1D
  → filtered NTC conversion at 0x0F406
  → FFFF99A5
  → pre-callback snapshot FFFF98EF
  → callback 73 / sub_463E4
  → FFFF1D39
  → end-of-sweep 0x6A copy FFFF1D12 → FFFF1CA8
  → FFFF1CCF (offset +0x27)
  → sub_471D4 copies to FFFF85CD
  → 0x28-byte mirror FFFF85C4 → FFFF859C
  → FFFF85A5 (offset +9)
  → sub_4410E floor input
```

At `sub_471D4`, the actual instruction direction is: read `U8[FFFF1CA8+0x27]` at `0x471DA`, write it to `U8[FFFF85C4+9]` at `0x471DC`, then read back `FFFF85CD` in the RTS delay slot at `0x47224`. It is not a step/slew calculation. ROM `0x84C3` is not the value source for this store. See the additive erratum in `CONTROL/WO65062.md`.

### IAT correction bound

The known `sub_463E4` path uses reference `0x8CF3=90`, gain `0x88BF/0x88C0=77`, divisor `0x280=640`, and an additional threshold/ceiling-related parameter `0x8CF9=100`. With an 8-bit input, the observed pre-cap arithmetic is less than 20 raw counts:

[
((255-90)\times77)/640 < 20
]

The relevant ROM bytes are identical between stock `f501.bin` and installed `f501_MOD.bin`. This is a bound on the traced producer path, not proof that no alternate writer can place a larger value in the copied field. The physical sensor identity/wiring and exact snapshot age remain unresolved.

### Actual low-seven-bit map ranges

Direct stock/installed image comparison gives the following ranges for the three selected surfaces (bit 7 excluded from numeric payload):

| Surface | Stock min–max | Installed `f501_MOD.bin` min–max |
|---|---:|---:|
| `0x09B2E` cold | 46–70 | 46–98 |
| `0x09C2E` high-octane | 46–70 | 46–98 |
| `0x09DAE` regular | 46–70 | 46–98 |

The low-seven-bit map interpolation and coolant blend are convex/limited to the participating map values. Therefore, for the traced producer route, the map payload is always above the known IAT correction bound: the first floor `P=max(M-D,0)` cannot clip that known path to zero. If both ROMs see the same `D` snapshot and no alternate writer changes it, the installed-minus-stock delta passes through the first floor one-for-one:

[
\Delta P = \Delta M
]

This is a conditional first-floor sensitivity result only. It is not a degree conversion and does not bypass the later mode selector, `FFFF14BC/FFFF14BD` selection, `FFFF1CE2` slew/bounds, knock clamp, optional ceilings, state-dependent composition, or final command overrides.

### Freshness and completeness boundary

The `FFFF85C4 → FFFF859C` mirror at `0x20F08` occurs before the callback loop's final `FFFF1D12 → FFFF1CA8` copy at `0x21234`. The latter follows the callback sweep. The subsequent `sub_471D4` timing-side copy consumes the `FFFF1CA8` snapshot, but the exact relative invocation cadence and elapsed age between these blocks are not established. The value should be described as a copied IAT-dependent correction snapshot, not a same-pass live sensor read.

A repository code-search check for `FFFF1D39` found the known producer report and project-state references but did not constitute an exhaustive instruction-level writer census. No global no-alternate-writer claim is made.

**Disposition:** floor-input source and arithmetic range are materially narrowed; first-floor non-clipping is supported for the traced producer path, with writer-completeness and snapshot-age caveats retained. RECORD_ONLY; no calibration or definition changes.
