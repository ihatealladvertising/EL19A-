# EL19A MAF / operating-model / fuel / A/F chain reconciliation — 2026-12-29

**Disposition:** Additive evidence reconciliation of the 2026-12-29 Gemini synthesis and the already-published target-side traces. This note corrects cross-signal over-joins while retaining newly proven software dataflow. No calibration XML/XDF, ROM, LST, A2L, or work-order lifecycle change.
**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N, 1 MiB.
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
**Pinned annotated LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Executive disposition

The 2026-12-29 target traces establish a new conditional dataflow connection from the ADC4 / `0x0FEE0` conditioning branch into the running operating-model calculation:

`ADC4 → 0x0FEE0 → FFFF1810 → FFFF1814 → FFFF183C → sub_37424 main branch → 0x094EE`.

This supersedes the earlier broad statement that the ADC4 / `0x0FEE0` branch has no connection to a normal running calculation. It does **not** prove a conventional physical `MAF g/s × global K / RPM → base fuel` model, nor does it yet prove that the resulting `FFFF84AC` word is the normal injector calculation input.

The most important new distinction is that three adjacent-looking RAM words are separate objects:

- `FFFF84A8`: reported Mode 01 PID 0x10 value (software MAF reporting).
- `FFFF8496`: separate calculated-load / PID 0x04 path, with snapshot `FFFF8494` used by the normal per-channel calculation.
- `FFFF84AC`: separate shared operating-model reference written by `sub_37424`.

Do not collapse these into a single MAF-derived TP/load/fuel value.

## 2. Newly established ADC4-to-operating-model dataflow

The established software path is:

1. `sub_2AA64(selector=4)` reads ADC0 ADDR4 at `FFFFF808`; the caller extracts the 10-bit ADC code with `>>6` and stages it at `FFFF17B6).
2. The sample is copied through `FFFF848E` and adjusted into query state `FFFF184C`. The first invocation initializes the query; subsequent invocations subtract a bounded state-derived correction.
3. `sub_369D0` queries the 64-entry UWORD_BE table `0x0FEE0` with `FFFF184C << 4`. Its result is clamped/filtered through `FFFF1840` and `FFFF1810`.
4. `sub_36E02` forms the target-versus-actual comparison contribution using filtered `FFFF1810` and `FFFF1820), with ROM/state weighting. The semantic identity of `FFFF1820` is not established.
5. `sub_37074` constructs `FFFF183C = max(0, U32[FFFF1814] + U16[FFFF1CD4] - 1)`. `FFFF1814` includes the filtered target/actual throttle comparison contribution. The `-1` is the fixed initialization sentinel from `FFFF1830), not a live sensor correction.

Thus the `0x0FEE0`-derived value is a contributor to the operating-model accumulator through the target/actual comparison path. It is **not** shown to be a direct airflow-mass variable at that point.

### Physical MAF qualification remains conditional

ADC4 is strongly associated with the ECU's MAF-circuit diagnostic input, and Nissan MR18DE service information identifies ECM terminal F11-45 as a MAF signal. However, the target board-level bridge F11-45 → PCB net → SH7058 AN4 has not been demonstrated. Keep the physical MAF assignment conditional.

The target query is dynamically corrected; the physical voltage axis, ADC reference, lookup ordinate units and direct g/s conversion remain unverified. Donor `mQTBL` similarity is useful structural evidence, not permission to import donor voltage/g/s scaling.

## 3. sub_37424 and 0x094EE: what is now proven

`sub_37424` is entry 3 in the `off_21744` callback group, following `sub_369D0). Its dispatch requires the documented service gates; the callback period remains unknown.

At the branch using `FFFF9984`:

- Nonzero selects the main operating-accumulator branch.
- Zero selects an ECT-indexed fallback path using `0x10FEA` and AN27-derived coolant input `FFFF84B8).

In the main branch, a positive `FFFF183C` is consumed with ROM UWORD `0x094EE`, ROM bytes `0x8B83` and `0x8A0A`, and the target division/interpolation helpers. A nonpositive accumulator takes a fallback subpath. The physical semantics of the `FFFF9984` gate and several additional branch gates remain unnamed.

Both branches converge on the common output stage:

`FFFF84AC = min(65535, floor(r6 × U8[FFFF18DC] / 128))`.

The direct writer observed in the complete annotated listing is `sub_37424` at PC `0x375CC`. The earlier attribution of a second `FFFF84AC` writer to `sub_28C5A` is withdrawn.

### 0x094EE disposition

The stock word is `27891 / 0x6CF3`. Its arithmetic correspondence is Q15:

`27891 / 32768 = 0.85116577`.

The new target trace supports the working name **Operating-Model Q15 Gain**. It does not establish a conventional global airflow-to-load K, an injector-flow constant, or a physical mass/air unit. The current V23 title `KCONST — Base MAF-to-TP Fuel Constant` is therefore stale and should be corrected in a later authorized XML pass; no XML change is made by this evidence note.

`FFFF183C`, `FFFF18DC`, and `FFFF84AC` retain unresolved physical domains/units. The latter's known downstream references include monitoring/qualification consumers; no target edge from `FFFF84AC` into `FFFF8494` / `FFFF1024` has been established in this trace.

## 4. Fuel-side objects and important limits

The earlier `0x10FEA` / `0x0A552` trace remains valid for its bounded path: the `0x10FEA` ECT-indexed result and `0x0A552` lookup combine into the TP-like/calculated-load state `FFFF8496), which is periodically mirrored to `FFFF8494` and consumed by `sub_5425C). Raw 128 in `0x0A552` is neutral in that correction equation.

The new `sub_37424` report corrects the `FFFF84AC` writer and describes the running operating-model branch. Do not infer from that correction that `FFFF84AC` and `FFFF8496` are aliases or that both feed the same consumers.

The initial report left the `loc_379B0` writer unresolved. The later audit in `EL19A_GEMINI_2026-12-29_OPERATING_NOTES_AUDIT.md` closes that address edge: `loc_379B0` sets GBR=`FFFF1850` at `0x379C2–0x379C4`, calls the A552 lookup at `0x37CC6–0x37CD0`, and stores its result to `FFFF18DC` at `0x37CDA`. `sub_37424` reads FFFF18DC at `0x375AA` and uses it in the FFFF84AC output at `0x375CC`. This closes the producer/reader edge, but not same-tick scheduling, physical units or any FFFF84AC → FFFF8494/FFFF1024 → injector connection.

The normal per-channel software fuel calculation remains separately traced:
`FFFF8494` or `FFFF1024` → `sub_5425C` → per-channel base/reference/delta → `sub_4A784` / `sub_543CC` → `FFFF1276` → `sub_28794` → ATUII `DCNT8A..D`.
The electrical injector-on time, fitted EXTAL, final output pin, and physical cylinder mapping remain unproven. No complete edge from `FFFF84AC` to that per-channel input chain is established.

## 5. 0x0AB22 and FFFF1C9A: corrected rich-operation / fuel-correction branch

The later target-side **V3** reconciliation supersedes V2's broader negative statement about the numeric fuel-path join. V2's local hysteresis observations remain useful, but it did not account for the separate UWORD write to `FFFF1C9C).

The V3 instruction trace establishes:

1. `sub_4E24C` reads the 8×8 UBYTE `0x0AB22` surface using RPM axis `0x0E24D` and load-like axis `0x0E022`. The processed map value is centred around 0x80 and passed through the 129/130 Schmitt-style hysteresis.
2. The same routine writes a derived UWORD to `FFFF1C9C` at PC `0x4F6C4`. This is distinct from the byte staging at `FFFF1302` described in V2.
3. In stock `loc_50374`, `sub_4E24C` executes before the ROM-option test. ROM byte `0x8CC8=0x81) has bit 1 clear; the SH-2 `TST #2` / `BT` polarity makes the branch skip the alternate `sub_4E0E4` writer. The `0x0AB22)-derived `FFFF1C9C` therefore survives this writer-selection point.
4. `sub_4E144` consumes `FFFF1C9C` with `FFFF1C9E` and `FFFF1054+0x4F4` (plus gates/corrections) to produce bounded/sentinel-capable `FFFF1C9A` at PC `0x4E1F8).
5. `sub_5425C` consumes `FFFF1C9A` in the four-channel fuel calculation. The separate `0x0F050) correction path also tests whether `FFFF1C9A > 0x4000) when constructing the shared channel-0 reference used by its four weighted channel calculations.

This establishes a real stock-ROM route from `0x0AB22` into the per-channel fuel-control calculation. It is not merely diagnostic or unused.

### What the map does not prove

The byte staged at `FFFF1302` can still be forced to 0x80 after the local state update; that V2 observation does not erase the separate UWORD write to `FFFF1C9C`. The map's high-side cells and interpolation contour shape the rich-operation threshold/state and the derived fuel-correction factor. They are **not** passed through as a continuous AFR command.

The CF48D/Nissan donor identity as a target-AFR-family map is a useful working clue, but the literal EL19A conversion `AFR ≈ 1881.6/raw` remains unproven. Do not import that conversion or label the table a calibrated continuous AFR setpoint.

### FFFF1C9A and 0x0F050 boundary

The separate 2026-12-29 source trace establishes `sub_4E144` as the positive writer of `FFFF1C9A`. Its output may be a sentinel (`0xFFFF)) under the `FFFF1C70==0x0F` gate; otherwise it is a bounded computed UWORD. Its physical unit and exact high-level identity remain unresolved. It is not a proven lambda measurement.

