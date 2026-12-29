# EL19A `0x65xxx–0x6Fxxx` ETC, Torque, Pedal-Progressivity & QH0/ADNVPTD Batch Solve V1

**Target ROM:** `VERSA f501.bin` (`EL19A` / `MR18DE` / `SH7058` / `FID 8CMCKRN5`, 1 MiB big-endian, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)  
**Disassembly Source:** `EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip`  
**Definition Baseline Compared:** `CALIBRATIONS/EL19A_SH7058_tunable_v20.xml` (left untouched)  
**Companion Data Table:** `EVIDENCE/EL19A_0x65XXX_0x6FXXX_ETC_BATCH_SOLVE_V1.tsv`

---

## 1. Scope, Methodology & External Reference Boundary

This dossier batch-solves the `0x65000–0x70600` Electronic Throttle Control (ETC), pedal-progressivity, torque-demand, QH0/ADNVPTD/TVO airflow, and throttle-target pipeline (`184` lookup callsites in the `.lst`), linking upstream pedal/sensor inputs all the way to the throttle servo command (`sub_369D0 -> sub_36A26 -> FFFF1840 -> FFFF1810 -> sub_36E02`).

**External reference availability check:** Four outside reference files referenced in prior task prompts (`outside_investigation_blocker_hints.md`, `US6276333.pdf`, `64811000p2_m.a2l`, and `Renault 3.5 V6 SH7058 4.09.ols.zip`) are not present inside the `/app/applet` workspace. Consequently, all A2L symbol matches and COMPU_METHOD names below are drawn exclusively from in-repo evidence (`v19_a2l_compu_candidates.tsv`, `EVIDENCE/COMPU_METHOD_TARGET_VERIFICATION_V2/compu_method_target_verification_v2.tsv`, and `EVIDENCE/A2L_FUNCTION_ANCHORS/a2l_function_anchors_v1_2_donor_target_crosswalk.tsv`) and are strictly tagged to separate target-verified facts from donor/consensus hypotheses:

- **`[PROVEN]`** — Directly observed in `VERSA f501.bin` bytes, `EL19A` SH-2 disassembly instructions, or target Mode 01 / Mode 22 PID serialization (`INDEX/obd_mode01_pid_map.tsv`, `INDEX/consult_mode22_pid_map.tsv`).
- **`[SH7058-CONSENSUS]` / `[P]`** — A2L functional/COMPU_METHOD names aligned via in-repo SH7058 donor/anchor crosswalks (`mTAPTR1`, `mTBASPDL1`, `mTCALABF`, `mQHTTE`, `mTTGTVO`, `mTTGADNV`, `mTTQH0ST`, etc.), retained as cross-ROM semantic hypotheses where target OBD/physics has not independently established the unit multiplier.

---

## 2. Executive Findings & `v20.xml` Coverage Gaps

1. **Master Scheduler & Dual-Channel (Main + Trustful/Mirror) Execution Proven:**
   - `sub_216A0` (`0x2182C..0x218DC`) and `sub_3E67C -> sub_28C36` dispatch symmetric Main and Trustful-Mirror branches inside `sub_6EBF8` (`loc_6ECF0` Main Pedal `sub_6F89A` vs `loc_6ED74` Mirror Pedal `sub_6F8EC`; `loc_6ED00` Main `sub_6FCFE / sub_6FF48 / sub_6F496 / sub_703A8 / sub_6EBF8 / sub_6CF6E / sub_6DC24` vs `loc_6ED84` Mirror `sub_6FD8C / sub_70168 / sub_704D0 / sub_6E284`).
   - Across **`27/27` Main↔Mirror/Trustful pairs** checked directly in `VERSA f501.bin`, the payload bytes are **100% identical** (`equal=True`): `0x0C3D6==0x11944`, `0x0C756==0x119C4`, `0x0C956==0x11BC4`, `0x0CD56==0x11FC4`, `0x0D456==0x121C4`, `0x0D656==0x123C4`, `0x0BB56==0x11744`, `0x0F712==0x128FE`, `0x10F8A==0x12D58`, `0x10EEA==0x12BDE`, `0x10F2A==0x12B9E`, `0x1100A==0x12CBE`, `0x1104A==0x12C7E`, `0x10206==0x12A4E`, `0x10CC2==0x12D18`, `0x10226==0x12A6E`, `0x10CE2==0x12D38`, `0x10246==0x12A8E`, `0x104EC==0x12B0E`, `0x10EAA==0x12B3E`, `0x10ECA==0x12B5E`, `0x1109A==0x12D98`, `0x0F3D6==0x0F3DE`, `0x0AB62==0x0AB72`, `0x0AFC2==0x0AFD2`. In addition, MT ROM `EL19A` duplicates `0x0C756==0x0C956`, `0x10206==0x10CC2`, and `0x10226==0x10CE2`, whereas `0x0D456` and `0x0D656` (`0x0000..0x02FC`, `0..764`) are distinct surfaces (`equal=False`).
