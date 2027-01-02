# WO90375 — Full-chain Nissan VTC symbol and calculation cross-reference

**Date:** 2027-01-01  
**Disposition:** RECORD_ONLY — source reconciliation and target behavior classification. No ROM, calibration values, XML/XDF definitions, hardware, or ECU state changed.  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058–SH705822N / 1 MiB  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned Stage-16 annotated listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## 1. Executive conclusion

The complete source comparison supports a much stronger **Nissan VTC / IVT control-function correspondence** than the earlier map-shape-only theory. Two target objects now have strong symbol/function candidates from the individual Nissan V6 RFCC A2L:

1. **EL19A `0x0A452` → V6 RFCC `mMKPVTCL` / `mMKPVTC`: proportional-gain map family.** The donor explicitly calls these P-gain computed maps in the C-VTC controller function. The target reads an 8×8 surface and multiplies the centered request by its result with an explicit unsigned divide-by-100. The P-gain interpretation fits the target arithmetic and the donor conversion. This is a strong functional match, not proof of exact symbol identity or calibration equivalence.
2. **EL19A `0x0F48E` → V6 RFCC `mTVTBASE` / `mTVTBASEL`: neutral-position duty-ratio curve family.** The donor explicitly declares an 8-point coolant-indexed neutral-position duty curve, with 100/256 = 0.390625% per count. The target curve uses the same eight-point −40…100°C grid; the target timer compare calculation produces exactly 0.3900% per command count, and its battery compensation is referenced to 12 V. This is a particularly strong function-and-calculation match. The target raw values differ from the V6 calibration image, so donor cell values are not transferable.

The chain has the outline of a VTC command generator: RPM/TP-conditioned request schedule, proportional gain, separately gated accumulation, coolant-dependent neutral duty, battery-voltage normalization, and a Channel-7B PWM compare update. The strongest evidence is for the **control function and output-calculation class**, not the physical actuator connection.

There are also three critical limits:

- **`0x0AF72` is not proven to be a degrees-of-cam-angle target map.** It is a temperature-gated, raw 128-centered request surface. The X query is an A552-corrected TP-like value, not a target-proven air-load axis. No donor symbol survives the axis, scale and consumer checks as an exact match.
- **`0x0EA5C` has eight zero cells in stock.** It is a disabled/neutral secondary request-difference term in this ROM, not an active I-gain map. Do not confuse the table at `0x0EA5C` with its RPM query axis at `0x0E12C`, and do not confuse either with the neutral reference byte `FFFF103C=0x80`.
- **A closed-loop actual-cam-phase error is not established in EL19A.** `FFFF103C` is initialized to `0x80`; the bounded direct-writer audit found no separate runtime writer. The I-like accumulator updates from the request delta, not from a demonstrated measured-cam-minus-target error. The external PHASE terminal-to-MCU receive route remains unresolved.

Accordingly, this is a strong VTC/IVT software-function cross-reference, but not proof that the stock path implements the same closed-loop controller as the M4R or that the F501 board output is physically wired to the IVT solenoid.

## 2. Evidence authority and Master Xref Pool disposition

The Master Xref Pool rules remain controlling: target ROM/listing/reader/writer evidence establishes EL19A semantics; donor A2L, XDF, XML, JSON and patent material supply source-specific functional candidates, not target proof. M4R-746 and M4R-712 are related variants and are correlated, not two independent confirmations.

The Target Metrology Register V1/V2 does not contain direct rows for the complete AF72/ADF2/A452 chain or its principal axes. This is a coverage boundary, not evidence that the objects do not exist. The V23/M4R cell crosswalk reports no ranked M4R row for `0x0AF72`, `0x0ADF2` or `0x0A452`. Individual V6 A2L declarations nevertheless expose a substantially stronger P-gain and duty-curve match than the crosswalk's structural-only/low-rank candidates.

Specific crosswalk adjudications made by this pass:

- `0x0A452`: historical V6 candidates `mMKPVTCL` and `mTAMADRET` were both listed structurally. Target arithmetic strongly favours the P-gain function of `mMKPVTCL`; the `mTAMADRET` degree-offset interpretation is rejected.
- `0x0F48E`: the crosswalk's highest M4R lead `Ctp_sta_off_ofs` is not the best function match. Its donor declaration is a UWORD coolant-indexed idle-speed setpoint offset in RPM, while the target curve is an unsigned byte inserted into a VTC-like duty command and then voltage-normalized. The individual V6 `mTVTBASE` declaration is the better function/calculation analogue.
- `0x0EA5C`: crosswalk raw cells are `[0,0,0,0,0,0,0,0]`; the direct V6 candidates `mMCBADVLM` and `mTKDVTCL` do not establish a matching active target symbol.
- `0x0AF72`: weak cross-pool suggestions include ignition-starting-advance objects. They do not match this target's VTC-like request path and are rejected.
- `0x0ADF2`: the 64-cell all-`0x80` table is the neutral companion in the target pair. Its historical “Cold Intake Cam Timing Map” title and “Donor 15-ROM Match” wording are not established by the current pool evidence and must not be treated as a verified symbol.

## 3. Target chain: input producers and map query contract

### 3.1 TP-like X input

The upstream target lineage is:

```
AN27/AN31 temperature path
    → 0x10FEA temperature-indexed UWORD curve
    → FFFF1848 / FFFF84AC
    → 0x0A552 multiplicative correction
    → FFFF8496
    → periodic shadow FFFF8494
    → U16[FFFF8494] >> 8 for the AF72/ADF2 X query
```

The target `0x10FEA` curve is an 8×1 UWORD object used in the TP-initial-value path. Its raw values descend with temperature. V6 RFCC declares `mTTPINT`, “TP initial value table”, as an 8×1 UWORD curve with a donor `ms` conversion candidate and a fuel-pulse-width/TP function membership. The V6 values also descend with temperature, but do not byte-match the target values. Treat `mTTPINT` as a strong upstream function-family analogue; do not promote milliseconds into the EL19A definition without target timer-frequency and pulse-width conversion proof.

`0x0A552` applies a multiplicative correction to this upstream working value before the `FFFF8494` snapshot. The resulting high byte is **TP-like raw working state**, not a proven load percentage, air mass, injector time or throttle angle. The literal `0xFF` alternate X query clamps to the final axis column; it does not disable the table.

### 3.2 RPM query and stock representation

`U8[FFFF85A4]` is the direct Y query for the paired maps. The controlling 2026-12-31 target-side erratum derives 50 diagnostic-RPM per count on the known writer/snapshot path. This is a stock target-side diagnostic representation; it is not derived from a desired redline.

`0x0F4AE` values `[24,40,56,64,72,80,88,104]` therefore represent **1,200, 2,000, 2,800, 3,200, 3,600, 4,000, 4,400 and 5,200 diagnostic RPM** in the stock query domain. The lookup helper clamps at both ends and does not extrapolate. The AF72 final row is neutral, so the surface has no non-neutral stock contribution at or above its 5,200-RPM final knot.

Do not project the Stage-1 RPM-axis rescaling or the user's future operating target into this stock-ROM description. That later rescaling is a separate calibration operation.

## 4. Paired request surfaces: 0x0ADF2 and 0x0AF72

In `sub_AE8CE`:

| Object | Call PC | Helper | Y / row | X / column | Result |
|---|---:|---|---|---|---|
| `0x0ADF2` | `0xAE910` | `sub_22C00` | `0x0F4AE` | `0x0F4CA` | `FFFF1708` |
| `0x0AF72` | `0xAE928` | `sub_22C00` | `0x0F4AE` | `0x0F50A` | `FFFF1707` |

