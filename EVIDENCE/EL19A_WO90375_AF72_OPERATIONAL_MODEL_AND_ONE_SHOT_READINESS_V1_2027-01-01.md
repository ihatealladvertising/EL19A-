# EL19A WO90375 — 0x0AF72 operational model and one-shot calibration readiness V1

**Date:** 2027-01-01  
**Disposition:** `RECORD_ONLY` — operational reconstruction only; no calibration proposal, ROM/XML/XDF edit, or hardware change.  
**Target:** stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, big-endian, 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned Stage-16 LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Executive result

The current evidence supports treating `0x0AF72` as a **warm-engine, low/midrange feed-forward correction input** to the Channel-7B command path. It is not a direct cam-angle target or direct solenoid-duty table.

Four operational properties are now explicit:

1. Its Y query is `FFFF85A4`, supported as 50 diagnostic-RPM/count. The last Y knot is 5,200 RPM; the last row is all neutral `0x80`. The generic 8×8 reader clamps above the final knot, so the AF72 surface contributes neutral at and above 5,200 RPM.
2. Its X query is the high byte of the A552-corrected `FFFF8494` shadow, not a proven load measurement. The bypass value `0xFF` is above the final X knot and clamps to the **last column**; it does not disable the surface.
3. Its varying result is temperature blended against a constant `0x80` companion. The selector uses `FFFF84BA), whose target representation is the AN27 NTC curve byte, °C = raw − 50. Thus the blend transitions from neutral at 60°C to full AF72 contribution at 70°C.
4. Even after that blend, status gates and alternate request sources can replace, suppress or hold the request. It is further conditioned by other surfaces, including `0x0A452), then by `0x0F48E), supply normalization and the Channel-7B selector logic.

This is enough to reject a blind “add advance” table edit. It is not yet enough to calculate a safe one-shot calibration in degrees of cam phase.

## 2. AF72 lookup contract and axes

### 2.1 Exact call and axes

`sub_AE8CE` at `0xAE8CE–0xAE940` makes two `sub_22C00` calls:

| Object | Call PC | Y / row axis | X / column axis | Result |
|---|---:|---:|---:|---|
| Neutral companion `0x0ADF2` | `0xAE910` | `0x0F4AE` | `0x0F4CA` | `FFFF1708` |
| Varying surface `0x0AF72` | `0xAE928` | `0x0F4AE` | `0x0F50A` | `FFFF1707` |

Both calls use Y query `U8[FFFF85A4]`. On the established producer/PID path this is 50 diagnostic-RPM/count. The shared Y knots `24, 40, 56, 64, 72, 80, 88, 104` therefore display as **1,200, 2,000, 2,800, 3,200, 3,600, 4,000, 4,400, 5,200 RPM**.

The X query is:
- `U16[FFFF8494] >> 8` when `FFFF1D80.bit5` **or** `FFFF922E.bit0` is set;
- literal `0xFF` when neither condition is set.

The `FFFF8494` source is the periodic shadow of A552-corrected `FFFF8496), whose working value is derived from the AN27-indexed `0x10FEA` TP-initial-value curve and the `0x0A552` multiplicative correction. Its precise engineering unit remains uncalibrated. Do not label it load, air mass, injector milliseconds, or throttle angle without a further source conversion.

AF72 X knots at `0x0F50A` are `25, 31, 38, 60, 76, 96, 121, 128`.

### 2.2 Reader boundary behavior

`sub_22C00` calls `sub_233CC` for each raw UBYTE axis, then `loc_231F8` performs the 8×8 two-dimensional interpolation.

The `sub_233CC` branch sequence at `0x233CC–0x23406` clamps both ends:
- Query below the first knot returns row/column index 0 with zero fraction.
- Query above the final knot returns index 7 with zero fraction.
- Interior queries return the lower knot index and a 16-bit fractional position.

Therefore:
- Above 5,200 RPM, the Y query clamps to row 7. AF72 row 7 is eight copies of `0x80`; the AF72 lookup is neutral at and above that speed regardless of X.
- Below 1,200 RPM, the Y query clamps to row 0; rows 0 and 1 happen to be identical in stock AF72.
- An X bypass query of `0xFF` clamps to column 7, not to a disabled/zero result. AF72's last-column values are `158, 158, 158, 168, 168, 158, 158, 128` from row 0 to row 7.

