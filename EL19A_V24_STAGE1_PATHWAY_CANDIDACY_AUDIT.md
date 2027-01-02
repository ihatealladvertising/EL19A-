# EL19A V24 (572-Entry) End-to-End Pathway & Stage-1 / Stage-2 Candidacy Audit

**Date:** 2027-01-01  
**Target ROM:** `VERSA f501.bin` (`EL19A`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB big-endian, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)  
**Definition Source:** `CALIBRATIONS/EL19A_8CMCKRN5_curated_v24.reconciled.preview.xml` (`572` root entries: `139` 1D, `362` 2D, `71` 3D; `504` nested axes)  
**Companion Full Register:** [`EL19A_V24_572_ENTRY_REGISTER.tsv`](EL19A_V24_572_ENTRY_REGISTER.tsv) (`572 / 572` entries indexed with ROM bounds, `mov.l` PCs, enclosing functions, pathway status, and Stage-1/Stage-2 candidacy)  
**Status:** `RECORD_ONLY` — planning and target-audit register only; no ROM, XML/XDF, patcher, or calibration payload modified.

---

## 1. Governing Calibration Constraints (2027-01-01 Alignment)

This audit reconciles all `572` V24 XML entries against the pinned annotated SH-2 listing and the current `2026-12-31..2027-01-01` programme rules:

1. **One-Shot Stage-1 Flash Discipline:** Stage 1 will be flashed once at a tuning shop with no corrective reflash assumed. Only surfaces with verified target readers, units, gates, and safe static baselines may be modified in Stage 1; **any active entry with unresolved downstream effects stays stock in Flash**.
2. **Stage-2 Live Dial-In & RAM Volatility:** Live `SID 0xA2` edits (`2,240 B` / `0x8C0 B` RAM mirror, up to `32` descriptors) are **RAM-volatile** across cold power loss and `A2 04` page switches. A host-side versioned save/replay/readback controller is mandatory alongside a safe Flash Page-1 fallback.
3. **Sport Priority & Fuel Baseline:** **Sport** (`ANCAP Súper 95` / `~90–91 AKI`) is the primary development target; **Normal** (`Súper 95`) and **Ludicrous** (`Premium 97` / experimental brief-event track mode) stay aligned on shared Stage-1 safety & mechanics. Zero catalytic converter / zero local emissions calibration constraint.
4. **Usable Powerband & OEM Valvetrain:** Optimize usable wheel-power area (`~4,500 rpm` to upper `6,000s`) and post-shift recovery for the installed bolt-on MR18DE (`M4R` intake manifold, pod intake, full catless header/exhaust, light crank pulley, single-mass mid-weight flywheel, stock injectors, **OEM MR18 springs/retainers retained**).
5. **RPM Boundaries (`7,000` Soft / `7,100` Hard):** Intended **7,000 rpm soft throttle ceiling** + **7,100 rpm hard backup cut** (neither is a prescribed shift target; no `7,200 rpm` operating-axis extension). Note that the actual high-side soft throttle-intervention actuator path remains **unresolved** in static ROM.
6. **Direct / Linear Pedal Authority:** Preserve the affirmative one-time-flash objective of direct, broadly linear `1:1` normalized pedal-to-driver-demand authority (`0x0D456/0x0D656` + mirrors) without artificial softening, while separately diagnosing APP -> demand -> torque arbitration -> throttle filter -> plate tracking (`ShiftPower` box ~3–4% Dynamic/Exp is a temporary workaround, not a requirement).

---

## 2. 572-Entry Audit Census Summary

Every one of the `572` V24 root entries in `EL19A_V24_572_ENTRY_REGISTER.tsv` maps to one mutually exclusive disposition:

