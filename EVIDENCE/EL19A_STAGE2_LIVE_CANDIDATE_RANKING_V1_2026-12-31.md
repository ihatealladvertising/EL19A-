# EL19A Stage 2 Live Candidate Ranking V1 — First-Pass Allocation

**Date:** 2026-12-31  
**Target:** Stock engineering reference `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N  
**Status:** First-pass ranked candidate register. **Not** a frozen descriptor manifest and **not** a calibration-value proposal.  
**Controlling strategy:** [One-shot Stage 1 / Stage 2 live-allocation decision](EL19A_ONE_SHOT_STAGE1_STAGE2_LIVE_ALLOCATION_DECISION_2026-12-31.md).  
**Technical authority:** [Sport-first / 7,000 rpm correction](EL19A_SPORT_FIRST_7000RPM_PLAN_CORRECTION_2026-12-31.md).

## 1. Allocation principle

The live payload is 2,240 bytes (`0x8C0`) with a 32-descriptor implementation limit. The former 19-descriptor / 22-surface / 2,144-byte draft is only a starting size estimate. Its VTC labels and shared acceleration-fuel alias are not accepted, and the warm-ignition alias still depends on the selected Sport branch.

Rank by **runtime leverage plus dependency closure**, not by table size or donor label. The initial live set should let the tuner make meaningful changes to airflow/load, fuel, spark, and torque/throttle after the one-shot Flash. Stage 1 must already provide safe values for every live-mirrored control.

## 2. First-pass high-priority Stage 2 candidates

| Priority | Surface(s) | Payload footprint | Why it merits live consideration | Qualification / dependency |
|---|---|---:|---|---|
| A1 | `0x0A552` | 256 B | Major multiplicative correction, neutral at raw 128; has two distinct consumers, including the `FFFF18DC → sub_37424 → FFFF84AC` path and the calculated-load / per-channel path. | Changes have coupled effects in two operating branches. Do not treat it as a simple WOT AFR table; edit predictions must account for both paths. |
| A1 | `0x0AB22` | 64 B | Changes the 129/130 rich-operation hysteresis contour; target path reaches `FFFF1C9C → FFFF1C9A → sub_5425C`, a consequential fuel-correction operand. | Directional/state-boundary control, not continuous lambda. Its tuning objective is branch transition behavior, not an invented AFR conversion. |
| A1 | Selected warm ignition map: `0x09C2E` and/or `0x09DAE` | 256 B if shared; 512 B if separate | The warm ignition path reaches final timing scheduling / Timer11; this is the principal high-load spark tuning control. | Do not share the two addresses just because stock bytes match. Confirm Sport's selected branch first. If both branches should receive the same calibration, a shared slot is a deliberate policy; otherwise keep distinct. |
| A1 | `0x0A0F2` | 64 B | Active ignition-advance ceiling (stock gate `ROM[0x08CD3]=0x80`); a warm-map edit can be clipped without this limit being understood and coordinated. | Companion to the selected warm map. Keep the separate mode / limit logic at `0x0E850` in the dependency audit; do not assume that this ceiling is the only output clamp. |
| A1 | `0x0FEE0` | 128 B | 64-entry ADC4-conditioned operating / airflow lookup with a target path through filtered state and the running operating model; it also participates in the first-order throttle-target conditioning chain. | Physical MAF connector identity and grams/second conversion are not established. Tune its target-side behavior, not an assumed donor voltage-to-g/s scale. |
| A1 | `0x094EE` | 4 B allocated | Q15 gain on the running/main operating-model branch; it is a direct companion to the `0x0FEE0` operating-model path. | Stock raw 27891 = 0.85116577. Main-branch gate and the distinct `0x10FEA` fallback must remain explicit. |
| A1 | `0x097F4` | 4 B allocated | Alters normalized load and related torque-map query coordinates; it can shift multiple downstream map lookups. | High leverage but broad blast radius: it also affects other derived coefficients. Do not treat as a local airflow trim. |
| A1 / conditional | `0x0913A` | 4 B allocated | Upper-bound scalar in the airflow / MAF family; may become consequential if modified-intake operation reaches its ceiling. | Retain as a live candidate only if the current bound is shown to constrain the measured range. Do not raise it pre-emptively. |
| A1 / conditional | `0x10AF4` + `0x10B14` | 64 B total | Paired P0101 rationality ceilings are relevant to the modified intake / manifold operating envelope. | Keep rationality active. Candidate only if measured airflow/load behavior shows that the stock thresholds are restrictive; no blanket percentage increase. |
| A1 | `0x0D8D6` | 512 B | Active engine operating-torque map; it reaches the `loc_5C6A8 → sub_5C250` consumer path in stock. | Physical throttle endpoint is not fully closed. Tune to logged requested/measured response; do not assign physical torque units from map shape alone. |
| A1 | `0x0CD56` + `0x11FC4` | 512 B shared canonical slot | Important paired forward/inverse throttle-air-charge / torque surfaces. Their relationship must be preserved; mismatch can raise the `FFFF14C8` vs `FFFF1754` consistency error and DTC 0x54. | One shared slot is appropriate only with byte equality and both pointer aliases verified for the exact image. Apply edits atomically; keep P2101 / ETC rationality functional. |
| A2 / conditional | `0x0F3D6` + `0x0F3DE` | 16 B total | TVO upper-limit schedules directly cap target throttle opening; target callers multiply their UBYTE result by 13. | Add only if stock schedules are a limiting dependency for the intended throttle/torque calibration. Otherwise set a verified safe Flash baseline and reserve the bytes. |

### 2.1 First-pass core-envelope arithmetic

A provisional set comprising the rows above, with the two warm ignition addresses provisionally shared and `0xCD56/0x11FC4` shared as one synchronized slot, requires:

- Ignition map + active ceiling: 320 B.
- Operating / load group (`0x0FEE0`, three 2-byte scalars allocated in 4-byte slots): 140 B.
- P0101 ceiling pair: 64 B.
- Fuel pair (`0x0A552`, `0x0AB22`): 320 B.
- Torque / throttle group (`0x0D8D6`, paired `0x0CD56/0x11FC4`, and the two 8-byte TVO schedules): 1,040 B.

**Total: 1,884 B (`0x75C`), 14 descriptors**, leaving 356 B (`0x164`) before optional support surfaces. These are planning figures, not an approved final selection.

If the two warm ignition maps must be kept as separate live slots, add 256 B and one descriptor: **2,140 B (`0x85C`), 15 descriptors**, leaving only 100 B (`0x64`). This is why branch selection is a material allocation decision, not an alias convenience.

The P0101 pair and TVO schedules are conditional candidates. If later evidence shows that one is not needed live, it should remain at a validated static Flash baseline and its bytes returned to the pool.

## 3. Important controls that are likely better as Stage 1 Flash baselines

### 3.1 Pedal-demand maps: high functional importance, poor mirror economics

The actual weighted pedal-demand surfaces are `0x0D456` / `0x0D656`, with separate Trustful mirror surfaces `0x121C4` / `0x123C4`. They are each 16×16 UWORD (512 B); the four physical tables total **2,048 B (`0x800`)**, before any airflow, fueling, spark or torque-map descriptor is allocated.

Their Q16 blend produces the main and mirror driver-demand outputs. They are important to the complete pedal/torque chain, but the full four-table family would consume 91.4% of the entire live payload. The current evidence identifies corresponding main/mirror relationships, not permission to collapse them into shared slots. Unless exact payload equality and pointer/consumer equivalence are proven, retain them as a coordinated **Stage 1 static baseline** and use the smaller downstream Stage 2 torque/throttle controls for post-flash dial-in. Do not prescribe a blanket 1:1 pedal-to-throttle curve.

### 3.2 Other compact or conditional support candidates

| Surface(s) | Size | First-pass disposition |
|---|---:|---|
| `0x0A8A2` IAT compensation | 64 B | Reserve as a conditional support candidate. Confirm target query, sensor context and output role before changing; do not assume donor units or wiring. |
| `0x0A652` warm enrichment | 16 B | Conditional. Its RPM-derived query is a 400-rpm floor-bin snapshot, not a continuous 50-rpm axis. Include only if logs show that this gated enrichment needs live adjustment. |
| `0x0F692` + `0x09106` | 32 B + 4 B allocated | Conditional only for closed-loop A/F target and clamp work. These are not established WOT AFR controls; lower priority than the main fuel multiplier and rich-operation state contour for track WOT tuning. |
| `0x09B1E`, `0x0EA90`, `0x0EBC8`, `0x0EBD8`, `0x0EBE8` | Various | Keep distinct until exact ECT / state gates and delivered-fuel joins are documented. Do not collapse enrichment schedules into a single generic multiplier. |
| `0x10AC4` / `0x10AE4` QH0 ceilings | 32 B + 16 B | Conditional torque/throttle companion. First determine whether these ceilings actually bind in the target operating range; do not raise them because the manifold is larger. |
| `0x0A0E2`, `0x0AC12` | 16 B each | Hold outside the initial core until their exact calibration effects and dependency roles are demonstrated. Small size alone is not a reason to allocate them. |

## 4. Flash-only / hold-stock boundaries

| Surface(s) | Disposition | Reason |
|---|---|---|
| `0x095D6` / `0x095DE` and alternate `0x095DC` / `0x095E4` | Stage 1 Flash-only; no live descriptor required | Hard injector-cut entry / recovery. Calibrate the active branch to the 7,000 rpm absolute ceiling; do not raise the hard cut above it. Alternate words remain disabled sentinels unless the active branch is deliberately and safely resolved. |
| Actual 7,000 rpm soft-throttle control | Stage 1 design requirement; unresolved address | Find the real path before final ROM build. `0x102E6` is not established as this limiter and must not be treated as one. |
| `0x09746..0x09753` | Flash-only if ever changed; default hold pending quantified effects | 14-byte QH0 PI-like block has three interior pointer dereferences at `0x0974A/C/E`; it cannot be blindly RAM-mirror-retargeted. |
| `0x09B2E` cold ignition | Flash-only if changed; do not alias into the warm slot | 256-byte object has an interior reference at `0x09C00`. Any cold/warm-up change must retain safe cold-engine behavior. |
| `0x0D456` / `0x0D656` + `0x121C4` / `0x123C4` | Stage 1 static group in this first-pass allocation | Full four-table footprint is 2,048 B and no equality-based alias is approved. Shape monotonically and keep main/mirror behavior coherent. |
| `0x0A342` / `0x0A382` | Hold stock; remove from VTC allocation | Selector / lookup / result staging are known, but cam-angle and physical actuator endpoint are not established. |
| `0x0AC62`, `0x0ACA2`, `0x0ACE2`, `0x0AD22` | Hold stock pending consumer closure; separate surfaces | Do not alias by stock byte equality or label them direct injector pulsewidth / AFR tables without proof. |
| `0x0D856` | Exclude from current live pool | Stock gate `ROM[0x08B52].bit4=0` bypasses it; all cells are neutral. |
| `0x0B012` / `0x0B112` / `0x0B212` | Keep stock as misfire / rotational-roughness protections | They are not knock-retard maps. Do not desensitize for flywheel / pulley changes by default. |
| `0x0F712` / `0x10F8A` and Trustful counterparts | Keep stock | Existing physical throttle-body flow conversion should not be distorted to compensate for torque-demand calibration. |

## 5. What this ranking does and does not decide

**Decided for this pass:**
- The highest-value Stage 2 families are airflow/load, fuel, warm ignition with the active ceiling, and engine torque / throttle-command surfaces.
- Paired maps and active limiters must be considered as functional dependencies.
- The four pedal-demand surfaces are important but do not fit economically alongside the major fuel / ignition / airflow / torque controls.
- The existing 19-descriptor draft is not to be frozen as written.

**Not yet decided:**
- Whether the high-octane or regular warm ignition surface is selected by Sport and whether both need separate live descriptors.
- Whether P0101 ceilings or TVO / QH0 ceilings actually bind and therefore merit live bytes rather than static Flash settings.
- Which compact support controls should consume the remaining budget.
- Whether all live Stage 2 edits survive cold power removal. See the mandatory persistence requirement in the controlling one-shot decision.
- Final descriptor order, exact page offsets, alias manifest, and calibration values.

## 6. Evidence used

- [End-to-end calibration-table operating model V1](EL19A_END_TO_END_CALIBRATION_TABLE_OPERATING_MODEL_V1.md) — target reader/query/result/consumer paths and explicit physical-unit boundaries.
- [MAF / operating-model / fuel-AFR chain reconciliation](EL19A_MAF_OPERATING_MODEL_FUEL_AFR_CHAIN_RECONCILIATION_2026-12-29.md) — `0x0FEE0`, `0x094EE`, `0x0A552`, `0x0AB22`, A/F feedback and per-channel fuel paths.
- [Torque / throttle / ETC / VTC closure](EL19A_TORQUE_THROTTLE_ETC_VTC_CLOSURE_2026-12-29.md) — active `0x0D8D6`, paired `0x0CD56/0x11FC4`, DTC 0x54 consistency relationship, and unresolved physical ETC endpoint.
- [ETC / pedal batch solve](EL19A_0x65XXX_0x6FXXX_ETC_BATCH_SOLVE_V1.md) — `0x0D456/0x0D656` and Trustful mirror paths, Q16 blend, and downstream driver-demand outputs.
- [Sport-first 7,000 rpm correction](EL19A_SPORT_FIRST_7000RPM_PLAN_CORRECTION_2026-12-31.md) — current priorities, 7,000 rpm ceiling and required safety boundaries.

**Change boundary:** Documentation only. No ROM bytes, calibration values, XML/XDF definitions, patcher code, ECU state, or live descriptor manifest were changed.


## 2026-12-31 Addendum — soft-limit and Sport axis coverage

The more specific target-path and axis review in [EL19A 7,000 rpm soft-limit boundary and Sport axis coverage V1](EL19A_7000RPM_SOFT_LIMIT_AND_SPORT_AXIS_COVERAGE_V1_2026-12-31.md) controls this first-pass ranking where older shorthand conflicts.

- The actual 7,000 rpm high-side soft-throttle path remains unresolved. Do not treat 0x102E6, 0x0F0B2 or 0x0F3D6/0x0F3DE as that limiter.
- 0x09C2E/0x09DAE and 0x0A552 are the two current priority RPM-axis re-grid candidates: both presently end at 6,400 rpm and use target-proven 50-rpm breakpoint conventions.
- 0x0FEE0 remains a consequential target-TVO / throttle-feedback conditioning lookup. It is not a proven MAF voltage-to-g/s transfer curve; keep physical ADC4 / MAF source identity conditional and its target-control role separate.
- 0x0AB22 is a rich-operation hysteresis/state contour, not a continuous AFR target. It remains a conditional branch-transition control, not a primary WOT lambda dial.
- 0x14EE2 is now interpreted in the A/F / STFT arbitration path, not as a knock retard map; its current XML knock label and breakpoint conversion require correction before live tuning.
- Do not automatically extend every RPM-labelled or RPM-compatible axis. Use the coverage dispositions in the linked report, preserve capped top-cell behavior where the query itself saturates, and hold unresolved 0x85A4 / 0x85D1 domains.

This is a documentation correction only. The candidate set is still not a frozen descriptor manifest; no calibration values or live slots are approved by this addendum.


## 2026-12-31 Addendum — V2 ETC boundary and actual re-grid design

The detailed [V2 ETC boundary and Sport re-grid design](EL19A_7000RPM_ETC_BOUNDARY_AND_REGRID_DESIGN_V2_2026-12-31.md) and its [machine-readable candidate spec](EL19A_SPORT_7000RPM_REGRID_CANDIDATE_V1_2026-12-31.json) supersede the earlier V1 screening details where they differ.

- The ROM-only high-side search closes at a bounded internal software boundary, not a physical throttle actuator: 0x0F3D6 / 0x0F3DE are commanded-TVO upper-opening schedules, and their demonstrated sinks are internal flow/QH0 and event/monitor paths. No distinct 7,000 rpm soft-throttle intervention to a motor/driver or external command has been proven.
- Do not use 0x0F3D6 / 0x0F3DE as a soft rev limiter. Their query saturates at 6,375 rpm and the axis ends at 3,200 rpm; top-cell carry extends through the upper band. The scalar 0x0957E is described by the V23 XML as an absolute TVO upper bound, but its PC path was not independently revalidated in the V2 pass.
- The approved *design proposal for review* uses ignition Y axis 0x0E4BC = [8,12,16,24,32,40,52,56,64,72,80,96,104,120,128,140] (50 rpm/step, top 7,000), removes the 5,600 rpm row, and interpolates it through target Q16 mechanics. Both 0x09C2E / 0x09DAE keep the same proposed matrix and bit-7 carrier pattern.
- The fuel proposal uses 0x0E291 = [8,16,24,32,40,48,52,56,64,72,80,88,96,112,128,140], removes the 6,000 rpm row, retains the high-value 2,800 rpm row, and endpoint-holds the stock 6,400 rpm row at 7,000.
- This is a stock-derived coordinate re-grid only, not a tuned calibration. No ROM/XML/XDF or live descriptor manifest changed; V23 remains canonical and the Stage-2 set remains unfrozen.
