# EL19A (`VERSA f501` / `8CMCKRN5`) Full Tunable Calibration Surface Index

**Source Authority:** `CALIBRATIONS/EL19A_8CMCKRN5_curated_v24.reconciled.preview.xml` cross-checked directly against `VERSA f501.bin` (`1 MiB`, `SH705822N`, `LOADER80`) and `tools/uprev_live_sci_port.py` (`collect_movl_pool_sites`).  
**Scope:** Complete domain-by-domain index of every practical tunable surface, gate flag, and axis supporting Stage-1 (Flash-Only) vs. Stage-2 (`0x8C0 B` / `<= 32`-descriptor CAN-live RAM mirror, `--profile el19a-stage2`) assignments and the end-to-end calibration chain.

---

## Legend & Eligibility Rules
- **`mov.l` Count:** Total PC-relative `mov.l` pool loads in code targeting the exact table base address.
- **Interior Check:**
  - `clean` = zero `mov.l` literals point inside `(addr + 1 .. addr + bytes - 1)`; safe to mirror in RAM at its base address.
  - `INT (real read)` = disassembly proves code reads interior offsets directly; **ineligible** for simple single-base RAM mirroring without sub-offset relocations (keep in Stage-1 Flash).
  - `INT (const allow)` = interior literal hits confirmed in disassembly to be scalar immediate constants (e.g., `cmp/eq`/`cmp/gt`/`cmp/ge` against `0xFEFD`/`0xFEFF`/`0xFF00`), not table reads.
- **Stock Morphology:** `vary` (populated curve/map), `CONST` (scalar or flat/uniform table), or `INACTIVE` (stock gate bit disabled / `0xFFFF` disabled).

---

## 1. Ignition Timing, Knock Control & Burn Speed

| Flash Addr | Size / Type | Axes (`X` / `Y`) | Stock | `mov.l` / Interior | V24 Label & Role | Assignment Recommendation |
|---|---|---|---|---|---|---|
| `0x09C2E` + `0x09DAE` | `16×16 U8` (`256 B`, identical pair) | `X:0x0E4AC(16)` `Y:0x0E4BC(16)` | `vary` | `5`+`2` / `clean` | **Warm Ignition Trim** (High-Octane / Regular; byte-identical in `f501`) | **Stage-2 Live** *(1 shared descriptor)* |
| `0x0A0F2` | `8×8 U8` (`64 B`) | implicit | `vary` | `1` / `clean` | **Active Ignition Advance Ceiling Clamp** (`U8 - 128` deg BTDC; gate `ROM[0x08CD3]=0x80` ON) | **Stage-2 Live** *(required w/ `0x09C2E`)* |
| `0x09B2E` | `16×16 U8` (`256 B`) | `X:0x0E4AC(16)` `Y:0x0E4BC(16)` | `vary` | `5` / `INT (0x09C00 @ 0x56EC6)` | **Cold Engine Ignition Trim** (includes cat-warmup retard) | **Stage-1 Flash** *(remove cat-heat retard)* |
| `0x0A0E2` | `4×4 U8` (`16 B`) | `X:0x0E002(4)` `Y:0x0E006(4)` | `vary` | `1` / `clean` | **MBT Flame Speed Map** (`Load × RPM`) | Stage-1 Flash *(or Stage-2 candidate)* |
| `0x0AC12` | `4×4 U8` (`16 B`) | `X:0x0E0A2(4)` `Y:0x0E2A1(4)` | `vary` | `1` / `clean` | **Ignition Timing Clamp / Trim Threshold Map** | Stage-1 Flash *(or Stage-2 candidate)* |
| `0x0E4E4` / `0x0E4EC` | `1×8 U8` (`8 B` ea) | implicit | `vary` | `1`+`1` / `clean` | **Ignition Timing Coordinator Base / Correction Curves** | Stage-1 Flash *(audit before touch)* |
| `0x0E424` / `0x0E434` / `0x0E43C` | `16B` / `8B` / `16B` (`U8`) | implicit | `vary` | `1` / `1` / `0` | **`mTA5N` / `mTA5TP` / `mTA5TW` Mid-Range Coolant Retard** | **Stage-1 Flash** *(clean cat-warmup retard)* |
| `0x0E850` | `1×8 U8` (`8 B`) | implicit | `CONST (+126)` | `1` / `clean` | Secondary Advance Ceiling Clamp (`+126°` stock, non-restrictive) | Leave stock |
| `0x0EAE0` / `0x0EAF0` | `1×16 U8` (`16 B` ea) | implicit | `CONST` | `1`+`1` / `clean` | Torque-Down Stage Retard Upper Clamp (Hi-Oct / Reg) | Stage-1 Flash *(audit/leave safe)* |
| `0x0E590` / `0x1063C` / `0x1064C` | `8B` / `16B` / `32B` | implicit | `vary/C` | `1` / `1` / `0` | Cranking Spark Advance & Coolant/RPM factors | Leave stock |
| `0x08CD3` | `1 B` flag (`0x80`) | scalar | `CONST` | `107` / `clean` | Option byte (`bit7=0x0A0F2 gate ON`, `bit1=trim-diff disabled`) | **Stage-1 Read-Only Check** *(keep `bit7=1`)* |
| `0x082E3`/`0x082E4`/`0x08997`/`0x08E2F`/`0x08ECB` | `1 B` ea | scalar | `CONST` | `1` ea / `clean` | **Knock Control Edges & Gates** (`RPM_hi` cutoff, load/ECT mins) | **Stage-1 Flash** *(keep knock ON to 7,100)* |
| `0x09056` / `0x0905E` / `0x0923A` / `0x0E19C` / `0x0E1B7` / `0x14EE2` | `2B` / `9B` / `8B` | scalar/`Y:0x14EDA(8)` | `C`/`vary` | `1` ea / `clean` | Knock Retard Step, Recovery Rate, `3×3` Max Clamp, Integration Curve | **Keep Stock** *(track safety net)* |