| Disposition Tier | Count | Engineering Meaning & Flash / Live Action |
|---|---:|---|
| `STAGE2_CORE_FLASH_AND_LIVE` | **11** | High-leverage Sport core controls (`11` surfaces across airflow, fuel, warm spark, ceiling, torque/throttle): bake safe Sport baseline in Flash AND expose in Stage-2 mirror. |
| `STAGE2_CONDITIONAL_OR_AXIS` | **18** | Priority axes (`0x0E4BC`, `0x0E291`, `0x0E24D`) plus conditional Stage-2 candidates (`0x0913A`, `0x10AF4/14`, `0x0F3D6/DE`, `0x10AC4/AE4`, `0x0A8A2`, `0x0A652`, `0x0F692..0x09106`, `0x0AF72/0x0ADF2/0x0F48E`) pending branch/binding confirmation. |
| `STAGE1_STATIC_FLASH` | **25** | Strong static Flash-only Sport baselines (`0x095D6/DE`, `0x0D456/0x0D656`+`0x121C4/0x123C4`, `0x09B2E`, `0x09746`, `0x0EDF0`, dashpot/ISC `0x0E678/88`, `0x0EB30`, `0x0EFDC/EFA4`, `0x100BE/12A0E`, fans `0x08BD2/BEA/BEB`, catless `0x12844`, warmup/DFCO, `0x0A0E2` after join check). |
| `HOLD_STOCK_SAFETY_OR_AXIS` | **119** | Genuine OEM protections (Knock `0x0821F..0x0E1B7`, Misfire `0x0B012/112/212`, stock injector latency `0x08578/0x08E64`, Cruise, EVAP/Trans, throttle physical flow `0x0F712/10F8A/128FE/12D58`), shared axes, and fixed gate flags. |
| `UNKNOWN_HOLD_BEFORE_FLASH` | **169** | Active non-constant entries (`mov.l > 0`) whose edit effects, physical units, or branch conditions remain open (including `0x0A342/0x0A382`, `0x0AC12`, the four transient fuel surfaces `0x0AC62/0x0ACA2/0x0ACE2/0x0AD22`, catalyst thermal model and unclassified curves). Some software paths are target-traced but remain here because a static calibration baseline or physical/edit-effect boundary is not approved. **Keep stock in one-shot Stage 1** until each edit effect is accepted. |
| `HOLD_STOCK_DEAD_OR_BYPASSED` | **230** | Constant `0x00`/`0xFF`/`0x80`/`4096`/`0xFFFF`/`0xFFFE` blobs, bypassed gates (`0x0D856` via `ROM[0x08B52]=0`), or `0 mov.l` unreferenced/donor entries. |
| **Total Verified V24 Roots** | **572** | **100% parity** with `CALIBRATIONS/EL19A_8CMCKRN5_curated_v24.reconciled.preview.xml`. |

*(Verification breakdown after the 2027-01-02 VVT neutral-companion reconciliation: `38` `TARGET_CLOSED_END_TO_END`, `131` `TARGET_READER_PARTIAL_CHAIN`, `39` `AXIS_OR_SUPPORTING_OPERAND`, `138` `UNVERIFIED_ACTIVE_CANDIDATE`, `226` `BYPASSED_OR_NEUTRAL_IN_STOCK`.)*

---

**Verification vs disposition:** verification status records how far a target software/data path is proven; Stage-1/Stage-2 disposition records whether editing is approved. The VVT neutral-companion reconciliation updates one verification state and removes that constant-neutral object from the conditional Stage-2 pool; this does not approve any calibration payload or static baseline.

## 3. End-to-End Control Chain & Pathway Atlas

### 3.1 Airflow, MAF Conditioning & Calculated Load
- **Primary Operating Chain:** `ADC4`-conditioned lookup **`0x0FEE0`** (`64x1` UWORD; `0xFEFD/FF/00` verified as immediate compare constants, safe for Stage 2) -> filtered state `FFFF1810` / `sub_21FFC` (`x[n-1] -> FFFF1820`) -> main branch (`FFFF9984 != 0`) Q15 gain **`0x094EE`** (`27891 = 0.8512`, paired with ECT fallback `0x10FEA`) -> `FFFF183C -> sub_37424 -> FFFF84AC` (separate from `FFFF8496/8494` TP/load).
- **Load Normalization & Ceilings:** **`0x097F4`** (`30914`, `5` `mov.l` refs) scales `100%` air-charge / `BFS` coordinates across load (`FFFF84A4`), torque (`0x5C224`), and `FFFF1338` — high blast radius; treat as a coupled group with `0x0FEE0`, `0x094EE`, `0x0A552`, and **`0x0913A`** (`mAFHMAX`, `10` `mov.l` refs).
- **P0101 MAF Rationality:** **`0x10AF4` + `0x10B14`** (`64 B` total) + **`0x10A84`/`0x10AA4`** enforce intake airflow plausibility. Keep P0101 enabled; adjust only if pod intake + M4R manifold logs show stock bounds clip legitimate airflow.
- **Open Unknowns:** `0x0FEE0` physical g/s & connector mapping remain unproven (`sub_36E02` operates in target raw domain); `0x105FC` (`sub_393DE`), `0x10974` (`sub_4AD8E`), `0x0C2D6/0x10D7A` (`4096` Q12 baro unity) and `0x0F0DE/E6` (`sub_...`) need consumer closure before touching.