- `0x0ADF2` is all 64 cells at `0x80`.
- `0x0AF72` varies from `0x80` to `0xBC` (128–188), with its final RPM row all `0x80`.
- Both use the same RPM Y query but different raw X axes. X is the high byte of the A552-corrected `FFFF8494` under the selector gates, or literal `0xFF` on the alternate branch.
- ROM thresholds `0x8F09=120` and `0x8F0A=110`, read against `FFFF84BA` (`°C = raw − 50`), blend the neutral companion and AF72 result: neutral at/below 60°C, interpolated from 60–70°C, full AF72 at/above 70°C on the normal paired path.
- The pair path itself is gated by `FFFF1D83+4.bit2` or the conjunction of `FFFF1D99+0x4B.bit4` and `FFFF356B.bit6`. Other branches can select alternate request bytes, write neutral, or hold the previous `FFFF1CA5` value. Parent `loc_AE670` also has refresh/skip conditions.

### 4.1 Symbol search for AF72/ADF2

**No exact symbol assignment is cleared.** Relevant donor candidates were tested and rejected as exact matches:

- V6 RFCC `mMRHVTI` is explicitly a “VTC target operation angle regular compensation value computed map”, but it is 4×4 UBYTE with a donor angle conversion and RPM/load-like axes. It does not match target 8×8 query geometry, target raw X domain, or a proven target angle conversion.
- M4R `Cmp_n_tq_vvtc_in_angl` and `Cmp_n_tq_cwup_vvtc_in_angl` are intake VVT relative-angle setpoint maps in UWORD crank-angle units. They remain `UNMAPPED_IN_EL19A`; they are not a direct match to AF72.
- VQ40/19BE2A XDF “Intake cam (VVT) target” and “Cold Intake Cam Timing Map” objects use RPM and load axes with an explicit degree conversion. AF72's X coordinate is not a target-proven load measurement, and no raw-to-degree transform exists in the EL19A consumer. The superficial 128-centred value resemblance is insufficient.

Best target-side functional description for now: **temperature-gated, RPM/TP-like indexed VTC request/feed-forward correction surface**. It is a VTC-path candidate with high confidence in its query and downstream command context, but its exact angle/request symbol and cell unit are unresolved. Keep Z raw.

## 5. P-gain calculation: 0x0A452

The target reader in `sub_AEE10` calls `sub_22C00` at `0xAEE4C`:

- X query: `U8[FFFF84BA]`, AN27 NTC temperature, target display `°C = raw − 50`.
- Y query: `U8[FFFF85A4]`, 50 diagnostic-RPM/count stock representation.
- X-axis `0x0F57E`: `[65,80,100,120,130,140,150,155]` → 15, 30, 50, 70, 80, 90, 100 and 105°C.
- Y-axis `0x0F576`: `[20,24,32,40,56,72,88,112]` → 1,000, 1,200, 1,600, 2,000, 2,800, 3,600, 4,400 and 5,600 diagnostic RPM.

All eight stock rows are identical: `[97,96,80,91,94,96,99,100]`. Thus the RPM coordinate is numerically inert in the current ROM; the effective stock surface is temperature-only.

Target arithmetic multiplies the centered request delta `FFFF1012−0x80` by the returned UBYTE and divides by 100 before staging the P-style word at `FFFF16FC`. This is a direct percentage-like gain application, not an angle conversion.

### 5.1 Strong individual Nissan A2L match: mMKPVTCL / mMKPVTC

V6 RFCC A2L `EVIDENCE/64811000p2_m.a2l` (blob `017f82c337667ead4780eb24316eae5420d88d54`) declares:

- `mMKPVTC`: “P-gain gain computed map”.
- `mMKPVTCL`: “The left bank P-gain gain computed map”.
- Both are 8×8 UBYTE MAPs in function `KF7-393.1C[8]`, whose description is “C-VTC control (hall IC crank angle sensor)”.
- Their attached `COMP_0027` conversion is 1 percent per count.
- The A2L declares RPM and coolant-temperature axes.

This is the best symbol/function match for `0x0A452`. It matches the map size, UBYTE gain data, RPM/ECT inputs, VTC controller function and the target's explicit divide-by-100 use.

**Limits:** the target A452 rows repeat, while V6 donor `mMKPVTCL` varies over both axes; raw cell values do not match. The donor A2L declares RPM before coolant temperature, whereas target helper arguments are X=temperature and Y=RPM. Do not claim exact symbol identity, import the donor Z conversion into XML, or copy donor cell values. The best adjudication is **strong target-calculation / donor-symbol analogue: VTC proportional gain**.

