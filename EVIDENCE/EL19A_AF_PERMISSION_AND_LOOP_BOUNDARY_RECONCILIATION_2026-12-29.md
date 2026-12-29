# EL19A — A/F permission controls, loop-boundary adjudication and 15-surface handoff reconciliation

**Date:** 2026-12-29  
**Disposition:** Additive RECORD_ONLY reconciliation of `gem 12 29.txt`, existing V23/UpRev target traces, and the bounded A/F follow-up.  
**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB, big-endian.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned annotated LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## 1. Executive disposition

The December 29 handoff adds useful joins across the selected UpRev surface set and the engine operating-model/fuel paths. The A/F follow-up adds target-side reads for `0x9154`, `0x957A`, and `0x957C), plus a more precise adjudication of the `sub_58F16` selector and the separate `0x0910C` high-exhaust-temperature target.

The central loop-boundary conclusion remains **OPEN**:

- `0x9154`, `0x957A`, and `0x957C` are genuinely read by EL19A and retain credible sensor/permission-window calibration roles. Their outputs have not been joined to the entry/exit decision in the A/F helper.
- `FFFF860B.bit3` selects a calibrated `0x09106` reference versus an equal immediate literal in the observed `sub_58F16` call. It is not proven to be the oxygen-feedback loop flag.
- `0x0910C` is read in a heavily guarded, separate high-exhaust-temperature path. Its result bit is not a general loop-state flag, and WOT selection is not established.
- `0x0AB22` now has a proven consequence in the fuel-correction path through `FFFF1C9C` and `FFFF1C9A`, but it is a rich-operation/threshold contour, not a continuously interpreted AFR setpoint and not proof of closed-loop transition.

The A/F target-selection and sensor-qualification mechanisms are therefore best kept separate from the normal four-channel fuel calculation until a target-side feedback-to-injector dataflow join is demonstrated.

## 2. A/F permission parameters: target reads found

The donor A2L crosswalk and direct target readers align as follows:

| EL19A address | Donor symbol | Donor description | Target-side evidence | Disposition |
|---|---|---|---|---|
| `0x9154` | `mAFPSL` | Lambda-control start A/F sensor voltage | Read in `sub_553B8` at PC `0x55904`; compared with per-index runtime UWORD under other status/qualification checks | Strong candidate for an A/F sensor-start qualification threshold |
| `0x957A` | `mLMCLSLW` | Lambda-control closed-permission A/F lower limit | Loaded through pointer at PC `0x553DE`, used in the per-index qualification sequence | Strong candidate for lower permission-window bound |
| `0x957C` | `mLMCLSUP` | Lambda-control closed-permission A/F upper limit | Read through the `0x957A+2` pointer at PC `0x55494`, used in the same qualification sequence | Strong candidate for upper permission-window bound |

These are actual EL19A target reads, not just donor-address resemblance. The corresponding A2L definitions are `mAFPSL` at donor A2L address `0x8FD4`, `mLMCLSLW` at `0x937A`, and `mLMCLSUP` at `0x937C`. The donor descriptions remain useful semantic clues; target arithmetic and output use still determine the EL19A role.

The routine produces local flags `FFFF8A44` and `FFFF8A45`. `sub_55F20` reads/copies those flags to caller output locations, and they take part in the later state/record aggregation path in `sub_55518`. The bounded trace did **not** establish a direct dataflow edge from these outputs to `sub_58F16` or its caller.

**Conclusion:** retain the three permission symbols as credible target-aligned calibration roles. Do not yet call them the actual closed-loop enable/disable thresholds; their direct output-to-loop-boundary join is missing.

## 3. `sub_58F16`: correct entry and actual selector behavior

The helper begins at `0x58F16`. The previously used name `sub_58F28` was an address-label mistake: `0x58F28` is a prologue instruction that sets GBR to `FFFF8D90`.

The observed parent is `sub_58BF8`, which calls `sub_58F16` at PC `0x58D7E`. The parent derives the selector from `FFFF860B.bit3):

- When `FFFF860B.bit3` is **set**, the helper reads calibrated UWORD `0x09106`.
- When the bit is **clear**, it uses immediate UWORD `0x1CB6`.

