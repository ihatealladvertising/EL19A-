# EL19A (`VERSA f501` / `8CMCKRN5`) Stage-1 + Live Stage-2 Master Workplan

**Target Vehicle / ECU:** 2008 Nissan Versa 6MT (`VERSA f501.bin`, `EL19A`, FID `8CMCKRN5`, Renesas SH705822N, `1 MiB` big-endian, `LOADER80`)  
**Hardware Modifications:** Pod intake, M4R 2.0L intake manifold (mild port & polish), open header / full catless exhaust, single-mass slightly lighter flywheel, lightweight crank pulley, clutch damper delete  
**Fuel & Regulatory Baseline:** `90+` AKI pump gas for **Sport** (`91` AKI typical), zero catalytic converter, local emissions rules do not regulate ECU calibration (emissions factors excluded from calibration targets; engine knock/thermal reliability retained)  
**Primary Design Center:** **Sport** is the sole active calibration-development priority and the cold-boot default (Page 1). The current Stage-2 mirror is a **19-descriptor / 22-surface draft**, not a frozen allocation.  
**Status:** **Phase 0 / Milestone A COMPLETE** (`tools/uprev_live_sci_port.py` retooled & SH-2 emulator verified); ready for Phase 1 Stage-1 + Baseline Stage-2 calibration design

> **Current technical authority (2027-01-01):** [`EVIDENCE/EL19A_SPORT_FIRST_7000RPM_PLAN_CORRECTION_2026-12-31.md`](EVIDENCE/EL19A_SPORT_FIRST_7000RPM_PLAN_CORRECTION_2026-12-31.md) §2027-01-01 superseding user clarification controls the intended **7,000 rpm soft throttle-limiter / 7,100 rpm hard backup** strategy. Neither is a shift target or sustained operating speed. The same document's stock-ROM trace observations and open soft-path question remain in force.
>
> **Current flash / allocation authority (2026-12-31):** [`EVIDENCE/EL19A_ONE_SHOT_STAGE1_STAGE2_LIVE_ALLOCATION_DECISION_2026-12-31.md`](EVIDENCE/EL19A_ONE_SHOT_STAGE1_STAGE2_LIVE_ALLOCATION_DECISION_2026-12-31.md) records the one-shot tuning-shop flash constraint and makes Stage 2 the deliberate post-flash live dial-in layer for major calibration surfaces. It supersedes any earlier assumption that a later corrective / permanent-flash pass will be available, and governs the selection and freeze criteria for the draft 19-descriptor allocation. It also requires resolving live-RAM persistence across cold starts before the Stage 2 workflow is treated as complete.

> **Persistence finding (2026-12-31):** [`EVIDENCE/EL19A_STAGE2_RAM_RETENTION_AND_RESTORE_BOUNDARY_2026-12-31.md`](EVIDENCE/EL19A_STAGE2_RAM_RETENTION_AND_RESTORE_BOUNDARY_2026-12-31.md) establishes that `A2 02` writes RAM only, cold init reloads Flash Page 1 when the guard is absent, and `A2 04` replaces the complete mirror from a Flash page. Warm restart preserves edits only if the RAM guard remains. A host-side versioned profile save / replay / readback-verify controller is therefore required before the shop visit; it is not implemented yet. The patcher's current `el19a-stage2` address list is explicitly marked a legacy implementation snapshot, not a final approved manifest.