### 5.2 Corroborating M4R P-gain declaration

M4R-746 A2L declares `Ctp_in_vvtc_pg` as a 12-point UWORD engine-speed-indexed curve: “Cartography with the proportional gains of the controller”, in the `OuAsoAeo_Ivvtctl` function. The M4R symbol-tree index gives unit `%/°Crk` and scaling `x*100`.

This corroborates the *control role*—a VTC proportional-gain calibration—but it is a 12×1 curve, not a direct geometry or address match to the target 8×8 table. M4R-712 and M4R-746 are related calibration variants, not independent confirmations.

## 6. Secondary request-difference term and accumulator

### 6.1 0x0EA5C is zero in the stock ROM

The table data object is `0x0EA5C`; the query-axis object is `0x0E12C`. The target invokes the 8×1 lookup at `0xAEE94`, querying the RPM-derived byte. The Master Xref Pool's V23/M4R cell crosswalk records the table's eight stock data cells as:

```
[0,0,0,0,0,0,0,0]
```

The result is multiplied by the difference between the request delta and the reference delta, divided by 100, then offset by `0x80` and staged at `FFFF16DC`. Because the lookup result is zero in stock ROM, this entire correction is neutral and the staged result remains `0x80`.

**Correction:** the table is not all `0x80`; it is all zero. `0x80` is the neutral output/reference. Do not describe this object as an active I-gain map or as a 1.28 multiplier.

No exact donor symbol is assigned. V6 `mKIVTCL` is an I-gain scalar with its own 1/128 conversion, not a matching 8×1 zero table. M4R's I-term parameters are useful controller-family context only.

### 6.2 FFFF103C is a neutral reference, not measured cam phase

Startup `sub_AE5C4` initializes `FFFF103C=0x80`. At `0xAEE88`, `sub_AEE10` reads this reference. A bounded direct-reference scan of the pinned listing found the startup initialization but no separate runtime writer. This does not prove a global absence of indirect/alias writes, but it supplies no evidence that the byte carries measured cam phase.

Therefore, the `0x0EA5C` term is not a demonstrated target-minus-actual angle correction. With zero table values, it is inactive in stock ROM regardless.

### 6.3 FFFF16F0 is an I-like request accumulator, not a proven phase-error integrator

The same target routine maintains a separate 24-bit accumulator at `FFFF16F0`. Its update is gated by status and request-magnitude conditions, including:

- `FFFF1D99+0x93.bit1`;
- an absolute request-delta threshold from ROM `0x8F40`;
- `FFFF85F3.bit6`.

The gated branch loads a pointer through `off_AEFBC` at `0xAEEF0`; that pointer resolves to `0x8870` (`dword_8840 + 0x30`). The byte read through that pointer at `0xAEEF4` is the coefficient used to multiply the request delta. The product is divided by 100, added to the previous accumulator, and the result is saturated to 24 bits. This establishes the coefficient access path, not its standalone physical unit or semantic symbol. Later thresholds and state determine how the accumulator, secondary term and P term contribute to `FFFF1700`.

This is structurally compatible with an integral/bias accumulation path. But the accumulated input is a request delta; no target-minus-actual cam-phase error is established. Do not promote it to a closed-loop VTC integrator solely because the M4R A2L has integral learning and anti-windup symbols.

M4R declarations provide the right comparator vocabulary:
- `Ctp_in_vvtc_awg`: RPM-indexed anti-windup gain curve to avoid integral-term saturation;
- `Cbx_in_vvtc_ena_int_ad`: allow learning of the integral term;
- `Cxx_in_vvtc_int_max_thd`, `Cxx_in_vvtc_int_val`, `Cxx_in_vvtc_int_val_inc`, `Cxx_in_vvtc_int_val_ini`: integral thresholds/state initialization;
- `Cbx_in_vvtc_pwm_bch`: select open-loop control.

These are direct M4R A2L declarations, not EL19A symbol matches. No exact target equivalent is established for the `0x8870` multiplier or the `FFFF16F0` accumulator state.

