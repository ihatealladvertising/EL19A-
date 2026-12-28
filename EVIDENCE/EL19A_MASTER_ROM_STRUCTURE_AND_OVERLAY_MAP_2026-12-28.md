# EL19A Master ROM Structure & Multi-Source Overlay Map — 2026-12-28

**Status:** Broad ROM structure analysis **CLOSED** (structural cartography complete across `[0x020404, 0x0C2CC8)`).  
**Target:** Nissan VERSA `f501.bin` / FID `8CMCKRN5` / SH705822N / 1 MiB big-endian.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**XML Overlay:** `CALIBRATIONS/EL19A_8CMCKRN5_curated_v24.preview.xml` (`545` non-axis tables).

> **Provenance Rule:** Only direct SH-2 instruction/byte evidence on `VERSA f501.bin` is **TARGET-PROVEN**. Same-architecture A2L/XDF/XML labels are **`[SH7058-CONSENSUS]` / `[P]`** hypotheses, and Nissan patents / UpRev tuning guides are **conceptual architecture only** — never address or scaling proof.

---

## 1. Complete Z01–Z22 Map + V24 XML Overlay Density

Literal-pool `.data.l` scan across every zone matched against all `545` non-axis tables in `EL19A_8CMCKRN5_curated_v24.preview.xml`:

| Zone | Range `[start, end)` | Size | XML Refs | `[P]` | `mXXX` | Primary Function / Structural Confidence |
|---|---|---:|---:|---:|---:|---|
| Z01 | `020404–021A9C` | 5,784 B | 1 | 1 | 0 | Interrupt/task dispatch, 122-entry callback loop, ATU31 62-entry group (`HIGH`) |
| Z02 | `021A9C–025D36` | 17,050 B | 0 | 0 | 0 | Snapshot caller (`sub_20DCE`), shared lookup helpers (`sub_22AB8..22EFC`), `sub_223FC` (`>> 7`) (`HIGH`) |
| Z03 | `025D36–02A000` | 17,098 B | 18 | 4 | 3 | Timer capture/compare, `DCNT8A–D` 4-ch scheduler (`MEDIUM_HIGH`) |
| Z04 | `02A000–031DAA` | 32,170 B | 2 | 1 | 0 | ADC acquisition, SCI1 RX/TX/TEI, diagnostic request dispatch (`MEDIUM`) |
| Z05 | `031DAA–036A26` | 19,580 B | 15 | 3 | 3 | DTC/status record readers; tail initiates `0x0FEE0` lookup (`HIGH`) |
| Z06 | `036A26–03B2B0` | 18,570 B | 38 | 10 | 11 | Airflow/throttle conditioning, VTC `0x0A342/0x0A382` (`FFFF85FB.bit7` @ `0x37BE0`) (`MEDIUM_HIGH`) |
| Z07 | `03B2B0–040000` | 19,792 B | 27 | 6 | 1 | Knock scalars, idle/start-up coolant, `0x0EE08/0x0EE28` (`sub_22E10` @ `0x3BE90`) (`MEDIUM`) |
| Z08 | `040000–04A784` | 42,884 B | **139** | 52 | 33 | **Ignition timing core**: `0x0A0F2` (`FFFF1E68.bit7`), `FFFF1992` (`FFFF1E55.bit7`), `FFFF8566`/`FFFF85DF` (`MEDIUM_HIGH`) |
| Z09 | `04A784–04B498` | 3,348 B | 9 | 1 | 0 | 4-ch fuel duration & timer handoff (`HIGH`) |
| Z10 | `04B498–052B6E` | 30,422 B | **46** | 11 | 9 | Load/ECT/AFR/cranking, `0x0AC12*0x0F0FE*4` (`sub_4B5B0`→`sub_50888`), **injector latency `0x08578/0x08E64`** (`MEDIUM_HIGH`) |
| Z11 | `052B6E–05D2AC` | 42,814 B | **62** | 10 | 3 | Per-ch fuel shaping, `sub_55518` (`0x14EE2`/`0x14EDA`), `sub_55F66` (`0x0E9AC`), `sub_59B50` (`FFFF85DF`) (`MEDIUM`) |
| Z12 | `05D2AC–05FA70` | 10,180 B | 1 | 0 | 0 | SCI2 helpers & timer/event service; calls Z13 (`MEDIUM`) |
| Z13 | `05FA70–0644B2` | 19,010 B | 10 | 1 | 0 | `sub_5FA70`: refs `0x09796` (min PW floor), `0x0EEDE` (possible VTC), `0x1031C` (pedal blend 0), 7 raw/const 2D curves (`MEDIUM` struct / `LOW` phys) |
| Z14 | `0644B2–070000` | 47,950 B | **93** | 18 | 23 | **ETC/APS/QH0/Pedal/Torque core**: `0x0F3D6` (`FFFF99E7.bit3`), `0x10954` (`ROM[0x08405].bit0`), `0x0C3D6` (`MEDIUM_HIGH`) |
| Z15 | `070000–080000` | 65,536 B | **40** | 20 | 13 | Central DTC writer `sub_71F74`, MAF/misfire (`0x0B012/0x0B112/0x0B212` @ `0x77C90`), fuel-trim monitors (`HIGH` DTC mech) |
| Z16 | `080000–090000` | 65,536 B | 17 | 7 | 4 | VSS/OSS, ROM/EEPROM integrity, cam/CKP/CMP, A/F monitors (`MEDIUM_HIGH`) |
| Z17 | `090000–0AE670` | 124,528 B | **64** | 19 | 8 | 9 monitor districts + 3 live-code gaps (see §3 below) (`MEDIUM_HIGH` struct) |
| Z18 | `0AE670–0AFB1A` | 5,290 B | 5 | 5 | 0 | Periodic callback & Ch-7 `BFR7B` state/output route (`MEDIUM`) |
| Z19 | `0AFB1A–0AFE5A` | 832 B | 0 | 0 | 0 | HCAN1 overrun ISR & mailbox maintenance (`MEDIUM_HIGH`) |
| Z20 | `0AFE5A–0B437E` | 17,700 B | 1 | 0 | 0 | Service-record dispatcher & HCAN1 TX priority (`MEDIUM_HIGH`) |
| Z21 | `0B437E–0B5818` | 5,274 B | 0 | 0 | 0 | HCAN1 RX ISR, `sub_B437E` ISO-TP parser, **`0x165F0/0x16630` 23-SID map** (`HIGH`) |
| Z22 | `0B5818–0C2CC8` | 54,448 B | 11 | 2 | 0 | OBD Mode `0x01` / Mode `$06` reporting builders (`MEDIUM_HIGH`) |