---

## 2. Variable Valve Timing (Intake Cam / VTC)

| Flash Addr | Size / Type | Axes (`X` / `Y`) | Stock | `mov.l` / Interior | V24 Label & Role | Assignment Recommendation |
|---|---|---|---|---|---|---|
| `0x0A342` | `8×8 U8` (`64 B`) | `X:0x0DFFA(8)` `Y:0x0DFF2(8)` | `vary` `[90..114]` | `1` (`0x37BEA`) / `clean` | **Intake Cam / VTC Map A** (`FFFF85FB.bit7` clear) | **Stage-2 Live Candidate** *(key for M4R top-end HP!)* |
| `0x0A382` | `8×8 U8` (`64 B`) | `X:0x0DFFA(8)` `Y:0x0DFF2(8)` | `vary` `[99..104]` | `1` (`0x37BE2`) / `clean` | **Intake Cam / VTC Map B** (`FFFF85FB.bit7` set) | **Stage-2 Live Candidate** *(pair w/ `0x0A342`)* |
| `0x0A452` / `0x0AF72` / `0x0F48E` | `64B` / `64B` / `8B` (`U8`) | `X:0x0F57E/0F50A` `Y:0x0F576/0F4AE` | `vary` | `1` ea / `clean` | Intake Cam / `BFR7B` Loop Gain & Target B (`sub_AEE10`/`sub_AE8CE`) | Stage-1 Flash *(keep closed-loop PID stable)* |
| `0x0ADF2` / `0x0EA5C` | `64B` / `8B` (`U8`) | `X:0x0F4CA` `Y:0x0F4AE/0E12C` | `CONST (0x80)` | `1` ea / `clean` | Neutral companion (`0x80` = 128) | Leave stock |

---

## 3. Fuel Delivery, AFR Targets & Decel/Overrun