## 7. Neutral-position duty and battery compensation: 0x0F48E

`sub_AF014` takes the 24-bit conditioned command and applies a dynamic base factor (ROM `0x8FC5=80`, target arithmetic equivalent to scaling the centered dynamic term by 128/80). Under the selected branch it then:

- queries `0x0F48E` at `0xAF142` using `U8[FFFF84B8]`;
- stores the raw curve result at `FFFF1054+0x685`;
- adds the curve contribution into the command word at `FFFF1054+0x36C).

Target `0x0F48E` is an 8-point UBYTE curve with raw data:

```
[72,80,87,96,103,107,113,131]
```

Its fixed grid is `[0,32,64,96,128,160,192,224]` through the target AN27 ECT input representation `°C = 0.625×raw − 40`, i.e. −40 to +100°C in 20°C steps.

### 7.1 Strong individual Nissan A2L match: mTVTBASE / mTVTBASEL

The V6 RFCC A2L in the same `KF7-393.1C[8]` C-VTC control function declares:

- `mTVTBASE`: “Neutral position DUTY ratio computed table”.
- `mTVTBASEL`: left-bank counterpart.
- Both are 8×1 UBYTE curves on a fixed −40 to +100°C axis in 20°C increments.
- Both use `COMP_0021 = 0.390625%/count = 100/256`.
- The available V6 calibration payload for each is `[97,102,108,110,114,118,121,125]`.

The target's `0x0F48E` uses the same temperature grid and feeds the base/neutral-duty side of the command, followed by the same type of battery-voltage compensation. The target raw values differ from the V6 calibration; do not copy them.

### 7.2 Exact target output-scale cross-check

The target Channel-7B compare calculation is:

```
compare = floor(x × 33 × 39 / 80)
period  = 4125
duty    = compare / 4125
        = x × 1287 / 330000
        = x × 0.0039
```

So the target timer ratio is **0.3900% per command count**. V6 `mTVTBASE` uses **0.390625% per count**. The difference is 0.000625 percentage points per count (about 0.16% relative), an exceptionally close match between the target timer quantization and the donor A2L's declared duty conversion.

The target also applies battery-voltage normalization using `150 / U8[FFFF852A]`. PID 0x42 establishes `FFFF852A = 0.08 V/count`, so 150 counts is 12.00 V. At 12 V the compensation factor is unity; away from 12 V the command is adjusted by the measured voltage. This matches the VTC base-duty concept and the independent VQ40 XDF descriptions of 12-V-referenced intake-cam solenoid duty with battery-voltage compensation.

**Adjudication:** `0x0F48E` has a **strong neutral-position / base-duty curve function-and-scale match to V6 `mTVTBASE` / `mTVTBASEL`**. It is the strongest single-symbol candidate in the output part of the target chain. The exact symbol identity remains unproven because the raw donor/target curve values differ and physical board output polarity/coil transfer remains open.

### 7.3 XDF and M4R cross-checks

- VQ40/19BE2A XDF has `Intake cam control - base solenoid duty vs coolant` bank-1 and bank-2 curves at `0xF173` / `0xF17B`: 8 points, −40…100°C, percent duty at 12 V, battery-voltage compensation, and a description placing the curve before position-control and learned-offset terms. This independently corroborates the *calculation role*, but VQ40 is a different ECU/application; it is not target proof.
- The target cell crosswalk's M4R `Ctp_sta_off_ofs` suggestion is rejected as a direct symbol match: the M4R A2L describes an idle-speed setpoint offset in RPM and stores it as UWORD, not an 8-point byte duty curve.
- Older V6 candidates `mTAVCD1`, `mTAVCN1`, `mTAVCNL`, and `mTAVCNS` are in an idle/GOV function group and their available calibration payloads are zero; they are not the best match for `0x0F48E`.

## 8. Output selection and physical endpoint

The software output path is:

```
FFFF1700
  → sub_AF014
  → FFFF1054+0x36C (24-bit temperature-conditioned command)
  → sub_AF17A (slot 0)
  → FFFF1D74
  → end-of-sweep snapshot FFFF1D0A
  → loc_AF538
  → ATUII_BFR7B_W (FFFFF592)
  → Channel-7B compare update
  → PB5 / TIO7B