>
> **First-pass Stage 2 candidate ranking:** [`EVIDENCE/EL19A_STAGE2_LIVE_CANDIDATE_RANKING_V1_2026-12-31.md`](EVIDENCE/EL19A_STAGE2_LIVE_CANDIDATE_RANKING_V1_2026-12-31.md) compares high-leverage Sport controls, companion dependencies, alias rules and mirror footprint. Its 14-descriptor / 1,884-byte envelope is a planning case, not an approved final manifest; the warm-ignition branch and conditional rationality / TVO controls still affect the allocation.
>
> **7,000 rpm soft-limit and Sport axis authority (2026-12-31):** [EL19A_7000RPM_SOFT_LIMIT_AND_SPORT_AXIS_COVERAGE_V1_2026-12-31.md](EVIDENCE/EL19A_7000RPM_SOFT_LIMIT_AND_SPORT_AXIS_COVERAGE_V1_2026-12-31.md) distinguishes the proven stock hard injector cut from the still-unlocated high-side 7,000 rpm soft-throttle path and identifies 0x0E4BC / 0x0E291 as the two priority 7,000 rpm axis re-grids. It supersedes generic extension of all RPM-labelled axes and any use of 0x102E6, 0x0F0B2 or 0x0F3D6/0x0F3DE as a soft rev limiter. The intended boundaries are 7,000 rpm soft throttle intervention / 7,100 rpm hard backup. No 7,200 rpm operating-axis extension is justified solely by the hard limit; use target-proven map coverage only as far as required through the soft range and, where query paths warrant, the 7,100 rpm guard boundary.
>
> **V2 ETC boundary and actual Sport re-grid design (2026-12-31):** [ETC boundary and Sport 7,000 rpm re-grid design V2](EVIDENCE/EL19A_7000RPM_ETC_BOUNDARY_AND_REGRID_DESIGN_V2_2026-12-31.md) records the furthest static target-side ETC limiter trace and the exact proposed warm-ignition / main-fuel axis and cell re-grids. The distinct high-side soft-throttle actuator path remains unproven; do not call the 0x0F3D6/0x0F3DE TVO schedules a 7,000 rpm rev limiter. The companion JSON carries the proposed matrices; this is not applied to the canonical ROM/XML.



---

## 1. Executive Audit of Current Patcher (`tools/uprev_live_sci_port.py`)

Audit performed directly against `tools/uprev_live_sci_port.py` (`3,534` lines), `tools/uprev_live_sci_port.md`, `tools/test_uprev_live_sci_port.py` (`13/13` passing), `VERSA f501.bin`, and `EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip`.

### 1.1 Verified Working Infrastructure
1. **Zero-ARC Warm Ignition hole reuse:** Already omits the dead EM43A `0xFFFF605E` / `0xFFFF6060` template slots and maps `0x09C2E` (`5` `mov.l` sites) + shared alias `0x09DAE` (`2` `mov.l` sites) into one `256 B` RAM slot.
2. **CAN-only ISO-TP transport (`SID 0xA2` -> response `0xE2` on `0x7E0 -> 0x7E8`):** `_find_can_sid_hooks` and `build_relocated_live_sci_patch` relocate the `0x2CC`-byte CAN service block (`0x0163A4..0x01666F`), append descriptor `24` (`0xA2` / `0xE2`), shift `lut0` (`0x0165F0`) and `lut1` (`0x016630`) by `+0x18`, and patch all 6 `lit_ea` pool references (`struct_base` `0x0163A4`, `struct_plus8` `0x0163AC`, `struct_plus12` `0x0163B0`, `lut0`, `lut1`). *(Confirmed `0x01667C` @ `0x0B6B34` sits past `0x0163A4 + 0x2CC = 0x016670` in the adjacent struct and is unaffected.)*
3. **Collision-free RAM allocation:** `0xFFFF4100..0xFFFF493F` (`0x840 B`: `0x40` header + `0x800` live mirror) sits below `SP = 0xFFFF7FFC`, clears all scanned OEM `mov.l` / `mov.w` / `GBR+0x100` windows, and stays outside the `loc_400` RIPEMD-160 span (`0xFFFF8500..0xFFFFB14C`).
4. **Checksums:** `LOADER80` checksums (`main16`, `ck_style1`, `cal16`) recompute and verify cleanly.

### 1.2 Four Findings & Required Fixes Before Final ROM Build
1. **Stock-SHA matching breaks on pre-tuned `.bin` inputs (`match_em43a_live_tables`, lines `1017–1178`):**
   - `match_em43a_live_tables` identifies live surfaces via stock EM43A SHA-256 hashes. Once Stage-1 + Stage-2 baseline edits are baked into an EL19A `.bin`, stock SHA matching fails.
   - `resolve_explicit_table_specs()` (`lines 1181–1240`) parses `--table 0xADDR[:LEN]` but currently lacks **shared-slot aliasing** (`0x09C2E+0x09DAE`, `0x0CD56+0x11FC4`) and human labels.
