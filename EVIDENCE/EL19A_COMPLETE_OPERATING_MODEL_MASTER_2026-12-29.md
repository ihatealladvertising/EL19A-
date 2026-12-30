# EL19A Complete Operating Model Master & Key-15 Tuning Guide

- **Date:** 2026-12-29
- **Mode:** `RECORD_ONLY` (documentation/evidence synthesis only; zero changes to `.bin`, `.xml`, `.xdf`, `.lst`, or calibration bytes)
- **Target ROM:** Stock `VERSA f501.bin` (`FID 8CMCKRN5`, SH7058 / SH705822N, 1 MiB, big-endian, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`) and `EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip`
- **Explicit Exclusion:** `f501_MOD.bin` is excluded from all analysis, comparisons, and claims.

---

## 1. Epistemic Closure Taxonomy

Every chain boundary below explicitly preserves the distinction between code-proven target behavior and peripheral/board inference:

| Tag | Meaning |
|---|---|
| `EXACT_TARGET` | Directly established from SH-2 instructions, ROM bytes, RAM/struct addresses, and fixed-point equations in `VERSA f501.bin`. |
| `TARGET_TIMER_DOMAIN` | Established down to SH7058 timer/ATU-II registers (`PSCR1=0x01`, `TCR8=0x55`, `DCNT8A–D`, `TCNT11`, `CYLR7B`/`BFR7B`). |
| `PARAMETERIZED` | Exact control path, scaling/offset arithmetic, and gate logic proven; physical external sensor/driver calibration unit (e.g., exact EXTAL Hz, injector flow cc/min, coil dwell ms) remains parameterized on hardware. |
| `INFERRED_HARDWARE_JOIN` | Physical board pinout / external sub-controller / cylinder mapping inferred from SH7058 peripheral assignment and MR18DE wiring context, not directly measured on oscilloscope. |

---

## 2. Executive Architecture: End-to-End Engine Control Loop

```
[SH7058 Sensors & Inputs]
  ├─ ADC0 AN0..AN7 (0xFFFFF800) ─► ADC0:0 -> sub_4D33C (0x09796 * 100 -> FFFF1990+0x220..0x226 -> sub_28794 offset)
  │                              └─ ADC4 (`sub_2AA64(4)`) -> 0x0FEE0 (#3 MAF) -> FFFF1810/1820 -> sub_36E02 -> FFFF183C
  ├─ ADC2 AN24/25 (DMAC2 ping-pong) -> 8 capture words (sub_425B0 -> FFFF895C; decoupled from FFFF1992 timing path)
  ├─ ADC2 AN27 (TRAPA62) -> ECT / IAT -> 0x10FEA, 0x0EDF0 (#13), cold/warm enrichment, ignition map blend
  ├─ ATUII Ch0/Ch1 (F440 CKP/CMP) -> RPM U16[FFFF85DA] / U16[FFFF85B2] (12.5 RPM/LSB; Mode 01 PID 0C verified)
  └─ SCI1 / SCI2 (EEPROM) / HCAN1 (NATS, external torque/cluster/sub-controller messages)

         │                                    │                                       │
         ▼                                    ▼                                       ▼
[1. AIRFLOW & LOAD MODEL]           [2. FUEL & CLOSED-LOOP A/F]            [3. TORQUE, THROTTLE & ETC]
  0x0FEE0 (#3) ─► FFFF183C            0x0A552 (#7) x 0x10FEA -> FFFF8496      0x0CD56 (#5a) + 0x0D856 (#14)
  0x094EE (#9) Q15 = 0.8512             └─► sub_20DCE -> FFFF8494 (Load)        └─► sub_6B160/B236/B53C -> FFFF1652
  0x0A552 (#7, 2nd caller) ─► FFFF18DC   + 0x0AB22 (#4) -> FFFF1C9C/1C9A     0x09746 (#2, 7-wd QH0 PI) -> FFFF1658
    └─► sub_37424 ─► FFFF84AC            + 0x09796 (#11) -> FFFF1540          0x09700 (#10) torque-reserve thresh (8192)
  0x097F4 (#8) ─► FFFF84A4 (8b Load)     + 0x0F050 (#12) -> FFFF1598 / w_i   loc_67388 -> FFFF1642 -> loc_660CC -> FFFF150C
                                         + sub_553B8 / sub_56B3C (O2 PI)      0x0D8D6 (#6) ─► loc_5C6A8 (active)
                                         + sub_55518 (FFFF8A70.bit4 -> 0x6400)  (loc_6A1B0 / loc_6CCFE DISABLED in stock ROM)
                                         + sub_915A4 (LTFT FFFF1C82/84)       0x11FC4 (#5b) ─► loc_695D2 -> FFFF1754
                                           └─► sub_48024 (0x095D6 #1 rev cut)    └─► 0x082828 FFFF2422 (DTC 0x54 & sub_6B236)
                                           └─► sub_4A876 ─► sub_28794         [NO on-chip MMT/MTU/PWM in SH7058;
                                           └─► ATUII DCNT8A..D (FFFFF640..46)  outputs are supervisory RAM / CAN / BFR7B]

[4. IGNITION TIMING]                [5. CHANNEL-7 / DIAGNOSTICS]
  0x09B2E / 0x09C2E / 0x09DAE         loc_AE670 (FFFF1D74) -> 0x02122A copy -> FFFF1D0A -> ATUII_BFR7B (FFFFF592)
  (& 0x7F data; bit7 = Knock flag)    0x0EEDE -> FFFF2150+0x728 (FFFF2878) diagnostic clamp only
    └─► FFFF1324 -> FFFF1D13 -> FFFF14BC -> FFFF1CE2 -> FFFF1088 -> FFFF1992
    └─► FFFF85CB = 112 - S8[FFFF1992] -> sub_27720 -> ATUII_TCNT11 (F5C0)
```

---

## 3. Top-15 Priority Tuning Surfaces: Complete Reference (`VERSA f501.bin` Stock Only)

*Note on original numbering:* User list items 1–14 include both `5` (`0x0CD56`) and `5b` (`0x11FC4`), totaling **15 priority calibration surfaces**.

| # | Slot Name | Stock Addr | Geometry / Stock Value | Exact Reader(s) & Gates | Exact Runtime Math & Outputs | Edit Prediction & Editability Rules |
|---:|---|---:|---|---|---|---|
| **1** | `_scalar_blk_16b` | `0x095D6` | `8×U16` (16 B): `[524, 368, 368, 65534, 500, 368, 368, 65534]` | `sub_48024` (`FFFF1D7C.bit5` selects normal vs alternate) | **`0x095D6 = 524`** = **6,550 RPM** hard-rev fuel-cut entry (`× 12.5 RPM/LSB`); **`0x095DE = 500`** = **6,250 RPM** recovery. `0x095DC`/`0x095E4` (`0xFFFE`) = alternate thresholds when `FFFF1D7C.bit5=1` (disabled sentinel in stock). Feeds `sub_48876 → FFFF1C70 → FFFF100E → sub_28794 → DCNT8A–D`. | `EXACT_TARGET`: Raising `+0x095D6`/`+0x095DE` by `+N` shifts fuel-cut entry/recovery by `+12.5×N RPM`. Keep recovery (`0x095DE`) strictly below entry (`0x095D6`) to maintain hysteresis. Leave `0xFFFE` sentinels unchanged unless enabling `FFFF1D7C.bit5` mode. |
| **2** | `_scalar_blk_14b` | `0x09746` | `7×U16` (14 B): `[10, 50, 65534, 0, 14500, 2000, 50]` | `sub_6B484` (`0x06B48C`); gates `FFFF864A.bit7`, `FFFF1658 <= U16[FFFF1D12+0x60]` | **7-word QH0 PI transient controller** (distinct from O2 PI!): `err = [0x9750](2000) - U16[FFFF84D4+0x38]`; if `FFFF864A.bit7` & `err > [0x9752](50)`, resets I-state `FFFF165A = [0x974E](14500)`; else `FFFF165A += err × [0x9746](10)`; outputs `P+I = ((err × [0x9748](50)) + (FFFF165A >> 10))` → `U16[FFFF1054+0x604]` (`0xFFFF1658`) → `loc_67388` arb (`FFFF1642`). | `EXACT_TARGET` (`PARAMETERIZED` throttle units): `+0x9746` = I-gain (`10`); `+0x9748` = P-gain (`50`); `+0x974E` = reset seed (`14500`); `+0x9750` = setpoint (`2000`); `+0x9752` = error re-seed threshold (`50`). Increasing P/I gains accelerates/amplifies throttle/QH0 response in `loc_67388`; do not confuse with `sub_56B3C` O2 PI. |
| **3** | `engine_op_curve_64x1_u16` | `0x0FEE0` | `64×U16` BE (128 B, `0x0FEE0..0x0FF5F`) | `sub_369D0` → `sub_22E98` (clamps query at `0x3F00`, 16-count spacing) | Query = `ADC4` (`ADDR4 >> 6`) dynamically adjusted after init (`sub_36D80`, `FFFF35C6.bit7`). Outputs `FFFF1810` (`x[n]`) → `0x20B92` copy → `FFFF1820` (`x[n-1]`) → `sub_36E02` derivative → `FFFF1814` → `FFFF183C` → `sub_37424` (`0x094EE` & `0x0A552`/`FFFF18DC`) → `U16[FFFF84AC]`. Also feeds Mode $01 PID `0x10` reporting. | `EXACT_TARGET` on operating-model/PID-`0x10` path (`PARAMETERIZED` MAF g/s): Rescaling `0x0FEE0` shifts `FFFF1810` / `FFFF183C` / `FFFF84AC` proportionally (with `#9` `0x094EE`). Keep monotonically smooth; note normal fuel load `FFFF8496` uses `sub_28C36` (`0x10FEA × 0x0A552`), NOT `FFFF84AC` directly. |
| **4** | `op_corr_map_8x8_u8` | `0x0AB22` | `8×8 U8` (64 B) | `sub_4E076` (RPM × Load `FFFF84A4`) | Hysteretic rich-operation state contour with **`129` / `130` threshold boundary**. Drives `FFFF1054+0x4F4` → `sub_4E144` → `U16[FFFF1C9A]` → `sub_478D4` (`FFFF1598`) / `sub_5425C` fuel branch selection (`> 0x4000` gate). | `EXACT_TARGET` selector behavior (`DIRECTIONAL` enrichment boundary): Cells `<= 129` vs `>= 130` flip branch state in `sub_4E144` / `sub_478D4`. Raise high-RPM/high-load region above `130` to engage open-loop/rich branch earlier; **not** a continuous AFR setpoint table. |
| **5a** | `throttle_map_16x16_u16_a` | `0x0CD56` | `16×16 U16` BE (512 B); byte-identical to `0x11FC4` in stock | Called in **`loc_695FC`** (`0x0218B0`), **`sub_6B160`**, **`sub_6B236`**, **`sub_6B53C`** (axes `0xE2C9`/`0xFEC0`, `sub_22D68`), & disabled `loc_6CC8C` | Subtracted by `0x8000`: feeds `FFFF1054+0x5E0` (`FFFF1634`) → `0x06A882` (`518`), `sub_6B0EC` (`5F6`); `sub_6B160` pairs with `#14` `0x0D856` → `FFFF164C` (`5F8`) → `FFFF1D72` → `sub_6B53C` → **`FFFF1652` (`5FE`)** → `loc_67388` → **`FFFF1642` (`5EE`)** → `loc_660CC` IIR → **`FFFF150C` (`4B8`)** & **`FFFF1D70` / `FFFF163C`** (`0x045F8C`, `0x06E0E2`, `0x0C0630`). | `EXACT_TARGET` (`PARAMETERIZED` TVO/torque units): Primary active torque-to-TVO/airflow-charge map (`value - 0x8000`). Raising cells increases `FFFF1634` / `FFFF1652` / `FFFF1642` command and decreases `|FFFF14C8 - FFFF1754|` margin unless paired **`#5b` `0x11FC4`** is adjusted compatibly! **Paired dependency with `#5b` (`0x11FC4`).** |
| **5b** | `throttle_map_16x16_u16_b` | `0x11FC4` | `16×16 U16` BE (512 B); byte-identical to `0x0CD56` in stock | **Active:** `loc_695D2` (`0x0219F0`) → `sub_692B8` (axes `0x128AE`/`0x128BF` + `FFFF1640`). **Disabled in stock:** `loc_6A1B0` → `sub_6A7B8` (`ROM[0x08B51].bit5=0`, `ROM[0x08CD3].bit7=1`) | Interpolated with `U16[FFFF1860+0x10C]` & `U16[FFFF1054+0x5EC]` (`FFFF1640`) → `FFFF1780` (`72C`) → `sub_69496` → `FFFF177C` (`728`) → `loc_694CA` (`0x12BDE`/`12B9E`/`12C7E`) → **`U16[FFFF1054+0x700]` (`0xFFFF1754`)**. Read by **`0x082828`**: computes `|FFFF14C8 - FFFF1754|` → **`U16[FFFF2150+0x2D2]` (`0xFFFF2422`)** → feeds `sub_6B236` (`0x06B2C6`) AND rationality monitor (`> 0x38` triggers **DTC slot `0x54`** via `sub_71F74`). | `EXACT_TARGET`: **Critical pairing rule!** Editing `#5a` (`0x0CD56`) without corresponding updates to `#5b` (`0x11FC4`) diverges `FFFF14C8` vs `FFFF1754`, increasing `FFFF2422` above `0x38` and risking **DTC `0x54` torque/throttle rationality trip** as well as feedback shift in `sub_6B236`. `sub_6A7B8` is dead in stock (`0x08B51.bit5=0`/`0x08CD3.bit7=1`). |
| **6** | `engine_op_map_16x16_u16` | `0x0D8D6` | `16×16 U16` BE (512 B, `0x0D8D6..0x0DAD5`; includes tail `0x0DAB6` bytes inside object) | **Active:** `loc_5C6A8` (`0x0219F8`) → `sub_5C250` (`0x5C288`, `sub_22AFC`, implicit axes + `0x097F4`-scaled `FFFF8494`). **Disabled in stock:** `loc_6A1B0` → `sub_6A75C` & `loc_6CCFE` → `sub_6CBC2` (`ROM[0x08B52].bit4=0`) | Output ` - 0x8000` (centred range `-586..+1666`) → `U16[FFFF1054+0x4F6]` (`FFFF154A`) → `sub_5C2A4` → **`U16[FFFF1054+0x4F8]` (`FFFF154C`)**, consumed actively on every pass by `sub_5C040` (`0x05C054`) and `sub_5C398` (`0x05C426`). Second path `sub_6CBC2` (`FFFF1254`) → `sub_6CC22` / `sub_6A75C` is **disabled in stock**. | `EXACT_TARGET` (`PARAMETERIZED` torque Nm): Stock cells are `32182..34434` (`0x8000` centered). Edits change `FFFF154C` feeding `sub_5C040`/`sub_5C398`; edits do **not** reach `FFFFA71C` (`loc_6CCFE`) or `FFFF2C84` (`loc_6A1B0`) unless `ROM[0x08B52].bit4` or `ROM[0x08B51].bit5` + `ROM[0x08CD3].bit7=0` are also altered. |
| **7** | `fuel_comp_map_16x16_u8` | `0x0A552` | `16×16 U8` (256 B); stock `112..138` (`128` = `100%`) | **Caller 1 (Primary):** `sub_28C36` (`0x29188`, X=`0xE339` `FFFF857A`, Y=`0xE291` `FFFF85DA` `×50 RPM`). **Caller 2:** `loc_379B0` (`0x37CC6`) → `U8[FFFF18DC]` → `sub_37424` | **Caller 1:** `N = floor(W × M / 512)` where `W = FFFF1848` (`0x10FEA` ECT table) and `M = U8[0x0A552]` (`128 = 1.0×`, `0.78125%/LSB`) → `FFFF84AC` / `min(4N, 0xFFFF) → FFFF8496 → FFFF8494` (normal calculated load / TP working word feeding 4-cyl fuel & `#6`). **Caller 2:** `U8[FFFF18DC] / 128` scales `sub_37424 → FFFF84AC` operating-model output. | `EXACT_TARGET`: Dual-impact map! Raising cells by `+X%` above `128` directly scales `FFFF8496`/`FFFF8494` (normal TP/load base) AND multiplies `sub_37424`'s `FFFF84AC` operating-model output by `(128+d)/128`, altering downstream fuel and `FFFF857A`-axis lookups. Preserve Y (`0xE291`) `×50 RPM` scaling. |
| **8** | `_scalar_u16_a` | `0x097F4` | `U16` BE: `30914` (`0x78C2`) | `0x03796C` (`sub_21BE4`), `0x05C224`/`0x05C478` (`sub_21AC0`), `0x068ADC` / `0x068C10` | **Denominator (`0x03796C`):** scales normalized load via `div(30914)` → saturated **`U8[FFFF84A4]`** (8-bit Load axis for ignition, `#4` `0x0AB22`, `0x0A0F2`). **Multiplier (`0x05C224`):** scales `FFFF8494` (`Load`) feeding `#6` `0x0D8D6`. **Coeff (`0x068ADC`):** stored at `FFFF1054+0x2E4` (`FFFF1338`), multiplied by `0x10F2A`/`0x1104A` (`FFFF1618`). | `EXACT_TARGET`: Inverse vs direct lever! Decreasing `0x097F4` *increases* `U8[FFFF84A4]` (shifting ignition/rich maps toward higher-load columns at identical MAF/TP) while *decreasing* `FFFF1338` and changing `#6` `0x0D8D6` query! Edit carefully as part of the `#3`/`#7`/`#8`/`#9` load-model group. |
| **9** | `_scalar_u16_b` | `0x094EE` | `U16` BE: `27891` (`0x6CF3`, Q15 `= 0.85116577`) | `sub_37424` (`FFFF9984 != 0` main running branch; zero selects `0x10FEA` ECT fallback) | Multiplies operating-model accumulator `FFFF183C` (`max(0, U32[FFFF1814] + U16[FFFF1CD4] - 1)`) by `ROM[0x094EE] / 32768` before `0x0A552` (`FFFF18DC / 128`) multiply → `U16[FFFF84AC]`. | `EXACT_TARGET`: Pure Q15 gain (`0..65535` = `0..2.000×`) on the running `FFFF84AC` operating-model branch (`0x0FEE0 → FFFF183C → FFFF84AC`). Zero effect when `FFFF9984 == 0` (`0x10FEA` fallback). Independent of `FFFF8496` normal TP path. |
| **10** | `_scalar_u16_mid` | `0x09700` | `U16` BE: `8192` (`0x2000`) | `sub_6D4BC` | Computes candidate = `((U16[0x10BA4 + min(U8[FFFF84B6],4)] × U16[FFFF8510]) >> 5) / 25`. If `candidate > 8192`, selects `candidate`; else keeps raw `U16[FFFF8510]`. Distinct floor `1280` at `0x09760` applied afterward. | `EXACT_TARGET`: **Engagement threshold** (NOT a speed limiter or upper clamp!). Raising `0x09700` delays engagement of the torque-reserve multiplier correction until `candidate` exceeds the new threshold. |
| **11** | `_scalar_u16_c` | `0x09796` | `U16` BE: `172` (`0x00AC`) | **`sub_4765C`** (2-word floor) and **`sub_4D33C`** (`ADC0` timer-offset scaler) | **Role 1 (`sub_4765C`):** `FFFF1054+0x4EC+2n = max(val, 172)` for `n=0,1` (`n=0` = `FFFF1540` feeds `#12` `0x0F050`'s shared reference `FFFF1598`). **Role 2 (`sub_4D33C`):** scales `U16[FFFF1D04]` (`ADC0:0`) with `×100` & `0x09796` → `FFFF1990+0x220..0x226` → `sub_28794` (`DCNT8A–D` conditional offset branch). | `EXACT_TARGET` (`PARAMETERIZED` latency ms/V): Dual-role scalar! Raising `0x09796` both raises the lower floor on `FFFF1540` (`0x0F050` channel-0 shared baseline) AND scales the `ADC0`-derived `sub_28794` injector timer offset. Never edit assuming a single-purpose latency table. |
| **12** | `_scalar_blk_4b` | `0x0F050` | `4×U8` (4 B): `[128, 128, 128, 128]` (`128` = Q7 unity `1.0×`) | `sub_47988` (`0x47B16` ch0 baseline `FFFF1598` → `i=0..3` loop when `FFFF1C70` selects adjusted path) | For channel `i=0..3`: `delta_i = U16[FFFF1598] + S16[FFFF1106+2i] - S16[FFFF11CC+2i]`; if `delta_i > 0`: `min(0xFFFF, floor(delta_i × U8[0x0F050+i] / 128))`; `0` if `==0`; `0xFFFF` if `<0`. Enters `sub_543CC` → `FFFF1D24+2i`. | `EXACT_TARGET`: Per-cylinder/per-channel positive-delta Q7 trim weight against the shared ch-0 fuel-loop reference (`FFFF1598`). Keep all four bytes equal unless intentionally trimming cylinder-to-cylinder distribution; `128` = neutral `1.0×`. |
| **13** | `engine_op_curve_16x1_u8` | `0x0EDF0` | `16×U8` (16 B): `[100, 100, 99, 99, 98, 97, 97, 96, 82, 80, 68, 56, 56, 56, 56, 60]` | `0x03C770` (`sub_22E10` on ECT `U8[FFFF84B4+4]`) | Interpolates target idle speed (`× 12.5 RPM/LSB`: warm `56 → 700 RPM`, cold `100 → 1,250 RPM`, overheat tail `60 → 750 RPM`), scales `×128` (`sub_223FC`) → `U8[r8+0x332]` target idle RPM. | `EXACT_TARGET` (`12.5 RPM/LSB` from `0x3C7AA` `*10` / `Mode 01` domain): Raising `0x0EDF0[i]` by `+4` adds `+50 RPM` to target idle speed at the corresponding coolant breakpoint (`0x0E0xx`). Direct, clean idle-RPM lever. |
| **14** | `engine_op_map_8x8_u16` | `0x0D856` | `8×8 U16` BE (128 B); **all 64 cells = `32768` (`0x8000`)** in stock | `sub_6B160` (`0x06B1D0`, `sub_22CF8`, axis `0x104AC+0x10`, query `U16[FFFF1054+0x3E6]`) | Computes `delta = max(0, FFFF164A - (CD56 - 0x8000))`; multiplies by `clamp(cell, 0, 0xA000)` Q15 (`>>15` signed `subc`), adds back `(CD56 - 0x8000)` → `FFFF164C` (`5F8`) → `FFFF1652` (`5FE`) → `loc_67388` → `FFFF1642`. | `EXACT_TARGET`: **Stock-neutral Q15 gain** (`32768 = 1.000×` clamped `[0..1.25×]` up to `0xA000`). Only affects `FFFF164C` when `FFFF164A > (CD56 - 0x8000)`! Raising cells above `32768` amplifies excess request `5F6` over `#5a` `0x0CD56`; lowering attenuates it. |

---

## 4. Complete Operating-Model Chains by Engine Subsystem

### 4.1 Airflow, Operating Model, & Load Calculation
- **Primary MAF / Air-Mass Curve (`0x0FEE0`, Key-15 `#3`):** `ADC4` (`sub_2AA64(4)`) → `10`-bit `>>6` → `sub_36D80` initialization latch (`FFFF35C6.bit7`) + state correction → `sub_22E98` (`0x0FEE0`, `64×U16`) → `U16[FFFF1810]`. `sub_21FFC` snapshots `U16[FFFF1810]` (`x[n]`) → `U16[FFFF1820]` (`x[n-1]`), feeding `sub_36E02` derivative → `FFFF1814` → `FFFF183C` (`max(0, U32[FFFF1814] + U16[FFFF1CD4] - 1)`).
- **Operating-Model Output (`U16[FFFF84AC]`):** `sub_37424` (`0x375CC`, dispatched when `FFFF8641.bit1=0` & `bit5=1`):
  - When `FFFF9984 != 0`: `r6 = FFFF183C * ROM[0x094EE] / 32768` (`27891/32768 = 0.85116577`).
  - When `FFFF9984 == 0`: ECT fallback curve `0x10FEA`.
  - Common tail: `FFFF84AC = min(65535, floor(r6 * U8[FFFF18DC] / 128))`, where `U8[FFFF18DC]` is written at `0x37CDA` by the second `0x0A552` caller (`loc_379B0`).
- **Normal Calculated Load / TP Working Word (`U16[FFFF8496] → U16[FFFF8494]`):**
  - Primary caller `sub_28C36` (`0x29188`) reads `W = U16[FFFF1848]` (`0x10FEA` from AN27 ECT/temp) × `M = U8[0x0A552]` (`#7`, `128 = 1.0×`), computing `N = floor(W × M / 512)` → `FFFF84AC` (initial scratch) and `min(4N, 0xFFFF)` → **`FFFF8496`**, rolled by `sub_20DCE` to **`FFFF8494`** (with prior copy `FFFF8498`).
  - **8-bit Normalized Load (`U8[FFFF84A4]`):** `0x03796C` divides via `sub_21BE4` by **`ROM[0x097F4] = 30914`** (`#8`), saturating `0..255`. Queries ignition maps, `#4` `0x0AB22`, and `0x0A0F2` (`min(2×U8[FFFF84A4], 255)`).
  - **OBD Load (`PID 0x04`):** `0x0F062` / `0x1033C` in `sub_75BF8` → `FFFF341C`.

### 4.2 Fuel Control, Closed-Loop A/F PI, STFT/LTFT, & ATU-II Injector Timer8
- **A/F Permission & Loop Arbitration (`sub_553B8` → `sub_56B3C` → `sub_55518`/`sub_55F20`):**
  - `sub_553B8` evaluates `0x9154`, `0x957A`, `0x957C` into permission flags `FFFF8A44`/`FFFF8A45` (copied to `FFFF8ADC`/`FFFF8ADD` in `sub_55F20`).
  - `sub_56B3C` executes A/F PI using `0x10A54`/`0x10A64` integral rates, `0x14EF4–0x14F02` bounds, `0x14EE2` arbiter input, producing unity-centered Bank 1 / Bank 2 correction **`FFFF2118` / `FFFF211A`**. (`0x09106` vs immediate `0x1CB6` is both raw `7350` in stock; high-EGT richening `0x0910C` sets `FFFF1D99.bit3`).
  - **`sub_55518` Open-Loop Unity Override (`0x55CE8`):** When `FFFF8A70.bit4 == 1` and per-channel `FFFF8A44+ch` gates trigger, `sub_55518` overwrites `U16[FFFF8A34+2*ch] = 0x6400` (`1.0000` open-loop unity), clamps to `0x9184`/`0x9182`, and outputs **`U16[FFFF33CC]`** (Bank 1 STFT handoff → `FFFF1C6C`) / **`U16[FFFF33CE]`** (Bank 2).
  - **LTFT & Shared Fuel Reference:** `sub_915A4` updates LTFT `FFFF1C82`/`FFFF1C84`. `sub_478D4(ch=0)` constructs shared `U16[FFFF1598]` (incorporating `FFFF1540` floored at `0x09796 = 172`, `FFFF1C9A` from `0x0AB22`/`FFFF1C9C`, and `FFFF1C8E`). `sub_47988` weights channels `0..3` by **`0x0F050`** (`#12`) → `sub_543CC` → `FFFF1D24+2i`.
- **Fuel Cuts & Injector Hardware Sink (`TARGET_TIMER_DOMAIN` / `PARAMETERIZED`):**
  - `sub_48024` enforces **`0x095D6`/`0x095DE`** (`#1` 6,550/6,250 RPM rev cut) and `0x0EB30` decel fuel cut via `FFFF1C70 → FFFF100E`.
  - Four-channel loop (`0x4ACF4–0x4AD3A`) runs `sub_5425C → sub_4A912 → sub_4A9C8 → sub_4A3C4 → sub_4A784 → sub_4B498 → sub_4A876(r4=FFFF100E, FFFF1276) → sub_28794`.
  - **`sub_28794`** writes ATU-II **`DCNT8A–D` (`0xFFFFF640..0xFFFFF646`)**: accepted branch adds **`floor(val × 25 / 8)`** timer ticks, while conditional `FFFF1D04` (`ADC0:0` × `100` & `0x09796` via `sub_4D33C`) supplies the alternate offset branch.
  - **Clock Domain:** `PSCR1 = 0x01` (`FFFFF404`) + `TCR8 = 0x55` (`FFFFF668`) = `Pφ/2 ÷ 32 = EXTAL/32` (`32/EXTAL` s/tick). Channel-to-cylinder wiring is `INFERRED_HARDWARE_JOIN` (MR18DE firing order `1-3-4-2`).

### 4.3 Torque, Pedal Progression, QH0, & Electronic Throttle Control (`ETC`)
- **Active Stock Flow (`sub_20DCE` 122-task table `0x02187C..`):**
  1. `loc_66C80` (`0x02189C`): `0x10266` (`U16[FFFF1000]*0x51`).
  2. `loc_6AEC8` (`0x0218AC`): `0x10FEB` → `FFFF1624` (`5D0`) → `sub_6B058` → `FFFF164E` (`5FA`).
  3. `loc_695FC` (`0x0218B0`): `0x10EEA`/`0x1100A`/`0x10F2A`/`0x1104A` → `FFFF1610` (`5BC`), AND **`0x0CD56` (`#5a`) `- 0x8000` → `FFFF1634` (`5E0`)** (feeds `0x06A882`, `sub_6B0EC` → `5F6`, `0x06B944`).
  4. `loc_6C450` (`0x0218B4`) → tail `loc_6B918`:
     - `sub_6BB9C` → `FFFF156A` (`516`)
     - `sub_6B160` (`#5a` `0x0CD56` + `#14` `0x0D856`) → `FFFF164C` (`5F8`)
     - `sub_6B236` (`#5a` `0x0CD56` + `FFFF2422` from `#5b`)
     - `sub_6B484` (**`#2` `0x09746` 7-word QH0 PI**) → `FFFF1658` (`604`)
     - `sub_6B53C` (`#5a` `0x0CD56`) → **`FFFF1652` (`5FE`)**, `FFFF1D72`
  5. `loc_696F0` (`0x0218C0`): `0x128FE`/`0x12D58` → `FFFF1054+0x6CE` / `+0x6F8`.
  6. `loc_67388` (`0x0218D0`): Arbitrates `FFFF1652` (`5FE`), `FFFF1658` (`604`), `FFFF3470` → **`U16[FFFF1054+0x5EE]` (`0xFFFF1642`)** & `FFFF1644`.
  7. `loc_660CC` (`0x0218D8`): `sub_6664A` converts `FFFF1642` → `FFFF14FA` (`4A6`, unfiltered) → 2-stage IIR (`FFFF1510`/`FFFF1538`) → `sub_66B0E >>13` → **`U16[FFFF1054+0x4B8]` (`0xFFFF150C`)**; `loc_66BB8` outputs **`U16[FFFF1D70]`** & **`U16[FFFF163C]`**. Consumed by `0x045F8C`, `0x06E0E2` (`→ U8[FFFF34F1].bit7`, `U16[FFFF2B82]`), and `0x0C0630`.
  8. `loc_67070` (`0x0218E8`): `FFFF14C8` (`474`) → `0x0F712`/`0x10F8A` `>>2` → `U16[FFFF33EC]`.
  9. `loc_695D2` (`0x0219F0`, **active `#5b` `0x11FC4`**): `sub_692B8` → `FFFF1780` → `sub_69496` → `FFFF177C` → `loc_694CA` → **`FFFF1754` (`700`)** → `0x082828` (`|FFFF14C8 - FFFF1754|` → `FFFF2422`, DTC `0x54` > `0x38`, feeds `sub_6B236`).
  10. `loc_5C6A8` (`0x0219F8`, **active `#6` `0x0D8D6`**): `sub_5C250` → `FFFF154A` → `sub_5C2A4` → **`FFFF154C` (`4F8`)** → `sub_5C040` / `sub_5C398`.
- **Branches Explicitly DISABLED in Stock `VERSA f501.bin` (`DO NOT EXPECT RUNTIME EFFECT UNLESS GATES FLIPPED`):**
  - `loc_6A1B0` (`0x0218C4`): Requires `ROM[0x08B51].bit5 == 1` AND `ROM[0x08CD3].bit7 == 0`. Stock has `ROM[0x08B51] = 0x40` (`bit5=0`) and `ROM[0x08CD3] = 0x80` (`bit7=1`) → `sub_6A75C` & `sub_6A7B8` never execute in stock.
  - `loc_6CCFE` (`0x0218E0`): Requires `ROM[0x08B52].bit4 == 1`. Stock has `ROM[0x08B52] = 0x00` (`bit4=0`) → returns immediately (`sub_6CBC2`/`sub_6CC22`/`loc_6CC8C` never execute in stock).
- **ETC Hardware Sink Boundary (`EXACT_TARGET` negative peripheral proof):** EL19A contains **zero** SH7058 `MMT`/`PWM`/`MTU`/`DAC` registers or external memory-mapped ASIC addresses (`0x00100000+`); `SCI2` is SPI EEPROM; `PFDR.bit12` is a watchdog/RAM check. Off-chip throttle actuation / relay control occurs across `HCAN1` / external throttle sub-controller / GPIO boundary rather than an on-chip SH7058 H-bridge PWM (`INFERRED_HARDWARE_JOIN`).

### 4.4 Ignition Timing & Knock-Control Gate Chain
- **Maps & Bit-7 Packing (`EXACT_TARGET`):** Three `16×16 U8` maps — `0x09B2E` (cold/alt), `0x09C2E` (high-octane), `0x09DAE` (regular; byte-identical to `0x09C2E` in stock `VERSA f501.bin`).
  - **CRITICAL EDITABILITY RULE:** Only bits `0..6` (`& 0x7F`) encode spark angle; **`bit7` is stripped as a Knock Control status flag** (`FFFF1324.bit7 → FFFF1DF3 / FFFF1E74`). Setting `value >= 128` unintentionally flips knock-control status AND wraps timing!
- **Normal Timing Pipeline:**
  `sub_4410E` (`max((U8[FFFF1324] & 0x7F) - U8[FFFF85A5], 0) → FFFF1D13`) → `sub_44E74` → `FFFF14BC` → `sub_45114` → `FFFF1D4C` → `sub_20DCE` `0x6A`-byte snapshot → **`FFFF1CE2`** (`1CA8+0x3A`) → `0x46BC8` slew/bounds (with `loc_42994` `0x09C2E` vs `0x09DAE` differential clamp `FFFF1C79` [= 0 in stock] and optional `0x0A0F2` ceiling when `ROM[0x08CD3].bit7 & FFFF1E68.bit7`, note `0x0A0F2` uses raw offset `x - 128`) → **`FFFF1088`** → `0x46E3E` (adds callback-73 `sub_43CA0` / callback-79 serial `FFFFB374[0]` unconditionally in delay slot, plus `FFFF9B22` `[-10, 0]` when `FFFF9BC0.bit2=1`) → **`FFFF1992`** → `sub_470CC` **`FFFF85CB = 112 - S8[FFFF1992]`** → `sub_27720` → **`ATUII_TCNT11` (`0xFFFFF5C0`)**.
- **PID `0x0E` Mapping:** Decodes `clamp(112 - FFFF85CB, -64, +63)` deg BTDC (`+1` in `S8[FFFF1992]` = `+1°` advance).
- **Quarantine:** `0x0B012`/`0x0B112`/`0x0B212` and DMAC2 `AN24/25` (`FFFF895C`, `FFFF1ACE`) are rotational-roughness/capture paths and have **no proven link** to `FFFF1992` spark retard.

### 4.5 Channel-7 `ATUII_BFR7B` PWM, `0x0EEDE`, & Idle/Diagnostic Limits
- **Channel-7 PWM Chain (`EXACT_TARGET` to timer register):** `loc_AE670` (`0x0219C4`) → `sub_AF17A` (`U8[FFFF1D12+0x62] = FFFF1D74`) → `sub_20DCE` `0x6A`-byte snapshot copy (`0x02122A`) → **`U8[FFFF1CA8+0x62]` (`0xFFFF1D0A`)** → `loc_AF47A` / `sub_AF538` → **`ATUII_BFR7B` (`0xFFFFF592`)** with `ATUII_CYLR7B` = `U8[0x08FD7] × 125 = 4125`. (`sub_AF374` checks `ROM[0x0860B].bit3` & `0x08F2D=40`; external solenoid/purge/VTC pin identity is `INFERRED_HARDWARE_JOIN`).
- **Idle Speed:** **`0x0EDF0`** (`#13`) sets ECT-indexed idle target at `12.5 RPM/LSB` (`700 RPM` warm).
- **`0x0EEDE` Limit Curve:** Clipped/`>>7` query via `sub_22EFC` (`0xE04A` axis) → `U16[FFFF2150+0x798]` → min-clamped against `U16[FFFF9002]` → `U16[FFFF2150+0x728]` (`0xFFFF2878`, diagnostic clamp only).
- **Misfire / Mode $06:** `PA0/TI0A` capture feeds `FFFF3382` selector (`0x13C0F`) and `FFFF2D2C` interval cluster (`0x77C90..0x7AE20`), reporting via `0x16750` Mode $06 rows (`MID A2–A5 TID 0B/0C`). DTC writes route through `sub_71F74` (`sub_ABD58` cluster).
- **Flash / J2534 Boot & Protection Boundary (Ref: `EL19A_FLASH_PROTECTION_STATIC_CLOSURE_V1.md`):** `sub_31382` (`0x27` seed/key, NCS constant `U32[0x5FE0]=0x124DCA1B`), `loc_400` boot RIPEMD-160 check over protected flash ranges (`0x000000..0x005FFF` etc.) — safe calibration edits within `0x008000..0x01FFFF` outside RIPEMD-160-covered code/vector blocks do not trip boot hash checks, provided ECU checksums are updated before CAN/J2534 write.

---

## 5. Practical Safe-Tuning Rule Checklist

1. **Maintain Paired Dependencies:** Always tune `#5a` (`0x0CD56`) and `#5b` (`0x11FC4`) together; keep `#3` (`0x0FEE0`), `#7` (`0x0A552`), `#8` (`0x097F4`), and `#9` (`0x094EE`) coordinated as one airflow/load model.
2. **Respect Dual-Role Scalars:** `#7` (`0x0A552`) scales **both** normal TP (`FFFF8496`) and `sub_37424` (`FFFF84AC`); `#8` (`0x097F4`) alters 8-bit load axis `FFFF84A4`, `#6` `0x0D8D6` query, and `FFFF1338`; `#11` (`0x09796`) moves **both** the `0x0F050` shared-reference floor and `ADC0` timer-offset scale.
3. **Bit-Mask & Sign Rules:** On `0x09B2E`/`0x09C2E`/`0x09DAE`, stay within `0..127` (`bit7` = knock flag); on `0x0A0F2`, apply signed `x - 128`; on `#6` (`0x0D8D6`), `#5a`/`#5b` (`0x0CD56`/`0x11FC4`), center around `0x8000` (`32768`); on `#14` (`0x0D856`), `32768` (`0x8000`) = `1.0×` (capped at `40960` `0xA000` = `1.25×`).
4. **Do Not Edit Dead/Stock-Gated Surfaces Expecting Stock Effect:** `loc_6A1B0` (`sub_6A75C`/`sub_6A7B8`) is disabled in stock by `ROM[0x08B51]=0x40` (`bit5=0`) & `ROM[0x08CD3]=0x80` (`bit7=1`); `loc_6CCFE` is disabled by `ROM[0x08B52]=0x00` (`bit4=0`); alternate rev limiters `0x095DC`/`0x095E4` (`0xFFFE`) are inactive unless `FFFF1D7C.bit5` is set; `0x09106` vs `0x1CB6` (`7350`) is numerically equal in stock.