```

The target compare uses the Channel-7B period 4125. The timer-register write is a real BFR7B update; it is not a write to TCNT7A.

Separate overrides must remain separate from the normal AF72/P-gain/base-duty path:

- A seven-sweep event gated by `FFFF85F4.bit6` selects ROM `0x8F2C=0xFF`.
- `FFFF3620.bit3` selects an integrity/fail-safe compare branch using `FFFF85D0` to choose `0x0339` or zero.
- Parent refresh/hold and alternate-source gates can prevent a fresh P/base command calculation even when an earlier lookup is evaluated.

Target code establishes the TIO7B/PB5 output route and Channel-7B buffer write. It does **not** yet establish the F501 PCB trace from PB5 through the output driver to ECM terminal 73 / IVT solenoid terminal 2. Same-family MR18 service documentation identifies terminal 73 as IVT control, but that is a vehicle/harness cross-reference, not the internal F501 board-net proof.

The active ICI0A capture path is a crank/POS candidate. No target PHASE terminal-65 → MCU receive-pin → cam-phase measurement consumer chain is proven. Do not infer a physical closed-loop cam-angle controller from the PWM output alone.

## 9. Nissan patent comparison — architecture context only

The patents below are useful as Nissan strategy context. They contain no EL19A ROM address, A2L symbol or target-specific byte conversion and are **not implementation proof**.

| Nissan patent | Disclosed strategy relevant to this trace | EL19A comparison boundary |
|---|---|---|
| US6637391 | Combines feedback and feed-forward control during a VVT soft-landing/revertive sequence; after feedback stabilization, it switches to feed-forward duty/controlled-quantity ramping. | Supports the distinction between phase feedback and a later duty/feed-forward path. EL19A's phase-feedback input remains unproven. |
| US6640758 | Uses coolant and intake-air temperatures to infer whether oil temperature/actuator response is adequate before permitting hydraulic VVT operation. | Supports temperature-dependent VTC permission and hydraulic-response gating as an architecture. It does not identify the EL19A 60–70°C map blend as the same strategy. |
| US5979378 | Diagnoses VVT by comparing crank-reference and cam-phase timing behavior between control states. | Demonstrates why an actual cam-phase signal is a separate required evidence item. No PHASE terminal-65 receive/consumer path is currently proven in EL19A. |
| US6729280 | Learns the VTC reference position from camshaft/crankshaft phase and builds a target phase from speed/load with coolant-temperature correction. | Useful comparator for reference learning and target scheduling; no exact target-side reference-learning symbol or measured cam-phase edge is matched here. |
| US20150211471 / US9200610 | Estimates and constrains sensed VTC conversion-angle response when switching advance/retard, to avoid an implausible instantaneous measured-angle jump. | A plausible signal-conditioning category; no exact FFFF103C/FFFF16F0 mapping or target phase estimate is established. |

## 10. Final symbol-match matrix

| EL19A object/state | Best donor symbol / function candidate | Match class | Decision |
|---|---|---|---|
| `0x10FEA` | V6 `mTTPINT` | TP-initial-value curve; same role family and temperature shape, donor unit ms but target timebase unresolved | Strong upstream functional candidate; retain target physical unit unresolved |
| `0x0AF72` | V6 `mMRHVTI`; M4R `Cmp_n_tq_vvtc_in_angl`; VQ40 intake-cam target maps | VTC target/request schedule context only; target axes and Z conversion do not match any donor definition exactly | Keep raw; no exact symbol |
| `0x0ADF2` | No symbol | Neutral companion, all 64 target cells 0x80 | Keep neutral-companion description; reject unsupported “Cold Intake Cam Timing Map” title as target proof |
| `0x0A452` | V6 `mMKPVTCL` / `mMKPVTC`; M4R `Ctp_in_vvtc_pg` | Strong P-gain calculation/function match; target map rows are RPM-invariant and raw values differ | Best P-gain symbol candidate; do not claim exact identity or import scaling/cells |
| `0x0EA5C` | No active donor match; V6 `mKIVTCL` only broad I-gain context | Eight zeros make the target term neutral in stock | No active I-gain map match |
| `FFFF16F0` | M4R integral-state / anti-windup family | Gated accumulation of request delta; not demonstrated cam-phase error integral | I-like accumulator function only; no exact symbol |
| ROM `0x8F09/0x8F0A` | V6 `mTWVTSLH` / `mTWVTSLL` | VTC target-map coolant switching threshold family | Functional analogue only; do not transfer raw thresholds |
| `0x0F48E` | V6 `mTVTBASE` / `mTVTBASEL`; VQ40 XDF base-solenoid-duty curves | Strong 8-point ECT base/neutral duty curve and nearly exact duty/voltage arithmetic | Best output-curve symbol candidate; donor raw cells not transferable |
| `FFFF852A` and normalization | M4R `Cbx_in_vvtc_ena_vb_cps`; VQ40 12-V base-duty model | Battery-voltage compensation function | Target voltage input is PID-42 proven; donor enable flag is only a functional analogue |
| `FFFF1D74 → FFFFF592` | M4R `Vxx_in_vvtc_pwm` observable | PWM command/output role | Software PWM path proven; physical F501 board-to-terminal connection still open |

## 11. Confidence and outstanding boundaries

**High confidence — target software arithmetic:** map reader contracts, temperature blend, P-term divide-by-100, zero secondary correction, request accumulator gates, 24-bit base construction, battery normalization, Channel-7B BFR write and timer compare scale.

**High confidence — V6 donor declaration:** `mMKPVTCL` is a VTC P-gain map; `mTVTBASE` is a neutral-position duty-ratio curve; both reside in the same C-VTC control function group. Donor A2L methods and calibration payloads are pinned.

**Medium-high — functional symbol correspondence:** `0x0A452 leftrightarrow mMKPVTCL`; `0x0F48E leftrightarrow mTVTBASE`. The arithmetic and function context are strong, but cell payloads and some axis semantics differ. Use “candidate symbol/function match”, not “confirmed exact symbol”.

**Open — exact AF72 target-schedule identity:** its X raw unit remains unresolved, its Z/degree conversion is unproven, and no donor symbol satisfies the target call/consumer chain.

**Open — closed-loop phase control:** no actual cam-phase input is traced into the target P/accumulator calculation. `FFFF103C` is a neutral startup reference under the bounded writer scan. The `0x0EA5C` branch is neutral in stock.

**Open — hardware:** the F501 PB5/TIO7B → board driver → ECM terminal 73 path and PHASE terminal 65 → MCU input path have not been closed physically.

## 12. Stage-1 and calibration boundary

This report is a stock-ROM functional/xref analysis only. It does not modify or rescale any stock RPM axis. The existing stock axis values and their target-side diagnostic representation remain the stock baseline. Any Stage-1 RPM-axis rescaling must be performed later as a separate, explicit calibration change; no intended future redline is used to interpret stock ROM values here.

No cell values, axes, scaling declarations, XML/XDF files, ECU state or hardware were changed. No iterative flash experiment is proposed. The next meaningful discriminator is the **physical cam-phase receive path and F501 board output net**, not a speculative table edit.

## 13. Source pins

### Target and existing target-side reports
- Target ROM: VERSA f501.bin; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Pinned listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`; SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- `EVIDENCE/EL19A_FFFF85A4_RPM_SCALE_ERRATUM_2026-12-31.md` — blob `72b24184856e64a6d3e2fa47b974a20292600b99`.
- `EVIDENCE/EL19A_WO90375_AF72_OPERATIONAL_MODEL_AND_ONE_SHOT_READINESS_V1_2027-01-01.md` — blob `015e54ba2011b423fe5b61657a0cb81ca9cc9c24`.
- `EVIDENCE/EL19A_THEORY_CONFIRMATION_SPOTCHECK_Z18_2026-12-27.md` — blob `32e1cec56bf47d8d74a980479cd6bea2bce3805a`.