2. **Newly Closed Producer Chains (Previously Unresolved in `WO90091` / `WO90234`):**
   - **`FFFF13D8` (`FFFF1054+0x384`) & `FFFF196C` (`FFFF1860+0x10C`):** Written at `0x39660..0x39678` from snapshot block `FFFF859C`:
     - `FFFF13D8 = max(U16[FFFF859C+0x14], 0x20)` (`FFFF85B0`, snapshot of `FFFF85D8`).
     - `FFFF196C = max(U16[FFFF859C+0x26], 0x20)` (`FFFF85C2`, snapshot of `FFFF85EA`, ATU-II ICR0A capture-derived timer rate).
   - **`FFFF33EC` (`FFFF33E6+6`):** Written at `0x67070..0x6708C` as **`0x10F8A(FFFF14C8) >> 2`**, i.e., TVO angle derived from `FFFF14C8` (`FFFF1054+0x474`), then consumed by `sub_65B3A` (`0x1501C`) and `sub_6E3CC` (`0x0AB62` / `0x0AB72`).
   - **`0x0F3D6`/`0x0F3DE` (`mTTVOULM`/`mTTVOULMS`) Exact Scale Coupling to `0x10F8A`:** Both `sub_65730` (`0x65850`) and `sub_6811A` (`0x68240`) literally multiply the `0..255` UBYTE table output by **`13` (`#0xD`)** (`255 × 13 = 3315`), aligning directly with the `0x10F8A` TVO coordinate (`0..3172`).
   - **`0x0FEE0` (64×1 UWORD) & `sub_369D0 -> sub_36A26` First-Order Throttle Lag:** `sub_36D80` updates `FFFF184C` from `FFFF848E` (snapshot of `FFFF8484` via `sub_20E16`), `sub_369D0` shifts `FFFF184C << 4` into `sub_22E98(0x0FEE0)` (`[0, 257..257, ..., 62195]`) -> `FFFF84A6` -> clamped `[0..0xFFFF]` `FFFF1840` -> first-order lag `sub_36A26` (`(U8[0x87C6]*FFFF1840 + (256-U8[0x87C6])*FFFF1810) >> 8` with `±1` hysteresis rounding toward target) -> `FFFF1810` -> `sub_36E02` (`FFFF1810` vs actual TPS `FFFF1820`).
3. **`EL19A_SH7058_tunable_v20.xml` Calibration Gaps Identified:**
   - **`NOT_IN_V20` Active ETC/Pedal Tables:** `0x10226` & `0x10CE2` (and Trustful mirrors `0x12A6E` & `0x12D38` — the second pedal progressivity curves blended by `0x0C3D6`/`0x11944`), `0x10246` & `0x12A8E` (Q15 pedal gain), `0x10D1A` (second 4×1 branch paired with `0x10D12`), `0x10D7A` (Q12 unity curve paired with `0x0C2D6`), `0x12B3E` (mirror of `0x10EAA`), `0x0FF60` (paired with `0x0FF70`), `0x0AFD2` & `0x0AFE2` (4×4 UBYTE siblings of `0x0AFC2`).
   - **Geometry / Label Discrepancies in `v20.xml`:**
     - `0x0CD56` is labeled `Y Axis Raw @ 0x0CD56 [x16]` in `v20.xml` even though it is the `16×16` UWORD surface matching `0x11FC4`.
     - `0x0F712` / `0x128FE` are `32×1` UWORD curves (`sub_22FAC` / `sub_2319C`, `r4=0x3E`, `48..34516`), and `0x0C3D6` / `0x11944` are **`8×8`** UWORD maps (`sub_22CF8` / `sub_23078`, `r4=0xE`, `X=0x0FE10/0x129CE` 8-pt, `Y=0x0FE20/0x129DE` 8-pt), not `16×16`.
     - `0x10D6A` (`sub_22F54`, `8×1`) and `0x104EC` / `0x12B0E` (`sub_22F54` / `sub_23144`, `8×1`) are 8-point UWORD curves; `0x0E1D2` and `0x0F56E` (`sub_22DF8`) are 16-point UBYTE fixed-grid (`0,16..224`) curves (labeled `8x1` in `v20.xml`).

