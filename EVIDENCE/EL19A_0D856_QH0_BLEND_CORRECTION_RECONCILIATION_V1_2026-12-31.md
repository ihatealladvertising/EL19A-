# EL19A 0x0D856 gated QH0 blend-correction map — V1

**Date:** 2026-12-31  
**Disposition:** Selected UpRev item 15 review; target function/leverage reconciliation. RECORD_ONLY.  
**Target:** stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned annotated listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## 1. Finding

ROM `0x0D856` is a genuine 8×8 UWORD_BE map (64 cells, 128 bytes) used as a **gated QH0-related delta/blend correction coefficient** inside `sub_6B160`. The stock payload is flat: all 64 cells are `0x8000`. The target arithmetic treats `0x8000` as unity for the coefficient applied to a signed-centered correction delta; the result is then added to a `0xA000` base and signed-saturated into `FFFF164C`.

This is not the primary 16×16 engine-torque map (`0x0D8D6`), not a direct torque command, and not an independently meaningful “1.25× engine torque” table. Its influence is conditional on a runtime bit gate, two internal query coordinates, the separate `0x0CD56`-derived term, and subsequent clamps/consumers.

## 2. Exact target geometry and queries

| Property | Target result |
|---|---|
| ROM extent | `0x0D856–0x0D8D5` |
| Storage | 64 × UWORD big-endian |
| Geometry | 8 rows × 8 columns; row-major; 16-byte row stride |
| Stock payload | All 64 values = `0x8000`; one unique value |
| Reader | `sub_22CF8` at callsite `0x6B1DE`, inside `sub_6B160` |
| Map pointer | `r4 = 0x0D856`, loaded from pool `0x6B3C0` at `0x6B1D0` |
| Column/X axis | `0x104AC`: [640, 768, 832, 896, 928, 960, 1024, 1152] |
| Column/X query | `U16[FFFF13D8]` |
| Row/Y axis | `0x104BC`: [856, 1024, 1505, 2314, 3635, 4096, 5120, 6144] |
| Row/Y query | `U16[FFFF143A]` |

At the callsite, `r6=0x104AC` is loaded at `0x6B1CC`; `r5=r6+0x10=0x104BC` is formed at `0x6B1D2–0x6B1D6`. The helper's row query is `U16[FFFF1054+0x3E6]` = `FFFF143A`; its column query is the stack argument `U16[FFFF1054+0x384]` = `FFFF13D8`.

Both axes are strictly ascending and their geometry is target-verified. Their physical units are not. In particular, the producer and update context for `FFFF13D8` remain unresolved; do not assign RPM, torque, load, throttle angle, or another engineering unit to either query from this trace alone.

## 3. Runtime gate — polarity correction

The enclosing `sub_6B160` reads `U8[0x8B52]` and executes:

- `0x6B172`: `TST #0x20,r0`
- `0x6B174`: `BT loc_6B21C`

