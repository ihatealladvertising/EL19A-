# WO90231 — ETC / Torque Q15 and Cell-Representation Scaling Review

**Date:** 2026-12-06 (America/Montevideo)  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 big-endian  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Source definition:** V10 XML blob `72d1b8838ec381a273323006712c11415c92ae6b`  
**Resulting definition:** V11 XML blob `37689a82dd1c1baa6024888571534abcea223b13`

## Conclusion

The requested general Q15 / normalized-ratio scale is **not established** for the listed ETC and torque-family map cells. The inspected target arithmetic shows several different representations and downstream uses; it does not show that these cell values universally represent fractions in `0..1`, a signed Q15 coefficient, or torque-ratio percent. No `x/32768`, `x×100/32768` or `x×0.00305` cell conversion is applied.

One narrower target-proven representation is applied: **0x0CD56 uses UWORD offset-binary around 0x8000**. Its target-side consumer subtracts `0x8000`, sign-extends the result and clamps it before storing the signed value. V11 therefore adds a reversible provisional signed-raw display (`x−32768`, inverse `x+32768`) to **0x0CD56 only**. This is a numeric representation conversion, not an engineering unit, torque ratio, or Q15 fraction. Its byte-identical mirror 0x11FC4 remains raw because its corresponding target consumer arithmetic has not been independently established.

## Per-address disposition

| Address | Target evidence | Q15 / percent decision | V11 disposition |
|---|---|---|---|
| `0x0B756` | `sub_22CF8` returns raw UWORD at `FFFF86E2`; first consumer adds it into a parallel accumulator, applies ceiling `0x17FFF` and `0x8000` bias/floor handling, then stores `FFFF3456`. | **No.** UWORD accumulator contribution; no cell-level divide/normalize to Q15 or percent. | Raw_UWORD cells. RPM×12.5 remains only on the X axis queried by `FFFF85B2`; Y axis queried by `FFFF8494` stays raw. |
| `0x0B956` | `sub_22D30` returns UWORD `FFFF27DE`; `sub_969C2` zero-extends the current and previous-pass values, multiplies them by signed ROM coefficients, applies arithmetic shifts, combines history terms, then saturates/converts through `sub_22434` and clamps the result. | **Not established.** The Q/fraction format of the separate ROM coefficients and the conversion helper are not fully resolved; that does not make the table cells Q15. | Raw_UWORD cells. Preserve RPM×12.5 only on Y axis `0x0FDAC` queried by `FFFF85B2`; X axis `0x10994` queried by `FFFF8494` stays raw. |
| `0x0C756` | UWORD 16×16, `sub_22D30` at `0x6BB24`; result staged at `FFFF1570`, with bounded reads in correction staging. Injector/actuator hypothesis rejected; no physical endpoint. | **No supporting arithmetic.** | Raw_UWORD cells. |
| `0x0C956` | UWORD 16×16, `sub_22D30` at `0x6BB40`; result staged at `FFFF1572`; generic correction staging, no physical endpoint. | **No supporting arithmetic.** | Raw_UWORD cells. |
| `0x119C4` | Exact byte-identical twin of 0x0C756; separate Trustful placement and separate axes/read path. Downstream destination has no established terminal physical reader. | **No mirror transfer of units.** | Raw_UWORD cells. |
| `0x11BC4` | Exact byte-identical twin of 0x0C956; separate Trustful placement and read path. | **No mirror transfer of units.** | Raw_UWORD cells. |
| `0x0CD56` | `sub_6B236` converts lookup UWORD to signed by subtracting `0x8000`, sign-extending, clamping against `FFFF164C`, and storing the signed value in `FFFF1D72`. The payload spans `0x7EDE..0x8682` (−290..+1666 relative to `0x8000`). Later code adds `0x8000` when re-entering the staged signed value as an unsigned lookup query. | **No Q15 / percent.** Direct evidence instead proves offset-binary signed-raw representation. | **[P] signed raw:** `x−32768`, inverse `x+32768`. No physical unit is assigned. |
| `0x11FC4` | Exact byte-identical twin of 0x0CD56, but its mirror reader `sub_230E8` has not been shown to share the exact `sub_6B236` signed-output conversion. | **No transfer from payload identity alone.** | Raw_UWORD cells; preserve separate placement and axes. |
| `0x0D456` | UWORD 16×16 result `FFFF10C6`; used with 0x0D656 result in `((65536−w)·A + w·B) >> 16`, producing UWORD `FFFF1002`. | **No.** The `65536` factor and `>>16` belong to the Q16 blend weight, not a Q15 cell scale. | Raw_UWORD cells. |
| `0x0D656` | UWORD 16×16 result `FFFF10C8`; sequentially queried with 0x0D456 and blended as above. | **No.** Same Q16 blend distinction; no cell fraction/percent normalization. | Raw_UWORD cells. |
| `0x121C4` | Exact mirror of 0x0D456; its output is separately staged at `FFFF1732` and blended with 0x123C4. | **No.** Q16 blend weight, not cell scaling. | Raw_UWORD cells. |
| `0x123C4` | Exact mirror of 0x0D656; output staged at `FFFF1734`, blended into `FFFF1028`. | **No.** Q16 blend weight, not cell scaling. | Raw_UWORD cells. |