---

## 3. End-to-End Pipeline Architecture

```text
[APS Sensor -> sub_65174] ──► U16 FFFF9878 (0..800 normalized pedal)
                                 │
      ┌──────────────────────────┴──────────────────────────┐
      ▼                                                     ▼
[Main: sub_6F5E8]                                   [Mirror: sub_6F8EC]
  0x0C3D6 (8x8 w) blends 0x10206/0x10226              0x11944 (8x8 w) blends 0x12A4E/0x12A6E
  (or alt 0x10CC2/0x10CE2) -> FFFF2286                (or alt 0x12D18/0x12D38) -> FFFF2C76
  * 0x10246 (Q15) * 0x10A34 (Q15 cap FFFF28F8)        * 0x12A8E (Q15) * FFFF28F8
  ──► U16 FFFF1000 (Pedal Demand 0..800)              ──► U16 FFFF1026 (Mirror Pedal Demand)
      │                                                     │
      ├─► sub_66CDC: 0x0D456 & 0x0D656 (16x16)              ├─► sub_67D0C: 0x121C4 & 0x123C4 (16x16)
      │     Q16 blend via 0x10286(FFFF158C)                 │     Q16 blend via FFFF158C
      │     ──► U16 FFFF1002 (0..764 domain)                │     ──► U16 FFFF1028 (0..764 mirror)
      │                                                     │
      ├─► sub_7004E: 0x10ECA..0x10EAA -> sub_6FF48          ├─► sub_70168: 0x12B5E..0x12B3E -> sub_70168
      │     ──► U16 FFFF345E (0..800 ratio)                 │     ──► U16 FFFF2C7A (mirror ratio)
      │           └─► sub_6EBF8 (0x0E5C0,0x0A3C2,0x0A092 -> U8 FFFF2462 -> 0x0C3D6 / 0x11944 X-axis)
      │           └─► sub_703A8 (0x0BB56 0x8000-ctr, 0x104EC)     └─► sub_704D0 (0x11744, 0x12B0E)
      │
[Torque <-> QH0 / ADNVPTD / TVO Pipeline]
  0x0C756 / 0x0C956 (16x16 S16) ──► FFFF1570 / FFFF1572  | Mirror 0x119C4 / 0x11BC4 ──► FFFF176A / FFFF1768
     └─► sub_6C4DC (0x6C77E) dynamically inverts 0x0C756 along Y=0x0FCBC at X=FFFF855E -> U16 FFFF190A
  0x0CD56 (16x16 S16: X=0x0FEC0, Y=0x0E2C9[FFFF13D8])    | Mirror 0x11FC4 (X=0x129EE, Y=0x128AE[FFFF196C])
     ├─► Forward: airflow/QH0 (0x1100A/0x10EEA, 0x1104A/0x10F2A) -> S16 torque (+ 0x0D856 in sub_6B160)
     └─► Inverse (sub_690C6): solves 0x0CD56(row=FFFF13D8) == FFFF1D72+0x8000 -> 0x0FEC0-domain FFFF1614/161A
  0x0F712 <-> 0x10F8A (32x1):
     ├─► sub_689BA: 0x0F712(FFFF33EA) -> Q(TVO), ((Q<<16)/(U8[0x8F67]*4))/clamp(FFFF85AC,0x20) -> FFFF1580
     ├─► 0x6707E:   0x10F8A(FFFF14C8) >> 2 -> U16 FFFF33EC (TVO -> 0x1501C & 0x0AB62/0x0AB72)
     └─► sub_65730 / sub_6811A: 0x0F3D6 / 0x0F3DE * 13 (`#0xD`) upper ceiling on target TVO
                                 │
                                 ▼