Both sources are numerically identical in stock: `0x09106 = 0x1CB6 = 7350`. At the donor x0.002 presentation, this is 14.70 A/F. Therefore the branch selects a *source*, but it creates no numerical difference in the pinned stock calibration. This is not evidence of a live open-loop/closed-loop transition.

The parent passes a query sourced from `U8[FFFF84B4+3]`. The helper also performs its initial lookups through shared axis `0x1128A) and curves `0x0F692`, `0x0F6B2`, and `0x0F7F2`.

A separate optional `0x0F6D2` lookup is gated by `FFFF8531 <= 2` and a nonzero incoming `r11`. In the observed parent call, `r11` is loaded with the nonzero pointer/value context `FFFF1D8E`, so the effective runtime discriminator in that call is the `FFFF8531` comparison. Project context associates this snapshot with vehicle speed / PID 0x0D, making a stationary/low-speed-related branch plausible; it does not establish the physical meaning of the curve or turn the selector into a general loop-state bit.

## 4. `FFFF860D.bit3` / `FFFF860B.bit3`: source still unresolved

The established refresh copies `FFFF860D` into `FFFF860B`; therefore the latter is a mirror at this boundary, not an independently generated flag.

The bounded follow-up inspected two nearby state-byte mutators:

- `sub_B119A` rebuilds bits 0, 1, 2 and 4 of `FFFF860D` from per-channel status-record bits. Its read/modify/write sequence preserves bit 3; it does not set or clear it.
- `sub_B12A6` updates bit 6 and likewise does not explain bit 3.

These results do not repeat or supersede the older direct-reference audit in WO64845. They only establish that the two inspected mutators are not the bit-3 producer. An initialization, indirect/aliased writer, another callback or other source remains possible.

**Disposition:** `FFFF860D.bit3` producer and physical meaning OPEN. Do not label either mirror bit as the A/F closed-loop state.

## 5. Separate `0x0910C` high-exhaust-temperature path

The guarded path around `loc_5446C` reads `0x0910C`, aligned with donor `mABFHT` (“high exhaust temperature richening control target A/F”, raw 7275 / donor x0.002 = 14.55). It is separate from the `sub_58F16` / `0x09106` source-selection branch.

The reader is only reached after a conjunction of runtime/status and comparison gates, including the per-channel status byte at `FFFF1E7C+4+index`, bits in `FFFF355B`, `FFFF1D99+0x75`, `FFFF34B8), and `FFFF3628+1), comparisons involving `FFFF849A`, `FFFF84B4`, `FFFF8798`, `FFFF859C`, and `FFFF84D4), and additional `sub_224EC` predicates. The fallback path uses `FFFF85B6).

On the selected path, the routine sets/clears `FFFF1D99.bit3` as a **result/status indicator** for whether the `0x0910C` target was selected and loaded. The input guard `FFFF1D99+0x75.bit4` is a distinct bit and must not be conflated with this result bit.

No explicit WOT boolean or WOT-specific caller context has been established. The donor `mABFHT` high-exhaust-temperature interpretation remains a credible candidate; calling it a WOT enrichment target is not supported yet.

## 6. Reconciliation of the 15 selected UpRev surfaces

The handoff's selected-surface inventory is retained as an investigation index, with the following target-side status and qualification boundaries:

| Address | Current working role | Qualification / unresolved boundary |
|---|---|---|
| `0x095D6` | Hard rev-limiter entry/recovery parameters; selected words scale by 12.5 RPM, with an alternate mode branch | Keep the entry/recovery pair distinct from the unbranched 4600-RPM value; preserve recovery below entry |
| `0x09746–0x09752` | QH0-associated, PI-like correction-state parameter block | Target arithmetic supports I-like update, P-like output, seed/reference and reseed boundary roles; donor LV/RV PI aliases do not align as equivalent gains/bounds; units and physical endpoint unknown |
| `0x0FEE0` | 64×1 UWORD fixed-grid lookup in the ADC4-conditioned operating-model path | Full extent `0x0FEE0–0x0FF5F` (128 bytes); `sub_22E98` clamps at query `0x3F00` and fetches the final UWORD at base+`0x7E`. ADC4/MAF physical connector bridge and voltage/g/s scaling remain conditional/unproved |
| `0x0AB22` | RPM × load rich-operation / fuel-correction contour | 130/129 hysteresis and `FFFF1C9C → FFFF1C9A → sub_5425C` path are established by V3; not a continuous AFR command or proven global closed-loop transition |
| `0x0CD56` / `0x11FC4` | Paired 16×16 QH0 / throttle-torque maps | Preserve the byte-identical pairing unless intentionally testing mismatch/fault behavior; physical torque units remain unassigned |
| `0x0D8D6` | 16×16 engine-operating / torque-model map candidate (`mTENGMAP` family clue) | Target interpolation and centered state path are established; literal Nm scale and physical query units are not |
| `0x0A552` | 16×16 UBYTE lookup; target output is used as a `/128` multiplier in the traced operating-model stage | `loc_379B0` writes the A552 result to `FFFF18DC` at `0x37CDA`; `sub_37424` reads it at `0x375AA` and applies it before writing `FFFF84AC` at `0x375CC`. Keep this separate from the other A552 consumer that contributes to `FFFF8496/FFFF8494`; physical table semantics/units remain provisional |
| `0x097F4` | Shared UWORD normalizer used in load/operating-model calculations | Stock 30914; participates in multiple calculations, so changing it rescales several dependent domains rather than a single display value |
| `0x094EE` | Operating-model Q15 gain (27891 / 32768 = 0.85116577) | Do not retain the handoff's “KCONST/base injector-flow constant” label; target trace does not prove conventional MAF×K/RPM or injector-flow units |
| `0x09700` | Torque-reserve correction engagement threshold and QH0 state seed | 8192 selects the corrected candidate in one path and initializes the QH0-related state; not a speed limiter |
| `0x09796` | Shared correction floor / ADC0 timer-offset parameter | Target uses include a 172 floor and a separate scaled timer-offset calculation; not proven battery voltage, dead time, milliseconds or minimum pulsewidth |
| `0x0F050` | Four-channel Q7 fuel-loop correction-weight vector | 128 is unity in its positive-delta branch; shared channel-0-derived reference and downstream physical endpoint remain unresolved |
| `0x0EDF0` | ECT-indexed idle-speed target curve | Output is used as a 12.5-RPM-scaled target in idle speed/torque/spark consumers; retain ECT conversion caveat |
| `0x0D856` | Neutral-stock gated QH0/torque correction-map candidate | All cells are `0x8000`; gated interpolation/blend is target-observed, but the actual physical effect is not demonstrated in stock |

The handoff's statement that only one item in the selected set is changed in the compared image is not used as functional evidence here. This reconciliation relies on the stock target, target readers, arithmetic and established consumer chains.

### Important MAF / operating-model correction

The ADC4 / `0x0FEE0` path now has a conditional software dataflow into `FFFF183C) and the nonzero-`FFFF9984` main branch of `sub_37424), where `0x094EE` participates before the separate `FFFF84AC` output. This supersedes the earlier broad “no ADC4 / 0x0FEE0 connection to a running calculation” statement.

It does **not** prove that the query is a calibrated MAF voltage, that the ordinate is g/s, that `0x094EE` is global fuel K, or that `FFFF84AC` feeds the normal `FFFF8494/FFFF1024 → sub_5425C` per-channel fuel calculation. Keep `FFFF84A8` (PID 0x10 MAF reporting), `FFFF8496` (calculated-load path), and `FFFF84AC` (operating-model output) distinct.

The initial handoff claim has since been confirmed by the listing: `loc_379B0` establishes GBR=`FFFF1850`, calls A552, and stores the result to `FFFF18DC` at `0x37CDA`; `sub_37424` reads the same byte at `0x375AA`. See the addendum and `EL19A_GEMINI_2026-12-29_OPERATING_NOTES_AUDIT.md`. The producer address edge is closed; the broader A/F loop boundary remains OPEN.

## 7. Integrated A/F and fuel-mode model

The supported architecture currently has at least three separate layers:

1. **A/F target/sensor qualification:** the `0x09106` / `0x0F692` / `0x0F6B2` / `0x0F6D2) helper, the permission-window readers `0x9154/0x957A/0x957C), and the separate `0x0910C` guarded target path. Their complete output-to-injector or loop-transition joins remain open.
2. **Rich-operation/fuel-correction mode:** `0x0AB22) with the 130/129 hysteresis; the derived `FFFF1C9C) survives the stock writer-selection branch, feeds `sub_4E144) / `FFFF1C9A), and that word is consumed by the four-channel `sub_5425C) calculation. This is a real fuel-control path, but not a literal continuously varying AFR target.
3. **Normal per-channel fuel/timer computation:** `FFFF8494` or `FFFF1024` enters `sub_5425C), then per-channel state/delta and timer-scheduling code. Final electrical injector-on time and the feedback contribution into this path remain unproven.

Thus `0x0AB22` is not merely diagnostic or unused, but its fuel-mode contour should not be equated with the complete closed-loop A/F boundary. Similarly, `0x9154/0x957A/0x957C` are genuine permission/qualification parameters but are not yet proven to be the loop transition bits.

## 8. Bounded next discriminators

1. Resolve the producer/initialization/alias path for `FFFF860D.bit3`, without repeating the completed direct-reference inventory in WO64845.
2. Trace the caller/dispatcher context of `loc_5446C` to determine whether the guarded `0x0910C` path is specifically exhaust-temperature-triggered, WOT-associated, or another operating condition.
3. Trace the output flags copied from `FFFF8A44/FFFF8A45` and the output of `sub_58F16` to the first consequential A/F control and fuel consumers.
4. Do not repeat the loc_379B0 A552/FFFF18DC writer check. The remaining O2 task is the actual feedback-error/permission-to-STFT/LTFT writer join; the upstream FFFF860D.bit3 producer and A/F target-to-integrator transition remain OPEN.

No new broad scanner is indicated. Reuse the existing reports and pinned listing.

## 9. Source records

- `gem 12 29.txt` — user/Gemini synthesis and selected UpRev 15-surface handoff.
- `EVIDENCE/EL19A_MAF_OPERATING_MODEL_FUEL_AFR_CHAIN_RECONCILIATION_2026-12-29.md` — ADC4/operating-model and fuel/A/F architecture reconciliation.
- `EVIDENCE/EL19A_FFFF84AC_094EE_OPERATING_MODEL_TRACE_2026-12-29.md` — exact callback/output arithmetic and `FFFF183C` lineage.
- `EVIDENCE/EL19A_0AB22_FUEL_PATH_RECONCILIATION_V3_2026-12-29.md` — supersedes V2's broad negative fuel-path conclusion and records the `FFFF1C9C → FFFF1C9A` route.
- `EVIDENCE/EL19A_0F050_REFERENCE_INPUT_AND_1C9A_SOURCE_TRACE_2026-12-29.md` and `EVIDENCE/EL19A_0F050_CHANNEL0_REFERENCE_PRODUCER_TRACE_2026-12-29.md` — `FFFF1C9A` and shared channel-0 reference.
- `CONTROL/WO64859.md` and prior WO64845 — `FFFF860B/FFFF860D.bit3` source boundary; no repeated direct-reference census.
- Pinned annotated listing, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`, plus donor A2L `64811000p2_m(1).a2l` for the three permission-symbol descriptions.

