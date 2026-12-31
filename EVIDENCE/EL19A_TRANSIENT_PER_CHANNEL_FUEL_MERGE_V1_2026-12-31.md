# EL19A transient per-channel fuel merge to ATUII compare bank

**Date:** 2026-12-31  
**Disposition:** Target-side software dataflow joined from per-channel transient term through the four-channel timer compare-register bank; RECORD_ONLY.  
**Target:** Stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned annotated LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## 1. Result

The normal four-channel preparation loop is joined through its timer compare-register write. The key distinction is that this is a software-domain timer schedule, not a proven physical injector pulsewidth or fuel-mass conversion.

| Edge | Target proof | Disposition |
|---|---|---|
| Shared lookup coefficient | `sub_4A4C8`, called once before the channel loop at `0x4ACF0`, writes `U8[FFFF124C]` at `0x4A566`. | Producer and lookup construction established; physical query identity remains partial. |
| Per-channel transient term | `sub_4A9C8`, called for each `ch=0..3` at `0x4AD1E`, stores the selected byte to `U8[FFFF1247]` at `0x4AA32`. | Producer established; shared scratch is overwritten and consumed in the same channel iteration. |
| Signed channel delta | `sub_5425C`, called at `0x4AD10`, writes `S16[FFFF119C+2×ch]` at `0x5436A`. | Producer established by WO90366 edge-resolution report. |
| Merge and saturation | `sub_4A784`, called at `0x4AD28`, combines the transient product, signed delta, channel mask/bias, `FFFF134E` and `FFFF1D6E`. | Merge arithmetic and intermediate stores established. |
| Shape transform | `sub_543CC`, using ROM words `0x93DA/0x93DC/0x93DE/0x93E0`. | ROM-parameterized UWORD transform established. |
| Timer compare write | `sub_4A876` calls `sub_28794`; the latter writes `FFFFF640+2×ch`. | Four-channel ATUII DCNT8A–D compare bank established as software sink. |

## 2. Inputs and channel loop

The four-channel loop begins at `loc_4AD00`; `R13) carries `ch=0..3`. The order relevant to this merge is:

1. `0x4AD10`: `sub_5425C(ch)` computes the selected channel base and signed reference delta.
2. `0x4AD1E`: `sub_4A9C8(ch)` computes the channel's transient lookup term.
3. `0x4AD22`: `sub_4A3C4(ch)` updates channel-mask/timer-control state.
4. `0x4AD28`: `sub_4A784(ch, channel-mask)` performs the merge and writes its shaped output.
5. `0x4AD32`: `sub_4B498(ch, channel-mask)` updates the parallel channel feedback/baseline state.
6. `0x4AD3A): after all four channels, `sub_4A876` dispatches the timer update.

### 2.1 Shared coefficient — FFFF124C

Before the loop, `sub_4A4C8` is called at `0x4ACF0`. It establishes `R13=FFFF1054` and forms offset `0x1F8) at `0x4A562–0x4A564`; `mov.b R2,@(R0,R13)` at `0x4A566` writes `U8[FFFF124C]`.

The byte is built through table queries including:
- ROM `0xE898) and `0xE860) queried from `U8[FFFF84B8]`;
- an intermediate query using `U8[FFFF84ED]`;
- ROM `0xE880) queried from `U8[FFFF85A9]` (the `FFFF859C+0x0D` field).

The routine rounds/clamps the combined result to an unsigned byte. The input producer chains for `FFFF84B8` and `FFFF85A9` remain only partly resolved; this does not establish a physical MAF, airflow, fuel or injector coefficient.

### 2.2 Per-channel transient term — FFFF1247

At `0x4A9C8), `sub_4A9C8` reads the raw selector byte `U8[FFFF859C]`. It uses that byte to index the first ROM vector at `0x14E08), then uses the channel index to read the second vector beginning at `0x14E09). The signed difference is formed at `0x4A9DC); a negative result receives the code's `+4` adjustment at `0x4A9E4).

