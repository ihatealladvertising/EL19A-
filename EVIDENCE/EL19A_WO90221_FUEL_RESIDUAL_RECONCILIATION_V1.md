# WO90221 V8 fuel subsystem reconciliation V1

**Date:** 2026-12-06
**Target:** EL19A / MR18DE MT / SH7058 / FID `8CMCKRN5`
**ROM:** `VERSA f501.bin`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**Work order:** `CONTROL/WO90221.md` — CLOSED / BOUNDED COMPLETE (2026-12-06), completed by `chatgpt-integrator-wo90221-20261206`

## Executive disposition

WO90221's first V8 increment resolves a positive semantic contradiction: `0x0ED64` is not a fuel-cut map. Together with its omitted companion `0x0EDA0`, it is a strict/soft coolant-temperature plausibility threshold pair, sharing one NTC-derived byte query and contributing only to a status verdict/enum path. The pair is corrected in V8 and retained as raw UBYTE because the physical °C conversion and the downstream meaning of the verdict remain unresolved.

The previously working `0x0A552` multiplier candidate is preserved. The evidence does not establish a final injector pulse-width, fuel-quantity, or target-AFR endpoint, so no K-multiplier or injector-latency units are promoted. Several other candidates have structural query/reader/blend evidence but lack a fuel-specific functional identity.

## 1. Address-by-address disposition

