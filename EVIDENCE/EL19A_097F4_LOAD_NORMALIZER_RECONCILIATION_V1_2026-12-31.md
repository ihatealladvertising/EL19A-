# EL19A 0x097F4 load-normalization reference — V1

**Date:** 2026-12-31  
**Disposition:** Selected UpRev item 9 review; target-side function and direct-reader reconciliation. RECORD_ONLY.  
**Target:** stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned annotated listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## 1. Finding

ROM UWORD `0x097F4` is `0x78C2` = 30,914. The strongest target-side description is **load-normalization reference / cylinder-filling scale reference**, not a global MAF K, direct fuel multiplier, or direct TP scaler.

The selected-item evidence resolves five code-level UWORD reads from four distinct literal-pool entries. The scalar is shared across several calculations with different directions of effect:

1. It is the denominator for the normalized 8-bit load coordinate `FFFF84A4`.
2. It is the denominator for the normalized X query into `0x0D8D6`.
3. It participates in a separate `sub_5C470` threshold comparison against `FFFF8494`.
4. It is copied to `FFFF1338`, where it multiplies a piecewise curve result in the `sub_68AF4` operating-model path.
5. It scales a second operating-model branch in `sub_68C08`, producing `FFFF2CA2` before a bounded internal copyout.

This is a shared normalization/model parameter with a broader blast radius than one displayed load value.

## 2. Exact direct-reader inventory

| Code PC | Function | Target operation | Result / role |
|---:|---|---|---|
| `0x3796C` | `sub_37424` running TP/load path | Loads ROM UWORD `0x097F4`; passes it as divisor to `sub_21BE4` with numerator `U16[FFFF8496] << 7`; result is capped at 255 | `U8[FFFF84A4] = min(255, (U16[FFFF8496] << 7) / 30914)` |
| `0x5C226` | `sub_5C220` | Loads ROM UWORD `0x097F4`; zero-guards it; computes `(U16[FFFF8494] * 40960) / 30914`, with `0xFFFF` fallback on zero divisor | X query for `0x0D8D6`; returned map path centers the result and feeds the engine-operating/torque model |
| `0x5C478` | `sub_5C470` | Loads the same ROM UWORD; multiplies it by ROM byte `0x88BE`, shifts right five, and compares against `U16[FFFF8494]` | Separate threshold/gating calculation; do not merge it with the `0x0D8D6` query |
| `0x68ADC` | `sub_68ADC` | Copies ROM UWORD `0x097F4` to `U16[FFFF1054+0x2E4]` = `FFFF1338` | Multiplier input to `sub_68AF4` |
| `0x68C10` | `sub_68C08` | Loads ROM UWORD `0x097F4`, multiplies by the caller-prepared UWORD at `FFFF1054+0x72A`, and stores the high word | Writes `U16[FFFF2150+0xB52]` = `FFFF2CA2`; caller copies this bounded internal result to `FFFF1054+0x740` |

**Address-count correction:** the four literal-pool entries are `0x37AF0`, `0x5C4B4`, `0x68B6C`, and `0x68CC4`. The pool at `0x5C4B4` is consumed by two distinct code readers (`0x5C226` and `0x5C478`), so four pool entries do not mean four code readers.

## 3. Downstream joins and quantitative effect

### 3.1 Normalized load coordinate