### 3.2 Fuel Delivery, AFR Feedback & Transient Enrichment
- **Delivered Pulsewidth Sink:** `sub_5425C` reads `TP` (`FFFF8494`, overridden only on fault) x `FFFF1C9A` x `FFFF1471` `>> 15` -> `FFFF1D66+` per-cylinder PW -> `sub_28794` -> `ATUII DCNT8A-D` injector timers.
- **Primary Open-Loop & Operating-State Controls:**
  - **`0x0A552`** (`16x16` U8, raw `128 = 1.0x`) writes **two distinct consumers**: `sub_379B0 -> FFFF18DC -> sub_37424 -> FFFF84AC` AND `sub_28C36 -> FFFF1860+0x7C` (`0x29194`). Priority RPM re-grid **`0x0E291`** (`400..7,000 RPM`, dropping `6,000` row, keeping `2,800` row).
  - **`0x0AB22`** (`8x8` U8, axis `0x0E24D`) is a **`129/130` hysteretic rich-operation state contour** (`-> FFFF1C9C -> FFFF1C9A -> sub_5425C`), NOT a continuous WOT AFR table.
- **Closed-Loop A/F Feedback & Arbitration:**
  - `sub_3A000 -> sub_3A178` uses `0x0B756`/`0x0B7D6` + `0x102FC` (`mTCALABF`) to linearize the **measured A/F sensor reading**, NOT target AFR (keep `0x0B756/0x0B7D6` stock).
  - **`0x0F692` (`7290`), `0x0F6B2` (`7290..7330`), `0x0F6D2` (`7310..7340`), `0x0F7F2` (`0..34`), `0x09106` (`mABFCMPV = 7350`)** via `sub_58F16/58BF8` form conditional A/F feedback targets (gated by `FFFF860B.bit3`), NOT guaranteed open-loop WOT lambda targets.
  - **`0x14EE2`** (`sub_55518`) belongs to **A/F / STFT arbitration** (`FFFF8A34/FFFF33CC = 0x6400` unity open-loop override), **NOT knock control** — fix XML label before any edit.
- **Unknowns / Hold Stock:** `0x0AC62`, `0x0ACA2`, `0x0ACE2`, `0x0AD22` are four separate reader/staging paths (`sub_962B8`/`sub_AC488`); do NOT alias `0x0AC62+0x0ACA2` or tune as direct wall-wetting without closing their injector-PW join. `0x0A652` (discrete `400 rpm` floor-bin query), `0x0A8A2` (`8x8` IAT), `0x09B1E/0x0EA90/0x0EBC8/D8/E8`, `0x0F276`, and `0x093DA` stay conditional/hold until joins close. Keep `0x08578`/`0x08E64` stock for OEM injectors.

### 3.3 Ignition Timing & Knock Control
- **Warm & Cold Ignition Chain:**
  - **`0x09B2E`** (`<60°C`, interior `0x09C00` @ `0x056EC6`) -> **Stage-1 Flash only** (remove artificial cat light-off retard while preserving cold combustion margin).
  - **`0x09C2E`** (`FFFF1D7D.bit7 = 0`) & **`0x09DAE`** (`FFFF1D7D.bit7 = 1`) -> `sub_231C8` (`bit7` carried from P00 corner, low 7 bits interpolated) -> Timer11. Priority RPM re-grid **`0x0E4BC`** (`400..7,000 RPM`, dropping `5,600` row per V2 spec).
  - **`0x0A0F2`** (`8x8` U8, `x-128 deg`, `[116..172]`): active ignition advance ceiling at `0x46D34` gated by `ROM[0x08CD3]=0x80` (`bit7=1`) and `r14+0x14 bit7`. Must be paired with warm spark in Stage 2 so gains aren't silently clipped.