**Change boundary:** RECORD_ONLY. No ROM, LST, A2L, XML/XDF, calibration payload, axes/scalings, tooling, live-ECU data, or work-order lifecycle changed.

## Addendum — Gemini operating-notes audit (2026-12-29)

The loc_379B0 → FFFF18DC writer candidate is now confirmed by the pinned target listing: GBR is set to FFFF1850 at 0x379C2–0x379C4; the A552 result is stored to GBR+0x8C (=FFFF18DC) at 0x37CDA. sub_37424 reads that same byte at 0x375AA. See `EL19A_GEMINI_2026-12-29_OPERATING_NOTES_AUDIT.md` for the full separation of FFFF84AC from FFFF8496/FFFF8494.

The note's proposed FFFF860D.bit3 producer at 0x470DE is rejected: sub_470CC sets GBR=FFFF85C4 at 0x470D0, and MOV.B @(0x49,GBR),R0 at 0x470DE reads FFFF860D. The following TST tests bit 3; this PC does not write the byte. The upstream producer remains OPEN.

No evidence in the note supplies a complete PI/integrator write path or exact FFFF8A44 → FFFF33CC store PC. Therefore the STFT/LTFT update loop, the proposed 0x6400 unity override, and the A/F-target/sensor-to-trim join remain OPEN. The new A552 writer closure does not close those A/F boundaries.

RECORD_ONLY. No ROM, LST, XML/XDF, calibration payload, axes/scalings or tooling changed.