Under SH-2 `TST` semantics, the T bit is set when the masked bit is zero. Therefore the branch is taken when `FFFF8B52.bit5` is **clear**. That branch bypasses the `0x0CD56`/ `0x0D856` lookup block and preserves the pre-existing `FFFF164C) word. The lookup block, including `0x0D856`, executes only when `FFFF8B52.bit5` is **set**.

This corrects the opposite polarity in `EVIDENCE/EL19A_CD56_AXIS_QUERY_RECONCILIATION_V2.md/.tsv` and the Gemini operating-note shorthand. The exact target instruction sequence is controlling. The bit's producer/meaning as a higher-level operating mode is not assigned here.

## 4. Target arithmetic and leverage

The `0x0D856` result is unsigned-extended, staged at `FFFF1638` before the cap, and capped at `0xA000` for the following blend. The target uses it as a Q15-like coefficient:

- `0x8000 / 32768 = 1.0000×) (unity)
- `0x9000 / 32768 = 1.1250×)
- `0xA000 / 32768 = 1.2500×) (upper cap)
- One count above unity changes the coefficient by `1/32768 = 0.0000305176), approximately 0.00305% of unity.

The coefficient multiplies a signed correction delta derived from a separate `0x0CD56` lookup (the `0x0CD56` output is centered by subtracting `0x8000`). The product is combined with the `0xA000` base and saturated to signed 16-bit range before being stored at `U16[FFFF1054+0x5F8]` = `FFFF164C`.

The exact leverage is therefore **conditional gain on a signed-centered QH0 correction delta**, not a direct percentage increase to engine torque. A cell increase above `0x8000` increases the magnitude of that delta contribution until the `0xA000` cap; a value below unity attenuates it. The change to `FFFF164C` still depends on the signed delta, interpolation coordinates, runtime gate and signed saturation. With the stock all-`0x8000` map, the table's coefficient contribution is unity wherever the lookup path runs.

## 5. Downstream boundary

`sub_6B236` subsequently combines the `FFFF164C` state with a separately signed-centered `0x0CD56)-derived value and stores the lower result into `FFFF1D72`. That field is used as an internal upper comparison/hold boundary in the QH0 PI-like state path; it is not established as Nm, engine torque, throttle angle, or a physical limiter threshold.

The optional `sub_6AF84` limiter chain is bypassed on stock `f501.bin` because `ROM[0x8CBE]=0` selects its identity-return path. This does not make `FFFF164C` constant: `sub_6B160` can still update it through the gated `0x0D856)/`0x0CD56` blend.

The enclosing function's static path and first software consumers are established. The physical meaning of `FFFF13D8`, `FFFF143A`, `FFFF164C`, `FFFF1D72`, the cadence/selector meaning of the bit-5 gate, and any final hardware/actuator endpoint remain unresolved.

## 6. Donor and label disposition

The V6/Juke donor symbol `mTEHOSMAP` is a **geometry-only/donor hypothesis**. The target map's all-`0x8000` payload and target query/consumer chain do not prove the donor name, axes, units or physical function. Do not use donor conversions.

**Recommended functional label:** `[P] Gated QH0 Delta-Gain / Blend Correction Map (0x0D856)`.

- **High confidence:** geometry, payload, reader, axis addresses/values, query RAM cells, bit-5 gate polarity, `0xA000` cap, unity value and composite `FFFF164C` store.
- **Medium confidence:** “QH0 delta-gain / blend correction” as the concise software-role label.
- **Unresolved:** engineering units, upstream query producer semantics, mode/selector meaning of `FFFF8B52.bit5`, final physical torque/actuator endpoint and dynamic effect.

## 7. Source reconciliation and corrections

Primary target-side evidence reused:
- `CONTROL/WO70009.md` — 8×8 helper contract, exact map/axis pointers, axes, query operands and blend arithmetic.
- `FINDINGS/records/FND-000024.md` — structural extent and donor-only guardrails.
- `CONTROL/WO65064.md` — `FFFF164C` → `FFFF1D72` downstream comparison/hold path and stock `0x8CBE) identity path.
- `EVIDENCE/EL19A_CD56_AXIS_QUERY_RECONCILIATION_V2.md/.tsv` — corrected in this checkpoint for the shared `sub_6B160` gate polarity.
- `EVIDENCE/EL19A_FFFF1024_SELECTOR_AND_15_SURFACE_EFFECT_PREDICTIONS.md` — selected-surface quantitative effect model and explicit TST/BT polarity check.

No broad scan was performed. No donor identity was promoted. No ROM bytes, calibration values, XML/XDF, axes/scalings, tooling, ECU state or hardware were changed.

**Disposition:** item 15's selected-item software-function/leverage review is complete. `0x0D856` is a real gated correction map but stock-neutral; it is not a standalone engine-torque lever. Physical units and actuator effects remain unresolved. RECORD_ONLY.
