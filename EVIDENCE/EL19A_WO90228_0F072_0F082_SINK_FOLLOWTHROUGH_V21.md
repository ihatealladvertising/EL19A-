# WO90228 V21 — 0x0F072 / 0x0F082 sink and dependent ECT-curve follow-through

**Date:** 2026-12-08  
**Target:** `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## Result

V21 extends the `0x0F072` / `0x0F082` pair beyond the shared intermediate `FFFF28F4`. The callback body at `0x4BCE8` transforms that value through `FFFF1481` and `FFFF1323`, then writes UWORD `FFFF134E`. That word is independently shown by the closed `WO65042`, `WO65043`, and `WO65044` traces to be consumed by three additional AN27/temperature-query curve paths: `0x0F33E`, `0x0F34E`, and `0x0F35E`.

This proves a shared software-coefficient dependency. It does **not** prove the physical function or engineering units of either source curve, `FFFF134E`, or the dependent outputs. No VSS/RPM/VSL, fuel, injector-pulse, or actuator semantics are assigned.

## 1. Callback registration and state gate

The ROM pointer at `0x21924` is `0x0004BCE8`. This is entry `(0x21924 - 0x2187C)/4 = 42` (zero-based) in the existing 122-entry callback vector at `0x2187C). WO65094 verifies that `sub_20DCE` dispatches 122 callback pointers sequentially. This establishes vector registration, not a fixed invocation frequency.

The callback prologue at `0x4BCE8` sets GBR to `FFFF1054` and loads `R5 = FFFF1D99`. It tests bit 4 of `U8[FFFF1D99+0x3A] = U8[FFFF1DD3]`:

- If clear, the path sets bit 4 and returns (`0x4BD04`, `0x4BED8–0x4BEDE`).
- If set, it clears bit 4 and runs the lookup/correction body (`0x4BD08–0x4BD0E`).

This is a local state gate/toggle. No elapsed-time cadence or physical control meaning is inferred.

## 2. Lookup queries, results, and shared intermediate

| Root | Call PC | Query | Result |
|---|---:|---|---|
| `0x0F072` | `0x4BE08` | Composite UBYTE from U16 `FFFF8494`, stack intermediates, and state/ROM inputs; bounded before the helper | UBYTE `FFFF1468` at `0x4BE14` |
| `0x0F082` | `0x4BE1C` | UBYTE `FFFF85A9` read at `0x4BE16` | UBYTE `FFFF1469` at `0x4BE26` |

`0x0F072` is not directly indexed by `FFFF8494`: the routine constructs a composite query using stack values, fixed-point multiplies/shifts, and a UBYTE cap. One branch of the preceding coefficient selection reads `U16[FFFFA338]`, `U8[0x8B55]), and ROM `U16[0x9694]` through `sub_223FC`; the alternate branch selects ROM constant `0xCA99`. These inputs do not establish a physical unit.

`0x0F082` uses `U8[FFFF85A9]`; the bounded writer search in WO65736 did not identify a physical source for that byte. Do not infer an RPM/VSS domain or transfer a donor name.

Delay-slot detail: `0x4BE0A` writes the `0x0F072) query-side byte to `FFFF1054+0x0DD = FFFF1131` before the helper returns. The actual lookup result is stored at `FFFF1468` by `0x4BE14`.

The routine sums `FFFF1468 + FFFF1469`, clamps to UBYTE, and stores `FFFF1467` at `0x4BE56`. It then forms `(256 - U8[FFFF1467]) × K >> 8`, where `K` is the bounded stack coefficient selected earlier, and stores the UWORD at `FFFF2150+0x7A4 = FFFF28F4` at `0x4BE72`.

## 3. Further local transformations and shared coefficient

The value at `FFFF28F4` is combined with ROM byte `0x8C74` and passed through a `sub_21BE4` fixed-point division/bounds path. The UBYTE result is stored at `FFFF1054+0x42D = FFFF1481` at `0x4BEA2`.

