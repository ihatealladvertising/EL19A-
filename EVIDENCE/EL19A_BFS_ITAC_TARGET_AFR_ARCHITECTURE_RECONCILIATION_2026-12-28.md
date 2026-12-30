# EL19A — BFS / ITAC / target-AFR architecture reconciliation

**Date:** 2026-12-28  
**Disposition:** Additive RECORD_ONLY synthesis of existing target-side traces and prior bounded searches.  
**Target:** VERSA f501.bin, FID 8CMCKRN5, SH7058/SH705822N, big-endian, 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned annotated LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## 1. Executive disposition

The existing EL19A evidence supports a target-side **TP-like initial cylinder-charge / pulse-width-equivalent quantity**, a target-confirmed multiplicative correction, separate warm/cold enrichment branches, runtime factor calculation, per-channel correction and hardware timer scheduling.

It does **not** establish that the normal fueling architecture is the conventional MAF × K / RPM → BFS pipeline described in donor Nissan tuning material. Nor does it establish a target AFR/lambda table, a target AFR conversion calibration, STFT/LTFT calibration, or a target-side ITAC implementation equivalent to a donor definition.

The most important distinction is:

- `0x10FEA` and `0x0A552` form a target-traced TP-like base/correction stage.
- The enrichment maps `0x09B1E`, `0x0EA90`, `0x0A652`, `0x0EBC8`, `0x0EBD8`, and `0x0EBE8` contribute through separate gated branches to a runtime factor.
- The MAF-related `0x0FEE0` route remains conditionally MAF-sourced and is not joined to the normal TP inputs.
- The AFR-like `0x0AB22` hypothesis is contradicted by its target arithmetic; it is a hysteretic threshold/state surface whose current stock output is neutralized.
- The conventional global airflow-to-load K, injector-flow constant and target AFR/lambda calibration remain NOT LOCATED.

This note reconciles the existing reports; it does not create a new calibration discovery, work-order transition or definition promotion.

## 2. Target-proven TP-like starting quantity

In `sub_28C36`, two distinct lookups are combined:

1. `U8[FFFF84BF]` is transformed and used to query the eight-point UWORD curve at ROM `0x10FEA`; the interpolated result is stored at `FFFF1848` and denoted W.
2. The raw runtime queries `U8[FFFF857A]` and `U16[FFFF85DA]` select/interpolate the 16×16 UBYTE surface at ROM `0x0A552`; its result is denoted M.

Target fixed-point arithmetic is:

```text
N = floor((W * M) / 512)
U16[FFFF84AC] = N
U16[FFFF8496] = min(4 * N, 0xFFFF)
```

At M = 128, the final TP-like word is W apart from the documented truncation. Thus `0x0A552` is a **target-confirmed multiplicative TP correction surface**, neutral at raw 128. Its X query `FFFF857A` remains a raw runtime state/query domain; it must not be renamed airflow, BFS load, throttle angle or volumetric-flow ratio from donor resemblance. Its Y query is RPM.

The periodic `sub_20DCE` snapshot copies `FFFF8496` to `FFFF8494`. That working quantity (or alternate `FFFF1024`, selected by mode) is consumed by the normal four-channel calculation.

M4R A2L `mTTPINT` / function `KF7-304.2[21]` is a strong *comparative* clue for an initial TP / “pulse width equivalent to cylinder air quantity” interpretation of `0x10FEA`. The M4R `COMP_0052 = 1/2048 ms` conversion is donor evidence only: EL19A timer calibration does not independently establish that scale for `0x10FEA`.

## 3. Warm/cold enrichment and runtime factor

The target-side fuel-enrichment trace establishes two branches which join at `FFFF1C8C`:

### High-ECT weighted branch

- `0x09B1E` is a 4×4 UBYTE step-selected table, using raw binned query bytes `FFFF85A4` and `FFFF849A`.
- `0x0EA90` is an eight-point ECT-indexed UBYTE curve using `FFFF84B8`.
- Their product is subject to a step/slew limiter and staged at `FFFF12FA`; the active path has explicit state gates and a bypass sentinel.

### Warm and cold correction branch