The subsequent branch uses `U8[FFFF8615].bit0` to select which state difference is tested:
- active branch: `U16[FFFF8494] - U16[FFFF8498]`;
- alternate branch: `U16[FFFF1024] - U16[FFFF102E]`.

That difference is compared against `U8[ROM 0x8E5E] << 8`; the code then indexes one of the byte tables rooted at `0xE868` or `0xE870` using the signed vector difference. The selected byte is stored to `U8[FFFF1247]) by the RTS delay-slot store at `0x4AA32`.

This output is not a persistent four-byte array: the loop calls `sub_4A9C8` once per channel, writes the shared scratch byte `FFFF1247`, and immediately consumes it in the following `sub_4A784) call. The raw selector/state and ROM-vector semantics are not promoted to a physical domain or donor label.

### 2.3 Signed channel delta — FFFF119C+2×channel

The separate channel base/reference computation in `sub_5425C` writes:
- `U16[FFFF1D66+2×ch]` as the selected channel base;
- conditionally refreshes `U16[FFFF15C8+2×ch]` as the baseline;
- computes and clamps their signed difference;
- writes `S16[FFFF119C+2×ch]` at `0x5436A`.

The later store at `0x5436A` is the producer edge closed by `EVIDENCE/WO90366_OPEN_EDGE_RESOLUTION_V1.md`. Do not use the earlier truncated trace ending at `0x5433C` to claim this producer was unresolved.

## 3. Merge equation and output shaping

`sub_4A784` begins with a channel gate. If the current channel bit is absent from `U8[FFFF100E]`, or `U8[FFFF8618].bit4` is clear, it supplies zero to the intermediate output path. Otherwise:

1. Reads `U8[FFFF1247]` and `U8[FFFF124C]`, multiplies them, then calls `sub_223FE`. The helper executes six arithmetic-right shifts (five in the body plus the RTS delay slot), so the product is reduced by `ASR6`; its negative-rounding branch adds `0x3F` before the shifts.
2. Uses `U8[FFFF1DD2].bit7` to choose subtract or add of `U8[FFFF12F8]`, flooring a negative result at zero.
3. Tests the current channel mask against `U8[FFFF127E]`; a matching bit selects an additional `0x32), otherwise zero.
4. Multiplies that term by `S16[FFFF119C+2×ch]`, shifts right by 10 and saturates to UWORD.
5. Multiplies by shared `U16[FFFF134E]`, shifts right by 13 and saturates.
6. Adds shared `U16[FFFF1D6E]`, saturating again.

The intermediate is stored at `U16[FFFF126E+2×ch]` at `0x4A856`. It is passed to `sub_543CC` at `0x4A85E), which uses the four ROM words at `0x93DA/0x93DC/0x93DE/0x93E0` and returns the shaped UWORD. The result is stored at `U16[FFFF1276+2×ch]` at `0x4A866`.

The compact software form is therefore:

```text
gated_ch = channel enabled AND FFFF8618.bit4
transient_ch = lookup_0xE868_or_0xE870(
                  signed(ROM_0x14E08[FFFF859C] - ROM_0x14E09[ch]),
                  state_difference_and_0x8E5E_threshold
              )
base_ch = ASR6(U8[FFFF1247] * U8[FFFF124C])
directed_ch = max(0, base_ch +/- U8[FFFF12F8])
bias_ch = 0x32 if (channel_mask AND U8[FFFF127E]) else 0
u_ch = sat_u16(ASR10(S16[FFFF119C+2*ch] * (directed_ch + bias_ch)))
v_ch = sat_u16(ASR13(u_ch * U16[FFFF134E]) + U16[FFFF1D6E])
FFFF1276[ch] = sub_543CC(v_ch; ROM[0x93DA..0x93E0])
```

The code has additional branch/gate and saturation details as described above; this expression is a structural summary, not an invitation to assign physical units to any raw quantity.