A second transform uses ROM constants `0x148B`, `0x2710`, and `0x128500), with another `sub_21BE4` / clamp stage. It writes a UBYTE to `FFFF1054+0x2CF = FFFF1323` at `0x4BEC0). The following multiply/shift/extract sequence writes a UWORD to `FFFF1054+0x2FA = FFFF134E` in the delay slot at `0x4BED6`.

The coefficient's source arithmetic and exact intermediate addresses are target-derived; its calibration meaning and physical unit remain unknown.

## 4. Confirmed dependent readers of FFFF134E

The following completed traces are reused, not repeated:

| Dependent curve | Lookup/query | Use of `FFFF134E` | Bounded destination |
|---|---|---|---|
| `0x0F33E` | `sub_22E10` at `0x4FBE0`, UBYTE `FFFF84B8` | result × `FFFF134E` × 100, shift right 14, UWORD cap | `FFFF1D58`, copied to `FFFF1D5A` |
| `0x0F34E` | `sub_22E10` at `0x4FC0C`, UBYTE `FFFF84B8` | same bounded fixed-point multiply | `FFFF15A2`, copied to `FFFF1D5C` |
| `0x0F35E` | `sub_22E10` at `0x4FC36`, UBYTE `FFFF84B8` | same bounded fixed-point multiply | `FFFF15A4`, copied to `FFFF1D5E` |

`FFFF84B8` is the shared target AN27 rescaled-temperature query image described by the V15 axis evidence. That query coordinate does not establish the cell units or downstream physical function. WO65044 notes a distinct neighboring `0x0F36E` path and `FFFF1D60` destination; V21 does not merge that placement or rely on it for this three-reader conclusion.

Thus the two `0x0F072/0x0F082` returns feed a software coefficient that is reused by at least three separate temperature-query curve calculations. The coefficient is not identified as injector K, fuel quantity, AFR, or any named physical gain.

## 5. Calibration boundary and remaining work

- Keep `0x0F072` and `0x0F082` raw UBYTE with their existing fixed 16-point query grids. No physical units or donor names are promoted.
- Keep `0x0F33E`, `0x0F34E`, and `0x0F35E` separate. Their common UWORD multiplier is confirmed; its meaning and output units are not.
- This path supplies no new proof of VSL, engine rev limiting, injector suppression, or a terminal actuator.
- No global no-reader conclusion is made for `FFFF28F4`, `FFFF1481`, `FFFF1323), or other indexed destinations. The older generic xref explicitly leaves several indexed operands in this routine unresolved; effective addresses above are derived from the target register/base/offset sequence.
- V16 remains the current validated calibration definition. No XML, ROM, A2L, LST, global xref, Findings, or other work-order status was changed.

## Reused evidence

- V2 residual trace: `EVIDENCE/EL19A_WO90228_RESIDUAL_TRACE_V2.md`, blob `67f16f9d07d3eb4b0158bf4b4d1f41cd60988800`.
- 122-entry callback dispatch: `CONTROL/WO65094.md`, blob `4f37fb04daafd0c96a3e2cc113f79e53768bce87`.
- Dependent curve traces: `CONTROL/WO65042.md` blob `9895042e8413e9b8156609be75ae11ff6fb0b5ba`; `CONTROL/WO65043.md` blob `49a15c50a0e5afcd70bc191d82d7a58861180e31`; `CONTROL/WO65044.md` blob `bf1a6f09d7a607c461bb8df5c15577de3caca5b9`.
- V15 temperature-axis evidence: `EVIDENCE/EL19A_V15_AXIS_AND_TEMP_COMPLETION_V1.md`, blob `4d9918ced2e458b0ffb386de3868109eddef8104`.
- WO65736's bounded FFFF85A9 writer negative is reused; no physical input identity is inferred.
- Target ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`; pinned LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

**Disposition:** bounded two-root sink/dependency follow-through. WO90228 remains **IN_PROGRESS** because the 43-root cohort and an independent physical VSL/actuator endpoint remain open.