- `0x0A652` is a 4×4 UBYTE interpolated input to a multiplicative warm correction term. Its two query domains are raw runtime bytes; their physical units are not established.
- `0x0EBC8`, `0x0EBD8`, and `0x0EBE8` are three eight-point UBYTE curve inputs to a gated cold correction product. `0x0EBC8` uses an ECT-derived fixed grid; the other two use explicit raw axes at `0xE092` and `0xE09A`.
- The warm and cold contributions are branch/state dependent; the cold three-factor product must not be assumed to run unconditionally.

The branches join in `sub_4DAB0` at UWORD `FFFF1C8C`. `sub_4E034` forms `FFFF1C9E` from the fixed `0x4000` term, the warm/cold result, the slew-limited term and another runtime contribution, with saturation/sentinel handling. `sub_4E144` then combines `FFFF1C9E`, `FFFF1C9C`, the `FFFF1054+0x4F4` term and flag-selected correction logic to produce runtime UWORD `FFFF1C9A`.

`FFFF1C9A` is a high-confidence runtime multiplicative operand consumed by `sub_5425C`. Its physical normalization is unresolved. Its co-use in Mode 01 PID 0x44 reporting does **not** prove it is a directly calibrated lambda/AFR target.

## 4. Per-channel arithmetic and timer contribution

`sub_5425C` combines `FFFF1C9A`, dynamic `FFFF1471`, and the selected `FFFF8494` / `FFFF1024` UWORD factor. The shared `sub_223FC` helper executes seven arithmetic-right shifts (including its RTS delay-slot instruction), so the normalization of `FFFF1C9A × FFFF1471` in this caller is ASR7, not ASR6. The normalized result is multiplied by the selected UWORD factor and shifted right 15 before the channel word is stored at `FFFF1D66+2*ch`. The routine conditionally refreshes a separate baseline at `FFFF15C8+2*ch`, then writes a signed clamped difference to `S16[FFFF119C+2*ch]`.

The dual-write and signed-delta edge is explicitly resolved by `EVIDENCE/WO90366_OPEN_EDGE_RESOLUTION_V1.md` and REC-000095. Do not confuse `FFFF1D66` (channel base), `FFFF15C8` (reference/baseline) and `FFFF119C` (signed difference).

`sub_4A784` consumes the signed delta with additional channel/state inputs, the shared coefficient `FFFF134E`, and the additive word `FFFF1D6E`. It writes `FFFF126E+2*ch`, calls `sub_543CC`, and stages `FFFF1276+2*ch`. `sub_28794` consumes the four values and programs the ATUII DCNT8A..D compare bank at `FFFFF640+2*ch`.

The timer setup and local conversion have also been reconciled: DCNT8A..H is clocked at EXTAL/32; the accepted `FFFF1276` value v contributes `floor(25v/8)` timer counts. The nominal local time contribution is `100v/EXTAL` seconds. The fitted board EXTAL and equivalence to electrical injector-on time at the physical pin remain unproven.

## 5. Injector correction at FFFF1D6E — corrected equation

The ROM bytes are `0x8578 = 0x5C (92)` and `0x8E64 = 0x4B (75)`. The input `FFFF852A` is a snapshot of an ADC0 ADDR0-derived byte, not a target-proven battery-voltage measurement.

The December 24 follow-up corrected the original shift count: `sub_223FC` executes **seven** arithmetic-right shifts, counting the RTS delay-slot instruction. The current expression is:

```text
D = max(0, 0x4B + ASR7((0xAF - U8[FFFF852A]) * 0x5C))
U16[FFFF1D6E] = D
```

`sub_4A784` adds this shared word on its normal gated path. This is a target-proven additive timer-domain correction, but not yet a calibrated battery-voltage injector dead-time map, and not a millisecond quantity. Earlier ASR6 wording is superseded.

The shared `FFFF134E` coefficient is another timer-builder operand, also reused in temperature-query correction paths. It is not established as global airflow-to-load K or injector-flow calibration.

## 6. BFS / MAF / K interpretation boundary

The evidence does not prove the complete conventional chain:

```text
MAF voltage/frequency
    -> airflow transfer (e.g. g/s)
    -> global K / RPM normalization
    -> BFS or cylinder charge
    -> target fuel quantity
```

`0x0FEE0` is a 64-entry UWORD lookup with a strong Nissan donor `mQTBL` shape/function comparison and a conditional MAF-source hypothesis based on the ADC4/P0102/P0103 evidence. However:

- Its physical connector-to-MCU source bridge is not proven.
- Its target-side consumer is in the ETC target/feedback conditioning path.
- Its voltage axis and airflow output units are not proven.
- No target dataflow from the selector-4 ADC sample through `0x0FEE0` into `FFFF8494` or `FFFF1024` has been demonstrated.

Therefore `0x0FEE0` must remain a raw/provisional MAF-related conditioning candidate, not a calibrated voltage-to-g/s transfer curve or an established normal-fuel input.

No target-proven scalar with the conventional airflow×K/RPM role has been identified. `FFFF1C9A` is a runtime factor, `0x0A552` is a TP multiplier, `FFFF134E` is a shared timer/correction coefficient, and `FFFF1471` is a dynamic auxiliary factor; none is the missing global K. No calibrated injector-flow constant has been located.

## 7. Target AFR / ITAC / mTP100 adjudication

### Target AFR / lambda

The earlier bounded searches (WO64903, WO65305, WO65813 and WO65828) found no target AFR/lambda calibration, AFR conversion, STFT/LTFT limit, or cylinder-fuel-trim calibration with a target consumer chain. The later fuel traces do not reverse that result: they identify TP/enrichment/factor arithmetic and a timer sink, not a lambda target or oxygen-feedback controller.

`0x0AB22` is explicitly **not** a target AFR map. The stock surface is centred on 128; the companion `0x0EBB0` vector is all 128; post-lookup processing and 129/130 hysteresis neutralize all non-neutral stock cells, leaving `FFFF1302=128` for every cell. Its current best description remains a provisional RPM×Load hysteretic-threshold surface. The earlier direct-AFR / varying-fuel-correction theory is withdrawn.

`0x102FC` remains a raw 16-point UWORD curve with an associated axis and a provisional `mTCALABF` donor lead. Its target reader/caller arithmetic does not establish a target AFR conversion or a fuel-quantity endpoint. No donor conversion is imported.

### ITAC / mTP100

The donor descriptions and Nissan forum guidance are useful architecture clues, not target proof. The target's TP-like path is not demonstrated to be the donor's MAF-derived BFS/ITAC calculation. No target object is assigned `mTP100` or a donor ITAC meaning. Existing scalar alignment for donor `mTP100` is a byte-mismatch/structural cross-reference, not a semantic or consumer match.

### Negative result boundary

“NOT LOCATED” here means no supported target-equivalent calibration/consumer relationship in the previously bounded candidate sets and the later reused traces. It is not a claim that no oxygen-sensor feedback or adaptive fuel control exists anywhere in firmware; the negative is about the searched calibration identities and their proven integration.

## 8. Current object dispositions

| Object / state | Current disposition |
|---|---|
| `0x10FEA` | Strong provisional ECT-indexed TP initial-value / pulse-width-equivalent cylinder-air candidate; physical scale remains donor-only |
| `0x0A552` | Target-confirmed multiplicative TP correction, neutral at raw 128; X query remains raw |
| `0x09B1E` / `0x0EA90` | Target-traced gated high-ECT weighted branch |
| `0x0A652` | Target-traced multiplicative input to warm correction; physical axes/semantic details provisional |
| `0x0EBC8` / `0x0EBD8` / `0x0EBE8` | Target-traced gated cold correction inputs; raw axes/units retained |
| `0x0FEE0` | Strong conditional MAF-source/ETC-conditioning candidate; not joined to normal TP/fuel |
| `0x0AB22` | Provisional RPM×Load hysteretic-threshold surface; direct AFR/fuel multiplier interpretation contradicted |
| `0x102FC` | Raw UWORD curve; `mTCALABF` remains a low-confidence donor lead only |
| `FFFF1C9A` | Runtime Q14 multiplicative operand; physical normalization unresolved |
| `FFFF134E` | Shared timer/temperature-query coefficient; semantic unit unresolved |
| `FFFF1D6E` | ADC0-derived additive timer-domain correction; sensor identity and physical unit unresolved |
| Global airflow-to-load K / injector-flow constant | NOT LOCATED |
| Target AFR/lambda conversion / STFT/LTFT / cylinder trims | NOT LOCATED in bounded calibration/consumer searches |
| Final electrical injector-on time / injector duty cycle | NOT PROVEN |

