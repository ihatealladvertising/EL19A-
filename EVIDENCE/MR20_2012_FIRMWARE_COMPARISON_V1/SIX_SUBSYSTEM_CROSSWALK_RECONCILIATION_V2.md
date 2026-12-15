# WO90270 — Six-Subsystem Crosswalk Reconciliation V2 (BB13D / 9AH3E ↔ EL19A)

**Status:** IN_PROGRESS (`RECORD_ONLY`; `is_target_proof=false` for all donor rows).
**Companion matrix:** `EVIDENCE/MR20_2012_FIRMWARE_COMPARISON_V1/SIX_SUBSYSTEM_CROSSWALK_RECONCILIATION_V2.tsv` (6 subsystem rows).
**Scope boundary:** Reconciles EL19A Loop 1–4 closed anchors, cross-ROM SH7058 OBD/ADC/ATU-II hardware anchors, BB13D/9AH3E linked-CFG joins, and MT-vs-CVT twin-pair counts without running `tools/nissan_mr20_crosswalk.py` locally (because `EVIDENCE/rr roms/14ME6B_*.bin.zip` is absent from this local workspace snapshot) and without regenerating the CI artifact yet.

## 1. Cross-ROM Donor Context & Linked-CFG Join Totals

From `EVIDENCE/MR18_MR20_V22_LINKED_CFG_CONTEXT_V1.tsv`, `EVIDENCE/EL19A_MR18_MR20_OBD_ADC_HARDWARE_MAP_V1.tsv`, and `EVIDENCE/EL19A_MR18_MR20_CROSS_ROM_CONTRACT_COMPARISON_V1.tsv`:

| ROM / Cohort | Matched EL19A V22 Addrs | Linked CFG Rows | Key Hardware / Diff Evidence |
|---|---:|---:|---|
| **BB13D** (2012 Qashqai MR20DE MT, FID `2TRKHB4N6`) | 131 | 861 | `SH705828N`; identical suffix from `0x14692` spans `964,974 B` across BB13D/9AH3E; `TCNT7A` split `0x0863C=8 / 0x08440=64 / 0x08E76=33` |
| **9AH3E** (2012 Sentra MR20DE CVT, FID `2TRKHB4N6`) | 138 | 884 | `SH705828N`; identical suffix from `0x14692` spans `964,974 B`; `TCNT7A` split `0x0863C=207 / 0x08440=64 / 0x08E76=1` |
| **4ME6B** (2014 Sentra MR20DE CVT, FID `2XHK1Q4DP`) | 121 | 871 | `SH705828N`; MAF PID `0x10` scale scalar `0x08429 = 72` (vs `92` in BB13D/9AH3E/EL19A) |
| **9SA1A** (2015 NV200 MR20DE CVT, FID `5X11MUNN0`) | 138 | 913 | `SH705828N`; full ATU-II & `ADCR2_B` hardware parity |
| **3HN8A** (2016 Micra/MR20 MT, FID `4XH5EYFT3`) | 102 | 588 | `SH705828N`; spark zero constant `110` (vs `112` in BB13D/9AH3E/EL19A) |
| **Qashqai** (`1TRKH1HN6` SH705828N donor) | 132 | 865 | Independent `SH705828N` donor structural reference |

Twin-class contract breakdown across `EL19A != EL13A` vs `BB13D != 9AH3E` (`EL19A_MR18_MR20_CROSS_ROM_CONTRACT_COMPARISON_V1.tsv`):
- `MR20_PAIR_ONLY_DIFF`: **101**
- `ASYMMETRIC_CVT_OR_MT_OVERLAP`: **63**
- `MT_CVT_DRIVEABILITY_EL13A_9AH3E`: **21**
- `4WAY_CONSERVED`: **65**
- `MR20_CONSERVED_MR20_SPECIFIC`: **42**

All 9 SH7058 ROMs share full ATU-II (`TCNT1A`, `ICR0AH`, `TCNT7A`, `TCNT11`, `DCNT8A`), `ADCR2_B`, and exact 32-byte NTC linearization table (`0x0F406` in EL19A ↔ `0x1047B` in BB13D/9AH3E), contrasting with `EE310` (SH7055, 0 ATU-II hits).

## 2. Six-Subsystem Reconciliation Summary

