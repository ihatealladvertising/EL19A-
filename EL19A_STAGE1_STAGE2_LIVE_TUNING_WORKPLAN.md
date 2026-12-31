# EL19A (`VERSA f501` / `8CMCKRN5`) Stage-1 + Live Stage-2 Master Workplan

**Target Vehicle / ECU:** 2008 Nissan Versa 6MT (`VERSA f501.bin`, `EL19A`, FID `8CMCKRN5`, Renesas SH705822N, `1 MiB` big-endian, `LOADER80`)  
**Hardware Modifications:** Pod intake, M4R 2.0L intake manifold (mild port & polish), open header / full catless exhaust, single-mass slightly lighter flywheel, lightweight crank pulley, clutch damper delete  
**Fuel & Regulatory Baseline:** `90+` AKI pump gas for **Sport** (`91` AKI typical), zero catalytic converter, local emissions rules do not regulate ECU calibration (emissions factors excluded from calibration targets; engine knock/thermal reliability retained)  
**Primary Design Center:** **Sport** is the uncompromised design center for Stage 1 and all 15 live Stage-2 surfaces, and is the **cold-boot default page (Page 1)**  
**Status:** Authoritative project workplan for ChatGPT / worker audit and Phase 0 -> Milestone D execution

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

## 2. Phase 0 — Patcher Upgrades Required in `tools/uprev_live_sci_port.py`

1. **Shared-Alias `--table` Syntax & Address-Pinned EL19A Preset:**
   - Extend `resolve_explicit_table_specs()` to accept `0xADDR1+0xADDR2:LEN[:LABEL]`, e.g.:
     - `0x09C2E+0x09DAE:256:warm_ignition_map`
     - `0x0CD56+0x11FC4:512:throttle_map`
   - Enforce byte-equality between primary and alias payloads before merging into one canonical RAM slot (`shared_slot = True`).
   - Add an address-pinned preset (e.g., `--profile el19a-curated15`) matching verified `8CMCKRN5` addresses directly on both stock and statically pre-tuned `.bin` files.
2. **Automated Interior-Pointer Collision Guard:**
   - During `probe_mr18_port_target()` / `resolve_explicit_table_specs()`, scan `movl_sites` in `(taddr + 1 .. taddr + tlen - 1)`. Fail loudly if any interior address exists unless explicitly allowlisted as verified immediate math constants (`0x0FEE0` -> `0xFEFD/0xFEFF/0xFF00`).
3. **3-Page Map Switcher Verification (`--map-pages 3`):**
   - Lock unit/CLI/emulator coverage for `--map-pages 3` (`0x0C39A0..0x0C51A0`, `6 KiB`, `A2 03 01` reporting `03 0F 08 00 01 03`) alongside `--profile el19a-curated15`.
4. **Preserve Repository Safety Rules:**
   - Keep `VERSA f501.bin`, `CALIBRATIONS/`, `CONTROL/`, `FINDINGS/`, and `EVIDENCE/` untouched; emit patched `.bin` and JSON manifest (`uprev-live-sci-port-manifest-v1`) into a dedicated build/work directory.

---

## 3. Stage-1 Calibration Surfaces (Flash-Only Base Layer — 100% Sport-First)

These surfaces live **outside** the `0x800 B` RAM mirror. They are tuned statically in Flash **strictly for Sport** (zero compromises for stock Normal feel or emissions), and shared across all 3 switcher maps:

### 3.1 Rev Limit & Extended `7,100` RPM Axes
- **Rev Limiter (`0x095D6`, 16 B; `0x095DC` hard entry / `0x095E4` recovery):** Locked permanently in Stage 1 at **7,000 RPM soft / 7,100 RPM hard** (`~6,950 RPM` recovery hysteresis).
- **High-RPM Axis Rescaling (`7,000–7,200 RPM`):** Extend top RPM columns/breakpoints smoothly from stock `6,000–6,400 RPM` out to `7,000–7,200 RPM` across fuel, ignition, torque, and MAF rationality axes (`0x0E291`, `0x0E4BC`, `0x0E24D`, `0x0E2C1`/`0x0E2C9`, `0x0FBC8`, `0x14EDA`, `0x0FC10`), re-interpolating intermediate cells to preserve mid-range fidelity.