| Flash Addr | Size / Type | Axes (`X` / `Y`) | Stock | `mov.l` / Interior | V24 Label & Role | Assignment Recommendation |
|---|---|---|---|---|---|---|
| `0x0A552` | `16×16 U8` (`256 B`) | `Y:0x0E291(16)` `X:0x0E339(16)` | `vary` | `2` / `clean` | **Fuel Compensation Main Map** (primary RPM×load fuel multiplier) | **Stage-2 Live** *(core WOT AFR)* |
| `0x0AB22` | `8×8 U8` (`64 B`) | `X/Y` implicit | `vary` | `1` / `clean` | **Rich-Operation / Open-Loop Transition Surface** (`129/130`) | **Stage-2 Live** *(CL-to-OL blend)* |
| `0x0F692` / `0x0F6B2` / `0x0F6D2` | `1×16 U16` (`32 B` ea) | `Y:0x1128A(16)` | `C(7290)`/`vary` | `1` ea / `clean` | **A/F Feedback Target AFR Curve A / B / C** (`0x0F692` = `7290` stock) | **Stage-2 Live (`0x0F692`)** *(no cat = free lambda)* |
| `0x09106` | `1×1 U16` (`2 B`) | scalar (`7350`) | `CONST` | `1` / `clean` | **`mABFCMPV` — A/F Feedback Target Clamp / Fallback AFR** | **Stage-2 Live** *(unlocks `0x0F692`)* |
| `0x0910C` | `1×1 U16` (`2 B`) | scalar (`7275`) | `CONST` | `1` (`0x54644`) / `clean` | **Secondary AFR Fallback / Threshold Word (`7275`)** | Stage-1 Flash *(or drop from Stage 2)* |
| `0x0A652` | `4×4 U8` (`16 B`) | `Y:0x0E2A1(4)` `X:0x0E0A2(4)` | `vary` | `1` / `clean` | **Warm Fuel Enrichment Multiplier Map** | **Stage-2 Live** *(tip-in/warm load fuel)* |
| `0x0B756` / `0x0B7D6` | `8×8 U8/U16` (`128 B` ea) | `X:0x0FD3C(8)` `Y:0x0FCFC(8)` | `vary`/`CONST` | `1`+`1` / `clean` | AFR Correction Map Bank 1 (`vary`) / Bank 2 (`neutral`) | Stage-1 Flash *(or Stage-2 alt for `0x0A552` fine trim)* |
| `0x0AC62` / `0x0ACA2` | `8×8 U8` (`64 B` ea) | `Y:0x0F226(8)` `X:0x0F22E(8)` | `vary` | `1`+`1` / `clean` | **Acceleration Fuel Comp Bank 1A / 1B** (wall-wetting transient) | Stage-1 Flash *(dial M4R plenum tip-in; or Stage 2)* |
| `0x0ACE2` / `0x0AD22` | `8×8 U8` (`64 B` ea) | `Y:0x0F226(8)` `X:0x0F22E(8)` | `vary` | `1`+`1` / `clean` | **Deceleration Fuel Comp Bank 2A / 2B** | Stage-1 Flash |
| `0x09B1E` / `0x0EA90` | `16 B` / `8 B` (`U8`) | `0x0E062/66` / implicit | `vary` | `1`+`1` / `clean` | **High-ECT Fuel Enrichment Weight (`0x09B1E`) & `mTKHTTW1` (`0x0EA90`)** | **Stage-1 Flash** *(set-and-forget ECT protection; frees 2 Stage-2 slots!)* |
| `0x0F072` / `0x0F082` | `1×16 U8` (`16 B` ea) | implicit | `vary` | `1`+`1` / `clean` | Fuel Mixture / Enrichment Multiplier Curve A / B vs RPM | Stage-1 Flash *(audit range at 7,100)* |
| `0x0F2DA` | `1×16 U8` (`16 B`) | implicit | `vary` | `1` / `clean` | **`mTTPMAX` TP Working-Value Upper Limit vs RPM** (fuel load ceiling) | **Stage-1 Flash** *(verify not capping M4R high-RPM TP!)* |
| `0x0950A` | `1×1 U16` (`2 B`) | scalar (`7799`) | `CONST` | `1` / `clean` | Total Combined Fuel + High-ECT Enrichment Ceiling Offset | Stage-1 Flash |
| `0x0E788` | `1×16 U8` (`16 B`) | implicit | `vary` `[90..75]` | `1` (`0x48C94`) / `clean` | **`mTFCRD` Fuel-Cut Retard Delay Curve** | Stage-1 Flash *(keep crisp Sport DFCO)* |
| `0x0868D` / `0x0868E` | `1 B` + `1 B` (`U8`) | scalar (`40` / `30`) | `CONST` | `1`+`1` *(bytes inside `0x0868C`)* | **`mEXNFC` / `mEXNRC` DFCO Cut-In / Resume Thresholds** | Stage-1 Flash *(keep stock/crisp)* |
| `0x0E7B8` / `0x0F014` | `1×8 U8` (`8 B` ea) | `Y:0x0E27D`/`0x0E285` | `CONST` | `1`+`1` / `clean` | Cat-Protection Fuel-Cut / Recovery Region Curves | Leave stock / disable cat-protection bias |
| `0x08E64` / `0x08578` / `0x09796` / `0x093DA` | `1B` / `1B` / `2B` / `8B` | — | `C`/`vary` | `1..5` / `clean` | Stock OEM Injector Latency, Slope, Min PW, PW Shaping | **Keep Stock** *(stock injectors retained)* |