2. **CRITICAL — `0x09746` (`14 B` QH0 PI block) has 3 verified interior `mov.l` dereferences:**
   - Disassembly of `VERSA f501.bin` proves three separate scalar reads inside `0x09746..0x09753`:
     - `0x0974A` @ `0x040836` (`mov.l off_409C0, r5; mov.w @r5, r2; cmp/hi r2, r6`)
     - `0x0974C` @ `0x04085A` (`mov.l off_409CC, r5; mov.w @r5, r2; cmp/hi r2, r6`)
     - `0x0974E` @ `0x02903A` (`mov.l off_291FC, r6`)
   - Retargeting only base `0x09746` (`0x06B48C`) leaves those 3 pointers reading stale Flash. **Resolution:** Keep `0x09746..0x09753` strictly in **Stage-1 Flash**.
3. **Interior literal verification on `0x0FEE0` (safe) vs `0x09B2E` (Stage 1):**
   - `0x00FEFD` (`0x0AF698`), `0x00FEFF` (`0x0625B0`), and `0x00FF00` (`0x03A2FC`, etc.) inside `0x0FEE0..0x0FF5F` (`128 B` MAF curve) are verified immediate integer compare constants (`cmp/eq`, `cmp/gt`, `cmp/ge`), **not** table reads. `0x0FEE0:128` is 100% safe to mirror via exact `mov.l == 0x00FEE0`.
   - `0x09B2E` (`256 B` Cold Ignition) has `0x09C00` @ `0x056EC6` and stays in **Stage-1 Flash**.
4. **Gate flags confirmed in stock `VERSA f501.bin`:**
   - `ROM[0x08B52] = 0x00`: `sub_6B160` (`0x06B16E..0x06B174`: `tst #0x20, r0; bt loc_6B21C`) bypasses `0x0D856` completely in stock `f501`. Excluded from Stage 2.
   - `ROM[0x08CD3] = 0x80` (`bit7 = 1`): confirms the `0x0A0F2` (`ign_ceil_map`, 8×8 U8) ceiling clamp is **active** and must be mirrored alongside `0x09C2E+0x09DAE`.

---

## 2. Phase 0 — Patcher Upgrades Completed (`tools/uprev_live_sci_port.py` + Workbench)

1. **`0x8C0 B` Contiguous RAM Mirror & `<= 32` Descriptor Scaling (Option 2 Retool Complete):**
   - Verified `0xFFFF4100..0xFFFF4A00` (`0x900 B`: `0x40` header + `0x8C0` payload) is 100% free on `VERSA f501.bin` (`is_ram_window_free -> True, []`).
   - Replaced the fixed `0x800` / `0x200` constants across `crc32_page`, `copy_page_raw`, and `can_sub4_map` with dynamic `page_size` and an interrupt-safe SH-2 `page_size`-stride loop (zero `MACL` clobber).
   - Scaled the signature descriptor block dynamically from `16` (`128 B`) to `32` slots (`192 B` when `17..32` descriptors are present).
2. **Shared-Alias `--table` Syntax & Address-Pinned `--profile el19a-stage2` Preset:**
   - Extended `resolve_explicit_table_specs()` to accept `0xADDR1+0xADDR2[...]:LEN` and added `--profile el19a-stage2` (`page_size=0x8C0`, `19` unique descriptors across `22` surfaces, works on both stock and pre-tuned `.bin` files).
   - Verified byte-equality enforcement on shared pairs (`0x09C2E+0x09DAE`, `0x0AC62+0x0ACA2`, `0x0CD56+0x11FC4`) and automated interior-`mov.l` collision detection (`0x0FEE0` immediate constants `0xFEFD/FF/00` allowlisted).