### Master Xref Pool / current target definition
- `REFERENCE_POOL/README.md` — blob `ca75d27ffef3156a2cf6a89eecf2489199081aff`.
- `REFERENCE_POOL/target_metrology_register_v2.tsv` — blob `a65c6eb040c1f472b09ddd54bef71f89080058b4`.
- `EVIDENCE/EL19A_V23_M4R_XDF_CELL_CROSSWALK_V1.tsv` — blob `2a00ac4a94ff53cd4d8013b0b1054c4d529ac426`.
- `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml` — blob `0b1d71772b3afe63f6e91035ee4206c828225538`.
- `CALIBRATIONS/EL19A_M4R_master_symbol_tree_index.tsv` — blob `3628e7e776840f7b015963cb0c5063867b1c1752`.

### Individual A2L / calibration sources
- V6 RFCC `EVIDENCE/64811000p2_m.a2l` — blob `017f82c337667ead4780eb24316eae5420d88d54`.
- V6 raw calibration payload inventory `EVIDENCE/V6_64810223F121200000_A2L_CALIBRATION_PAYLOADS_2026-11-27.tsv` — blob `b074f7c2b9023938f025d56cec29b4147c6febf8`.
- M4R-746 `EVIDENCE/renault new/m4r/RD9A0200_INV.A2L` — blob `447b3b8725652fe30e028d97167a7738e257b850`.
- M4R-712 `EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L` — blob `320f1a81f4f18dbe93032cd5d085a783471fd8f9`.
- Juke RFCC `EVIDENCE/Nissan Juke 1.6-dig-T S19 (9APCTDEM06)/Nissan Juke 1.6-dig-T S19 (9APCTDEM06)/RFCC_2XHK19BDF1.a2l` — blob `b99e142f781c9e6d7982a439609172a069a9a2d8`.
- 4Y713 A2L `upload/4y713/64601000_m3.a2l` — blob `10c31082eb13e9582fd80f4a34f3ea39c6b49efb`.

