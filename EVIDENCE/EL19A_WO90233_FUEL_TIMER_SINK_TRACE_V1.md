# WO90233 — Sink-first fuel delivery trace: FFFF119C → FFFF1276 → ATUII_DCNT8A V1

**Date:** 2026-12-09  
**Work order:** `CONTROL/WO90233.md` — IN_PROGRESS  
**Target:** `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned annotated LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## Result

A sink-first trace now establishes a concrete path from the four-channel UWORD buffer `FFFF1276 + 2*channel` into the SH7058 timer compare registers labelled `ATUII_DCNT8A_W`. The producer path is `sub_4A784` (called from the per-channel loop at `0x4AD28`), which reads `U16[FFFF119C + 2*channel]` and combines it with additional state and arithmetic. It writes an intermediate to `FFFF126E + 2*channel`, passes that through `sub_543CC`, then stores the transformed UWORD to `FFFF1276 + 2*channel`. The follow-on `sub_4A876` passes the base pointer `FFFF1276` to `sub_28794`, which iterates four channels and writes per-channel timer compare values at `FFFFF640 + 2*channel`.

This establishes that the `FFFF119C` array contributes to a path that programs the timer compare bank. It does **not** establish the engineering unit of `FFFF119C`, `FFFF126E` or `FFFF1276`, nor a physical fuel-mass, AFR, injector-flow or pulsewidth calibration identity. The producer of `FFFF119C + 2*channel` remains unresolved.

## 1. Sink: sub_28794 timer programming

At `0x4A8B0–0x4A8B4`, `sub_4A876` loads the `sub_28794` entry and calls it at `0x4A8B2`. The BSR delay slot at `0x4A8B4` adds `R2=0x222` to `R5=FFFF1054`, so the callee receives `R5=FFFF1276`. This is exact pointer setup, not a symbol-name inference.

At `sub_28794` entry:
- `0x287A6–0x287A8` sets GBR to `FFFF1CA8`.
- `0x287AE` copies incoming `R5` (the `FFFF1276` array base) to `R14`.
- `0x287B6` copies incoming `R4` (channel-enable mask) to `R11`.
- `0x287B8` loads `R12=ATUII_DCNT8A_W` (register base `FFFFF640)); `R10` receives the same base.
- `0x287C4` sets loop count to four; `R2` begins as channel mask 1.
- For each channel, `0x287D6` reads `U16[@R14]`, then the loop advances `R14` by two at `0x2888E` and `R12` by two at `0x28884`.
- The calculation compares/qualifies the per-channel value against `U16[FFFF1D04]`, a channel timer/status word at `ATUII_DCNT8A_W + 0x26), and the per-channel gating state. It scales the accepted value using the fixed word `0x0320` at `0x28828–0x28836`, applies a further mode-dependent fallback using `U8[FFFF3628+0x0A]` and `0x03E8`, then updates the timer-control state.
- `0x28864–0x2886C` writes the calculated UWORD to `@R12`, i.e. `FFFFF640 + 2*channel`, the `ATUII_DCNT8A_W` compare register bank. `0x2887E–0x28882` updates the channel's `+0x26` timer-control word.

This is the consequential hardware timer sink for this path. It is distinct from the separately traced hardware injector-cut mask/skip path; do not merge their semantics.

## 2. FFFF1276 producer: sub_4A784

The per-channel loop in `sub_4AD28` passes:
- `R4=R13`, the current channel index, at `0x4AD26);
- `R5=R14`, the per-channel mask/state returned from `sub_220C0), in the delay slot of the `sub_4A784` call at `0x4AD28).