3. **3-Page Map Switcher Verification (`--map-count 3`):**
   - Verified `--profile el19a-stage2 --page-size 0x8C0 --map-count 3` (`0x0C39E0..0x0C5420`, `6,720 B`, `A2 03 01 -> E2 03 13 08 C0 01 03`) via `15/15` tests in `tools/test_uprev_live_sci_port.py` (including full SH-2 opcode execution) and `19/19` tests in `tools/test_nissan_sh705x_workbench.py`.
4. **Preserve Repository Safety Rules:**
   - `VERSA f501.bin`, `CALIBRATIONS/`, `CONTROL/`, `FINDINGS/`, and `EVIDENCE/` remain strictly read-only.

---

## 3. Stage-1 Calibration Surfaces (Flash-Only Base Layer — 100% Sport-First)

These surfaces live **outside** the `0x800 B` RAM mirror. They are tuned statically in Flash **strictly for Sport** (zero compromises for stock Normal feel or emissions), and shared across all 3 switcher maps:

### 3.1 RPM boundaries and calibration coverage
- **Rev-limiter intent:** Stage 1 is intended to implement a **7,000 rpm soft throttle-limiter ceiling / 7,100 rpm hard engine-speed backup**. Neither value is a prescribed shift point or expected sustained operating speed; the driver chooses actual shifts from measured power and gear crossover. The user anticipates that a real shift may briefly approach approximately 6,800 rpm if the curve justifies it.
- **RPM-axis coverage:** Re-grid target-proven RPM axes from stock `6,000–6,400 RPM` to cover the usable band through the 7,000 rpm soft region. Extend a specific map to the 7,100 rpm hard-guard boundary only if its runtime query can still reach beyond the soft intervention and boundary coverage is needed. Do not blanket-extend maps, and do not create a 7,200 rpm operating region solely because the hard backup is 7,100 rpm.

### 3.2 Direct 1:1 Pedal Authority & Validated ETC / Airflow Headroom
- **Accelerator Pedal Mapping (`0x0D456` / `0x0D656` + mirrors `0x121C4` / `0x123C4`):** Preserve the user's one-time-flash objective of a direct, broadly linear `1:1` pedal-to-requested-demand relationship, maximizing driver authority without unnecessary dead zones, delay, exponential softening or rate limiting. Do not assume the table output is literal throttle-plate degrees; trace its normalized input/output domain and validate APP1/APP2, driver demand, requested throttle and actual plate position. Apply only the minimum measured shaping needed for stability or disproportionate near-closed response; do not substitute an arbitrary soft pedal map for the requested directness.
- **Throttle Max Opening (`0x09868`), Lowest Ceiling (`0x09866`), QH0 Flow Ceiling (`0x10AC4`), P0101 Rationality (`0x10AF4`/`0x10B14`):** Preserve accurate requested-versus-actual throttle and airflow modeling through the `7,000 RPM` soft throttle-limiter region, with the `7,100 RPM` hard limit as independent backup. Do not command unrestricted WOT through the soft threshold, arbitrarily raise ceilings by a fixed percentage, or suppress P0101/P2101 to mask a model mismatch. Calibrate these dependencies from measured M4R-manifold / pod-intake behavior while retaining ETC plausibility and fault protection.

### 3.3 Rev-Hang Elimination & Single-Mass Flywheel Idle Stability
- **Off-Throttle ISC / Dashpot (`0x0EB30`, `0x100BE` / `0x12A0E` Base Opening Area, `0x0EFDC` Catch-Up):** Strip out emissions-driven dashpot air hold above `1,500 RPM` for rapid decel between shifts; preserve a short `1,200–1,400 RPM` landing ramp + responsive `0x0EFDC` underspeed recovery so the light flywheel never dips or stalls on clutch-in.
- **Idle Speed Target (`0x0EDF0`, 16×1 U8):** Bump warm idle `+50 to +100 RPM` (`~750–800 RPM`) to stabilize light-flywheel idle and M4R plenum vacuum.
- **QH0 PI Torque-Follower Block (`0x09746..0x09753`, 7 U16 words):** Tuned in Flash (avoiding the `0x0974A/C/E` RAM-mirror hazard) to sharpen tip-out decel drop cleanly without low-speed driveline bucking.