---

## 2. Multi-Source Overlay Matrix (A2L / XDF / XML / Patents)

| Subsystem | EL19A Target Proof (`VERSA f501.bin`) | XML / A2L / XDF Analogues (`[P]` / Reference Only) | Nissan Patent / Tuning Guide Context (Conceptual Only) |
|---|---|---|---|
| **Lookup Engine** | `sub_22AB8` (8×8 impl), `sub_22CB8` (16×16, Y×4, 7-bit + bit7 P00 flag), `sub_22DF8`/`sub_22E10` (8/16-pt impl, clamp `224`/`240`, sign-ext quirk), `sub_22EFC` (8-pt expl), `sub_223FC` (signed `>> 7`) | Verified in `tools/reader_trace_helper_profiles.py` (`13/13` tests OK) | Standard SH7058 Hitachi fixed-point bilinear/linear interpolation primitives |
| **Fuel & Injector** | `sub_50088`: `U16[FFFF1D6E] = clamp((((175 - U8[FFFF852A]) * U8[0x08578=92]) >> 7) + U8[0x08E64=75], 0, 65535)` (`175=14.0 V` @ 0.08 V/LSB); `0x09796` min PW floor in Z13 | `mTMKTW` (`0x0DE5E`), `0x092F2` target AFR, `0x09272` high-ECT enrich, `0x0FEE0` 64-pt conditioning curve; **fixed `>> 6` → `>> 7` in V24 XML** | MAF + `KCONST` + pulsewidth model (no standalone VE table expected) |
| **Ignition & Timing** | `0x0A0F2` gated by `ROM[0x08CD3].bit7=1` & `FFFF1E68.bit7`; `FFFF1992` zero-seed latch `FFFF1E55.bit7`; `0x0AC12 * 0x0F0FE * 4` cold-weighted clamp `[90..110]<<8` around `0x6400` in `sub_50888` | `0x09B2E`/`0x09C2E`/`0x09DAE` 16×16 trims (`sub_22CB8` bit-7 corner flag); `0x0A0E2` 4×4 MBT flame-speed analogue; `p_659_r19e1.a2l` / `64811000p2_m.a2l` ignition vocabulary | Model/blend/correction coordinator rather than a single absolute RPM×Load base spark map; PID `$0E`/`FFFF85CB` gives diagnostic degree-BTDC command coordinate |
| **Knock vs. Misfire** | `0x0B012/0x0B112/0x0B212` (`sub_22DA8` @ `0x77C90`, `GBR+0xFC.bit1`) feed rolling roughness histories (`FFFF2870/2871`); `0x14EE2` (`0x14EDA=[0,24,48,72,96,120,144,240]`, **fixed `168`→`240`**) → `FFFF8ACA`, **not** joined to `sub_55F66`/`FFFF8566` | `19BE2A.xdf` `0xB191/B291/B391` call B-family misfire thresholds; `RFCC_2XHK19BDF1.a2l` separates `vKNKFB`/`vKNKSL`/`vKNSCNT`; `64811000p2_m.a2l` separates `mDRET`/`mDADV` | UpRev/Nissan patents distinguish frequency-band knock detection, accepted-event counters, learned retard accumulation, and sensor-fault circuit DTCs (P0327/P0328 on AN26) |
| **VTC / Intake Cam** | `0x0A342/0x0A382` gated by `FFFF85FB.bit7` (`0x37BE0` via `sub_22C38`); `0x0EEDE` referenced in Z13 (`sub_5FA70`); Ch-7 `BFR7B` in Z18 | Provisional PID P-gain surfaces; full cam-target setpoint & phaser duty mapping still open (`WO90375`) | Closed-loop cam-angle error → solenoid duty model |
| **ETC / Idle / Torque** | `0x0F3D6` (`FFFF99E7.bit3`, `sub_22EFC` × 13); `0x0EE08/0x0EE28` (`sub_22E10` + fixed `0x80`); `0x10954` (`ROM[0x08405].bit0`, `sub_22F80`); `0x0C3D6` Q15 pedal blend weight; `0x0C0D6` used in Z17 Gap 2 | `mTTGADNV`/`mTTQH0ST` flow potential curves; `mMRDRTQSP?` (`0x0C0D6`); `0x0F0B2` (`mTSENNRPM` patent/crosswalk in `EL19A_0F0B2_APS_TPS_LIMP_HOME_CROSSWALK_AND_PATENT_CONTEXT_2026-12-27.md`) | Torque-demand → target throttle-area (QH0) → opening angle pipeline; `0x0F3D6/0x0F3DE` upper limits are opening schedules, not proven slew-rate limits |
| **Diag / ISO-TP / Transport** | `sub_B437E` PCI dispatch; `ROM[0x165F0/0x16630]` maps **23 registered SIDs**; `0x11`, `0x34`, `0x36`, `0x37` → `0xFF` (NRC `0x11`); `WO90382`: no app caller/staging path to `0x4B34` | `tools/f501_flash_modules` (`138/138` offline tests passed on OpenJDK 25.0.5) keeps write/erase SIDs fail-closed | Separate application ISO-TP dispatcher from bootloader/external programming transport |