### 3.2 Linear 1:1 Pedal-to-Throttle & High-RPM Airflow Headroom
- **Accelerator Pedal Mapping (`0x0D456` / `0x0D656` + mirrors `0x121C4` / `0x123C4`):** Linear `1:1` pedal travel vs. requested torque/throttle across gear ratios without upper-RPM OEM flattening. Smooth initial `0–10%` tip-in transition only as needed for single-mass flywheel + clutch damper delete drivability.
- **Throttle Max Opening (`0x09868`), Lowest Ceiling (`0x09866`), QH0 Flow Ceiling (`0x10AC4`), P0101 Rationality (`0x10AF4`/`0x10B14`):** Ensure true `100%` WOT blade opening to `7,100 RPM`; raise `0x10AC4` and `0x10AF4`/`0x10B14` high-RPM throttle-load ceilings (`+15–25%` above `4,000 RPM`) so M4R manifold + pod intake never trip false `P0101` limp mode.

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

## 4. Stage-2 Live Pool (`15` Descriptors / `17` Surfaces = `1,880 B` / `2,048 B`)

Every slot below is **statically pre-tuned** in Flash (Page 1 = Sport) AND **RAM-mirrored** at `0xFFFF4140..0xFFFF493F` (`0xFFFF4100` header + `0x800 B` mirror) for live OBD2 tuning (`SID 0xA2`) and 3-map switching.  
**`168 B` + `1` descriptor slot (`#15`, index `0..14` used, `15` free)** remain strictly reserved for Sport dyno discovery.

| Idx | Flash Addr(s) | Label | Bytes | Page Off | `mov.l` | Static Pre-Tune & Live-Tune Function (Sport Design Center) |
|---:|---|---|---:|---:|---:|---|
| 0 | `0x09C2E` + `0x09DAE` *(shared)* | `warm_ignition_map` (16×16 U8) | 256 | `0x000..0x0FF` | 7 *(5+2)* | Reclaims Warm Ignition budget cleanly at `@0x000` (zero EM43A ARC stubs). Pre-pulled `-1.5°` safety margin on `90+` AKI; live-tuned `3,500–7,100 RPM` to knock-free MBT margin. |
| 1 | `0x0A0F2` | `ign_ceil_map` (8×8 U8) | 64 | `0x100..0x13F` | 1 | `ROM[0x08CD3]=0x80` confirms gate ON; raise above target advance so `0x09C2E` isn't clamped past `4,500 RPM`. |
| 2 | `0x0FEE0` | `engine_op_curve_64x1_u16` (MAF) | 128 | `0x140..0x1BF` | 1 | Confirmed safe (`0xFEFD/FF/00` are math constants). Dial pod intake + M4R 2.0L velocity curve so trims sit within `±3%`. |
| 3 | `0x0A552` | `fuel_comp_map_16x16_u8` | 256 | `0x1C0..0x2BF` | 2 | Primary RPM×load open-loop multiplier; dial `12.6–12.8:1` WOT (`~12.5:1` above `5,800 RPM` for `90+` AKI thermal margin). |
| 4 | `0x0AB22` | `op_corr_map_8x8_u8` | 64 | `0x2C0..0x2FF` | 1 | `129/130` hysteretic rich/open-loop transition contour for seamless tip-in fueling without mid-range bog. |
| 5 | `0x0A652` | `warm_fuel_enrich_4x4_u8` | 16 | `0x300..0x30F` | 1 | Warm load enrichment multiplier; trim transient acceleration fuel for large M4R plenum + open header. |
| 6 | `0x09B1E` | `hi_ect_fuel_weight_4x4_u8` | 16 | `0x310..0x31F` | 1 | High-ECT enrichment blend weight for hot track sessions. |
| 7 | `0x0EA90` | `mTKHTTW1` (8×1 U8 ECT comp) | 8 | `0x320..0x327` | 1 | Coolant-temp component protection fueling curve during back-to-back pulls. |
| 8 | `0x0F692` | `af_target_curve_a` (16×1 U16) | 32 | `0x328..0x347` | 1 | Part/mid-load target AFR (`0` interior `mov.l` hits); freed from `14.7:1` cat-oscillation constraint for crisp transitional lambda (`~13.5–14.2:1`). |
| 9 | `0x09106` | `mABFCMPV` (U16 A/F clamp) | 2 *(+2)* | `0x348..0x34B` | 1 | A/F target clamp; unlocks richer part-load targets from `0x0F692`. |
| 10 | `0x0910C` | `af_hi_egt_thresh` (U16) | 2 *(+2)* | `0x34C..0x34F` | 1 | Repurposed from cat over-temp protection to exhaust-valve/piston thermal guard (`5,800–7,100 RPM`). |
| 11 | `0x097F4` | `load_norm_100pct` (U16 `30914`) | 2 *(+2)* | `0x350..0x353` | 5 | 100% cylinder-filling load normalizer; aligns `BFS` load axis scaling with M4R + header VE. |
| 12 | `0x094EE` | `op_gain_q15` (U16 `27891`) | 2 *(+2)* | `0x354..0x357` | 2 | Q15 air-to-load operating gain paired with `0x097F4` and `0x0FEE0`. |
| 13 | `0x0D8D6` | `mTENGMAP` (16×16 U16) | 512 | `0x358..0x557` | 1 | Primary operating torque map; softens over-torquey short-gear `1,500–3,500 RPM` hit and expands `4,500–7,100 RPM` top-end breathing. |
| 14 | `0x0CD56` + `0x11FC4` *(paired)* | `throttle_map_16x16_u16` | 512 | `0x558..0x757` | 19 *(11+8)* | Target throttle opening vs. torque/RPM. Tames 1st/2nd gear jerkiness while unlocking crisp top-end response; written atomically via **one shared slot** (`0` `DTC 0x54` / `P2101` divergence). |