- **Active Unclosed Ignition & Knock Boundaries:**
  - **Warm Branch Bit (`FFFF1D7D.bit7`):** `0x09C2E` and `0x09DAE` are stock byte-identical, and `0x4D50E` only modifies `bit6`; no runtime writer toggling `bit7` has been confirmed yet (reads at `0x2AE08`, `0x5A21C`, `0x5BBFE`, `0x67334`). Confirm Sport's active branch (and `0x0E850` mode limit) before relying on a single shared alias.
  - **`0x0A0E2`** (`sub_43E48` @ `0x43EFC`) feeds `FFFF1B30` alongside `0x0F3E6` and `0x0F05A`; **`0x0AC12`** (`sub_4B5B0` @ `0x4B606`) feeds `FFFF2410`. Hold both out of Stage-2 core until their final timing-word deltas are closed.
  - **Knock Control (`27` V24 entries `0x0821F..0x0E1B7`, `0x1108A` @ `0x6735A`):** Retain 100% active for `90+ AKI` / track safety; note continuous sensor-ADC -> knock-retard magnitude join (`sub_43CA0` / `FFFF21E1` / `FFFF9BD8`) remains partially unclosed (`WO` ongoing), so do not assume knock retard will rescue an over-advanced base map.

### 3.4 Intake Cam / VVT vs `ATUII_BFR7B` (`PB5/TO7B`) vs `0x0A342 / 0x0A382`
- **Critical Correction (`0x0A342 / 0x0A382` Revoked from VTC):** `sub_3723C` selects `0x0A342` (`FFFF85FB.bit7=0`) or `0x0A382` (`bit7=1`) and writes `FFFF1852/185A`, `FFFF189C/C4` (`0` in stock since `ROM[0x8F68]=0`), `FFFF8568`, and `FFFF18D8`. **Zero operand edge reaches `ATUII_BFR7B` or a cam phaser.** Reclassified as **`Paired Correction Response Surface A / B`** and removed from Stage-2 VTC slots (`UNKNOWN_HOLD_BEFORE_FLASH`).
- **Channel 7B Feed-Forward / MCU PWM Path (TARGET-CLOSED TO PB5):** The stock chain is `0x0ADF2/0x0AF72` -> `sub_AE9EA/sub_AE942` -> `FFFF1CA5` -> `sub_AEC4A/sub_AEE10` (`0x0A452/0x0E12C`) -> `sub_AF014` (`0x0F48E`) -> `FFFF16E0` -> `sub_AF17A(R4=0)` -> `FFFF1D74` -> post-sweep `FFFF1D0A` -> `loc_AF538` -> `ATUII_BFR7B_W` (`FFFFF592`) -> PB5/TO7B MCU pin. Boot sets `CYLR7B=4125`, `TCR7B=0x55`, `TCR7A=0x35`, `TIER7=0`, `PBCRL=0x0445`, then `TSTR2=0x2F`. Correct polarity: `FFFF3620.bit3=0` calculated / bit3=1 fallback; in the calculated branch `FFFF85F4.bit6=0` selects `FFFF1D0A`, bit6=1 selects `ROM[0x8F2C]`. `FFFF85D0=min(U16[FFFF8596]>>6,255)`; the local seven-sweep latch is traced. Producers of `FFFF3620.bit3` and an ordinary `FFFF1E6C.bit5` writer remain open. **PB5-to-board-driver/ECM terminal 73/solenoid wiring and cam phase feedback are unproven.** Keep Stage-2/edit dispositions conditional until physical actuator identity and calibration effect are established.

### 3.4.1 VVT calibration-readiness correction — 2027-01-02

WO90395 reconciles software-path verification against calibration edit permission:

- `0x0AF72` remains the conditional feed-forward request/correction surface candidate. Its software path reaches PB5/TO7B, but raw X/Z meaning and the physical command-to-cam-phase transfer remain unresolved. Keep its Stage-2/edit disposition conditional; do not label it a cam-angle target.
- `0x0ADF2` is the all-`0x80` neutral companion. Its individual result participates in the same closed software path to PB5/TO7B, so its verification status is `TARGET_CLOSED_END_TO_END`; its calibration disposition is now `HOLD_STOCK_DEAD_OR_BYPASSED` and it is not an editable Stage-2 target.
- `0x0A452` is a centered-request P-term coefficient calculation with divide-by-100 composition. The V6 `mMKPVTCL/mMKPVTC` match remains functional/calculation analogy only. No measured cam-phase error input is established; retain `UNKNOWN_HOLD_BEFORE_FLASH`.
- `0x0EA5C` contains eight zero stock cells; its secondary request-difference term is neutral in this ROM. It is not a 128-valued curve or active I-gain. Retain stock.
- `0x0F48E` remains the coolant-indexed Channel-7B output-conditioning curve. The V6 `mTVTBASE/mTVTBASEL` function/scale analogy is strong, but physical output polarity, PCB connection, coil current and phaser response remain open. Its Stage-2 disposition stays conditional.
- The actual terminal-65 PHASE receive path, PB5-to-terminal-73 board/solenoid join, command-to-phase transfer, oil/hydraulic readiness relationship and engine-specific optimum cam schedule remain open. No cell, axis or ROM changes are authorized by this readiness update.

Software verification to the MCU output is not equivalent to calibration readiness or physical actuator verification. See `EVIDENCE/EL19A_VVT_CALIBRATION_READINESS_AND_V24_DEFINITION_CORRECTION_V1_2027-01-02.md` and its machine-readable register.

### 3.5 Electronic Throttle Control (ETC), Pedal Demand & Torque Model
- **Driver-Demand -> Torque -> Throttle Chain:**
1. **Pedal Transfer and Progressivity:** APP1/APP2 capture, fault arbitration, 0..800 normalization, blend surface `0x0C3D6`, normal/alternate progressivity pairs `0x10206/0x10226` and `0x10CC2/0x10CE2`, conditional Q15 gain/ramped scalar, primary weighted-demand pair `0x0D456/0x0D656` plus blend `0x10286`, and mirror paths `0x11944` / `0x121C4/0x123C4` are joined through software command/monitor states. Preserve main/mirror dependencies. The broad-linear normalized-demand goal remains a calibration-baseline decision; trace closure does not prescribe payload changes.
2. **Operating Torque & QH0 Follower:** **`0x0D8D6`** (`16x16` U16 `mTENGMAP` -> `loc_5C6A8 -> FFFF154C -> sub_5C040/398` — **Stage-2 Core** for torque-model evaluation) and **`0x09746..0x09753`** (`14 B` QH0 PI block -> **Stage-1 Flash only**).
3. **Paired Forward/Inverse Throttle Model:** **`0x0CD56` + `0x11FC4`** remain paired and coordinated (**Stage-2 Core, 1 shared atomic slot**). The software model and downstream command/monitor paths are proven; physical blade scale and actuator output are not.
4. **Inactive Branch:** **`0x0D856`** is bypassed (`ROM[0x08B52]=0x00`, all `0x8000`).
- **ETC Boundary:** APP-to-software-commanded-throttle and monitor processing are target-closed. Physical ETC actuator wiring remains an open hardware boundary.

### 3.6 Idle Speed, Dashpot & Single-Mass Flywheel Behavior
- **`0x0EDF0`** (`16x1` U8, `x12.5 RPM` @ `0x3C770`): **Stage-1 Static** (`+50..+100 RPM` warm idle bump for SMF + M4R vacuum stability).
- **Dashpot / Rev-Hang & Neutral Control:** **`0x0E678` / `0x0E688`** (dual branches in `sub_403D8` gated by `FFFF85F8.bit4` & `FFFF85FF+1.bit6`), **`0x0EB30`** (`sub_480A4`), **`0x0EFDC`** (underspeed catch-up), **`0x0EFA4`**, **`0x100BE` / `0x12A0E`** (ISC base opening area + mirror), **`0x100DE/0x12A2E`**. **Open Check:** confirm exact MT neutral vs in-gear polarity before aggressive dashpot trimming so partial-RPM neutral blips and clutch-in recovery stay stable.