The helper does not extrapolate beyond the axis endpoints. This is a critical one-shot constraint: there is no non-neutral AF72 surface authority above the 5,200-RPM row.

### 2.3 Exact AF72 stock payload

Rows are RPM ascending; columns follow `0x0F50A` ascending:

| RPM | 25 | 31 | 38 | 60 | 76 | 96 | 121 | 128 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,200 | 128 | 148 | 168 | 168 | 148 | 138 | 138 | 158 |
| 2,000 | 128 | 148 | 168 | 168 | 148 | 138 | 138 | 158 |
| 2,800 | 128 | 168 | 178 | 188 | 178 | 158 | 158 | 158 |
| 3,200 | 128 | 168 | 178 | 188 | 178 | 168 | 168 | 168 |
| 3,600 | 128 | 128 | 168 | 168 | 168 | 168 | 168 | 168 |
| 4,000 | 128 | 128 | 158 | 158 | 158 | 158 | 158 | 158 |
| 4,400 | 128 | 128 | 158 | 158 | 158 | 158 | 158 | 158 |
| 5,200 | 128 | 128 | 128 | 128 | 128 | 128 | 128 | 128 |

`0x0ADF2` is all 64 cells at `0x80`. This makes it the neutral companion in the pair, not an additional varying schedule.

The table has a strong region of departure from neutral around 2,800–3,600 RPM and returns to neutral in its final row. That is an observed stock shape, not a claim that it commands positive cam advance.

## 3. Temperature blend: actual threshold domain

The paired output consumer `loc_AE9EA` reads ROM bytes:
- `0x8F09 = 0x78 = 120`;
- `0x8F0A = 0x6E = 110).

Its threshold query is `U8[FFFF84BA]`. This is a snapshot of `FFFF84C1), the direct curve output from the AN27 NTC path. The target conversion for this representation is **°C = raw − 50**. The sensor is AN27 NTC-derived; its exact harness function should remain separately qualified.

With the descending pair thresholds, the normal paired blend is:

| `FFFF84BA` | Displayed temperature | Paired result |
|---:|---:|---|
| `<=110` | `<=60°C` | `0xADF2` endpoint = 128 (neutral) |
| `111..119` | `61..69°C` | Linear interpolation from 128 toward AF72 |
| `>=120` | `>=70°C` | Full AF72 endpoint |

For the interior range, the target arithmetic corresponds to:
`pair = 128 + trunc((AF72_lookup − 128) × (FFFF84BA − 110) / 10)`.

At the 70°C endpoint the interpolation reaches the full AF72 result. This means the varying surface has no paired-map authority below 60°C, ramps in over 60–70°C, and is fully selected above 70°C—**but only when the surrounding state gates select this pair path**.

## 4. Request gates and alternate sources

### 4.1 Pair validity / neutral sentinel

Before the pair value is finally stored to `FFFF1CA5`, `sub_AE942` evaluates status state. The normal endpoint/interpolation path is entered when:

`FFFF1D83+4.bit2 SET`

**or**

`FFFF1D99+0x4B.bit4 SET AND FFFF34AB.bit6 SET`.

Otherwise the routine can write the explicit neutral sentinel `0x80).

When `FFFF34AB.bit6` is set, a signed correction byte at `FFFF1054+0x386` is conditionally applied to the paired result; the corrected value is accepted only in the valid UBYTE range and negative results are floored at zero.

### 4.2 Alternate FFFF1CA5 producers

`sub_AE942` can choose sources other than the AF72/ADF2 pair:
- a byte from `FFFF85AC` or `FFFFA378+0xF44`, selected by ROM `0x87B3.bit1), under the `FFFF8CD6.bit0` branch;
- `U16[FFFF8478+2] >> 2`, clamped to a byte, under a separate status path;
- a no-write/hold path, preserving the previous `FFFF1CA5) value.

Thus AF72 is a conditional source for a shared request byte, not the only possible command source.

### 4.3 Callback refresh gate

At `loc_AE670), the pair lookups run first. If `FFFF34C1+0x47.bit5` is set, execution branches directly to `sub_AF17A), skipping `sub_AE942`, `sub_AEAE8), `sub_AEB6C), and the `sub_AEC4A/sub_AEC7C/sub_AEE10/sub_AF014` refresh chain. Later gates involving the `sub_AF290` result, `FFFF1D99+0x4B.bit4), and `FFFF34C1+0xAA.bit6) can also skip the calculation refresh. In those cases, prior working state is retained and the slot-0 output step still runs.

This means fresh AF72 lookup bytes do not guarantee a new PWM calculation every callback. The path has status-dependent sample/hold behavior.

## 5. Neutral reference and A452 conditioning

### 5.1 Neutral centering is established

Startup `sub_AE5C4` initializes:
- `FFFF1D76 = 0x80);
- `FFFF1012 = 0x80);
- `FFFF1CA5 = 0x80);
- `FFFF1CA6 = 0x80).

The active callback calls `sub_AEC4A` with `R4=0). That routine computes:
`FFFF1012 = clamp_u8(0x80 + FFFF1CA5 − FFFF1D76)`.