---

## 4. Airflow, MAF Conditioning & Cylinder Load Model

| Flash Addr | Size / Type | Axes (`X` / `Y`) | Stock | `mov.l` / Interior | V24 Label & Role | Assignment Recommendation |
|---|---|---|---|---|---|---|
| `0x0FEE0` | `1×64 U16` (`128 B`) | implicit | `vary` | `1` / `INT (const allow: FEFD/FEFF/FF00)` | **`mQTBL` MAF / Internal Airflow Conditioning Curve** | **Stage-2 Live** *(pod intake + M4R MAF recal)* |
| `0x097F4` | `1×1 U16` (`2 B`) | scalar (`30914`) | `CONST` | `5` / `clean` | **Air Charge at 100% Load / Cylinder Filling Scaler** | **Stage-2 Live** *(shifts load-axis utilization)* |
| `0x094EE` | `1×1 U16` (`2 B`) | scalar (`27891`) | `CONST` | `2` / `clean` | **Operating-Model Q15 Gain** (`0.8512`) | **Stage-2 Live** *(pairs w/ `0x097F4` & `0x0FEE0`)* |
| `0x0913A` | `1×1 U16` (`2 B`) | scalar (`956`) | `CONST` | `10` / `clean` | **`mAFHMAX` Intake / MAF Upper Bound Scalar** | **Stage-1 Flash** *(raise if M4R+pod saturates ceiling)* |
| `0x10AF4` / `0x10B14` | `1×16 U16` (`32 B` ea) | `Y:0x0FC10(16)` | `vary` | `2`+`2` / `clean` | **P0101 MAF Rationality Throttle-Load Ceiling vs RPM A/B** | **Stage-1 Flash** *(raise `+15–25%` >4k RPM for M4R)* |
| `0x10A84` / `0x10AA4` | `1×16 U16` (`32 B` ea) | implicit | `vary` | `3`+`3` / `clean` | Load Query Conditioning Lookup A / Sibling B (`P0101`) | Stage-1 Flash *(audit alongside `0x10AF4`)* |
| `0x0A8A2` | `8×8 U8` (`64 B`) | implicit | `vary` | `1` / `clean` | **Intake-Air Temperature (IAT) Compensation Map** | Stage-1 Flash *(pod under-hood IAT compensation)* |
| `0x0A272` | `4×4 U8` (`16 B`) | `X:0x0E002` `Y:0x0E006` | `vary` | `1` / `clean` | Cylinder Fresh-Air Rate Map (`Load × RPM`) | Stage-1 Flash |

---

## 5. Electronic Throttle Control (ETC), Torque Model & Pedal Chain