### 3.4 Catless Warm-Up Spark, Misfire, Knock & DTCs
- **Remove Cat Light-Off / Warm-Up Retard (`0x09B2E` Cold Ignition, `0x0E424` `mTA5N`, `0x0F276` `mTTINJDTW`, `0x10984`):** Replace catalyst-heating spark retard with smooth mechanical warm-up timing (conservative for cold oil/bore safety, zero artificial exhaust-heating retard).
- **Light-Flywheel Misfire Desensitization (`0x0B012`, `0x0B112`, `0x0B212`, `0x0E598`, `0x0E5A8`, `0x0E64C`):** Widen high-RPM/overrun crank-velocity jitter thresholds to prevent false `P0300` codes from single-mass flywheel + LW crank pulley inertia.
- **Knock Control (`0x082E3`, `0x082E4`, `0x08E2F`, `0x14EE2`):** **Keep OEM knock detection 100% active** and un-numbed to `7,100 RPM` as the primary hardware safeguard on `90+` AKI and Ludicrous runs.
- **Catless DTC Mask (`0x1284A` SupMask):** Suppress `P0420` / rear-O2 / catalyst-monitor readiness DTCs cleanly while keeping primary Bank 1 Sensor 1 A/F, knock sensor, MAF, and ETC fault protections active.

---

## 4. Stage-2 Live Pool (`19` Descriptors / `22` Surfaces = `2,144 B` / `2,240 B` `0x8C0`)

Every slot below is **statically pre-tuned** in Flash (Page 1 = Sport) AND **RAM-mirrored** at `0xFFFF4140..0xFFFF49FF` (`0xFFFF4100` header + `0x8C0 B` mirror) for live OBD2 tuning (`SID 0xA2`) and 3-map switching.  
**`96 B` (`0x60 B`) + `13` descriptor indices (`19..31`)** remain free inside `0x8C0 B` / `32` descriptors.

