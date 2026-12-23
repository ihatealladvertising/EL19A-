# EL19A injector, MAF and K-multiplier backtrace — V2 checkpoint

**Disposition:** Supplemental, additive evidence checkpoint prepared for publication to `main`. No ROM, LST, A2L, XML, code, or work-order lifecycle status is changed.

**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, big-endian, 1 MiB.

**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned annotated LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

> **Additive reassessment — 2026-12-23:** The Section 4 conclusion that 0x0FEE0 should be excluded from the MAF candidate set is superseded as a categorical physical-source conclusion. The better-supported target acquisition is sub_2AA64(selector=4) → ADC0 ADDR4 (FFFFF808) → FFFF17B6 after >>6. Same-family 2007/2010 Versa MR18DE service material identifies ECM terminal F11-45 as the MAF signal; if the target board connects F11-45 to MCU AN4, the path is conditionally MAF-sourced. The ETC target-vs-actual-TPS consumer remains proven, while the F11-45→AN4 board bridge, table output units, exact helper grid and normal-fuel connection remain unresolved. See the dated Section 7 addendum in EL19A_MAF_AND_K_MULTIPLIER_RECONNAISSANCE_2026-12-23.md and FND-000086 / REC-000091. This does not promote a voltage-to-g/s definition.

## 1. What the injector trace now pins down

The normal-control per-channel loop processes four channels (`ch = 0..3`). The timer sink is the ATUII `DCNT8A` compare bank at `FFFFF640 + 2*ch`, written by `sub_28794`. The values reaching that bank are built through `sub_4A784` and `sub_543CC`, staged at `FFFF126E + 2*ch` and `FFFF1276 + 2*ch`, then passed to `sub_28794`.

The signed per-channel array `S16[FFFF119C + 2*ch]` is read by `sub_4A784`, `sub_4A912`, and `sub_4B498`. The later target trace `EVIDENCE/WO90366_OPEN_EDGE_RESOLUTION_V1.md` follows `sub_5425C` beyond its earlier store and proves a *second* store:

- `U16[FFFF1D66 + 2*ch]` is computed from the selected `FFFF8494` / `FFFF1024` input path, the `FFFF1C9A` ratio operand, `U8[FFFF1471]`, and fixed-point arithmetic. The selected UWORD is `FFFF8494` when `FFFF8613+2.bit0` is set and `FFFF1024` on the alternate branch.
- Under its gate, `U16[FFFF15C8 + 2*ch]` latches the reference/baseline.
- The later block at `0x5433E..0x5436A` is documented by the later edge-resolution report as computing/clamping a signed difference and storing `S16[FFFF119C + 2*ch]` at `0x5436A` (`GBR=FFFF1054`, offset `0x52 << 2 = 0x148`). `CONTROL/WO90273.md` repeats that later checkpoint. The effective destination is arithmetically consistent. However, the extracted prose in the V1 report describes the difference in `r4/r5` and then names `r5` as the stored register; I have not independently re-decoded every instruction in this later block during this pass. Treat the **second destination and the later report's signed-delta interpretation as a strong target-trace finding**, but recheck the exact register transfer before promoting the delta equation or units in XML.

This establishes a per-channel signed-delta input that influences the fire/skip qualification and timer-building path. It does **not** establish milliseconds, injector flow, mass per injection, physical cylinder assignment, or the external pin mapping. The ATUII compare bank is a hardware scheduling endpoint; without the final timebase / output-channel proof it should not be called a measured injector pulsewidth.

### Documentation chronology correction

`EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md` and the older row in `EVIDENCE/WO90366_NEW_CALIBRATION_INPUTS.tsv` state that the `FFFF119C` producer remains unresolved. Those records describe the earlier inspected range ending at `0x5433C`, where the confirmed destination is `FFFF15C8`. The later `WO90366_OPEN_EDGE_RESOLUTION_V1.md` includes the additional `0x5433E..0x5436A` block and records the distinct `FFFF119C` store; `CONTROL/WO90273.md` has a 2026-12-21 checkpoint citing that dual-write result. Therefore the best current interpretation is **two stores to two different arrays**, not one address correction that invalidates the later store. The later `FFFF119C` store is supported by the later trace/checkpoint, but its exact register-transfer equation needs the narrow instruction recheck noted above. The stale summary/TSV needs an additive supersession note when publication is permitted.