The `0x0F050` vector remains a provisional per-channel fuel-loop correction-weight vector. `sub_478D4` is called with channel index zero to calculate shared reference `FFFF1598`; `sub_47988` then reuses that fixed reference across four channel calculations. The `0x09796` floor can affect the `FFFF1540` scale used in the shared-reference calculation. This is a distinct fuel-correction/reference path, not proof that `0x0AB22` carries continuous AFR units.

V3 therefore supersedes V2's **no-varying-route-to-normal-injector-calculation** conclusion, while retaining V2's warning against assigning a donor-derived direct AFR conversion.

## 6. Closed-loop A/F target path remains separate pending a join


The target A/F subsystem has a real selection path in `sub_58F28), including:

- `0x09106`: Nissan donor symbol `mABFCMPV`, target A/F clamp/fallback value (raw 7350 = 14.70 AFR).
- `0x0F692`, `0x0F6B2), `0x0F6D2): target AFR curves read in the scheduler.
- `0x0F7F2`: target trim/offset curve.
- Shared axis `0x1128A`.

The separate `0x102FC` A/F sensor-conversion candidate is read in the A/F sensor module. Its physical input/voltage axis and downstream control effect require their own target-side closure.

The target evidence currently does **not** show the selected A/F target or the sensor-conversion output feeding `FFFF1C9A), `sub_5425C`, or the final injector scheduling path. Therefore the existence of a closed-loop A/F target routine is confirmed, but a complete closed-loop feedback-to-injector correction chain is not.