### 3.7 Speed & RPM Limiters
- **Hard Injector Cut (CLOSED):** **`0x095D6`** (entry, stock `6,550 RPM`) / **`0x095DE`** (recovery, stock `6,250 RPM`) via ATUII (`DCNT8A-D`) — **Stage-1 Static Flash** to **`7,100 RPM` backup** (`~6,850–6,900` recovery). Alternate branch `0x095DC/0x095E4` (`0xFFFE`) stays bypassed.
- **Soft Throttle Rev Limiter (OPEN / UNRESOLVED):** **`0x102E6`** is a proven stock torque-arbitration input (`sub_6758C -> FFFF2B8C`), but its eight stock `0xFFFF` entries are a no-cap sentinel; it is **not** the 7,000-rpm soft rev limiter. **`0x0F0B2`** remains lower/VSS-degraded RPM; **`0x0F2DA`** is a `FFFF8496` TP ceiling; **`0x0957E`** (`545`) is a non-RPM scalar TVO bound. **Action required:** identify the separate high-side intervention or validate the backup strategy before relying on the 7,100-rpm hard cut alone.
- **Vehicle Speed Limiter (VSL, CLOSED):** `0x08F9F` (`103` = `206 km/h`) / `0x08FB0` (`101` = `202 km/h`) verified active (`0x47FC0..0x48020`) — optionally raise in Stage 1 if track speeds warrant.

### 3.8 Cooling Fans & Temperature Linearization
- **`0x08BD2`** (`1x24` U8 via `0x08BCE` base @ `0x7EC0A`; `[148, 150, ...]` = `98°C / 100°C`, `0` = off slots) + **`0x08BEA`** (`150 = 100°C`) + **`0x08BEB`** (`2°C` hysteresis) — **Stage-1 Static Flash** (mild `-4 to -6°C` fan-on shift viable for track thermal stability after verifying A/C vs ECT slot mapping). Keep `0x0F406` NTC linearization stock.

### 3.9 Catless Diagnostics, Misfire & EVAP
- **`0x12844`** (`84 B` SupMask referenced across `100+` `mov.l` sites): Suppress **ONLY** `P0420` / rear-O2 heater / catalyst monitor bits after exact bit-offset verification. Retain ALL primary A/F, MAF (`P0101`), knock, coolant, and ETC (`P2101`) faults.
- **`0x0B012 / 0x0B112 / 0x0B212`**: Misfire rotational-roughness (NOT knock). Keep **stock** unless SMF/crank pulley triggers verified false `P0300`.
- **Catalyst Thermal Model (`0x0B422..0x0B5A2`, `0x0B956`, `0x0F5A2..D2`, `0x0FC90`, `0x1008E`) & EVAP:** Hold stock (`UNKNOWN_HOLD_BEFORE_FLASH` / `HOLD_STOCK_SAFETY_OR_AXIS`).

---

## 4. Revised Stage-2 Live Pool Recommendations (Sport-First)

Based on this V24 audit and the `2027-01-01` decisions, the legacy 19-descriptor draft (`2,144 B / 2,240 B`) should be updated **before freezing the Stage-2 manifest**:

1. **Drop `0x0A342` + `0x0A382` (`128 B`, 2 slots)** — proved NOT VTC (`Paired Correction Response Surface A/B`), freeing **`224 B`** total (`96 + 128 B`).
2. **Do not blindly alias `0x0AC62+0x0ACA2` (`64 B`, 1 slot)** — unclosed transient paths; hold in Flash until delivered-PW join closes (frees another **`64 B`** -> **`288 B` free**).
3. **Hold `0x0A0E2` & `0x0AC12` (`32 B`, 2 slots)** out of the core live pool until `sub_43E48` / `sub_4B5B0` timing effects are quantified (frees **`320 B`** total).
4. **Confirm `0x09C2E` vs `0x09DAE` (`FFFF1D7D.bit7`) branch** before sharing one `256 B` slot vs allocating two.
5. **Reinvest recovered bytes only into verified high-leverage Sport controls:**
   - **`0x10AF4 + 0x10B14`** (`64 B`) if pod intake + M4R triggers P0101 rationality during dyno pulls.
   - **`0x0AF72` (`64 B`) [+ `0x0F48E` (`8 B`)]** only if hardware verification confirms `PB5/TO7B` drives the MR18 intake cam VVT solenoid.
   - Keep **`0x0D456/0x0D656` + `0x121C4/0x123C4`** (`2,048 B`) as a coordinated **Stage-1 Static Flash baseline** (shared consistent linear driver demand across modes).

---

## 5. Pre-Flash Unknowns & Verification Checklist