## 9. Recommended next discriminators

Continue only with bounded work that can change the architecture conclusion:

1. Test whether the selector-4 ADC/conditional MAF-source path has a target-proven def-use route into `FFFF857A`, `FFFF8494` or `FFFF1024`. The MAF-to-normal-fuel link is the highest-value missing edge.
2. Resolve the physical normalization and upstream state inputs of `FFFF1C9A` without assuming lambda.
3. Resolve `FFFF134E` and the external/timer interpretation of `FFFF1D6E` only where their actual consumer arithmetic can distinguish a physical duration or fuel-flow role.

Do not repeat the completed `0x10FEA`/`0x0A552` arithmetic, restart a broad scanner, relabel `0x0AB22` as AFR, or import donor MAF/K/ITAC/AFR conversions.

## 10. Provenance

Primary target-side reports:

- `EVIDENCE/EL19A_TP_INITIAL_VALUE_FUEL_CORRECTION_RECONCILIATION_2026-12-23.md`
- `EVIDENCE/EL19A_FUEL_ENRICHMENT_LATENCY_TARGET_TRACE_V1.md` (including the December 24 follow-up corrections)
- `EVIDENCE/WO90366_OPEN_EDGE_RESOLUTION_V1.md`
- `FINDINGS/reconciliations/REC-000095.md`
- `EVIDENCE/EL19A_ATUII_CHANNEL8_CLOCK_AND_TP_STATE_INPUT_RECONCILIATION_2026-12-23.md`
- `EVIDENCE/EL19A_MAF_AND_K_MULTIPLIER_RECONNAISSANCE_2026-12-23.md`
- `EVIDENCE/EL19A_0AB22_MODE_FLAG_ARITHMETIC_ADJUDICATION_V2.md`
- `CONTROL/WO90233.md` and `CONTROL/WO90273.md`
- `CONTROL/WO65813.md`, `CONTROL/WO65819.md`, and `CONTROL/WO65828.md`

**Changes:** This report is an additive synthesis only. No ROM, LST, A2L, XDF, XML, calibration bytes, axes/scalings, Findings records, scanner/tooling, or work-order lifecycle was changed by this reconciliation.

## 2026-12-30 erratum — superseding the ASR6 and unscaled-input statements

The earlier ASR6 equation in this record is superseded by the exact target instruction count in EVIDENCE/EL19A_FUEL_ENRICHMENT_LATENCY_TARGET_TRACE_V1.md (2026-12-24 follow-up) and later WO90228 V11 evidence. sub_223FC has six SHAR instructions in its main body plus one additional SHAR in the RTS delay slot at 0x2240A. The caller's resulting expression is:

    D = max(0, 75 + ASR7((175 - U8[FFFF852A]) * 92))

The input's physical scale is also now established: U8[FFFF852A] is the AN0/ADDR0-derived byte staged from FFFF858A. OBD Mode 01 PID 0x42 represents this same byte at 0.08 V/count. Therefore the 175-count pivot is 14.00 V. This identifies the control-module-voltage input representation; it does not calibrate the electrical board net independently.

U16[FFFF1D6E] remains an internal additive timer/duration correction used by sub_4A784. The downstream DCNT clock is EXTAL/32, but the actual board EXTAL frequency and pin-level injector-on-time relation are not established. Do not assign ms/us or a calibrated dead-time curve.

Use the current metrology row in REFERENCE_POOL/target_metrology_register_v2.tsv and the correction in EVIDENCE/EL19A_TARGET_METROLOGY_REASSESSMENT_V2_2026-12-30.md. The original historical text and lifecycle disposition are preserved; this erratum supersedes the old calculation and input-scale boundary.