Likewise, `FFFF9984` selects the main operating-accumulator branch versus the ECT fallback in `sub_37424); its physical semantic identity is unresolved. It must not be labelled open-loop/closed-loop based on its branch polarity alone.

## 7. Current integrated model

The best-supported model is three related but not yet fully joined layers:

1. **ADC4 / MAF-candidate / operating-model layer:** ADC4 → adjusted lookup query → `0x0FEE0` → filtered target/actual comparison → `FFFF183C` → `sub_37424` main branch using `0x094EE) → `FFFF84AC` under its gates. Physical MAF assignment and engineering units remain conditional/open.
2. **Calculated-load / normal per-channel fuel layer:** `0x10FEA` + `0x0A552) correction → `FFFF8496` / `FFFF8494` (or mode-selected `FFFF1024`) → `sub_5425C) → per-channel timer-scheduling chain. This software path is target-traced, but mass/flow/time units and final electrical injector-on time remain open.
3. **A/F target / sensor-feedback layer:** `0x09106`, target curves and `0x102FC) sensor-conversion candidate in the A/F routines. The downstream join into the normal per-channel fuel calculation remains unproven.

These layers now include two proven, distinct routes into fuel-related calculations: the ADC4-derived operating-model route to `FFFF84AC), and the `0x0AB22` → `FFFF1C9C` → `FFFF1C9A` route to `sub_5425C). The evidence still does not justify merging them into one conventional MAF/BFS/closed-loop algorithm.

## 8. Bounded next discriminators (reuse existing work; no broad rescan)

1. Do not repeat the loc_379B0 → FFFF18DC writer audit unless contradictory evidence appears. The next discriminator is any independent target consumer/alias that joins FFFF84AC to the normal FFFF8494/FFFF1024 per-channel calculation; preserve the no-edge conclusion until such a join is shown.
2. Trace the actual consumers of `FFFF84AC) and test specifically for stores/reads joining it to `FFFF8496), `FFFF8494), or `FFFF1024). Treat the three words separately until an instruction proves an alias or copy.
3. Trace the selected A/F target and sensor-conversion results to their first consequential consumers, testing for a direct join to `FFFF1C9A) / `sub_5425C). Do not re-run the already established target selection or repeat completed `0x0FEE0` query-grid work.
4. Resolve the physical ADC4 pin/net and only then assign any physical MAF voltage/airflow units.

No new scanner development is indicated. Reuse the published reports listed below.

## 9. Source records and supersession

- `EVIDENCE/EL19A_FFFF84AC_094EE_OPERATING_MODEL_TRACE_2026-12-29.md` — current target writer, callback gates, accumulator equation, main/fallback branch, and `FFFF84AC` output equation.
- `EVIDENCE/EL19A_MAF_AND_K_MULTIPLIER_RECONNAISSANCE_2026-12-23.md`, `FINDINGS/records/FND-000086.md), and `FINDINGS/reconciliations/REC-000091.md` — ADC4 / `0x0FEE0` path and physical MAF qualification.
- `EVIDENCE/EL19A_TP_INITIAL_VALUE_FUEL_CORRECTION_RECONCILIATION_2026-12-23.md` — bounded `0x10FEA) / `0x0A552) → `FFFF8496) / `FFFF8494) path.
- `EVIDENCE/EL19A_BFS_ITAC_TARGET_AFR_ARCHITECTURE_RECONCILIATION_2026-12-28.md` — prior synthesis; its broad no-MAF-to-running-model statement is superseded by the new `FFFF183C) → `sub_37424) trace, while the no-physical-g/s/global-K/closed-loop-to-injector boundaries remain.
- `EVIDENCE/EL19A_0AB22_MODE_FLAG_ARITHMETIC_ADJUDICATION_V2.md` — explicit rejection of the `0x0AB22) varying-fuel/AFR interpretation.
- `EVIDENCE/EL19A_0F050_REFERENCE_INPUT_AND_1C9A_SOURCE_TRACE_2026-12-29.md` and `EVIDENCE/EL19A_0F050_CHANNEL0_REFERENCE_PRODUCER_TRACE_2026-12-29.md` — `FFFF1C9A) and `0x0F050) branch/reference mechanics.

The user-supplied `gem 12 29.txt` is an integration aid, not a substitute for the cited target reports. Its `0x0AB22 → FFFF1C9C → FFFF1C9A → sub_5425C` claim is supported in the limited sense established by the later V3 target trace: the rich-operation contour contributes to a derived fuel-correction operand. V2's `FFFF1302=0x80` neutralization describes a separate byte-stage and does not erase the V3 UWORD write to `FFFF1C9C`. This still does not establish a continuous AFR command or the complete closed-loop transition. The handoff's phrase “MAF → KCONST → Fuel Comp → TP → Load” remains narrowed to the conditional ADC4/operating-model path above; `0x094EE` is retained as an operating-model Q15 gain, and `FFFF84AC`, `FFFF8496`, and `FFFF84A8` remain distinct.

**Change boundary:** RECORD_ONLY. No ROM, LST, A2L, XML/XDF, calibration payload, axes/scalings, or work-order lifecycle changes. WO90273 remains IN_PROGRESS.

## Addendum — A552 writer/reader closure (2026-12-29)

The exact target listing confirms the `loc_379B0` A552 writer and its `sub_37424` reader. See `EL19A_GEMINI_2026-12-29_OPERATING_NOTES_AUDIT.md` for the full PC/GBR reconciliation. The A552 result is stored at FFFF18DC by PC 0x37CDA (GBR=FFFF1850); sub_37424 reads that byte at 0x375AA (GBR=FFFF180C), then applies the `/128` multiplier in the UWORD FFFF84AC output at 0x375CC.

This addendum supersedes the earlier unresolved-writer statements in this document. It does not merge FFFF84AC with FFFF8496/FFFF8494, establish physical map units, or prove a normal injector-output path. No calibration or XML/XDF content changed.