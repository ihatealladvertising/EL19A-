# EL19A 0x0F050 — channel-0 reference producer trace (2026-12-29)

**Disposition:** RECORD_ONLY target-side follow-through. This resolves the immediate producer of the shared UWORD input used by the four-channel `0x0F050` weighting path. It refines, but does not change, the provisional functional label.

**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, big-endian, 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.  
**Listing source:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, Library file `file_00000000fc2c820eb592f21d9c27911c`.

## 1. Finding: FFFF1598 is calculated once from channel 0, then reused

The parent sequence at PCs `0x47B16–0x47B28` establishes the execution order:

- `0x47B16`: `bsr sub_478D4`.
- Delay slot `0x47B18`: `mov #0, r4`. The callee therefore receives channel index zero.
- `0x47B1A–0x47B1C`: initializes the following loop with `R14=0`, `R13=4`.
- `0x47B1E–0x47B28`: calls `sub_47988` for channel indices 0, 1, 2 and 3.

The annotated listing contains one direct call to `sub_478D4` (at `0x47B16`), in addition to the function entry itself. Inside the routine, `R7 = 2 × R4`; the final store at `0x47980` targets `FFFF1054 + 0x544 + R7`. Because the direct call passes `R4=0`, this confirmed invocation writes **only UWORD `FFFF1598`**.

Inside the adjusted path of `sub_47988`:

- `0x47A0C` loads base `FFFF1054`.
- `0x47A10` loads displacement `0x544`.
- `0x47A16` reads `U16[FFFF1054+0x544] = U16[FFFF1598]`.
- Only afterward, `0x47A1A` copies the channel offset `R14=2×channel` to the indexed-address register for the channel-specific reads at `0x47A22` and `0x47A26`.

Consequently, each of the four `sub_47988` calls uses the same fixed `FFFF1598` reference. It is **not** reading `FFFF1598+2×channel` as the baseline. The best description is a dynamically calculated **channel-0 reference**, reused by all four channel calculations.

## 2. How sub_478D4 constructs the reference

The producer at `0x478D4–0x47984` uses the channel index supplied in R4. For the confirmed invocation, that index is zero.

### A. Branch-selected preliminary value

Inputs and operations:

- `U16[FFFF1C9A]` is loaded at `0x478DC` and compared with `0x4000` at `0x478FA`.
- `R7=2×channel` is constructed at `0x478DE–0x478E2`.
- `U16[FFFF1C6C+2×channel]` is read at `0x478E8`.
- `U16[FFFF2150+0xE6+2×channel]` is read at `0x478F4`.
- Depending on the branch, `U16[FFFF1C82+2×channel]` is also included, or the routine uses the alternate offset branch selected by `ROM[0x8A87].bit1`.

The register arithmetic reconstructs the preliminary nonnegative term `q_i` as:

```
if U16[FFFF1C9A] > 0x4000 and ROM[0x8A87].bit1 is CLEAR:
    q_i = max(0,
              U16[FFFF1C6C + 2*i]
            + U16[FFFF2236 + 2*i]
            - 0x6400)
else:
    q_i = max(0,
              U16[FFFF1C6C + 2*i]
            + U16[FFFF1C82 + 2*i]
            + U16[FFFF2236 + 2*i]
            - 0xC800)
```

Here `FFFF2236 = FFFF2150 + 0xE6`. The `0xFFFF3800` literal at `0x4792E` is added as a numeric base in the arithmetic; it is not dereferenced as a RAM word. Its signed value is `-0xC800`. Likewise, the `-100` immediate at `0x47918`, shifted left eight, contributes `-0x6400` in the alternate branch.

The exact physical meaning of the RAM operands and the ROM option bit remains unassigned.

### B. Multiply/offset and final fractional correction

After the preliminary term is clamped nonnegative:

- `0x4793E–0x47944` reads `U16[FFFF1054+0x4EC+2*i]`.
- `0x47946` reads `U16[FFFF1D6E]`.
- `0x4794A–0x47954` multiplies the preliminary term by the `+0x4EC` word, extracts the high word of the product, and adds `FFFF1D6E`.
- If the `+0x4EC` word is nonzero, `0x4795A–0x4796E` adds a further signed-like correction derived from `U16[FFFF1C6C+0x22+2*i] - 0x8000`, with an eight-bit fractional shift.
- `0x47970–0x47978` caps the result at `0xFFFF`.
- `0x4797A–0x47980` stores the UWORD into `FFFF1054+0x544+2*i`.

For the actual call, `i=0`, so this produces `U16[FFFF1598]`.

The operation can be summarized structurally as:

```
reference_0 = U16[FFFF1D6E]
            + high_word(q_0 * U16[FFFF1540])
            + fractional_adjustment(U16[FFFF1C8E] - 0x8000)
```

The fractional adjustment is conditional on the scale word being nonzero, and the final result has an upper cap of `0xFFFF`. This expression summarizes the dataflow; §2A retains the branch-specific arithmetic.

## 3. Cross-item dependency: 0x09796 participates in the shared reference

`sub_4765C` applies the `0x09796 = 172` floor to the two intermediate words at:

- `FFFF1054+0x4EC = FFFF1540`
- `FFFF1054+0x4EE = FFFF1542`

The `sub_478D4` invocation uses channel index zero and reads the first of these words, `FFFF1540`, as its scale input. Therefore, when the calculated channel-0 value would otherwise fall below 172, `0x09796` changes the construction of `FFFF1598`. Since that value is then reused by all four calls to `sub_47988`, the `0x09796` floor can influence the shared reference used across all four weighted channel candidates.

This establishes a concrete dependency edge:

`ROM[0x09796] → UWORD FFFF1540 → UWORD FFFF1598 → four-channel adjusted-bound calculation using ROM[0x0F050+i]`.

The floor only changes the value when the unfloored calculation is below 172; it is not an unconditional additive 172 term.

A second input, `U16[FFFF1D6E]`, is independently traced as an ADC0-derived compensation value. Its external sensor identity and physical unit remain unresolved. `U16[FFFF1C9A]` is a computed internal state written by `sub_4E144`; do not treat it as a proven raw sensor or engineering-unit quantity in this path.

## 4. Revised interpretation of 0x0F050

Keep the provisional label:

**[P] Per-Channel Fuel-Loop Correction Weight Vector**

Refinement: the four weights are applied to per-channel differences against a common **channel-0-derived reference** at `FFFF1598`. The reference is not an independent static scalar and is not regenerated separately for channels 1–3 during the confirmed caller sequence.

This increases the demonstrated tuning leverage of the vector: each byte still weights its own channel's positive difference, but all four calculations share the same channel-0-derived anchor. It also reveals a specific upstream interaction with `0x09796`.

**Confidence:** High for the call order, channel-zero argument, fixed shared read, address calculation, and cross-item dependency. Medium for the broader description of the computed reference as a fuel-loop correction baseline. Physical units, cylinder mapping, and the ultimate downstream actuator controlled by the `FFFF1D15/FFFF1D3A` qualification outputs remain unresolved.

No ROM, XML/XDF, calibration bytes, axis/scaling definitions, or tooling were modified.


## Additive polarity correction — ROM 0x8A87 (2026-12-29)

A direct instruction-level re-read of `sub_478D4` corrects the `0x8A87` bit description in §2A: after the comparison `U16[FFFF1C9A] > 0x4000`, the code executes `TST #2, r0` at `0x47904` and `BT loc_47918` at `0x47906`. On SH-2, that branch is taken when the tested bit is clear. Therefore the `-0x6400` branch is selected when `ROM[0x8A87].bit1` is **clear**; when bit 1 is set, the code adds `U16[FFFF1C82+2*i]` and uses the `-0xC800` term. The equations above are corrected accordingly. No other part of the `FFFF1598` producer/reuse finding changes.