## Arithmetic distinctions that prevent false Q15 promotions

1. **Map interpolation:** `sub_22D30`, `sub_22D68`, `sub_22CF8` and related helpers return UWORD table values. Their internal interpolation arithmetic does not establish engineering units for the stored cells.
2. **Q16 blend:** the D456/D656 and 121C4/123C4 blend uses a UWORD weight `w` with complementary weight `65536−w`, then shifts the sum right 16. The Q16 basis belongs to the blend weight and is not evidence that either map stores Q15 fractions.
3. **B956 recursive multiply-accumulate:** the UWORD map result is one signal input; separate signed ROM coefficients are selected from coefficient tables or fixed ROM words, followed by arithmetic shifts and a conversion/clamp helper. The coefficient format and terminal physical units remain unresolved.
4. **CD56 offset-binary:** the explicit `−0x8000` / sign-extension / re-add-`0x8000` chain is a direct signed-offset representation. It is not division by 32768 and does not establish torque percent.

## Mirror and axis preservation

Correct mirror pairs retained:
- 0x0C756 ↔ 0x119C4
- 0x0C956 ↔ 0x11BC4
- 0x0CD56 ↔ 0x11FC4
- 0x0D456 ↔ 0x121C4
- 0x0D656 ↔ 0x123C4

The already-proven RPM axis conversions on 0x0B756 and 0x0B956 remain limited to the vectors driven by `FFFF85B2`. No RPM, load, torque or throttle unit is transferred onto `FFFF8494`, `FFFF85AC`, or helper query multipliers.

## Donor-consensus decision

The existing same-architecture crosswalk does not establish a multi-donor A2L/ROM declaration matching these target consumer paths with a compatible physical unit. Donor symbol names, numerical ranges, or a Q15-like multiply in a neighboring routine therefore do not satisfy policy §9 for a physical-unit promotion.

## V11 change summary

- 346 roots; 364 axes; 710 inline scaling declarations unchanged.
- One root data display updated: 0x0CD56 now uses reversible signed-offset-binary display.
- Raw roots: 328; non-raw roots: 18.
- No ROM bytes, map geometry, axes, mirror placements, or unrelated scalings changed.
- No Q15 fraction, torque-ratio percent, or physical torque/pedal/throttle unit promoted.

**Confidence:** HIGH for the 0x0CD56 offset-binary conversion; HIGH for the weighted-blend Q16 arithmetic and known B756/B956 accumulator paths at the cited boundaries; LOW / UNRESOLVED for all physical ETC/torque units and the precise B956 coefficient format.


## Final validation and bounded closeout

- V11 XML blob: `37689a82dd1c1baa6024888571534abcea223b13`.
- GitHub Actions run #194 / `47724037188`: V8/V9/V10/V11 pinned-ROM XML audits passed; V11 has 346 tables / 364 axes, errors 0, swapped 0, valid true, warnings 150, unavailable 0.
- RomRaider exporter tests: 22 PASS.
- Inbound-reference audit run #412 / `47724037461`: SUCCESS.
- Global registry validation and metadata validation run #1703 / `47724037244` fail on one pre-existing unrelated record: `WO90199.md` has unsupported status `COMPLETE`. It remains assigned to `kilo-worker-wo90199-20261207`, acceptance checks are unchecked, and no trace report exists in its current file. This WO did not alter its owner, status or content.
- WO90231 is closed as BOUNDED COMPLETE for the Q15/representation investigation. The external registry error remains visible and unresolved; no blanket pass is claimed.