The bounded direct-store audit found no separate runtime writer of `FFFF1D76`; under this audited path it remains `0x80). Therefore `FFFF1012 = FFFF1CA5) on that path. `sub_AEE10` then centers this byte by subtracting `0x80).

This establishes that `0x80` is the neutral request/reference point for the shared command byte. It does not establish the physical angle represented by any other value.

### 5.2 A452 is effectively a temperature coefficient in stock f501

The target call at `0xAEE4C` passes:
- first/Y axis `0x0F576), query `U8[FFFF85A4]` (RPM ×50);
- second/X axis `0x0F57E), query `U8[FFFF84BA]` (AN27 NTC byte, °C = raw−50).

The data rows in `0x0A452` are identical; each is:
`[97, 96, 80, 91, 94, 96, 99, 100]`.

Consequently, the RPM row coordinate is numerically inert in the stock image, and the effective result is a one-dimensional temperature coefficient along `0x0F57E`. Its knots `65,80,100,120,130,140,150,155` display as 15,30,50,70,80,90,100,105°C.

`sub_AEE10` multiplies the centered `FFFF1012−0x80` request by this UBYTE coefficient, divides by 100 (using the target signed divide helper), and adds the neutral UWORD center `0x8000` to stage `FFFF16FC). Therefore AF72's request delta is attenuated/amplified by this stock temperature-dependent coefficient before the later 24-bit command construction. Example: at the 70°C knot, A452 is 91; at 90°C it is 96; at 105°C it is 100. These are target arithmetic facts, not cam-angle multipliers.

The separate `0x0E12C` lookup uses the `0xEA5C` data vector, which is all zero in stock ROM. Its direct contribution is therefore neutral in the current calibration.

## 6. Downstream command construction and output

The active callback's downstream path is:

`FFFF1012 → sub_AEE10 → FFFF16FC / FFFF16DC / gated FFFF16F0 → FFFF1700 → sub_AF014 → FFFF16E0 → sub_AF17A(R4=0) → FFFF1D74 → post-sweep FFFF1D0A → loc_AF538 → ATUII_BFR7B_W (FFFFF592) → PB5/TO7B`.

`sub_AF014`:
- derives a 24-bit base around neutral `0x800000` from `FFFF1700`, scaling the signed delta by `128/80);
- reads `0x0F48E` using normalized sibling `FFFF84B8) (same AN27 acquisition, distinct representation `°C ≈ 0.625×byte−40`);
- combines that temperature curve with the dynamic base;
- forms `FFFF16E0), which is then supply-normalized in `sub_AF17A` using `FFFF852A) and coefficient 150.

The post-sweep snapshot copies `FFFF1D74` to `FFFF1D0A`; the BFR7B stage uses the previous completed sweep's value. The final compare calculation is `floor(x×33×39/80)` with Channel-7B period 4125. This is the MCU timer compare ratio, not a proven electrical solenoid duty or cam phase.