| Flash Addr | Size / Type | Axes (`X` / `Y`) | Stock | `mov.l` / Interior | V24 Label & Role | Assignment Recommendation |
|---|---|---|---|---|---|---|
| `0x0D8D6` | `16×16 U16` (`512 B`) | implicit | `vary` | `1` / `clean` | **`mTENGMAP` Engine Torque Operating Map** | **Stage-2 Live** *(tame low-gear surge, boost 4.5–7.1k RPM)* |
| `0x0CD56` + `0x11FC4` | `16×16 U16` (`512 B`, identical pair) | `X:0x0FEC0/129EE` `Y:0x0E2C9/128AE` | `vary` | `11`+`8` / `clean` | **Throttle Map / QH0 Torque-Conversion A & Mirror B** | **Stage-2 Live** *(1 shared canonical RAM slot; zero DTC 0x54)* |
| `0x0D456` / `0x0D656` + `0x121C4` / `0x123C4` | `16×16 U16` (`512 B` ea ×4) | `X:0x1133A/12E18` `Y:0x0F6F2/128DE` | `vary` | `1` ea / `clean` | **`mTAPTR1` Weighted Pedal/Correction Surface A/B + Mirrors** | **Stage-1 Flash** *(linear `1:1` pedal base, keep mirrors matched)* |
| `0x10246` / `0x12A8E` | `1×16 U16` (`32 B` ea) | `Y:0x109B4/12C3E` | `CONST (0x8000)` | `1`+`1` / `clean` | **APS Progressivity Q15 Multiplier (+ Mirror)** | **Stage-1 Flash** *(keep unity `0x8000` or tune slope)* |
| `0x10ECA`/`0x10EAA` + `0x12B5E`/`0x12B3E` | `1×16 U16` (`32 B` ea) | `Y:0x105DC/12B7E` | `vary` | `1` ea / `clean` | Pedal-Ratio Lower Baseline / Upper Envelope (+ Mirrors) | **Stage-1 Flash** *(preserve mirror symmetry)* |
| `0x0C3D6` | `8×8 U16` (`128 B`) | `X:0x0FE10` `Y:0x0FE20` | `vary` | `1` / `clean` | Pedal-Progressivity Blend Weight Surface | Stage-1 Flash |
| `0x090CC` | `1×1 U16` (`2 B`) | scalar (`32767`) | `CONST` | `18` / `clean` | **ETC Torque-Request 100% Ceiling Scalar** (`0x7FFF`) | **Stage-1 Check** *(already unclipped at `0x7FFF`)* |
| `0x0F3D6` / `0x0F3DE` | `1×8 U8` (`8 B` ea) | `Y:0x0F3C6`/`0x0F3CE` | `vary` | `1`+`1` / `clean` | **TVO Upper Limit Table Schedule A / B** | **Stage-1 Flash** *(ensure `100%` WOT plate to 7,100 RPM)* |
| `0x10AC4` / `0x10AE4` | `32 B` / `16 B` (`U16`) | implicit | `CONST` | `1`+`1` / `clean` | **QH0 Throttle-Flow Potential Upper Limit & Multiplier** | **Stage-1 Flash** *(raise if M4R hits flow cap)* |
| `0x0F712`/`0x10F8A` (+ mirrors `0x128FE`/`0x12D58`) | `1×32 U16` (`64 B` ea) | reciprocal | `vary` | `7..13` / `clean` | **`mATGTVO`/`mTTGTVO` Throttle Opening <-> Area Vectors** | **Keep Stock** *(physical 60mm TB flow curve unchanged)* |
| `0x09746..0x09753` | `7× U16` (`14 B`) | scalar block | `CONST` | `1` + **3 interior (`0x974A/C/E`)** | **QH0 PI Torque-Follower Parameters** (`mSLPGAIN..mSLVSP2`) | **Stage-1 Flash ONLY** *(verified `0x0974A/C/E` interior reads)* |
| `0x0D856` | `8×8 U16` (`128 B`) | `Y:0x104BC` `X:0x104AC` | `CONST (neutral)` | `1` / `clean` | Gated Torque-Correction Map (**BYPASSED** by `ROM[0x08B52]=0x00`) | **Excluded** *(inactive in `f501`)* |
| `0x0C756` / `0x0C956` / `0x0CB56` | `16×16 U16` (`512 B` ea) | `X:0x0FCDC` `Y:0x0FCBC` | `vary` | `1..3` / `0x0C956` & `0x0CB56` have `INT` | QH0 Correction Surface A/B & Torque-to-Throttle Inverse | **Stage-1 / Leave Stock** *(until QH0 inverse scaling needed)* |
| `0x10954` | `1×16 U16` (`32 B`) | `Y:0x0F912(16)` | `vary` | `1` / `clean` | Maximum Engine-Output Torque Curve | Stage-1 Flash *(raise upper RPM envelope if capping)* |

---

## 6. Idle Speed, Rev-Hang / Dashpot (`QDSPT`), & Limiters