[Actuator Target & First-Order Throttle Lag: sub_36D80 -> sub_369D0 -> sub_36A26 -> sub_36E02]
  FFFF848E (snap FFFF8484) ──► sub_36D80 ──► U16 FFFF184C (<< 4)
     ──► sub_369D0: sub_22E98(0x0FEE0, 64x1) ──► FFFF84A6 ──► clamp FFFF1840 (raw TPS target)
     ──► sub_36A26: first-order lag filter k=U8[0x87C6] ──► FFFF1810 (filtered TPS target)
     ──► sub_36E02: closed-loop PID vs FFFF1820 (actual TPS)
```

---

## 4. Per-Subsystem Reference Summary

### A. Pedal Progressivity & Rate/Blend Network (`sub_6F4E4`, `sub_6F542`, `sub_6F5E8`, `sub_6F8EC`, `sub_6EBF8`)
- **`0x0C3D6` / `0x11944` (`8×8` UWORD, `0..32768`, `[SH7058-CONSENSUS] mTCALABF`):** Q15 blend weight `w` queried by `X=U8[FFFF2462] << 8` (`0x0FE10`/`0x129CE`) and `Y=FFFF84EA` (`0x0FE20`/`0x129DE`). When `U8[0x8405].bit7 == 1`, bypassed by `U16[0x965C]` / `U16[0x1171E]`.
- **`FFFF2462` producer (`sub_6EBF8`, `0x6F2D0..0x6F488`):** Combines `0x0E5C0` (`8×1` UBYTE on `U16[FFFF85EA]>>3`), `0x0A3C2` (`4×4` UBYTE filter gain on `X=FFFF345E>>2` × `Y=FFFF85EA>>3`), and `0x0A092` (`8×8` UBYTE `sub_22C00` on `X=FFFF2463` × `Y=FFFF246E`) to compute `FFFF2462`.
- **Progressivity Curves (`16×1` UWORD on `0x109B4`/`0x12C3E` `0..840` step `56`, queried by `U16[FFFF9878]`):**
  - When `FFFF1D99+0x7A.bit3 == 0`: blends `0x10206` & `0x10226` (Mirror `0x12A4E` & `0x12A6E`).
  - When `FFFF1D99+0x7A.bit3 == 1`: blends `0x10CC2` & `0x10CE2` (Mirror `0x12D18` & `0x12D38`).
  - Note: all four (`0x10206==0x10CC2`, `0x10226==0x10CE2` and their mirrors) differ from `EL13A` (`[EL13A-DIFF]`), reflecting MT-specific pedal mapping in `EL19A`.
- **Post-Blend Multipliers:** Multiplied Q15 (`>> 15` rounded) by `0x10246` / `0x12A8E` (unity `32768` in stock ROM, gated by `FFFF8613+4.bit3`) and then multiplied Q15 by `FFFF28F8` (derived from `0x10A34` capped by `FFFF28FA`, whose ramp is gated by `0x09F7E` `4×4` UBYTE pedal-delta threshold) to produce **`FFFF1000`** (Main) and **`FFFF1026`** (Mirror).

### B. Weighted Pedal-Demand Surfaces & Torque Surfaces (`0x0D456`/`0x0D656`, `0x0C756`/`0x0C956`, `0x0CD56`)
- **`0x0D456` / `0x0D656` (Main) & `0x121C4` / `0x123C4` (Mirror) (`16×16` UWORD, `0..764`, `[SH7058-CONSENSUS] mTAPTR1/2`):**
  - Queried by `X=FFFF84FE` (`0x1133A`/`0x12E18` `0..2550`, Consult Mode 22 `0x121A`) and `Y=FFFF1000`/`FFFF1026` (`0x0F6F2`/`0x128DE` `0..764`).
  - Q16-blended using `0x10286` (`FFFF158C`, `0..65535`): `((65536 - w)*A + w*B) >> 16` -> **`FFFF1002`** (Main) and **`FFFF1028`** (Mirror).
- **`0x0C756` / `0x0C956` (Main) & `0x119C4` / `0x11BC4` (Mirror) (`16×16` UWORD, `32639..45475`):**
  - `0x8000`-centered signed surfaces (`S16` range `-129..+12707`); `X=0x0FCDC`/`0x129AE` (`0..2000`), `Y=0x0FCBC`/`0x1298E` (`0..727`, queried by `FFFF1000`).
  - Forward calls (`0x6BB24`/`0x6BB40` -> `FFFF1570`/`FFFF1572`; Mirror `0x69CC4`/`0x69CA8` -> `FFFF176A`/`FFFF1768`) select `max(FFFF84FE, FFFF850C)` vs `FFFF84FE` via `FFFF3628+0xE.bit1` for X.
  - **Dynamic Row-Inversion (`sub_6C4DC`, `0x6C77E`):** Uses `GBR=0x0FCBC` (`0x0FCBC` and `0x0FCDC` at `GBR+0x20`) to slice `0x0C756` at `X=FFFF855E`/`FFFF856C` across all 16 Y rows, then calls `sub_22F80` against `U16[FFFF156E]` / `U16[FFFF2A7A] + 0x8000` -> **`U16[FFFF190A]`** (`0x0FCBC` `0..727` domain).
- **`0x0CD56` / `0x11FC4` (`16×16` UWORD, `32478..34434`, `[SH7058-CONSENSUS] mQHTTE`):**
  - `Y=0x0E2C9`/`0x128AE` (`16×1` UBYTE `0..128`, queried by `FFFF13D8` / `FFFF196C`, except `0x6B6E0` which queries `FFFF85AC`), `X=0x0FEC0`/`0x129EE` (`16×1` UWORD `0..65535`).
  - Bidirectional: 8 forward calls + 5 mirror forward calls yield `0x8000`-centered signed torque (`-290..+1666`), while `sub_690C6` (`0x69166`/`0x6917C`) and `sub_692B8` (`0x69472`) invert `0x0CD56` / `0x11FC4` rows via `sub_22F80` / `sub_23170` with `FFFF1D72 + 0x8000` back into `0x0FEC0`-domain load/ADNVPTD (`FFFF1614` / `FFFF161A`).
- **Auxiliary Torque/Offset Curves:** `0x0D856` (`mTEHOSMAP`, `8×8` UWORD `32481..34093`, `X=0x104AC[FFFF13D8]` × `Y=0x104BC[FFFF143A]`, clamped `<= 0xA000` in `sub_6B160`), `0x10954` (`mTMAXPTQ`, `34341..35009` in `sub_6FADC`), `0x10BC8` (`8×1`, `33107..34070` `0x8000`-centered on `X=0x10BD8[FFFF855E]` in `sub_6BFE4`), `0x10D6A` (`mTTALPHA`, `8×1`, `0..19661` Q16 `0..0.30`), `0x0F952` (`mHADFD`, `8×1` const `32`), `0x1108A` (`mTTRQPIG`, `8×1` const `32767`), `0x1109A`/`0x12D98` (`mTTRQRTO`/`mTTRQRT_S`, `16×1`, `1024..2048`), `0x102E6` (`8×1` const `65535` -> `-0x8000` = `+32767` in `sub_6758C` on `(FFFF85DA<<8)-0x2000`).

### C. QH0 / ADNVPTD / TVO Flow Linearization & Upper Limiters
- **`0x0F712` / `0x10F8A` (Mirror `0x128FE` / `0x12D58`) (`32×1` UWORD, `[SH7058-CONSENSUS] mTTGTVO`):** Monotonic TVO (`0..3172`) ↔ Throttle Flow Potential (`48..34516`). `sub_689BA` computes `ADNVPTD = ((Q(TVO) << 16) / (U8[0x8F67]*4)) / max(FFFF85AC, 0x20)` -> `FFFF1580`; `0x6707E` maps `FFFF14C8 -> 0x10F8A >> 2 -> FFFF33EC`.
- **`0x10EEA` / `0x1100A` (`mTTGADNV` / `mTTQH0ST`) & `0x10F2A` / `0x1104A` (`mTTGADNVH` / `mTTQH0STH`) + Mirrors (`0x12BDE`/`0x12CBE`, `0x12B9E`/`0x12C7E`):** `32×1` UWORD low-flow (`0..64512` QH0 ↔ `0..45187` ADNVPTD) and high-flow (`64512..65535` QH0 ↔ `2824..53333` ADNVPTD) tables bridging target airflow and TVO.
- **`0x10AC4` (`mTQH0LMT`, `16×1` const `64848`) & `0x10AE4` (`mTQH0VSP`, `8×1` const `65535`):** Multiplied and Q16-rounded (`+0x8000 >> 16`) -> `FFFF1404` in `sub_68D94`.
- **`0x0F3D6` / `0x0F3DE` (`mTTVOULM` / `mTTVOULMS`, `8×1` UBYTE `67..255`):** Queried by `U8[FFFF85A9]` (`FFFF85D1`) on `0x0F3C6`/`0x0F3CE`, multiplied by `13` (`#0xD`), clamped, and used to cap target TVO.