Two important non-table overrides remain:
- `FFFF85F4.bit6` selects ROM `0x8F2C=0xFF` for seven sweeps after the qualified one-sweep event generated by `sub_AF374/sub_AF410).
- The integrity/fail-safe mirror `FFFF3620.bit3) selects the fallback compare path (`FFFF85D0>0 ? 0x0339 : 0)); this same monitor is associated with fuel/ignition protection.

No target-minus-actual cam-phase error or PI/integrator loop has been established in this path.

## 7. What the stock data implies for operating coverage

- **Below 60°C AN27 representation:** the neutral ADF2 endpoint is selected; AF72's varying payload contributes nothing on the normal pair branch.
- **60–70°C:** AF72 contribution is progressively introduced.
- **Above 70°C:** AF72 becomes the full paired-map endpoint, while A452's effective temperature coefficient continues shaping the request.
- **2,800–3,600 RPM:** AF72 has its strongest raw departures from neutral for middle X query values (up to 188).
- **At/above 5,200 RPM:** the reader clamps to AF72's last row, all 128; AF72 contributes neutral regardless of X. This surface does not define a high-RPM cam schedule.
- **When X is forced to 0xFF:** reader clamps to the rightmost column; that is a specific operating column, not a disable command.
- **When status gates select an alternate source, neutral sentinel or hold path:** AF72 need not determine the current request even though the map lookup has run.

These are operational software boundaries. They do not tell us whether a positive raw delta means cam advance, retard, higher duty, or a specific number of cam degrees.

## 8. One-shot calibration readiness

A non-iterative calibration requires more than identifying the output pin. The current static trace gives the table's RPM and NTC domains, temperature blending, raw neutral, clamping, alternate inputs and downstream arithmetic. It still lacks the transfer needed to convert an AF72 cell change into actual cam angle or torque.

Before any single flash is proposed, the following model inputs must be closed:

1. **Physical output join and electrical polarity:** SH7058 PB5/TO7B through the F501 board driver to ECM terminal 73, then to the MR18 IVT solenoid. The MR18 service information confirms terminal 73 is the IVT control output, but the internal board/net and polarity still need direct evidence or a part-matched schematic.
2. **Actual PHASE measurement:** trace ECM terminal 65 through the F501 board to the MCU input and identify the live edge/phase calculation, or use a validated independent measurement record. The present software capture audit has not proven that path.
3. **Raw-to-cam transfer:** establish which direction of command changes cam angle and the magnitude/time response over RPM, temperature and oil-pressure state. Neither AF72 Z nor the BFR7B compare ratio supplies a degree conversion.
4. **Shared request state:** finish the meaning of `FFFF8494 >> 8`, alternate `sub_AE942` sources, `FFFF34AB.bit6` correction, refresh/hold gates and the exact active mode envelope. A one-shot table must be right in the actual state where it will execute.
5. **Torque optimum / engine envelope:** define whether the desired schedule maximizes low/midrange torque, high-RPM breathing, knock margin, or a chosen compromise. Static disassembly cannot determine the optimum cam phase by itself.

**Decision:** current evidence is enough to describe when AF72 contributes and how it is transformed, but not enough to select new cell values for a one-time flash. Keep `0x0AF72), axes, `0x0ADF2), `0x0A452), `0x0E12C), and `0x0F48E) stock until the remaining physical and transfer functions are known. Do not convert raw 128-centered counts to crank-angle degrees or duty.

## 9. Source anchors and reused records

- Pinned Stage-16 listing: SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- `sub_22C00` / `sub_233CC) / `loc_231F8`: `0x22C00–0x22C2E), `0x233CC–0x23406), `0x231F8–0x2324C`.
- `sub_AE8CE): `0xAE8CE–0xAE940`; `sub_AE942) / `loc_AE9EA): `0xAE942–0xAEA94`.
- `loc_AE670): `0xAE670–0xAE6D4); `sub_AE6D6): qualification; `sub_AEC4A): `0xAEC4A–0xAEC7A`.
- `sub_AEE10): `0xAEE10–0xAF010); `sub_AF014): `0xAF014 onward); `loc_AF538): BFR7B compare selection.
- `EVIDENCE/EL19A_WO90375_CHANNEL7B_REMAINING_SOFTWARE_GAPS_CLOSURE_V1_2027-01-01.md` — selector meanings and query producer lineages.
- `EVIDENCE/EL19A_MR18_MR20_NTC_SIGNAL_PATH_V1.md` and `EVIDENCE/EL19A_WO90248_FFFF84BA_SOURCE_DISCRIMINATION_V1.md` — distinct AN27 NTC representations, conversions and snapshot.
- `CONTROL/WO65037.md) — paired map blend and alternate `FFFF1CA5` writers.
- `CONTROL/WO65290.md) — `0x0A452) and `0x0E12C) readers/conditioning into `FFFF1700).
- `CONTROL/WO90232.md) — query and axis source crosswalks.

No ROM, calibration value, XML/XDF/A2L, ECU state, PCB, harness, or tool was changed.