The main TP/load callback produces `U16[FFFF8496]` after the separate `0x0FEE0` airflow-model and `0x0A552) correction/blending path. It then forms:

`load8 = min(255, floor((TP_like_8496 × 128) / 30914))`

At the stock denominator, `load8 = 128` when `TP_like_8496 = 30914`. This is the target basis for the working “100% load / cylinder-filling reference” description. The 8-bit result is consumed as a load coordinate, including by the `0x0A272` lookup; changing `0x097F4` therefore shifts downstream load-indexed behavior even though it does not directly change the upstream TP calculation.

### 3.2 Engine-operating map coordinate

The separate `sub_5C220` path uses `U16[FFFF8494]`, not `FFFF8496`, and computes a normalized query proportional to:

`X = (U16[FFFF8494] × 40960) / 30914`

That query selects the X coordinate for `0x0D8D6`. The result then passes through the existing centered correction/gain path. Keep `FFFF8494` and `FFFF8496` as separate runtime quantities; do not collapse their paths into one TP variable.

### 3.3 Additional model scaling paths

- `sub_68ADC` copies the scalar into `FFFF1338`. The adjacent piecewise curve path selects/interpolates one of the `0x10EEA/0x1100A` or `0x10F2A/0x1104A` segments and stages its result at `FFFF1618`. `sub_68AF4` multiplies the two UWORD inputs, shifts right 16, saturates, and writes `FFFF2BC8`; the caller copies this to `FFFF2BC6`, later consumed into `FFFF15D0`. This is an internal model chain; its physical units and actuator endpoint remain unassigned.
- `sub_68C08` independently uses the scalar in a high-word multiply to form `FFFF2CA2), then a caller copies that result to `FFFF14B8) (the `FFFF1054+0x740` stage). This is a distinct branch and must not be folded into the `sub_68AF4` chain.

## 4. What changing the scalar does — and does not do

- Increasing `0x097F4` reduces or leaves unchanged the normalized `FFFF84A4` load coordinate at a fixed `FFFF8496` input, and reduces the normalized `0x0D8D6` X query at a fixed `FFFF8494` input.
- The same increase raises the directly copied `FFFF1338` multiplier and the high-word result of the `sub_68C08` product, all else equal.
- It also changes the `sub_5C470` comparison threshold term. Its downstream mode/decision effect is not promoted beyond the observed comparison.
- It does **not** directly rescale `FFFF84AC`, `FFFF8496`, or the initial TP calculation. The TP-like inputs are produced upstream by other surfaces and arithmetic.
- It is not established as a conventional MAF transfer constant, injector-flow constant, displacement/cylinder-volume value, or physical grams/second conversion.

The directions above are target-path-relative. The ultimate physical effect of the two `FFFF2150`/control-model branches remains unresolved.

## 5. Label and confidence

**Recommended functional label:** `[P] Load Normalization / Cylinder-Filling Reference (0x097F4)`.

- **High confidence:** ROM location, UWORD width, stock value, five direct code readers, normalized-load equation, separate `0x0D8D6` query equation, and the two internal model-scale branches.
- **Medium confidence:** the “100% load / cylinder-filling reference” wording as a convenient calibration description.
- **Unresolved:** physical units of `FFFF8494` and `FFFF8496`, cylinder-volume/air-mass interpretation, exact physical significance of the `sub_5C470` gate, and physical endpoints of the `sub_68AF4`/`sub_68C08` outputs.

Do not assign a physical unit or promote a global MAF K interpretation from this evidence.

## 6. Source reconciliation and scope

Primary target-side evidence reused:
- `CONTROL/WO65163.md` — corrected ROM-vs-RAM address notation and five direct code readers.
- `CONTROL/WO65089.md` — two-piece curve query and downstream `sub_68AF4` chain.
- `CONTROL/WO90234.md` and `EVIDENCE/EL19A_WO90234_POSTPROCESS_AND_SINK_FOLLOWTHROUGH_V4.md` — `FFFF1630 → FFFF152C/FFFF1618/FFFF1338 → FFFF2BC8 → FFFF2BC6 → FFFF15D0` internal chain and the separate `FFFF2CA2 → FFFF14B8` copyout.
- `EVIDENCE/EL19A_MAF_TP_LOAD_FUEL_TORQUE_15SURFACES_RECONCILIATION_2026-12-29.md` — integrated MAF/TP/load and `0x0D8D6` coordinate equations.

No broad scan was repeated. The historical `FFFF97F4` RAM notation is incorrect for this scalar: the target object is ROM UWORD `0x000097F4`; no RAM mirror is promoted.

**Disposition:** item 9's software-role review is complete at the current target-evidence boundary. Physical calibration units and hardware endpoints remain explicitly unresolved. RECORD_ONLY; no ROM, calibration values, XML/XDF, axes/scalings, tooling, ECU state, or hardware were changed.