### D. Baro Ceilings, Reserve Diagnostics & Auxiliary Modules (`sub_6FADC`, `sub_7004E`, `sub_703A8`, `sub_6D4BC`, `sub_6E3CC`, `sub_65B3A`)
- **`sub_6FADC`:** Pairs `0x0C2D6` (`8×8` Q12 const `4096` = `1.0`, `mMPAMBFAC`, queried by baro/evap `FFFFA338`) and `0x10D7A` (`16×1` Q12 const `4096`) with `sub_22434` (`>> 12`), bounded by `0x10954` (`mTMAXPTQ`), writing `FFFF3470` (`FFFF3454+0x1C`).
- **`sub_7004E` & `sub_70168` (`0x10EAA`/`0x10ECA`, Mirror `0x12B3E`/`0x12B5E`):** Normalize `FFFF2A72/2A74/2A7C` between `0x10ECA` (`32108..33208`) and `0x10EAA` (`34858..49188`) into `0..800` -> `FFFF2B66/2B68/2B6A`, clamped in `sub_6FF48` to `U16[FFFF345E]`.
- **`sub_703A8` & `sub_704D0` (`0x0BB56`/`0x11744` & `0x104EC`/`0x12B0E`):** `0x0BB56` (`16×16` flat `32768`, `S16=0`) and `0x104EC` (`8×1` `0..320`, `sub_22F54`) scale `FFFF3472` via `(255 - clamp(FFFF345E*255 / FFFF24E8, 255))`.
- **`sub_6D4BC`, `sub_6D976`, `sub_6E3CC`:** Reserve/diagnostic state machines using zeroed `0x0AFC2`/`0x0AFD2`/`0x0AFE2` (`4×4` UBYTE), zeroed `0x0E1D2` (`16×1` UBYTE), `0x0F426` (`16×1` UBYTE on AN27 ECT `FFFF84B8`), and `0x0AB62`/`0x0AB72` (`4×4` UBYTE `20..60` on RPM/400 `FFFF85A4` [`WO90260`] × TVO `FFFF33EC`).
- **`sub_65B3A` (`0x1501C`):** `8×1` UWORD (`34..160`, `sub_22E60`) queried by `min(FFFF33EC<<7, 0xFFFF)` -> added to `FFFF2442` -> clamped `FFFF279A`.