| Idx | Flash Addr(s) | Label | Bytes | Page Off | `mov.l` sites | Static Pre-Tune & Live-Tune Function (Sport Design Center) |
|---:|---|---|---:|---:|---:|---|
| 0 | `0x09C2E` + `0x09DAE` *(shared)* | `warm_ignition_map_16x16_u8` | 256 | `0x000..0x0FF` | 7 *(5+2)* | Reclaims Warm Ignition budget cleanly at `@0x000`. Pre-pulled `-1.5°` safety margin on `90+` AKI; live-tuned across the usable range through `7,000 RPM`, with extension toward `7,100 RPM` only if its runtime query requires guard-boundary coverage. |
| 1 | `0x0A0F2` | `ign_advance_ceiling_8x8_u8` | 64 | `0x100..0x13F` | 1 | `ROM[0x08CD3]=0x80` gate ON; raise ceiling above target advance so `0x09C2E` isn't clamped past `4,500 RPM`. |
| 2 | `0x0A0E2` | `mbt_flame_speed_4x4_u8` | 16 | `0x140..0x14F` | 1 | MBT flame-speed compensation (`Load × RPM`) for M4R chamber efficiency & high-RPM timing polish. |
| 3 | `0x0AC12` | `ign_clamp_thresh_4x4_u8` | 16 | `0x150..0x15F` | 1 | Ignition timing clamp / trim threshold `4×4` table. |
| 4 | `0x0A342` | `vtc_intake_cam_a_8x8_u8` | 64 | `0x160..0x19F` | 1 | Intake Cam / VTC Map A (`FFFF85FB.bit7` clear); advance mid-range VE & optimize overlap past `5,000 RPM` for open header + M4R runners. |
| 5 | `0x0A382` | `vtc_intake_cam_b_8x8_u8` | 64 | `0x1A0..0x1DF` | 1 | Intake Cam / VTC Map B (`FFFF85FB.bit7` set); kept matched/coordinated with `0x0A342`. |
| 6 | `0x0FEE0` | `engine_op_curve_64x1_u16` (MAF) | 128 | `0x1E0..0x25F` | 1 | Confirmed safe (`0xFEFD/FF/00` are math constants). Dial pod intake + M4R 2.0L velocity curve so trims sit within `±3%`. |
| 7 | `0x0A552` | `fuel_comp_map_16x16_u8` | 256 | `0x260..0x35F` | 2 | Primary RPM×load open-loop multiplier; dial `12.6–12.8:1` WOT (`~12.5:1` above `5,800 RPM` for `90+` AKI thermal margin). |
| 8 | `0x0AB22` | `op_corr_map_8x8_u8` | 64 | `0x360..0x39F` | 1 | `129/130` hysteretic rich/open-loop transition contour for seamless tip-in fueling without mid-range bog. |
| 9 | `0x0A652` | `warm_fuel_enrich_4x4_u8` | 16 | `0x3A0..0x3AF` | 1 | Warm load enrichment multiplier; trim transient load fueling for M4R plenum + open header. |
| 10 | `0x0AC62` + `0x0ACA2` *(shared)* | `accel_fuel_comp_1a/1b_8x8_u8` | 64 | `0x3B0..0x3EF` | 2 *(1+1)* | Verified byte-identical pair in `f501`; shared wall-wetting transient enrichment for crisp M4R throttle snap. |
| 11 | `0x0A8A2` | `iat_comp_map_8x8_u8` | 64 | `0x3F0..0x42F` | 1 | Pod intake under-hood IAT fuel/air compensation (`8×8`). |
| 12 | `0x0F692` | `afr_target_curve_a_1x16_u16` | 32 | `0x430..0x44F` | 1 | Part/mid-load target AFR; freed from `14.7:1` cat-oscillation constraint for crisp transitional lambda (`~13.5–14.2:1`). |
| 13 | `0x09106` | `mabfcmpv_afr_clamp_u16` | 2 *(+2)* | `0x450..0x453` | 1 | `mABFCMPV` A/F target clamp; unlocks richer part-load targets from `0x0F692`. |
| 14 | `0x097F4` | `air_charge_100_load_u16` | 2 *(+2)* | `0x454..0x457` | 5 | `30914` 100% cylinder-filling load normalizer; aligns `BFS` load axis scaling with M4R + header VE. |
| 15 | `0x094EE` | `op_model_q15_gain_u16` | 2 *(+2)* | `0x458..0x45B` | 2 | `27891` Q15 air-to-load operating gain paired with `0x097F4` and `0x0FEE0`. |
| 16 | `0x0913A` | `mafhmax_upper_bound_u16` | 2 *(+2)* | `0x45C..0x45F` | 10 | `mAFHMAX` intake/MAF upper bound scalar (prevents airflow clipping at high RPM on pod + M4R + header). |
| 17 | `0x0D8D6` | `engine_op_map_16x16_u16` | 512 | `0x460..0x65F` | 1 | `mTENGMAP` primary operating torque map; softens short-gear `1,500–3,500 RPM` surge and preserves pull across `4,500 RPM` through the upper 6,000s, with calibrated soft intervention at `7,000 RPM` and hard backup at `7,100 RPM`. |
| 18 | `0x0CD56` + `0x11FC4` *(shared)* | `throttle_map_16x16_u16` | 512 | `0x660..0x85F` | 19 *(11+8)* | Target throttle opening vs. torque/RPM. Tames 1st/2nd gear jerkiness while unlocking crisp top-end response; written atomically via **one shared slot** (`0` `DTC 0x54` / `P2101` divergence). |

- **Total Mirror Footprint:** `2,144 B` (`0x860 B`) used, **`96 B` (`0x60 B`) free**, **`19 / 32` descriptors**, **`59` `mov.l` instructions (`41` unique literal pool entries)**.
- **Explicitly Excluded:** `0x09746` (`0x0974A/C/E` interior reads -> Stage 1), `0x095D6` (no live rev-limit needed -> Stage 1), `0x0D856` (`ROM[0x08B52]=0x00` inactive), `0x09B2E` (Cold Spark -> Stage 1), and `0xFFFF605E`/`0xFFFF6060` (dead EM43A ARC stubs).

---