| Address/family | Target facts already established | V8 disposition | Boundary / no-repeat |
|---|---|---|---|
| `0x0A552` | 16×16 UBYTE; Y=`0x0E291` with reader-internal ×4 query-coordinate transform; X=`0x0E339` raw. Two callers (`0x29188`, `0x37CC6`); query contexts include U8 `FFFF857A` and `(r10)+0x46`; values 112..138 with 128 as the neutral multiplier candidate. Result is stack-staged / second caller chains into `0x0A272` and staging `FFFF2F00+0x3EA`. | **KEEP existing `[SH7058-CONSENSUS]` working object and `Data_Pct_x0p78125` display scaling.** Do not regress to raw. Mark provenance consensus-only (`is_target_proof=false`). | No verified injector PW, fuel-mass, or target-AFR sink. The ×4 operation is reader coordinate arithmetic, not a physical unit. No claim of measured lambda/AFR. Reuse WO90065 / WO65305 records; do not repeat axis or caller work. |
| `0x0ED64` | 16×1 UBYTE, reader `sub_22E10` inside `sub_488BA`; query U8 `FFFF84B8` (= rescaled AN27 NTC coolant-temperature image). Strict threshold against U8 `FFFF85A9`; result contributes to `FFFF34D2.bit6` / 0–1 verdict path and `FFFF11F3` enum-state input. | **RECLASSIFY** from “Fuel Cut Bosch” to `[P] Coolant-Temperature Strict Plausibility Threshold Curve`; category `Diagnostics//Coolant Temperature Plausibility`; remain `Raw_UBYTE`. | No physical °C mapping. Meaning of `FFFF85A9`, status bit downstream interpretation, and enum state remain unresolved. No actuator/fuel/spark endpoint. |
| `0x0EDA0` | 16×1 UBYTE companion curve, read by the same helper in `sub_488BA` with the same U8 `FFFF84B8` query. Soft threshold on alternate verdict branches; payload bytes `78 78 78 78 78 70 58 54 50 4C 48 38 38 38 38 38`. The 16 bytes are embedded within a `.sdata` string body but are explicitly addressed and consumed by the target lookup. | **ADD** missing `[P] Coolant-Temperature Soft Plausibility Threshold Curve`; category `Diagnostics//Coolant Temperature Plausibility`; `Raw_UBYTE`; static raw query grid `0,16,...,240`. | Same unresolved °C mapping and verdict semantics as 0x0ED64. This is not a seventeenth point: `0x0EDB0` is a separate null terminator. |
| `0x0EE68` | 16×1 UBYTE coolant-temperature query curve in `sub_48D2E`; U8 `FFFF84B8`; value is conditioned/floored and published to `FFFF1384`. | **KEEP** existing raw candidate; axis caption now records the `FFFF84B8` raw query coordinate. | Publication-cell consumer/meaning unresolved. No °C conversion. |
| `0x0F01C` | 16×1 UBYTE coolant-temperature query curve in `sub_48D2E`; U8 `FFFF84B8`; combined with `0x0EE68`, floored by separate 4-entry bin table `0x0F02C`, and published to `FFFF1441`. | **KEEP** existing raw candidate; axis caption now records the `FFFF84B8` raw query coordinate. | No °C conversion; bin selector physical domain remains unresolved. |
| `0x0F02C` | Separate 4-entry UBYTE floor lookup indexed by a 0–3 bin derived from U8 `FFFF84E4` and ROM thresholds `0x0E21A..0x0E21C`; chosen value floors both `0x0F01C` and `0x0EE68` curve results before publication. Raw values `38,48,54,62`. | **ADD** separate `[P]` raw four-entry lookup with static index axis 0..3. | Physical meaning of the bin selector remains unresolved; do not label it coolant degrees, gear or load. |
| `0x0C0D6` | 16×16 UWORD; reader `sub_22D30` PC `0xA95D2`; query U16 `FFFF859C+0x16`; selector U8 `FFFF1C70`; result UWORD `FFFF2936`, plus a related FFFF2150 staging store. WO65338 found no indexed downstream reads of `FFFF2936`. | **KEEP raw/provisional.** No fuel category or scaling promotion. | Caller/geometry already known. Physical axes, result meaning and indirect-entry consumer remain unresolved. Only a genuinely new bounded indirect/consumer observation would change disposition. |
| `0x10206` / `0x10226` and `0x10CC2` / `0x10CE2` | 16-point UWORD alternatives; common axis `0x109B4`, query U16 `FFFF9878`; selected by `FFFF1E13.bit3`; results stage `FFFF2B4E/FFFF2B50`, then enter weighted correction/blend processing. The later blend destination is `FFFF2286`. | **KEEP structural candidates; no fuel/AFR/injector identity promotion.** | Selector/reader/blend paths are already recorded. A blend result is not a fuel quantity endpoint. Do not repeat WO65008/WO65305. |
| `0x10286` | 16-point UWORD lookup, axis `0x1072C`, query U16 `FFFF16C2` (conditionally refreshed from `FFFF84FE`); output `FFFF158C` is a blend weight for `0x0D456/0x0D656`. | **KEEP raw/provisional blend-weight identity.** | It is not a K-multiplier or injector dead-time table on current evidence. Do not repeat WO65278. |
| `0x10BC8` / `0x10BD8` | 8-entry UWORD pair; non-monotonic axis causes all nonnegative U16 queries to select terminal index 7, yielding effective zero; observed consumers subtract `0x8000`. | **RETAIN but flag functionally inert under current bytes.** | Not a productive physical fuel curve. Do not repeat FND-000044 / REC-000047. |
| `0x12A4E` / `0x12D18` | 16-point UWORD alternatives, shared axis `0x12C3E`, query U16 `FFFF9878`, selector `FFFF1E13.bit3`; paired with Release-1 `0x12A6E / 0x12D38`. | **KEEP unresolved selector-pair candidates.** | No proven fuel, K-multiplier or injector-latency role; no donor-only label transfer. |
| `0x0AC62 / 0x0ACA2 / 0x0ACE2 / 0x0AD22` | Target reader/query and runtime staging already traced; axes and query coordinates are recorded. | **KEEP raw/provisional transient-response candidates.** | No verified fuel-schedule or injector-PW endpoint. Juke `mMTEX1` temperature mapping remains donor-only. Do not repeat completed reader/axis work. |
| `0x0AB62 / 0x0AB72` | Existing structural candidates in the fuel-cut family; bounded work found no actuator/injector/spark endpoint. | **KEEP generic/raw candidates; remove any implication that an actuator role is established.** | Do not repeat WO65822/WO65831 negative scans. |
| `0x0ED64 / 0x0EDA0` fuel-cut hypothesis | FND-000018 / REC-000022 positively contradict the old RPM/fuel-cut labelling: the input is coolant temperature, and the only outward result is a plausibility status verdict/enum input. | **CLOSED RECLASSIFICATION** as above. | No RPM query exists in the reader. No actuator/fuel-cut endpoint is reached. |
| K-multiplier / injector latency scalars | WO65813 says K-value and injector dead-time/latency were NOT LOCATED. WO64902 keeps voltage-dependent candidates `0x0FC40/0x110DA` and `0x0FB32/0x10A74` (query `FFFF84BE`) but explicitly lacks identity proof. | **NO scaling/unit/function promoted. Keep candidate leads raw.** | No 14V, dead-time, or K-value semantics from voltage query or donor labels alone. Do not repeat completed negative searches. |
| OBD PID `0x44` / `0xB9B18` | Handler arithmetic is `clamp((U16[FFFF1C7A] × U16[FFFF1C9A]) / 0x0E5B, 0, 0xFFFF)`. FFFF1C9A has a confirmed writer; FFFF1C7A writer remains unresolved under the bounded search. Divisor derivation and physical interpretation of both operands are unresolved. | **KEEP as a raw arithmetic/diagnostic record; no commanded-AFR, fuel mass or injector duty scaling promotion.** | Do not relabel output as proven target equivalence ratio; no additional producer scan absent new path evidence. |