### XDF, XML and M4R JSON/signal graph
- VQ40/19BE2A XDF `19BE2A.xdf` — blob `ec96ed721a49d6d100cf9f5fbc0f9c8273914119`.
- RFCC donor `EVIDENCE/CF48D.xml` — blob `adfa8e74939596807a53894f5874f87fe8435ed7`.
- RFCC donor `EVIDENCE/CF49A.xml` — blob `266fcd935a911d0e608a57446ec76ea9a1c41125`.
- `EVIDENCE/EMS3110_M4R_VVT_SIGNAL_MAP_V1.tsv` — blob `03362ed8cc661f141c7a32e387c983507cef6ef7`.
- `EVIDENCE/EMS3110_M4R_IGNITION_VVT_SCOPED_SUBGRAPH_V1.json` — blob `95a6e95468bbd48f4ada0cb5c55b91333fc27514`.
- `EVIDENCE/EMS3110_M4R_IGNITION_VVT_SCOPED_SUBGRAPH_V1.tsv` — blob `f674804e903a9e4b42dcf840ceb05687a60561c3`.
- `EVIDENCE/EMS3110_M4R_IGNITION_VVT_SCOPED_SUBGRAPH_V1_NODES.tsv` — blob `39b938148b76ec2c6a830cb810036c9225f815aa`.

### Nissan patent references
- US6637391, “Control apparatus of variable valve timing system for internal combustion engine”: https://patents.justia.com/patent/6637391
- US6640758, “Engine valve timing controller”: https://patents.justia.com/patent/6640758
- US5979378, “Diagnosis apparatus for diagnosing variable valve timing mechanism”: https://patents.justia.com/patent/5979378
- US6729280, “Reference position learning apparatus and method of a variable valve-timing controlling system”: https://www.freepatentsonline.com/6729280.html
- US20150211471 / US9200610, “Control device for internal combustion engine”: https://patents.justia.com/patent/20150211471

**No target ROM, calibration values, XML/XDF, A2L, ECU state, hardware, or existing Master Xref Pool asset was modified.**