## 2. What the injector sink does and does not tell us about fuel

The trace gives us a fixed endpoint to reason backwards from, and separates several roles:

| Item | Supported role | Still not established |
|---|---|---|
| `FFFF119C + 2*ch` | Signed per-channel delta, derived relative to gated `FFFF15C8 + 2*ch`; read by per-channel qualification/filter/timer code | Physical unit and whether it is a pulse-duration delta |
| `FFFF15C8 + 2*ch` | Gated per-channel reference/baseline written by `sub_5425C` | Absolute fuel quantity or pulse duration |
| `FFFF126E + 2*ch` | Per-channel timer-building intermediate from `sub_4A784` | Engineering unit |
| `FFFF1276 + 2*ch` | Per-channel value passed to timer conversion / ATUII `DCNT8A` compare bank | Timebase, real injector on-time, and physical pin/channel mapping |
| `FFFF1D6E` / `FFFF1D04` | Separate ADC0-derived offset term entering timer compare arithmetic | Battery-voltage identity, volts, microseconds/milliseconds, or injector dead-time law |
| `FFFF134E` | ROM-derived shared coefficient used by `sub_4A784` and three additional temperature-query curve paths | Injector K, injector flow, global airflow-to-load gain, or a physical unit |
| `FFFF1C9A` | UWORD operand read directly by `sub_5425C`; the same field is used for Mode 01 PID `0x44` commanded-equivalence-ratio reporting | Exact internal conversion/engineering scale and whether it is a direct lambda target without any intermediate transformation |
| `FFFF1471` | Runtime byte multiplied into the per-channel calculation; its observed conditional update writes `0x80` (Q7 unity) | Independent cylinder trim or fixed K calibration; physical meaning of its state selectors |
| `FFFF8494` / `FFFF1024` | Branch-selected UWORD multiplier in the per-channel calculation; `FFFF8494` is the periodic mirror of the `0x0A552`-derived `FFFF8496` value | Engineering units or confirmation that this is physical throttle position, load, or air mass |
| `FFFF124C` / `FFFF1247` / `FFFF12F8` / `FFFF127E` | Distinct temperature/RPM-query, transient, state/direction and channel-selection inputs to timer construction | Exact physical conversion for each input; these are not one global multiplier |

`FFFF134E` should remain its own coefficient candidate. Its producer is the callback path based on `0x0F072` / `0x0F082`; it is reused by `0x0F33E`, `0x0F34E`, and `0x0F35E` temperature-query calculations. That shared reuse is evidence against naming it a global fuel K.

### More of the timer-builder input mix is now classified

The existing WO90233 V4/V7 fuel matrices and WO90228 V14 trace identify several independent inputs to `sub_4A784`:

- `FFFF124C` is directly written by `sub_4A4C8@0x4A566`. Its calculation combines lookups using `FFFF84B8`, `FFFF84ED`, `FFFF85A9` and ROM curves `0xE898`, `0xE860`, `0xE880`. This is a sensor-/RPM-query correction branch; source domains/units of all query bytes are not fully closed.
- `FFFF1247` is supplied by the separate `sub_4A9C8` transient / dTp correction path. Keep it distinct from the steady fuel quantity input.
- `FFFF12F8` comes from a state/polarity path involving `FFFF1DD2.bit7`; it changes the signed direction of one timer-builder term.
- `FFFF127E` is a channel-selection/mask input, not a physical scale.
- `FFFF1D6E` is a separate offset/base component. The battery-conditioned term is computed in `sub_50088` from `0xAF - U8[FFFF852A]`, multiplied by ROM `0x8578 = 92`, shifted right seven, and added to ROM `0x8E64 = 75`. The resulting value enters timer construction, but timer clock and physical units remain unknown; this is a **battery-dependent injector-offset/dead-time candidate**, not a proven millisecond value.