---

## 3. Z17 Gaps — Closed as Live Executable Code

- **Gap 1 (`0x0A4E30–0x0A5090`, 608 B):** District 5 continuation (`0xA0690`, `0x84A9/84AA`, `0x9264/9266`, `FFFF1054`, `FFFF2150`).
- **Gap 2 (`0x0A8E00–0x0A9700`, 2,304 B):** **Torque/DTC-eligibility monitor routine** — directly references **`0x0C0D6`** (`mMRDRTQSP?`), **`0x12844`** (84-byte SupMask vector), **`0x0928A`** (3-counter thresholds), and `0x0EBC0`, plus 15 other ROM constants/curves.
- **Gap 3 (`0x0AB050–0x0ABD58`, 3,336 B):** Half-ROM `0x80000` boundary / alternating-bit pattern routine (`0x00015554`, `0xFFFF5556`, `0xFFFFAAAA`, `0x0007FFFF`, `0x00080000`).

---

## 4. Remaining Focused Engineering Frontiers (Post-Cartography)

With broad ROM structure closed, future work should be **targeted calibration refinement** rather than broad scanning:
1. **VVT / intake-cam control** (`WO90375`): identify cam setpoint, error, and phaser command linkage around `0x0A342/0x0A382`, `0x0EEDE`, and Z18 `BFR7B`.
2. **Physical unit closure** on the few high-value `[P]` curves/scalars: injector tick-to-ms period (`0x08578/0x08E64`), `0x10954` / `0x0C0D6` torque Nm scaling, and `0x0FEE0` MAF voltage-to-airflow transfer.
3. **Runtime producers** for the two remaining timing flags/bytes: `FFFF1E68.bit7` (`0x0A0F2` gate) and `FFFF8566` (timing accumulator / `sub_43CA0`).