---

## 5. Key Query RAM & Snapshot Mirror Map (`sub_20DCE`)

| Working RAM | Snapshot Mirror (`sub_20DCE`) | Proven Producer / OBD Anchor | Scaling / Domain Status |
|---|---|---|---|
| `FFFF85DA` | `FFFF85B2` (`0x20F08`, 40B block) | Mode 01 `0x0C` / Mode 22 `0x1201` RPM | **`[PROVEN]`** `raw * 12.5 RPM` (used in `0x102E6` via `(FFFF85DA<<8)-0x2000`) |
| `FFFF85D4` | `FFFF85AC` (`FFFF859C+0x10`) | `U16[FFFF8596] >> 5` (timer capture `48MHz / FFFF85E4`, then one additional shift) | **`[PROVEN]`** Raw timer-rate UWORD; sub_20DCE calls sub_21FFC (source FFFF85C4 → dest FFFF859C, 0x28 bytes), so +0x10 mirrors 85D4 to 85AC (`0x0CD56` `0x6B6E0`, `0x1108A`, `0x0BB56`) |
| `FFFF85EA` | `FFFF85C2` (`FFFF859C+0x26`) -> **`FFFF196C`** (`0x39678`, `>=0x20`) | ATU-II ICR0A capture (`sub_25804 -> FFFF1C64 -> loc_347C4 -> FFFF85EA`) | **`[PROVEN]`** Raw capture UWORD (`0x11FC4` Y-axis, `0x0E5C0`, `0x0A3C2`) |
| `FFFF85D8` | `FFFF85B0` (`FFFF859C+0x14`) -> **`FFFF13D8`** (`0x39664`, `>=0x20`) | `FFFF85C4+0x14` (`3BC7C`, `3C1FE`, `3E82E`) | **`[PROVEN]`** Producer closed (`sub_39650`), feeds `0x0CD56` Y-axis & `0x10AC4` |
| `FFFF85D1` | `FFFF85A9` (`FFFF859C+0x0D`) | `FFFF85C4+0x0D` | **`[PROVEN]`** Byte index on `0x0F3D6`/`0x0F3DE` (`0..128` grid) |
| `FFFF84FE` | `FFFF855E` (`0x20EEA`, 96B block) | Mode 22 `0x121A` (`FFFF855E`) | **`[PROVEN]`** `0..727`/`0..764` scale (`0x0D456`/`0x0D656`, `0x0C756`/`0x0C956`, `0x10AE4`, `0x0F56E`) |
| `FFFF850C` | `FFFF856C` (`0x3605C` -> `FFFF8534+0x38`) | `sub_36012` from `S32[FFFF34A8]` | **`[PROVEN]`** Paired with `FFFF84FE` via `max()` on `0x0C756`/`0x0C956` |
| `FFFF84EA` | `FFFF854A` (`FFFF8534+0x16`) | `FFFF84D4+0x16` | **`[PROVEN]`** `0..2000` query for `0x0C3D6` Y-axis, `0x104EC`, `0x10EAA`, `0x10ECA`, `0x09F7E` |
| `FFFF8484` | `FFFF848E` (`0x20E16`, 10B block; Mode 22 `0x1204`) | `FFFF8480+4` -> `sub_36D80` -> `FFFF184C` | **`[PROVEN]`** Drives `0x0FEE0` (64×1) target TVO linearization |
| `FFFF9858` | `FFFF9854` -> `FFFF9878` (`sub_65174`: `0..727 -> 0..800`) | Dual-channel APS ADC (`sub_6502C -> sub_65174`) | **`[PROVEN]`** `0..800` normalized pedal input into `0x10206`/`0x10CC2`/`0x10A34` |
| `FFFFA360` | `FFFFA338` (`0x20F70`) | Mode 01 `0x32` (`s16/4 Pa`) / Mode 22 `0x1129` | **`[PROVEN]`** Barometric/vapor pressure queried on `0x0C2D6` |
| `FFFF84B8` | — | NTC AN27 Coolant Temp (`ECT`) | **`[PROVEN]`** Queries `0x0F426` (`16×1`) |
| `FFFF85CC` | `FFFF85A4` | `sub_3470C@0x34798`: `min(U16[FFFF85CE]>>5, 255)` | **`[PROVEN — WO90260 / v21]`** `400 RPM/bin` saturating RPM (queries `0x0AB62`/`0x0AB72` Y-axis) |
| `FFFF14C8` | — | `sub_6707E`: `0x10F8A(FFFF14C8)>>2` -> `FFFF33EC` | **`[PROVEN]`** TVO target/state into `0x1501C` & `0x0AB62`/`0x0AB72` |