## 2. Corrected coolant plausibility family detail

### Strict threshold 0x0ED64

- ROM extent: `0x0ED64..0x0ED73`, 16 bytes, UBYTE, 16×1.
- Raw values: `120,120,120,120,120,100,96,92,88,84,84,72,72,72,72,72`.
- Reader: `sub_488BA`, `sub_22E10`; query: U8 `FFFF84B8` (AN27 rescaled NTC coolant-temperature image).
- Use: strict threshold vs U8 `FFFF85A9`; result participates in status verdict and bit6 of `FFFF34D2`.

### Soft threshold 0x0EDA0

- ROM extent: `0x0EDA0..0x0EDAF`, 16 bytes, UBYTE, 16×1.
- Raw values: `120,120,120,120,120,112,88,84,80,76,72,56,56,56,56,56`.
- Reader: `sub_488BA`, `sub_22E10`; same U8 `FFFF84B8` query.
- Use: soft threshold on alternate verdict branches; same outer status-verdict path.
- Layout caveat: the bytes overlap the tail of a `.sdata` string body; target code deliberately loads the exact pointer and interpolates these bytes. `0x0EDB0` is the string terminator, not part of the table.

### Common query grid

`sub_22E10` uses `idx=q>>4`, `frac=q&0x0F`, interpolating adjacent byte entries across the 0,16,...,224 breakpoints; q>=240 returns entry 15. The V8 static axis data is a raw display coordinate only. No °C mapping, RPM conversion or voltage conversion is applied.



### 0x0F02C — separate four-entry coolant-curve floor table (V8 addition)

FND-000019 / REC-000023 establish ROM extent `0x0F02C..0x0F02F`, UBYTE values `38,48,54,62`. The target reader computes a 0–3 bin by comparing U8 `FFFF84E4` against the three ROM thresholds `0x0E21A..0x0E21C`; the selected byte is used as a lower floor for both `0x0F01C` and `0x0EE68` curve results before publication. The bin's physical meaning remains unresolved.

V8 now includes `0x0F02C` as a distinct `[P]` four-entry raw UBYTE lookup with static index coordinates 0,1,2,3. It is not assigned a coolant °C axis, gear, mode or load label. Its separate placement and four-point extent are preserved; it is not treated as part of the 16-point `0x0F01C` curve.

## 3. Fuel-related semantic/physical promotion boundary

V8 already carries the `0x0A552` `[SH7058-CONSENSUS]` multiplier candidate with working `Data_Pct_x0p78125` scaling (128 displays as 100%). This increment preserves it rather than reverting it to raw. The target byte values and 128-neutral relationship support that useful multiplier display, but do not establish final injector pulse width, fuel mass, or a target-AFR output. Its donor/functional role remains `is_target_proof=false` in V8 provenance.

None of the other listed live UWORD curve/blend candidates converges on a target-confirmed injector/fuel-quantity endpoint in the reviewed records. Therefore this increment intentionally does not assign any of them MAF, K-multiplier, injector dead-time/latency, cranking fuel, purge, AFR, lambda, or fuel-mass identities.