## 5. Three-Page Flash Switcher Profiles (`0x0C39E0..0x0C5420`, `--map-count 3`)

`3 × 0x8C0 B` (`6,720 B` total, `0x0C39E0..0x0C5420`). **Page 1 is always loaded on cold boot.** Normal and Ludicrous are built strictly as content variants inside Sport's 19 descriptors with zero Stage-1 or descriptor compromises:

| Page | Mode | Role | Throttle & Torque (`0x0CD56`+`0x11FC4`, `0x0D8D6`) | Ignition & VTC (`0x09C2E`+`0x09DAE`, `0x0A0F2`, `0x0A342/82`) | Fuel & Overrun (`0x0A552`, `0x0AB22`, `0x0AC62`, `0x0F692`) |
|---:|---|---|---|---|---|
| **Page 1** *(Default)* | **Sport** | Core track & daily street tune (`90+` AKI) | Smooth, controlled `1,500–3,500 RPM` low-gear torque delivery; direct, predictable pull to the `7,000 RPM` soft throttle ceiling; `7,100 RPM` remains hard backup only | Live-tuned `90+` AKI MBT-margin ceiling; `0x0A0F2` open; VTC dialed for top-end HP | `12.6–12.8:1` WOT (`~12.5:1` past `5,800 RPM`), clean `0x0AB22`/`0x0AC62` transitions, fast DFCO engine braking |
| **Page 2** | **Normal** | Relaxed derivative (Sport toggle **OFF**) | Softer initial pedal-to-throttle ramp and stock-like low/mid torque ceiling | Conservative OEM-grade spark + milder cam overlap with `90` AKI safety headroom | Same M4R `0x0FEE0`/`0x097F4`/`0x094EE` airflow scaling; conservative AFR + clean DFCO |
| **Page 3** | **Ludicrous** | Short-term event / show-off testing (buried in Settings) | Instant maximum throttle snap & aggressive mid-to-high load demand | Near-knock-limit high-load WOT advance (`93+` AKI / careful logging strongly advised) + rows `0–1` (`2,500–6,500 RPM`) retarded `-10°` to `-20°` | Extra top-end fuel + overrun enrichment in `0x0A552`/`0x0AB22` low-load cells for decel crackles inside the stock Stage-1 DFCO delay (`0x0E788`) window |

---

## 6. Android Auto APK Integration Contract (CAN `0x7E0 -> 0x7E8`, `SID 0xA2`)

One ELM327 / CAN adapter (`ATSP6`, `ATSH7E0`, `ATCRA7E8`, `ATCAF1`, 500 kbps 11-bit) handles **live-logging, 19-descriptor live edits, and 3-map switching** simultaneously through a serialized CAN request queue:

1. **Startup Handshake & Auto-Discovery:**
   - Bundle the patcher's JSON manifest (`uprev-live-sci-port-manifest-v1`) in the APK for table geometry, endianness, and V24 physical axis/value scaling.
   - On connect, execute `A2 03` (verify `guard_ok=1` & `0xFFFF4140`), `A2 03 01` (verify `0x13` = `19` descriptors, `0x08C0` page, `0x03` maps), `A2 05` (read active map `1..3`), `A2 06 01..03` (verify page CRCs), and `A2 07 00..12` (verify all 19 descriptor offsets/lengths).
2. **Low-Latency Single-Frame Live Editing (`A2 01` / `A2 02`):**
   - Requests address 24-bit byte offsets (`0..0x8BF`) relative to `0xFFFF4140` with `B1 = (width << 4) | subcmd`:
     - `1`-byte (`01`/`02`, 6 B) and `2`-byte (`11`/`12`, 7 B) frames fit inside **one single 8-byte ISO-TP CAN frame** (ideal for live cell tuning with zero FC handshake delay).
     - Reserve `4`-byte (`21`/`22`, 9 B = 2 CAN frames) for full-table bulk syncs.
   - Shared tables (`0x09C2E+0x09DAE`, `0x0AC62+0x0ACA2`, `0x0CD56+0x11FC4`) update both Flash pointers automatically from one canonical RAM slot edit.