| Flash Addr | Size / Type | Axes / Notes | Stock | `mov.l` / Interior | V24 Label & Role | Assignment Recommendation |
|---|---|---|---|---|---|---|
| `0x0E678` / `0x0E688` | `1×16 U8` (`16 B` ea) | implicit (`400..6000` RPM bins) | `vary` `[0,18,18,18,47,47,47,25,3..]` | `1`+`1` / `clean` | **Rev Hang Airflow / Alt (`QDSPT` `94 L/min` plateau)** | **Stage-1 Flash** *(cut 1,600–3,200 RPM hang; tune 800–1,200 SMF catch)* |
| `0x0EFA4` | `1×16 U8` (`16 B`) | implicit | `vary` | `1` / `clean` | `QDSPT`/Dashpot Calculation Ceiling vs Timer Input | **Stage-1 Flash** *(audit alongside `0x0E678`/`0x0E688`)* |
| `0x0848A` / `0x0848B` / `0x08550` / `0x0924E` / `0x092C4` | `1B..2B` | scalars | `CONST` | `1` ea / `clean` | `mDDSHPTD`/`N` reduction rates, `mDSHCUT`, `QDSPT` enable/APO | **Stage-1 Flash** |
| `0x0EDF0` | `1×16 U8` (`16 B`) | implicit | `vary` | `1` / `clean` | **Idle-Speed Target vs Coolant** | **Stage-1 Flash** *(bump warm idle `+50..100 RPM` for SMF)* |
| `0x0EFDC` | `1×8 U8` (`8 B`) | implicit | `vary` | `1` / `clean` | **Idle Air Feedback — Catch-Up vs RPM Below Target** | **Stage-1 Flash** *(boost underspeed anti-stall for SMF)* |
| `0x100BE` / `0x12A0E` | `1×16 U16` (`32 B` ea) | implicit | `vary` | `1`+`1` / `clean` | Base Throttle Area (ISC Opening Area) vs Coolant (+ Mirror) | **Stage-1 Flash** *(keep pair identical)* |
| `0x095D6`..`0x095E5` | `16 B` block (`8×U16`) | `0x095D6/DC` entry, `0x095DE/E4` recov | `CONST` (`524`) | `1` (`0x4802C`) / `clean` | **Hard Rev Limiter Block** (Normal + Alt Gate) | **Stage-1 Flash** *(7,000 soft / 7,100 hard; no live tune needed)* |
| `0x102E6` | `1×8 U16` (`16 B`) | implicit | `CONST (0xFFFF)` | `1` / `clean` | Soft Rev-Limiter / ETC Torque Ceiling vs RPM (**Disabled `0xFFFF`**) | **Stage-1 Flash** *(optionally enable `7,000` soft ceiling before `7,100` fuel cut!)* |
| `0x08F9F` / `0x08FB0` / `0x08E7A` | `1 B` ea | scalars | `CONST` | `1` ea / `clean` | Vehicle Speed Limiter (Cut Entry / Resume / Delay) | Stage-1 Flash *(raise if track Vmax hits stock speed cut)* |

---

## 7. Misfire Diagnostics, Catless SupMask & Key RPM Axes

| Flash Addr | Size / Type | Role | Stock | `mov.l` / Interior | Assignment Recommendation |
|---|---|---|---|---|---|
| `0x0B012` / `0x0B112` / `0x0B212` | `16×16 U8` (`256 B` ea) | Misfire Rotational-Roughness Thresholds A / B / Baseline | `vary` | `1` ea / `clean` | **Stage-1 Flash** *(widen upper-RPM thresholds for SMF + LW pulley)* |
| `0x0ECCE..0x0ED1E` / `0x0E598`/`0x0E5A8` | `16 B` vectors | Misfire RPM Reference & Gate Vectors | `vary`/`C` | `1` ea / `clean` | **Stage-1 Flash** *(audit `7,100` RPM coverage)* |
| `0x12844` | `84 B` vector | **Diagnostic / Emissions Monitor Eligibility SupMask** (note: `0x1284A` is offset `+6` inside `0x12844`) | `vary` | `200+` / `clean` | **Stage-1 Flash** *(disable `P0420`/rear-O2 cat monitor bits only; keep WB/KS/MAF/ETC ON)* |
| `0x0E291`, `0x0E4BC`, `0x0E24D`, `0x0E2C1`, `0x0E2C9`, `0x0FBC8`, `0x0FC10`, `0x14EDA`, `0x128AE` | `8–16` pt axes | **Primary RPM Axes** across Fuel (`0x0A552`), Spark (`0x09C2E`/`0x09DAE`), Throttle (`0x0CD56`/`0x11FC4`), P0101 (`0x10AF4`) | `vary` | various | **Stage-1 Flash** *(extend top column/row from `6,000–6,400` to `7,000–7,200 RPM` & keep mirrors synced)* |
| `0x0DFFA` / `0x0DFF2` | `8` pt axes (`8 B` ea) | **Intake Cam / VTC X & Y Axes** (`[0..224]` / `[8..128]`) | `vary` | `1`+`1` / `clean` | **Stage-1 Check** *(rescale top RPM breakpoints to `7,100` if needed)* |