This decomposition is useful: the final per-channel compare value is not simply a product of one global K and a base fuel number. It includes the selected Tp-like input, commanded-equivalence-ratio operand, runtime Q7-like factor, transient and temperature/query corrections, signed state-dependent adjustment, a battery-dependent offset candidate, and a further ROM-coefficient shaping function before the timer register.

## 3. Main fuel-side correction candidate: `0x0A552`

`0x0A552` is currently the strongest identified *fuel-side compensation surface*, not the MAF transfer curve or global K scalar.

- Geometry/storage: 16×16 UBYTE.
- Payload: raw values approximately 112–138, with 128 as the neutral centre used by the current percentage-style representation.
- Lookup: `loc_28C5A` calls the lookup with axes `0x0E291` and `0x0E339`; the runtime inputs are RPM-derived `U16[FFFF85DA]` and state-derived `U8[FFFF857A]`.
- The lookup result is combined with the separate `0x10FEA` lookup result and fixed-point arithmetic to create `U16[FFFF8496]` at `0x29302`.
- Periodic `sub_20DCE` copies `FFFF8496` into rolling snapshot `FFFF8494` at `0x20E34`; the fuel calculation consumes `FFFF8494` as an input.

This is a real path from a 16×16 correction surface into a word used by the four-channel fuel calculation. However, `FFFF857A` is generated by `sub_3723C` from `FFFF1860`, `FFFF855A`, and `FFFF10BC`, with lookup tables `0x10A84` / `0x10AA4`. Its physical domain is unresolved. `FFFF8496/FFFF8494` is not proven to be airflow, load, mg/stroke, or injector quantity. Thus `0x0A552` is a fuel-path correction candidate, not the global airflow-to-load K.

## 4. The reported-MAF path is not a proven physical MAF transfer

The target software path for the value serialized as Mode 01 PID `0x10` starts with selector 4:

`sub_2AA64(0x04)` → ADC0 `ADDR4` at `FFFFF808` → `FFFF17B6` → `FFFF848E` → adjusted query `FFFF184C` → `0x0FEE0` → `FFFF84A6` / `FFFF1840` → filtered target state `FFFF1810`; a separate calculation publishes `FFFF84A8` for PID `0x10` reporting.

At `0x252AC..0x252B2`, the caller executes three `SHLR2` instructions. Each `SHLR2` shifts right by two, so the net arithmetic is `raw ADDR4 >> 6` before storing `FFFF17B6`. This instruction meaning is specified in the Renesas SH-2E / SH7058 hardware manual (SHLR2: `Rn >> 2`).

But the physical input on ADC0 channel 4 is not identified. More importantly, `0x0FEE0` is now positively placed in the ETC throttle-target conditioning path: its result is clamped and filtered into `FFFF1810`, which `sub_36E02` compares against `FFFF1820`. That makes `0x0FEE0` unsuitable for promotion as a physical MAF voltage-to-g/s transfer curve. The reported PID label does not prove the sensor wiring or g/s semantics.

The acquisition attribution to `sub_2AA64(selector=4)` is also the better-supported target path. The separate `sub_253C0` helper has its only directly identified callsites for selectors `0x1B` and `0x1F` (AN27 / AN31 thermistor paths); a register-ledger attribution of `FFFF17B6` to `sub_253C0` / ADCR2_B is a bad join.

There is no proven edge in the current bounded traces from diagnostic `FFFF84A8` / PID `0x10` or the P0101 monitor outputs into the `FFFF8496/FFFF8494` fuel calculation. Keep the reporting/ETC branch separate from the normal fuel branch until a target instruction proves the join.

## 5. Global K and injector-flow candidates — current disposition

No EL19A scalar has yet been shown to perform the SH7058 donor-style airflow-to-load calculation `load = K × airflow / RPM` using a verified airflow input and a verified load consumer. Nor has an injector-flow constant been identified by target reader and physical units.

Rejected or held look-alikes:

- `0x883A` / donor `mKAPPA`: target role is a weight in a VSS-conditioned correction blend, not fuel K.
- `0x8438 = 0x5C`: PID `0x10` serialization factor, not MAF transfer or engine K.
- `FFFF134E`: shared temperature-query coefficient / timer-builder factor; exact role and units unresolved, not global K.
- `FFFF1471`: runtime multiplier with an observed `0x80` update, not a ROM scalar or proven cylinder trim/K.
- `0x0FEE0`: ETC throttle-target conditioning path, not physical MAF transfer.
- `0x0A552`: fuel-side correction map candidate, not airflow-to-load K.
- ADC0 `FFFF17BA` → `FFFF858A` → `FFFF1D6E` / `FFFF1D04`: separate timer-offset path; not MAF or global K on current evidence.

## 6. Next bounded step

The remaining high-value gap is not another broad scan. It is a source-side join between the known normal fuel inputs and the known injector timer builder:

1. Keep `sub_5425C`'s `FFFF1D66` / `FFFF15C8` / `FFFF119C` equations as the known per-channel calculation anchor.
2. Keep `FFFF8494` and the `0x0A552` / `0x10FEA` production path separate from the reported PID-10 branch.
3. Trace the physical domains / writers of `FFFF1860`, `FFFF855A`, `FFFF10BC`, `FFFF1024`, and `FFFF1471` only where they directly determine the normal fuel quantity path; do not assume they are airflow or lambda from their names or diagnostic associations.
4. Search for a multiplicative constant only where target arithmetic actually combines verified air mass and RPM and produces the value used as load/base fuel. The target formula—not donor name or address alignment—must identify K.
5. Retain the injector offset branch separately until its input pin and timebase prove or reject a battery-voltage dead-time interpretation.

## 7. Publication status

Published to `main` as a supplemental, additive evidence checkpoint under the user's explicit instruction. The integration gate was refreshed immediately before publication and read `UNLOCKED`. `CONTROL/WO90273.md` remains `IN_PROGRESS`; this report records a bounded continuation and does not close or take over the parent WO. No other WO was claimed, no duplicate WO was created, and no lifecycle status was changed. The publication does not alter the staging XML, V22 baseline, V23 preview, ROM/LST/A2L inputs, or Findings index.

## Sources in the repository

- `EVIDENCE/WO90366_OPEN_EDGE_RESOLUTION_V1.md` — dual-write producer proof and downstream `FFFF119C` consumers.
- `CONTROL/WO90273.md` — 2026-12-21 checkpoint recording the dual-write result.
- `EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md` and `EVIDENCE/WO90366_NEW_CALIBRATION_INPUTS.tsv` — earlier bounded summary; their remaining-unresolved statement is superseded by the later V1 edge-resolution note for the second store.
- `EVIDENCE/EL19A_WO90233_FUEL_TIMER_SINK_TRACE_V1.md` — `FFFF119C` reader to `FFFF1276` to ATUII `DCNT8A` sink.
- `EVIDENCE/EL19A_CID1208_FFFF8496_MODE22_AXIS_DEPENDENCY_AUDIT_V1.md` — `0x0A552` / `FFFF8496` / `FFFF8494` source and query relationships.
- `EVIDENCE/EL19A_WO90257_LOAD_AIRFLOW_QUERY_SCALE_V1.md` — PID 0x10 and FFFF8496 writer/reporting distinctions.
- `EVIDENCE/EL19A_MAF_AND_K_MULTIPLIER_RECONNAISSANCE_2026-12-23.md` — current MAF/K candidate ranking.
- `EVIDENCE/EL19A_ETC_ACTUATOR_BOUNDARY_TRACE_V1.md` and `EVIDENCE/EL19A_0x65XXX_0x6FXXX_ETC_BATCH_SOLVE_V1.md` — `0x0FEE0` target-conditioning path.
- `CONTROL/INTEGRATION_PROCEDURE.md` and `CONTROL/INTEGRATION_STATUS.md` — publication procedure and current unlocked gate state.