# EL19A Z13 sub_22F80 interpolation contract and prior-state query source — V18

Date: 2026-12-27  
Disposition: RECORD_ONLY / bounded target-LST trace of the sub_22F80 wrapper, its axis/fraction/interpolation helpers, and the query producer feeding the V17 FFFF9072 state. No ROM, LST, calibration definitions, XML/XDF, A2L, scalings, scanner/tool source, zone boundaries or work-order lifecycle changed.

**Target:** Nissan VERSA `f501.bin`, 1 MiB, FID `8CMCKRN5`, SH7058 / SH705822N.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Result

The V17 edge `sub_22F80 -> U16[FFFF9072]` is now characterized mechanically:

- `sub_22F80` is a **generic one-dimensional UWORD-axis / UWORD-value-vector interpolator wrapper**, not a physical-signal-specific routine.
- The call at `0x623AA` pairs breakpoint axis `0x0F982` with value vector `0x1061C`; both are traversed as 16 UWORD entries at two-byte stride (selected offset range `0x00–0x1E`).
- Its query is the UWORD in `r6`, produced by the immediately preceding arithmetic and conditional `sub_21BE4` divide path described below.
- The wrapper returns the interpolated UWORD in `r0`; the caller stores it at `U16[FFFF9072]` at `0x623B0`.
- `FFFF9072` has both a same-pass consumer in the later Z13 arithmetic block and the previously established end-of-pass handoff `FFFF9072 << 1 -> FFFF8E28`.

This establishes lookup geometry and computation flow. It does **not** establish the physical name, unit, or calibration role of either ROM object or the resulting RAM word.

## 2. Wrapper contract: `sub_22F80`

Entry and transfer window: `0x22F80–0x22FA0`.

The routine:
1. Saves `pr` and the incoming `r4` pointer.
2. Copies incoming `r5` to `r0`, and zero-extends incoming `r6` into `r5`.
3. Calls `sub_2340C` with the axis base in `r0`, the UWORD query in `r5`, and the initial last-entry offset `r4 = 0x1E` (set in the call delay slot).
4. Restores the saved value-vector base into `r6`. The selected axis offset remains in `r4`; `r5` contains the interval fraction returned by `sub_2340C`.
5. Loads the adjacent value-vector words at `[value_base + r4]` and `[value_base + r4 + 2]`.
6. Places the lower endpoint in `r0`, the upper endpoint in `r2`, and the fraction in `r3`, then tail-calls `sub_231C8`.

The caller's `r12 = FFFF34B3` is not consumed by this wrapper; the caller uses it after the lookup for separate state reads.

## 3. Axis search and fraction construction: `sub_2340C` / `sub_23700`

`sub_2340C` begins at `0x2340C` and walks the UWORD axis backwards from byte offset `0x1E`, decrementing the selected offset by two bytes until it finds the interval containing the query or reaches a boundary.

Observed behavior:
- Exact breakpoint match returns that breakpoint's offset with a zero fraction.
- For an interior interval, it forms `(query - lower_breakpoint) << 16`, forms the adjacent breakpoint difference `upper - lower`, and calls `sub_23700` to divide the fixed-point numerator by that difference.
- A query below the lowest breakpoint reaches offset zero with zero fraction.
- A query above the highest breakpoint returns the last offset (`0x1E`) with zero fraction.
- A zero interval width makes `sub_23700` return zero through its divisor-zero path.

`sub_23700` is a 32-step unsigned `DIV1` quotient helper. Its caller supplies the positive adjacent-breakpoint difference as divisor and the shifted query displacement as numerator. The resulting fraction is then used by `sub_231C8`; it is a fixed-point interpolation position, not a separately stored axis index.

The 16-entry extent here is established by the initial offset `0x1E`, the two-byte decrement and the word reads. Raw breakpoint values and their physical domain were not extracted in this pass.

## 4. Endpoint interpolation: `sub_231C8`

`sub_231C8` receives:
- `r0`: first endpoint value;
- `r2`: adjacent endpoint value;
- `r3`: fixed-point fraction.

It uses `MUL.L` and the product high word (no rounding) to form the interpolated UWORD. The endpoint-order comparison selects separate ascending/descending arithmetic branches. Preserve the previously recorded caller-orientation caveat: do not assume the descending branch is interchangeable with conventional `A + (B-A)f` interpolation without testing endpoint ordering and exact/boundary cases. This report does not alter the existing RP-007 helper annotation.

## 5. Exact `0x623AA` call binding

The caller setup at `0x623A2–0x623B0` is:

| Register / result | Target value or use |
|---|---|
| `r4` | `0x1061C` — value-vector base |
| `r5` | `0x0F982` — UWORD breakpoint-axis base |
| `r6` | query UWORD; zero-extended in the `jsr` delay slot |
| `r12` | `FFFF34B3` — retained by caller for later accesses, not used by `sub_22F80` |
| `r0` on return | interpolated UWORD |
| destination | `U16[FFFF9072]` at `0x623B0` |

Thus the V17 source should be read as an interpolated value-vector result at `FFFF9072`, not as the raw output of a sensor reader.

## 6. Query provenance immediately upstream of `sub_22F80`

Inside `sub_5FA70`, `GBR = FFFF8E54` (selected at `0x5FA84–0x5FA86`). The callsite query is formed in `0x62318–0x623A0`:

1. `0x62318–0x6231A` loads `U32[FFFF8E10]` into `r5`; it is also staged at `GBR+0xB4`.
2. A nonzero `GBR+0x330` gate permits the following calculation. If the gate is zero, the intermediate `r6` is set to zero.
3. On the gated path, the routine reads `U16[GBR+0x1E]` and calculates a bounded intermediate from:
   - `0x8000 - (U16[GBR+0x1E] >> 1)`;
   - the high word of that value multiplied by `0xA3D7`;
   - the constant `0x2E14`;
   - `U32[FFFF8E10]`;
   - the signed offset `-0x7FFF`.
   The result is accepted only when the signed-positive test at `0x6234A` passes; otherwise `r6` is zero.
4. The current intermediate is staged at `GBR+0xB0`. The routine then tests `U16[FFFF9076]`.
5. If `FFFF9076` is nonzero, the intermediate is shifted right 12 bits, constrained to a UWORD (values above `0xFFFF` take the `0xFFFF` cap), multiplied by `5120`, and passed as `r1` to `sub_21BE4`; `r0` is `U16[FFFF9076]`. The quotient returned by this unsigned-division helper is stored at `U16[FFFF9074]` and becomes the query in `r6`.
6. If `FFFF9076` is zero, the routine does not invoke the divide helper: it stores `0xFFFF` at `FFFF9074` and carries `r6 = 0xFFFFFFFF` into the wrapper. The wrapper zero-extends this to query `0xFFFF`; the axis helper then uses its upper-bound path if that value exceeds the final axis breakpoint.

The zero-`FFFF9076` branch is therefore an explicit sentinel/query path, not evidence that `sub_21BE4` is called with a zero divisor. `sub_21BE4` itself has a divisor-zero error path (sets `U32[FFFF983C] = 0x44E` and returns zero), but the caller's `FFFF9076` check bypasses that path here.

## 7. Same-pass use and previous-pass feedback

The value returned by `sub_22F80` is used beyond simply being retained for the next pass:

- `0x623B0` stores the interpolated UWORD at `FFFF9072`.
- In the later block `0x62BA6–0x62BD0`, `U16[FFFF9072]` is multiplied by another `sub_21BE4` result. The product is shifted/scaled; the resulting word is staged at `FFFF90B4`, then constrained to UBYTE and written to `FFFF2150+0xAFE = FFFF2C4E`.
- That UBYTE is then combined with `U16[GBR+0xD8]` in further scaled arithmetic and stored at `FFFF2150+0x2B8 = FFFF2408`.
- At the end of the routine, `U16[FFFF9072]` is separately zero-extended, shifted left one and stored at `U16[FFFF8E28]` (`0x64400–0x6441A`). This remains the prior-pass input to the V17 `FFFF8E28 -> FFFF8F2E` refresh-candidate path.

These are software staging and calculation fields. No new direct peripheral-register write, timer output, injector/ignition sink or DTC-slot writer was joined to `FFFF9072`, `FFFF90B4`, `FFFF2C4E` or `FFFF2408` in this bounded trace.

## 8. Confidence and open items

- **HIGH:** `sub_22F80` wrapper mechanics; `sub_2340C` UWORD-axis selection; `sub_23700` division role; `sub_231C8` endpoint interpolation role; callsite pair `0x0F982/0x1061C`; return store to `FFFF9072`; same-pass and prior-pass RAM transfers.
- **MEDIUM:** exact algebraic interpretation of the composite query builder and the full fixed-point scale of the `sub_21BE4` result; this pass preserves the observed instruction sequence rather than assigning physical units.
- **OPEN:** physical identity/engineering unit of the `0x0F982` axis, semantic identity of the `0x1061C` value vector, meaning of `FFFF9076`, and ultimate function of the resulting state.
- No direct DTC/actuator endpoint join established. This is a bounded static trace, not proof that no indirect consumer exists elsewhere.

**Disposition:** RECORD_ONLY. No ROM, LST, calibration, XML/XDF, A2L, scaling, tooling, zone boundary or work-order lifecycle changed.