## 4. K-value / injector latency boundary

WO65813 records K-value and injector dead-time/latency as NOT LOCATED. WO64902's voltage-dependent candidate pairs `0x0FC40/0x110DA` and `0x0FB32/0x10A74` are retained as voltage-query leads on `FFFF84BE`, not relabelled as injector latency. The completed target traces were read and reused: WO90129 (`EVIDENCE/EL19A_WO90129_TRACE_V1.md`, blob `47ff3711c96668e00a4b91472104429c3cadd72f`) finds a single `sub_22F54` call at PC `0x9154A` with R4=`0x110DA`, R5=`0x0FC40`; the result is extended/compared at `0x91556` and controls GBR flag bytes. WO90130 (`EVIDENCE/EL19A_WO90130_TRACE_V1.md`, blob `bb04f23951ea4573e1d4a88382cde9346d89c9ca`) finds `sub_22F54` calls at `0x911C4` and `0x91720` with R4=`0x10A74`, R5=`0x0FB32`; results are extended/compared and control GBR flags. Both reports explicitly leave physical meaning unresolved. The board supply/voltage domain and final injector pulse-width consumer are not proven. This WO therefore makes no K-multiplier or latency unit promotion.

## 5. Evidence register

- `EVIDENCE/EL19A_WO90041_RESIDUAL_SCOPE_AUDIT_V1.md` — blob `26736a4f35dd08a79129a3c7a9aa36cc2c765d76`.
- `EVIDENCE/EL19A_FUEL_SINK_FIRST_TRACE_V1.md` — blob `c4f9d1a5959db326fbcffe4354750374e48f0ca8`.
- `FINDINGS/records/FND-000018.md` — blob `65c1c9872f34ef30bddb943ff3af4947d03f9b2f`.
- `FINDINGS/reconciliations/REC-000022.md` — blob `8c0f040be13cedda607da7b6245308bf724825c1`.
- `FINDINGS/records/FND-000019.md` — blob `8f2004cf7be77600e5fbcb331c63585b037b59ab`.
- `FINDINGS/reconciliations/REC-000023.md` — blob `eb6df096f677ed045ae8212ad47fa15317f7cb10`.
- `CONTROL/WO65822.md` / `CONTROL/WO65831.md` — bounded negative results: no fuel-cut table result reaches actuator/injector/spark endpoint.
- `CONTROL/WO64902.md` — injector candidate boundary: `0xC776..0xC936` are internal rows of the `0xC756` map, not independent injector curves; minimum PW/reciprocal/cranking candidates not found; `0xFC40/0x110DA` and `0xFB32/0x10A74` remain weak voltage leads.
- `CONTROL/WO65813.md` — family gap reconciliation: K-value and injector dead-time/latency NOT LOCATED; no candidate reaches fuel quantity/injector pulse scheduling endpoint.
- `EVIDENCE/EL19A_WO90129_TRACE_V1.md` / `EVIDENCE/EL19A_WO90130_TRACE_V1.md` — completed target-side voltage-reader traces; comparison/flag paths only, physical unit/function unresolved.

## 6. Current change boundary

V8 is changed to correct the contradicted `0x0ED64` name/category, add the directly read `0x0EDA0` companion curve, add the separate target-proven `0x0F02C` four-entry floor lookup, and annotate the shared raw coolant query coordinate for the related `0x0EE68` / `0x0F01C` curves. No physical temperature conversion was added. The `0x0A552` working scaling is preserved. All unresolved objects remain available as raw/provisional candidates.

**Disposition:** CLOSED — BOUNDED COMPLETE. All candidates in WO90221's enumerated fuel/K-multiplier/injector-latency review set have a documented keep/promote/reclassify/unresolved disposition. No additional same-architecture SH7058 conversion/name was found that can be transferred to an EL19A target without contradicting target evidence or over-claiming a physical endpoint. Existing useful consensus objects are preserved; target-proven coolant plausibility tables are corrected/added; unresolved candidates remain raw/provisional with exact boundaries. Full V8 validation is required for this final closeout commit and is recorded in the updated V8 manifest after the run.