3. **Single-Bus Arbitration (Logger + Live Edits):**
   - Maintain one strict single-in-flight transaction queue on `0x7E0`: stream OEM logging PIDs (RPM, MAF, Load/BFS, TPS/APS, Spark Advance, A/F Sensor 1, STFT/LTFT, Knock, Coolant) continuously, yielding immediately to queued `A2 01/02/04` requests.
4. **UI Exposure & `IMASK = 0xF` Map-Switch Interlock:**
   - **Main Screen:** Simple **Sport** button/toggle (`Page 1` Sport <-> `Page 2` Normal via `A2 04 01` / `A2 04 02`) + live gauges/table editor.
   - **Settings / Advanced Dialog:** Gated **Ludicrous** toggle (`A2 04 03`) with explicit thermal/octane warning.
   - **Mandatory Runtime Guard:** Because `copy_page_raw` sets `SR IMASK = 0xF` across `560` longwords (`0x8C0 B`) during `A2 04`, enforce a pre-switch PID check blocking `A2 04` unless **VSS = 0 km/h, TPS < 1%, and RPM < 1,400** (key-on or stationary idle only).
5. **RAM Snapshot Export:**
   - Because warm restarts preserve live RAM (`0xAA5555AA` guard) until a map switch or battery pull, provide an **`A2 01` full-mirror export** (`0x8C0 B`) to save road/dyno edits back into `--map-table` / `--map-page` builds for permanent Flash baking.

---

## 7. Execution Milestones & ChatGPT Audit Checklist

### Milestones
- **Milestone A — Phase 0 Patcher & Tests *(DONE)*:** Implemented `0x8C0 B` mirror / `32`-descriptor scaling, `--table 0xA+0xB:LEN`, `--profile el19a-stage2`, interior-`mov.l` guard, `--map-count 3`, and full SH-2 opcode emulator tests (`15/15` + `19/19` passing).
- **Milestone B — Pass-Through Validation Build *(NEXT)*:** Emit stock-value 3-page CAN port (`--profile el19a-stage2 --map-count 3 --transport can --can-sid 0xA2 --ram-base 0xFFFF4100`), verify `main16`/`ck_style1`/`cal16` checksums `OK`, and confirm zero-error bench CAN `A2` comms (`A2 03 01 -> E2 03 13 08 C0 01 03`).
- **Milestone C — Stage-1 + Baseline Stage-2 Flash & Street/Dyno Live Tune:** Flash Sport Stage-1 + baseline Stage-2 Pages 1–3; verify zero `P0101`/`P0300`/`P2101` faults, crisp SMF idle/decel, and `7,000/7,100` cut; then live-tune Sport (`0x0FEE0`/`0x097F4`/`0x094EE`/`0x0913A` airflow -> `0x0F692`/`0x0AB22`/`0x0A552`/`0x0AC62`/`0x0A8A2` fuel -> `0x0D8D6`/`0x0CD56` torque/throttle -> `0x0A342/82` VTC -> `0x0A0F2`/`0x09C2E`/`0x0A0E2` timing), followed by Normal & Ludicrous page derivatives.
- **Milestone D — Final Flash Bake-In & APK Integration:** Bake exported `A2 01` snapshots into Flash Pages 1–3, verify `A2 06` CRCs, and validate the Android Auto APK end-to-end.

### Open Items for ChatGPT / Worker Audit
- [x] Phase 0 shared-alias `--table` implementation, `0x8C0` / `<= 32`-descriptor scaling, `0x0FEE0` allowlist, and SH-2 emulator verification complete (`15/15` tests green).
- [ ] Audit V24 XML scaling/compu-methods for Stage-1 tables (`0x0E291`, `0x0E4BC`, `0x0E24D`, `0x0E2C1`, `0x0EB30`, `0x100BE`, `0x1284A`) and design cohesive Stage-1 Sport base edits.
- [ ] Verify bench CAN timing (`copy_page_raw` `560`-longword duration under `IMASK = 0xF` at idle / key-on) on physical `SH7058` ECU hardware prior to road switching.