| Subsystem | EL19A Verified Loop 1–4 Anchors | BB13D / 9AH3E Hardware & CFG Leads (`is_target_proof=false`) | Open Stop Boundary |
|---|---|---|---|
| **1. Crank/Cam & Engine State** | `INT_ATU02_ICI0A` / `INT_ATU12_IMI1AE` → `sub_257AC` (`FFFF14E0 - FFFF8650 >> 5 -> FFFF85E4`) → `sub_34476` (`0x02DC6C00 / FFFF85E4 -> FFFF8596`) → `sub_3470C` (`FFFF85DA`/`FFFF85A8` `12.5 RPM/LSB`, `FFFF85A9` `25 RPM/LSB`, `FFFF85A4` `50 RPM/LSB`) | `ICR0AH_hits=9`; `PID 0x0D` VSS PC `0xE4352` (`VSS_RAM=0xFFFF84F7`, `gate=0x086CD=0`); identical suffix from `0x14692` (`964,974 B`); `0` linked-CFG joins in BB13D/9AH3E | CKP/CMP missing-tooth state machine, ATU prescalers, and target-side RPM/VSS CFG tracing beyond suffix equality |
| **2. MAF & Temperature Conditioning** | `ADCR2_B=0xFFFFF859 @ 0x2AB36`; `AN0->FFFF858A`; `AN27->0x0F406->PID 0x05`; `AN31->0x0F406->PID 0x0F`; `sub_36E02->sub_3709C` (`PID 0x10 MAF U16[FFFF84A8]`, `ROM[0x08438]=92`); `0x75BF8` (`0x1033C` + `0x0F062/FFFF2998` → `PID 0x04 FFFF341C`) | `ADCR2_B_PC=0x2B572`; `Universal_32B_NTC=0x1047B`; `PID_0x10_MAF_RAM=0xFFFF84B4` (`0x0841A=92`); BB13D/9AH3E CFG links for `0x0F406->0x1047B`, `0x0F712/0x10F8A->0x10830`, `0x10EEA->0x12A46`, `0x10F2A->0x12A86` | Physical MAF V-to-g/s transfer curve inside BB13D/9AH3E and EL19A `0x0F712`/`0x10F8A` physical unit provenance |
| **3. Fuel & Injectors** | `sub_28C36 -> FFFF8496/8494 -> loc_4AD00 -> sub_5425C -> FFFF1D66 -> FFFF119C -> sub_4A912 -> sub_4A784 (+FFFF1D6E @ 0x500CA) -> FFFF126E -> sub_543CC -> sub_28794 -> DCNT8A..D (0xFFFFF640)`; `0x0C0D6 @ sub_A95BA` (`12.5 RPM x FFFF8494 -> FFFF2936 -> U32[FFFF2930]`) | `DCNT8A_hits=6` (first PC `0x291F8`); `load_ram=0xFFFF84D4`, `lambda_ram=0xFFFF209A`; MT/CVT driveability pairs (`0x0A552`, `0x0A452`, `0x0AC62..0x0AD22`, `0x0B756`, `0x0B956`, `0x0CD56`) | Donor K/injector-flow constant, dead-time curve verification in BB13D/9AH3E, and `FFFF8496` physical units |
| **4. Ignition & Coils** | `sub_472DC` (`0x09B2E/0x09C2E/0x09DAE`) + `sub_4410E` → `0x46E3E` (`FFFF1992`) → `sub_470CC` (`ROM[0x841D]=112 - FFFF1992 -> U8[FFFF85CB]` `PID 0x0E`) → `sub_27AC6/sub_27720 -> TCNT11_W + TCNT1A_W + PDIOR_W`; knock maps `0x0B012/0x0B112/0x0B212` | `TCNT11_hits=15` (`0x25270`), `TCNT1A_hits=16`, `spark_zero=0x08403=112` (`spark_ram=0xFFFF866B`); BB13D/9AH3E `0x09B2E/0x09C2E/0x09DAE -> 0x09B3E @ 0x4998E,0x49A62` | BB13D/9AH3E OCT/RON & MT/CVT base-map separation in `0x08200..0x14691`, dwell table, and external coil pin routing |
| **5. Throttle, Idle & VTC** | ETC `0x0FEE0 -> FFFF84A6/FFFF1840 -> sub_36A26 -> FFFF1810 -> sub_B89FE -> PID 0x4C`; PWM/IVT `0x1109A -> FFFF1624/FFFF11C0`; `0xAF538..0xAF592` (`U8[FFFF1D0A] * 33 * 0x27 -> TCNT7A_W`) | `PID_0x4C_PC=0xE4E8E`; `TCNT7A_hits=7`; MT vs CVT split (`BB13D: 0x0863C=8 / 0x08E76=33` vs `9AH3E: 0x0863C=207 / 0x08E76=1`); CFG leads `0x0EEDE->0x0FF75`, `0x0EE96->0x0FF4D`, `0x0A0E2->0x0A01E`, `0x0A272->0x0A1BE` | Idle target/feedback loop and MR20DE IVT/VTC cam-phaser physical solenoid assignment |
| **6. Diagnostics & Protection** | Hard rev limit `sub_48024` (`U16[FFFF85B2]` vs `0x095D6=6550`/`0x095DE=6250`) → `sub_47B54 -> FFFF1C70 -> DCNT8A..D` skip; `sub_71F74` DTC slots (`90 P1715`, `150 P0128 @ 0x0F256`); `0x0F062 -> PID 0x32 + PID 0x04`; `0x0F0B2` cut vote | Full SH7058 ATU-II parity; `MT_CVT_DRIVEABILITY_EL13A_9AH3E=21`; CFG leads `0x0F062->0x0FA1B/0x1011B`, `0x0F10E->0x101CB`, `0x0F256->0x10313`, `0x0F426->0x1049B` | Complete BB13D/9AH3E DTC table decoding, rev/VSL scalar verification inside `0x08200..0x14691`, and fail-safe endpoints |

## 3. Acceptance Stop Boundary

1. **No semantic promotion:** All donor CFG leads carry `is_target_proof=false`; physical units, coil dwell, injector K/dead-time, idle loop, and VTC solenoid mapping inside BB13D/9AH3E require dedicated donor CFG/dataflow proof.
2. **Current-head CI artifact & `14ME6B` boundary:** `EVIDENCE/rr roms/14ME6B_*.bin.zip` is not in this local checkout, and `el19a_listing_symbols.json` CI artifact regeneration (run from CI where `14ME6B` is staged or updated) still remains required before `WO90270` can close.