- **Total Mirror Footprint:** `1,880 B` (`0x758 B`) used, **`168 B` free**, **`15 / 16` descriptors**, **`42` `mov.l` sites** (`+1` spare descriptor reserved strictly for Sport).
- **Explicitly Excluded:** `0x09746` (`0x0974A/C/E` interior reads -> Stage 1), `0x095D6` (no live rev-limit needed -> Stage 1), `0x0D856` (`ROM[0x08B52]=0x00` inactive), `0x09B2E` (Cold Spark -> Stage 1), `0x0C756`/`0x0CB56` (unproven VTC phase + `512 B` footprint), and `0xFFFF605E`/`0xFFFF6060` (dead EM43A ARC stubs).

---

## 5. Three-Page Flash Switcher Profiles (`0x0C39A0..0x0C51A0`, `--map-pages 3`)

`3 × 0x800 B` (`6 KiB` total, saving `4 KiB` of tail flash). **Page 1 is always loaded on cold boot.** Normal and Ludicrous are built strictly as content variants inside Sport's 15 tables with zero Stage-1 or descriptor compromises:

| Page | Mode | Role | Throttle & Torque (`0x0CD56`+`0x11FC4`, `0x0D8D6`) | Ignition (`0x09C2E`+`0x09DAE`, `0x0A0F2`) | Fuel & Overrun (`0x0A552`, `0x0AB22`, `0x0F692`) |
|---:|---|---|---|---|---|
| **Page 1** *(Default)* | **Sport** | Core track & daily street tune (`90+` AKI) | Smooth, controlled `1,500–3,500 RPM` low-gear torque delivery; unrestricted linear pull to `7,100 RPM` | Live-tuned `90+` AKI MBT-margin ceiling; `0x0A0F2` open | `12.6–12.8:1` WOT (`~12.5:1` past `5,800 RPM`), clean `0x0AB22` transitions, fast DFCO engine braking |
| **Page 2** | **Normal** | Relaxed derivative (Sport toggle **OFF**) | Softer initial pedal-to-throttle ramp and stock-like low/mid torque ceiling | Conservative OEM-grade spark with `90` AKI safety headroom | Same M4R `0x0FEE0`/`0x097F4`/`0x094EE` airflow scaling; conservative AFR + clean DFCO |
| **Page 3** | **Ludicrous** | Short-term event / show-off testing (buried in Settings) | Instant maximum throttle snap & aggressive mid-to-high load demand | Near-knock-limit high-load WOT advance (`93+` AKI / careful logging strongly advised) + rows `0–1` (`2,500–6,500 RPM`) retarded `-10°` to `-20°` | Extra top-end fuel + slight overrun enrichment in `0x0A552`/`0x0AB22` low-load cells for decel crackles inside the stock Stage-1 DFCO delay (`0x0E788`) window |

---

## 6. Android Auto APK Integration Contract (CAN `0x7E0 -> 0x7E8`, `SID 0xA2`)

One ELM327 / CAN adapter (`ATSP6`, `ATSH7E0`, `ATCRA7E8`, `ATCAF1`, 500 kbps 11-bit) handles **live-logging, 15-table edits, and 3-map switching** simultaneously through a serialized CAN request queue:

1. **Startup Handshake & Auto-Discovery:**
   - Bundle the patcher's JSON manifest (`uprev-live-sci-port-manifest-v1`) in the APK for table geometry, endianness, and V24 physical axis/value scaling.
   - On connect, execute `A2 03` (verify `guard_ok=1` & `0xFFFF4140`), `A2 03 01` (verify `0x0F` descriptors, `0x0800` page, `0x03` maps), `A2 05` (read active map `1..3`), `A2 06 01..03` (verify page CRCs), and `A2 07 00..0E` (verify offset/length parity).