---

## 8. Locked Stage-2 Pool Assignment (`el19a-stage2` — Option 2 Implemented)

With `tools/uprev_live_sci_port.py` retooled to **`0x8C0 B` (`2,240 B`) contiguous mirror payload** (`0x900 B` total at `0xFFFF4100..0xFFFF49FF`) and **`<= 32` table descriptors**, all primary airflow, fuel, AFR, IAT, VTC cam, torque, throttle, and ignition control surfaces run live simultaneously without compromise (`0x095D6` Rev Limit, `0x09746` with interior reads, `0x0D856` inactive, and `0x09B2E` Cold Spark remain in **Stage-1 Flash**):

1. `0x09C2E+0x09DAE` (`256 B`, shared) — Warm Ignition A/B (`@0x000`)
2. `0x0A0F2` (`64 B`) — Active Ignition Advance Ceiling Clamp (`@0x100`)
3. `0x0A0E2` (`16 B`) — MBT Flame Speed `4×4` (`@0x140`)
4. `0x0AC12` (`16 B`) — Ignition Clamp / Trim Threshold `4×4` (`@0x150`)
5. `0x0A342` (`64 B`) — Intake Cam / VTC Map A (`@0x160`)
6. `0x0A382` (`64 B`) — Intake Cam / VTC Map B (`@0x1A0`)
7. `0x0FEE0` (`128 B`) — `mQTBL` MAF Conditioning Curve (`@0x1E0`)
8. `0x0A552` (`256 B`) — Fuel Compensation Main (`@0x260`)
9. `0x0AB22` (`64 B`) — Open-Loop / Rich Transition Contour (`@0x360`)
10. `0x0A652` (`16 B`) — Warm Fuel Enrichment `4×4` (`@0x3A0`)
11. `0x0AC62+0x0ACA2` (`64 B`, shared byte-identical pair) — Accel Fuel Comp 1A/1B (`@0x3B0`)
12. `0x0A8A2` (`64 B`) — IAT Compensation `8×8` (`@0x3F0`)
13. `0x0F692` (`32 B`) — A/F Feedback Target Curve A (`@0x430`)
14. `0x09106` (`2 B` -> `4 B` align) — `mABFCMPV` A/F Target Clamp (`@0x450`)
15. `0x097F4` (`2 B` -> `4 B` align) — 100% Load Air Charge Scaler (`@0x454`)
16. `0x094EE` (`2 B` -> `4 B` align) — Operating-Model Q15 Gain (`@0x458`)
17. `0x0913A` (`2 B` -> `4 B` align) — `mAFHMAX` Intake/MAF Upper Bound (`@0x45C`)
18. `0x0D8D6` (`512 B`) — `mTENGMAP` Operating Torque Map (`@0x460`)
19. `0x0CD56+0x11FC4` (`512 B`, shared) — Throttle Map A & Mirror B (`@0x660`)

- **Verified Allocation:** **19 descriptors (`0..18`) / 22 ROM surfaces**, **`2,144 B` (`0x860 B`) used / `96 B` (`0x60 B`) free inside `0x8C0 B`**, **`59` `mov.l` instructions / `41` unique literal pool words retargeted**, zero interior hazards.