## 4. Timer compare-register sink

After four channel iterations, `sub_4A876` checks the channel-enable byte `U8[FFFF100E]` and calls `sub_28794` at `0x4A8B2). The call delay slot at `0x4A8B4` advances `R5=FFFF1054` by `0x222), so the callee receives the exact array base `FFFF1276`; `R4` carries the channel-enable mask.

In `sub_28794`:
- `0x287A6–0x287A8` sets GBR to `FFFF1CA8`;
- `0x287AE` copies the incoming `FFFF1276` pointer to `R14);
- `0x287B6` saves the channel mask;
- `0x287B8` loads the ATUII compare-register base `FFFFF640` (`ATUII_DCNT8A_W`);
- the loop handles four channels, advancing the data pointer and peripheral pointer by two bytes per channel;
- the routine performs channel/timer-state qualification and update arithmetic, including the `0x0320` scale and mode-dependent `0x03E8` fallback;
- at `0x2886C`, it writes the new UWORD to `@R12), i.e. `FFFFF640+2×ch`; the channel timer-control word at peripheral offset `+0x26` is also updated.

This is a target-proven software write to the four compare registers conventionally labelled `ATUII_DCNT8A..D`. It closes the software merge-to-compare sink. It does not establish the output pin, external driver polarity, channel-to-cylinder mapping, injector current, effective open time, timer clock frequency or a physical-time conversion.

## 5. Separate paths not to merge into this equation

- The four 8×8 UBYTE surfaces `0x0AC62`, `0x0ACA2`, `0x0ACE2` and `0x0AD22` are read into `FFFF2150+0x920` / `FFFF2150+0x921` staging slots in the previously traced monitor/calculation branch. There is no target-proven connection from those slots to `FFFF1247`, `FFFF126E`, `FFFF1276` or the ATUII compare write in this trace. Do not title them injector transient fuel maps on this evidence.
- The `0x0F050` Q7 channel-weight vector belongs to the separate `FFFF1598 → sub_47988 → FFFF1D24+2×ch` correction/qualification branch. Its `FFFF1106+2×ch` producer remains open. This is not the `FFFF1247 → sub_4A784` timer-builder scratch path.
- `sub_4B498` is a parallel feedback/baseline update: it reads the channel delta and transient/coefficient inputs, updates `S16[FFFF11CC+2×ch]`, and can refresh `U16[FFFF15C8+2×ch]` from `U16[FFFF1D66+2×ch]`. It is not the final timer-register writer; that is `sub_28794`.

## 6. Remaining parameterized boundary

The software path is now connected from target-side transient/channel inputs through the final ATUII compare-register bank. Keep all of the following explicitly unassigned unless separate target proof becomes available:

- engineering meaning/scale of the `0x14E08/0x14E09` vector difference and `FFFF1247`;
- physical identity of the upstream inputs to `FFFF84B8`, `FFFF84ED), and `FFFF85A9`, and any MAF/airflow interpretation of the lookup coefficient `FFFF124C`;
- fuel mass, injector K, injector dead-time, AFR/lambda and target equivalence;
- EXTAL frequency, DCNT clock/prescaler, compare-count-to-time conversion and injector electrical on-time;
- timer output pin, external driver topology/polarity, and channel-to-cylinder mapping.

The known ADC0/PID-0x42 voltage source that contributes to `FFFF1D6E` does not make `FFFF1D6E` milliseconds or microseconds; it remains an internal additive timer-correction word.

**Disposition:** `SOFTWARE_MERGE_TO_ATUII_DCNT8A_D_COMPARE_BANK_ESTABLISHED; PHYSICAL_OUTPUT_AND_UNITS_PARAMETERIZED`.

RECORD_ONLY. No ROM, LST, A2L, XML/XDF, calibration values, axes/scalings, code, build scripts, ECU state, live vehicle or physical hardware was changed or tested.