In `sub_4A784`:
- `0x4A790–0x4A792` establishes GBR=`FFFF1054`.
- `0x4A798` forms `R12=2*channel`; `0x4A794` saves the incoming mask in `R14`.
- `0x4A79A–0x4A7AA` gates the calculation using `U8[FFFF100E]` and bit 4 of `U8[FFFF8618]). A failed gate branches to `loc_4A84A` and supplies zero.
- The enabled path reads `U8[FFFF124C]` and `U8[FFFF1247]` at `0x4A7B2/0x4A7B8`, multiplies them and calls `sub_223FE). It then applies a direction-dependent adjustment selected by `FFFF1DD2.bit7`, using `U8[FFFF12F8]`, and floors a negative result to zero.
- `0x4A7FE–0x4A806` computes the address `FFFF1054 + 0x148 + 2*channel = FFFF119C + 2*channel` and reads a UWORD there. This is a confirmed sink-side consumer of the four-channel array.
- The value is combined with the calculated base term and a channel/mode offset selected from `U8[FFFF127E]`; a multiply and fixed shifts/clamps follow.
- `0x4A820–0x4A834` multiplies by `U16[FFFF134E]`, shifts and saturates; `0x4A836–0x4A844` adds `U16[FFFF1D6E]` and saturates again.
- `0x4A850–0x4A856` stores the intermediate UWORD at `FFFF1054 + 0x21A + 2*channel = FFFF126E + 2*channel`.
- `0x4A858–0x4A85E` passes that intermediate in `R4` to `sub_543CC`. The BSR delay slot at `0x4A860` advances the output base from `FFFF1054+0x21A` to `FFFF1054+0x222`.
- `0x4A862–0x4A866` stores the returned UWORD at `FFFF1276 + 2*channel`.

## 3. sub_543CC output transform

`sub_543CC` establishes GBR=`0x93DA` and reads UWORD parameters at `0x93DA`, `0x93DE`, `0x93DC` and `0x93E0`. It combines the input `R4` with these words using fixed `0x64` (100) products, right shifts, unsigned saturation and a final comparison/minimum selection. The returned UWORD in `R0` is therefore a ROM-parameterized transform of the intermediate, not a direct copy of `FFFF126E`. The exact four raw parameter values and complete algebraic normalization should be added to the matrix if the later release needs a human-readable equation; no engineering-unit name is assigned here.

## 4. Exact path and remaining gaps

```text
U16[FFFF119C + 2*channel]
  -> sub_4A784 arithmetic / state gates / FFFF124C, FFFF1247,
     FFFF12F8, FFFF127E, U16[FFFF134E], U16[FFFF1D6E]
  -> U16[FFFF126E + 2*channel]
  -> sub_543CC (ROM words 0x93DA/0x93DE/0x93DC/0x93E0)
  -> U16[FFFF1276 + 2*channel]
  -> sub_28794 per-channel timer conversion / gating
  -> U16[FFFFF640 + 2*channel] = ATUII_DCNT8A_W compare bank
```

**Resolved:** sink-side reader and timer register writer; four-channel pointer stride; `FFFF119C+2*channel` is a consequential input; intermediate and final RAM stores; sub_543CC transform boundary.

**Open:** all writers/alternate writers of `FFFF119C..FFFF11A3`; physical identity and units of those words; full engineering equation for sub_543CC; whether the timer count corresponds to injector on-time in a specific time unit; calibration interpretation of the contributing factors. This trace does not prove MAF, target AFR, fuel mass, injector K, battery-voltage dead-time or minimum-pulse-width semantics.

## Disposition

**PROMOTE (structural sink dependency only) / no XML promotion.** This is material sink-side evidence that should guide WO90233's next producer trace. No ROM, LST, XML, manifest or closed-WO changes. WO90233 remains IN_PROGRESS.

## Source ranges

Pinned Stage-14 listing:
- `0x4AD00–0x4AD50`: channel loop and call to sub_4A784.
- `0x4A784–0x4A874`: per-channel calculation, intermediate and final FFFF1276 store.
- `0x4A876–0x4A8B4`: call to sub_28794 with FFFF1276 base in the BSR delay slot.
- `0x28794–0x288A8`: four-channel timer conversion and ATUII_DCNT8A_W writes.
- `0x543CC–0x54462`: ROM-parameterized output transform.