Do not cut or flash the final one-shot Stage-1 ROM until these specific open boundaries are closed:

| Priority | Open Item / Address | Exact Discrepancy / Gap | Required Discriminator |
|---:|---|---|---|
| **P0** | **7,000 RPM Soft Throttle Limiter** (`0x102E6` excluded; `0x0F3D6/DE` are low-range TVO schedules) | No proven high-side RPM-to-software-commanded-throttle intervention; `0x102E6` is a proven stock torque-arbitration input but all `0xFFFF` no-cap, while `0x0F3D6` tops at 3,200 RPM and query saturates at 6,375 RPM. | Continue bounded target trace for the separate high-side intervention or document the unresolved static boundary before final flash decision. |
| **P0** | **Host Stage-2 Profile Save/Restore** | `A2 02` is RAM-only; battery pull or `A2 04` wipes mirror. | Build & bench-test host profile save + `A2 02` replay + `A2 01` readback verifier before shop visit. |
| **P0** | **Warm Spark Branch `FFFF1D7D.bit7`** (`0x09C2E` vs `0x09DAE`) | No in-ROM runtime `bit7` setter located outside init; stock maps identical. | Verify whether `FFFF1D7D.bit7` can toggle in live operation before aliasing or setting Sport/Ludicrous splits. |
| **P1** | **ETC Dynamic Path & Pedal Semantics** (`0x0D456/656`, `0x10206..0x12D38`) | APP-to-demand normalized units & target filter/plate lag vs `ShiftPower` unmeasured. | Log APP1/APP2, demand, requested TVO, actual TPS, RPM with ShiftPower bypassed; trace `sub_6F5E8`/`6F8EC` selection. |
| **P1** | **`0x0A552` Dual Consumer & `0x0FEE0` Join** | `0x0A552` writes both `FFFF84AC` and `FFFF1860+0x7C`; same-tick PW impact unquantified. | Verify `FFFF84AC` vs `sub_5425C` PW coupling and log stock MAF/load vs wideband on M4R + pod intake. |
| **P1** | **VVT Actuator Hardware Verification** (`0x0AF72 -> BFR7B` vs `0x0A342/82`) | `PB5/TO7B` circuit & `FFFF3620.bit3` / `FFFF1E6C.bit5` producers unverified. | Bench/oscilloscope `PB5/TO7B` -> VVT solenoid + log `0x0F4C2` cam deviation / `FFFF1D76` on car. |
| **P2** | **Dashpot MT Gear/Neutral Bits** (`0x0E678/88`, `0x0EB30`) | `FFFF85F8.bit4` & `FFFF85FF+1.bit6` neutral vs clutch/in-gear polarity provisional. | Verify exact bit polarity in `sub_403D8` / `sub_480A4` and log decel RPM hang with SMF. |
| **P2** | **Catless SupMask Bit Map** (`0x12844..0x12897`) & Fan Channels (`0x08BD2`) | `100+` readers across `0x12844`; exact `P0420` / rear-O2 bits vs `P0101/P2101` unenumerated; fan A/C vs ECT channel mapping provisional. | Decode exact `0x12844+off` bit per DTC and `sub_7EBD8` fan-table index before editing. |
| **P2** | **Continuous Knock-to-Retard & `0x0A0E2`/`0x0AC12`** | Continuous knock retard amplitude (`0x0821F..0x0E1B7`, `0x1108A`, `0x0E850`) and `sub_43E48`/`sub_4B5B0` sinks unclosed. | Trace `sub_43CA0` / `sub_43E48` / `sub_4B5B0` outputs to `Timer11` before modifying `0x0A0E2` or `0x0AC12`. |


## 2027-01-01 Channel 7B PWM update

The V24 register now marks `0x0AF72`, `0x0A452`, and `0x0F48E` as target-closed to the MCU Channel 7B PWM path. `0x0ADF2` remains a constant `0x80` companion and is not approved as an adjustable cam target. `0x0A342/0x0A382` now use the non-VVT Paired Correction Response Surface A/B titles. Stage-1/Stage-2 dispositions remain unchanged. The physical PB5-to-solenoid path and closed-loop cam behavior remain open. Full trace: `EVIDENCE/EL19A_WO90375_CHANNEL7B_PWM_AND_VVT_BOUNDARY_CLOSURE_V1_2027-01-01.md`.