2. **Low-Latency Single-Frame Live Editing (`A2 01` / `A2 02`):**
   - Requests address 24-bit byte offsets (`0..0x7FF`) relative to `0xFFFF4140` with `B1 = (width << 4) | subcmd`:
     - `1`-byte (`01`/`02`, 6 B) and `2`-byte (`11`/`12`, 7 B) frames fit inside **one single 8-byte ISO-TP CAN frame** (ideal for live cell tuning with zero FC handshake delay).
     - Reserve `4`-byte (`21`/`22`, 9 B = 2 CAN frames) for full-table bulk syncs.
   - Shared tables (`0x09C2E+0x09DAE`, `0x0CD56+0x11FC4`) update both Flash pointers automatically from one canonical RAM slot edit.
3. **Single-Bus Arbitration (Logger + Live Edits):**
   - Maintain one strict single-in-flight transaction queue on `0x7E0`: stream OEM logging PIDs (RPM, MAF, Load/BFS, TPS/APS, Spark Advance, A/F Sensor 1, STFT/LTFT, Knock, Coolant) continuously, yielding immediately to queued `A2 01/02/04` requests.
4. **UI Exposure & `IMASK = 0xF` Map-Switch Interlock:**
   - **Main Screen:** Simple **Sport** button/toggle (`Page 1` Sport <-> `Page 2` Normal via `A2 04 01` / `A2 04 02`) + live gauges/table editor.
   - **Settings / Advanced Dialog:** Gated **Ludicrous** toggle (`A2 04 03`) with explicit thermal/octane warning.
   - **Mandatory Runtime Guard:** Because `copy_page_raw` sets `SR IMASK = 0xF` across `512` longwords during `A2 04`, enforce a pre-switch PID check blocking `A2 04` unless **VSS = 0 km/h, TPS < 1%, and RPM < 1,400** (key-on or stationary idle only).
5. **RAM Snapshot Export:**
   - Because warm restarts preserve live RAM (`0xAA5555AA` guard) until a map switch or battery pull, provide an **`A2 01` full-mirror export** to save road/dyno edits back into `--map-table` / `--map-page` builds for permanent Flash baking.

---

## 7. Execution Milestones & ChatGPT Audit Checklist

### Milestones
- **Milestone A — Phase 0 Patcher & Tests:** Implement `--table 0xA+0xB:LEN:label`, `--profile el19a-curated15`, interior-`mov.l` guard, and `--map-pages 3` tests in `tools/uprev_live_sci_port.py` / `tools/test_uprev_live_sci_port.py`.
- **Milestone B — Pass-Through Validation Build:** Emit stock-value 3-page CAN port (`--ram-base 0xFFFF4100 --map-pages 3`), verify SH-2 emulator (`cold/warm boot`, `A2 03..07`, `0xAA5555AA`), verify `main16`/`ck_style1`/`cal16` checksums `OK`, and confirm zero-error bench CAN `A2` comms.
- **Milestone C — Stage-1 + Baseline Stage-2 Flash & Street/Dyno Live Tune:** Flash Sport Stage-1 + conservative Stage-2 Pages 1–3; verify zero `P0101`/`P0300`/`P2101` faults, crisp SMF idle/decel, and `7,000/7,100` cut; then live-tune Sport (`0x0FEE0`/`0x097F4`/`0x094EE` airflow -> `0x0F692`/`0x0AB22`/`0x0A552` fuel -> `0x0D8D6`/`0x0CD56` torque/throttle -> `0x0A0F2`/`0x09C2E` timing), followed by Normal & Ludicrous page derivatives.
- **Milestone D — Final Flash Bake-In & APK Integration:** Bake exported `A2 01` snapshots into Flash Pages 1–3, verify `A2 06` CRCs, and validate the Android Auto APK end-to-end.

### Open Items for ChatGPT / Worker Audit
- [ ] Confirm Phase 0 shared-alias `--table` implementation and `0x0FEE0` math-constant allowlist inside the interior-`mov.l` collision scanner.
- [ ] Audit V24 XML scaling/compu-methods for Stage-1 tables (`0x0E291`, `0x0E4BC`, `0x0E24D`, `0x0E2C1`, `0x0EB30`, `0x100BE`, `0x1284A`) before generating static binary edits.
- [ ] Verify bench CAN timing (`copy_page_raw` duration under `IMASK = 0xF` at idle / key-on) on physical `SH7058` ECU hardware prior to road switching.
