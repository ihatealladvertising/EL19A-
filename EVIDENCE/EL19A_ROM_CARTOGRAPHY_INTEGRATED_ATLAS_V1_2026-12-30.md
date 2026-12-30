# EL19A Integrated ROM Cartography — V1

**Date:** 2026-12-30  
**Disposition:** RECORD_ONLY; additive consolidation of the 2026-12-29 archive and later target evidence already on `main`.  
**Target:** Nissan VERSA `VERSA f501.bin`, 1 MiB, FID `8CMCKRN5`, SH7058 / SH705822N.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Source archive:** root `rom cartography.zip`, blob SHA `03b91a4a9bebaea11ea0f722412a8bd485ad25ea`, 122,937 bytes, 93 entries.

## 1. Atlas model

Keep three map dimensions distinct: **physical regions R01–R31** (byte neighborhoods and object pools), **functional zones Z01–Z22** (execution/service organization), and **logical pathways** (ROM object → reader/query → transform/branch → RAM state → consumer/endpoint). Physical proximity, callback reachability, table shape or donor vocabulary alone does not establish functional ownership or physical units. The established 22 main-application boundaries are unchanged.

## 2. Physical regions R01–R31

| Region | Span / anchor | Classification | Caveat |
|---|---|---|---|
| R01 | `0x000000–0x000400` | Vector table; startup begins at 0x000400 | Outer boundary pending |
| R02 | `0x000400–0x002C00 observed` | Startup continuation/helper/initialization/validation | Outer boundary and 0x2C00 transition pending |
| R03 | `0x005C94–0x005FE0` | Erased 0xFF gap | No active object demonstrated |
| R04 | `0x005FE0–0x006000` | 32-byte active island | Semantics open |
| R05 | `0x006000–0x006EFE` | Erased 0xFF gap | No active payload |
| R06 | `0x006EFE–0x006F2E` | Secondary FID/metadata record | Not calibration |
| R07 | `0x006F2E–0x008000` | Erased 0xFF gap | No active payload |
| R08 | `0x008000–0x008080` | Short erased block | No function assigned |
| R09 | `0x008080–0x008100` | Repeated 0xEE island | Meaning open |
| R10 | `0x008100–0x008200` | Erased pre-calibration block | — |
| R11 | `0x008200–0x009B00` | Checksum/header, identity/configuration and scalar/control pool | Mixed object roles |
| R12 | `0x009B00–0x01135A` | Main calibration and operational lookup bank | Calibration, axes and support mixed |
| R13 | `0x01135A–0x0119C4` | Pointer-referenced DTC descriptor payloads | Diagnostic data by default |
| R14 | `0x0119C4–0x012E38` | Mirror/trustful calibration bank | Per-object semantics |
| R15 | `0x012E38–0x012E44` | DTC array prefix fragment | Preserve boundary |
| R16 | `0x012E44–0x013780` | 197 x 12-byte DTC record array | Diagnostic state |
| R17 | `0x013780–0x013A98` | 198-entry DTC descriptor pointer index | Points into R13 |
| R18 | `0x013A98–0x013E94` | ECU identity/pointer directory | FID/database/processor metadata |
| R19 | `0x013E94–0x0144B0` | Consult Mode 22 CID descriptor directory | 259 rows across 391 slots |
| R20 | `0x0144B0–0x0150A0` | CID-like records/copy buffers/service curves | Mixed diagnostic/operational |
| R21 | `0x0150A0–0x0154E0` | Runtime extrema pointer lists | 16 UBYTE-min, 16 UWORD-max, 9 UWORD-min |
| R22 | `0x0154E0–0x016678` | Mixed lookup islands/protocol fragments | CAN/OBD and unresolved islands |
| R23 | `0x016678–0x016CD0` | Mode 06 descriptor/index family | 43 rows, 0x20 stride |
| R24 | `0x016CD0–0x017118` | Static initialization/copy-source district | dword_16CD0 feeds FFFFB61C |
| R25 | `0x017118–0x020000` | Erased gap | — |
| R26 | `0x020000–0x0203A4` | Alternate VBR vector table | Runtime/interrupt entries |
| R27 | `0x0203A4–0x020404` | Default-handler vector slots | 24 target 0x021A9C |
| R28 | `0x020404–0x021A9C` | Early interrupt/exception physical district | Address overlaps Z01 |
| R29 | `0x021A9C–0x0C2CC8` | Main runtime/application envelope | Contains Z02–Z22 |
| R30 | `0x0C2CC8–0x0FFF80` | Erased upper-ROM tail | No active payload |
| R31 | `0x0FFF80–0x100000` | 128-byte trailer candidate | Five non-FF bytes; role unresolved |

R11/R12 are the central calibration district, but R12 mixes calibration payloads, explicit axes, query-index/derived curves, ADC/operational support and residuals. R13/R17 are pointer-linked diagnostic structures; R14 is a distinct mirror/trustful bank. R15–R24 form a multi-schema diagnostic/service/reporting district. R26–R29 span the runtime transition/application envelope. R28 physically overlaps Z01 by address; those are different map dimensions. R30/R31 are tail/fill/trailer neighborhoods, not missing application code by default.

## 3. Functional zones Z01–Z22

| Zone | Span | Best-supported role | Confidence |
|---|---|---|---|
| Z01 | `0x020404–0x021A9C` | Interrupt/task dispatch; 122 periodic callbacks + separate 62-entry ATU31 task group | HIGH |
| Z02 | `0x021A9C–0x025D36` | Interrupt-side coordination, snapshot/state preparation, shared lookup callers and predicates | HIGH |
| Z03 | `0x025D36–0x02A000` | Timer capture/compare, event scheduling, four-channel DCNT8A–D scheduler | MEDIUM_HIGH |
| Z04 | `0x02A000–0x031DAA` | ATU31 timer island, shared ADC helper, SCI1 transport, request dispatch and diagnostic handoff | MEDIUM_HIGH |
| Z05 | `0x031DAA–0x036A26` | Diagnostic/status readers and response assembly; 0x0FEE0 bridge into Z06 | HIGH structure |
| Z06 | `0x036A26–0x03B2B0` | ADC-derived airflow/throttle conditioning, transfer curve, lag and feedback state | MEDIUM_HIGH |
| Z07 | `0x03B2B0–0x040000` | Knock-control state, idle/start-up coolant curves and idle-air feedback | MEDIUM |
| Z08 | `0x040000–0x04A784` | Ignition map selection, correction/limit composition and Timer11 preparation | HIGH function |
| Z09 | `0x04A784–0x04B498` | Four-channel fuel duration and timer handoff | HIGH |
| Z10 | `0x04B498–0x052B6E` | Load/coolant shaping, enrichment, cranking fade and injector latency | HIGH structure |
| Z11 | `0x052B6E–0x05D2AC` | Per-channel fuel baseline/delta shaping and timer-facing state | HIGH structure |
| Z12 | `0x05D2AC–0x05FA70` | SCI2 transaction helpers and timer/event service | MEDIUM_HIGH |
| Z13 | `0x05FA70–0x0644B2` | Stateful calculation/lookup dispatcher centered on sub_5FA70 | MEDIUM structural |
| Z14 | `0x0644B2–0x070000` | APS/TPS, ETC torque/throttle, QH0/ADNV, gear/ASCD, pedal progressivity | MEDIUM_HIGH |
| Z15 | `0x070000–0x080000` | Shared DTC record writer and monitor families | HIGH mechanics |
| Z16 | `0x080000–0x090000` | Distributed speed, integrity, throttle, cam, overheat, cruise/CAN and A/F monitors | MEDIUM_HIGH |
| Z17 | `0x090000–0x0AE670` | Monitor districts, SCI2 sequence, ordered orchestration, DTC qualification, Mode 06 ties | MEDIUM_HIGH structural |
| Z18 | `0x0AE670–0x0AFB1A` | Channel-7 callback and output-state route | MEDIUM |
| Z19 | `0x0AFB1A–0x0AFE5A` | HCAN1 overrun/mailbox maintenance | MEDIUM_HIGH |
| Z20 | `0x0AFE5A–0x0B437E` | Service-record dispatcher and HCAN1 transmit request/priority path | HIGH mechanics |
| Z21 | `0x0B437E–0x0B5818` | HCAN1 receive/mailbox/parser and payload staging | HIGH mechanics |
| Z22 | `0x0B5818–0x0C2CC8` | Diagnostic/reporting builders, Mode 01 and Mode 06 | HIGH service role |

### Z17 internal overlay

Nine mapped districts cover **94.98%** of Z17. Preserve the three explicit unmapped gaps:
- `0x0A4E30–0x0A5090` (`0x260` bytes);
- `0x0A8E00–0x0A9700` (`0x900` bytes);
- `0x0AB050–0x0ABD58` (`0xD08` bytes).

Mapped districts:
1. `0x090000–0x0928FA`: pre-catalyst/cold-start/emissions monitor family.
2. `0x0928FA–0x094200`: catalyst MID 21 / P0420 routines.
3. `0x094200–0x098A00`: idle/knock/IAT/fuel-temperature/ECT/VSS/APP/TPS monitors.
4. `0x098A00–0x09D390`: SCI2 caller, brake-switch and integrity monitors.
5. `0x09D390–0x0A4E30`: MAP/EVAP/fuel-level/FTP routines.
6. `0x0A5090–0x0A8E00`: EVAP orchestration and thermostat P0128 routines.
7. `0x0A9700–0x0AB050`: ETC/throttle/PSP/integrity monitors.
8. `0x0ABD58–0x0AC300`: transmission monitor district.
9. `0x0AC300–0x0AE670`: accel/decel compensation, MAF scalar references and SCI2/serial diagnostic routines.

The gaps total `0x1868` bytes; mapped bytes total `0x1CE08` (118,280). This is structural coverage, not a claim that every routine has a closed physical identity.

## 4. Calibration-linked and state pathways

| Path | Class / zones | Objects and target-supported relationship | Evidence limit |
|---|---|---|---|
| CP-IGN-01 | CONTROL / Z08→Z01/Z02 | `0x09B2E/0x09C2E/0x09DAE`, axes `0x0E4AC/0x0E4BC); `loc_472DC` selects/blends maps; common interpolation stages correction through `FFFF1324/1325 → FFFF1D13 → FFFF14BC → FFFF1992 → Timer11`. | Preserve frozen map-specific MBT-relative encoding (outside knock X−64; inside knock X−192; `0x80` as separate knock/status marker). Not absolute spark degrees; final CKP-to-plug phase/dwell remains open. |
| CP-IGN-02 | CONTROL / Z08 | `0x0A0F2` query uses `FFFF85D1` and capped `2×FFFF84A4`; it bounds one `FFFF1088` component. | Not a total-advance ceiling; call/bypass gates remain distinct. |
| CP-IGN-03 | CONTROL / Z07/Z08 | Paired warm-map differential branch stages `FFFF1C79`. | Structural path remains even where stock equality removes the numerical difference. |
| CP-FUEL-01 | CONTROL / Z05→Z06 | `0x0FEE0` → conditioning state `FFFF183C/FFFF84A6` → clamp/lag (`sub_36A26`) → target/actual comparison. | **64 UWORD entries / 128 bytes**, corrected by later target audit; physical units unresolved. |
| CP-FUEL-02 | CONTROL / Z10→Z11→Z09 | `0x0EA90` high-ECT curve × `0x09B1E` 4×4 load/RPM weight → `0x09272` step limiter → `0x0950A` cap. `0x092F2` Q14 fallback and `0x09276` cranking fade are separate paths. | Do not combine enrichment, equivalence fallback and cranking fade. |
| CP-INJ-01 | CONTROL / Z10→Z11/Z09 | Battery snapshot plus `0x08578/0x08E64` creates latency word `FFFF1D6E` and bounded pulsewidth adders. | Timer-count-to-ms conversion open; latency is not enrichment. |
| CP-ETC-01 | CONTROL / Z14 | `0x0C756/0x0C956/0x0CB56/0x0CD56` torque/throttle family with paired `0x11FC4`, plus QH0 support values. | Preserve `0x0CD56/0x11FC4` relationship; true Nm/QH0 laws and motor/PWM endpoint remain open. |
| CP-ETC-02 | CONTROL / Z07/Z14 | Idle/start-up coolant and idle-air feedback cohort: `0x0EDC8/0x0EDD8/0x0EE08/0x0EE28/0x0EFC4/0x0EFDC`. | Sensor identity and units remain object-specific. |
| CP-STATE-01 | STATE / Z14→Z13 | `sub_644B2` copies `U16[r3+0x784]` to `FFFF8E22`; Z13 stages it and shifts `>>2 >>2 >>2 >>1` on a bounded branch before an eight-point `0x0EEDE` query. | Source object, physical domain, units and endpoint open. `0x0E520` and `0x0E04A` remain separate paths absent direct convergence. |
| CP-DTC-01 | MONITOR / Z15↔Z17 | Monitor state → `sub_ABD58` qualification (static masks including `0x12844`, snapshot RAM, runtime predicates) → `sub_71F74` shared Z15 writer. | Per-slot trigger/clear gates vary; writer presence is not complete gate proof. |
| CP-DIAG-01 | REPORTING / Z20→Z22 | Service descriptors, Z21 parser/payload staging, and Mode 01/06 response builders are distinct contracts. | `0x163A4/0x163A8), `0x163B0) and `0x165F0) remain separate until an index/consumer join is proved. |

### Later-main corrections carried into the imported material

- `0x0FEE0` is **64×1 UWORD / 128 bytes**, not 32×1. `sub_22E98` clamps at index 63 and reads through `0x0FF5F`; the ZIP's R12 axis/support note is stale on this count.
- `loc_379B0` writes the `0x0A552` result into `U8[FFFF18DC]`; `sub_37424` reads it and writes `FFFF84AC` at `0x375CC`. Keep `FFFF84AC` distinct from `FFFF8496/FFFF8494`.
- `0x094EE` is part of the Q15 operating-model gain branch; `0x097F4` normalizes load query position and does not directly change the base TP word.
- `0x0AB22` is a 129/130 rich-operation contour/state latch, not a continuous AFR slider. The `0x0F050` shared reference, `FFFF1C9A` producers, STFT/LTFT state and PI controller are separate stages.
- Current `main` closes PI P-side arithmetic and identifies STFT/LTFT RAM words; the loop-entry join, `FFFF860D.bit3` producer, Bank 2 update and persistent LTFT commit remain open.
- Do not replace the frozen MBT-relative ignition encoding with absolute advance or a donor-only convention.

## 5. Diagnostic and communication architecture

### DTC orchestration and persistence

`Z16/Z17 monitor state → sub_A6B30 ordered/state-gated child runner → sub_ABD58 qualification → sub_71F74 Z15 writer → DTC record`.

The writer updates the three-byte status record at `FFFFA074 + 3×slot`. The DTC atlas contains 198 slot rows; gate evidence remains divided into 11 manually confirmed trigger gates, 84 same-function candidates requiring branch review, 76 writer-bearing rows without exact fixed-mask join, and 27 rows without writer crosswalk. These are evidence-status counts, not equally established diagnoses.

### Mode $06 descriptor family

- R23 includes **43 rows** at `0x16750–0x16CAF`, with 0x20-byte stride.
- The executable reader is near `0x0BAE30`; `0x0BAE2C` and `0x0BB000` are literal/data references, not function entries.
- Row 0 at `0x16750` raw bytes:
  `01 83 0B 02 00 05 00 00 FF FF B4 1A 02 00 00 05 FF FF B4 1E 02 00 00 01 00 01 67 48 00 00 00 10`.
- This row has identifier/type fields, at least two RAM-space references (`FFFFB41A`, `FFFFB41E`) and additional descriptor words. Exact measured/limit/status/response roles remain reader-dependent.
- The older “no target row dump” package status is superseded by the later row-0 target dump **for row 0 only**. The remaining rows and row-0 field semantics are not closed.
- Mode $06 and DTC qualification are parallel consumers of monitor state. A reported limit is not automatically an engine calibration.

### HCAN1 / service transport

- **Z20 outbound:** 30 records rooted at `FFFF9A66` are walked by `sub_AFE5A`; bounded endpoint writes are `HCAN1_TXPR1_W=FFFFD820` and `HCAN1_TXPR0_W=FFFFD822`. CAN IDs, payload, peer and per-record meanings are unresolved.
- **Z21 inbound:** `INT_HCAN1_RM1` reads `FFFFD808/FFFFD840`, services mailboxes `FFFFDCC8` (30), `FFFFDCA8` (29) and `FFFFDC68` (27), then stages seven bytes into `FFFF3DBC` through pointer `0x163A8`; `FFFF3DB2/FFFF3DAC` are adjacent parser state.
- Keep `0x163A4/0x163A8` pointer-selected data separate from `0x163B0` descriptor records and `0x165F0` service lookup. Full service-code mapping, first application consumer and TX/RX pairing remain unverified.
- Z19 remains a separate HCAN1 overrun/mailbox-maintenance island.

## 6. Open discriminators

1. Recover R01/R02 outer boundaries, startup helper `0x000830), and the `0x002C00` code/data transition.
2. Identify the caller that loads R3 for the R12 direct-index quartet. X axis is `0x0FD9C); Y pointer remains caller-supplied.
3. Finish the R12 address-ordered object/gap census without absorbing operational support or diagnostic objects into calibration.
4. Close Z07→Z08/Z10 state consumers, Z10 common-to-Z11 channel boundary and Z09 timer conversion.
5. Complete A/F loop-entry/feedback joins, `FFFF860D.bit3` producer, Bank 2 STFT update and persistent LTFT commit.
6. Close injector timer-count-to-time conversion and final electrical output endpoint.
7. Trace remaining Z17 children into `sub_ABD58`; retain the three explicit gaps and slot-level gate caveats.
8. Decode Mode $06 row offsets, row-0 writers/limits/status and response placement before expanding the remaining rows.
9. Follow the first consequential reader of `FFFF3DBC/FFFF3DB2/FFFF3DAC`; resolve `0x165F0` index separately.

## 7. Preservation rules

- Keep R01–R31 physical regions separate from Z01–Z22 functional zones.
- Keep CONTROL, MONITOR and REPORTING classes distinct absent target-side proof of shared control use.
- Record geometry, axes, query transform, branch gates, arithmetic, RAM result and first consumer in one pathway.
- Preserve unknown gaps and provisional physical identities.
- Keep imported source snapshots unchanged; reconcile conflicts here rather than rewriting dated source files.
- This is an evidence/documentation update only. No ROM, disassembly/listing, calibration XML/XDF, axes/scalings, ECU state, tooling or work-order lifecycle changed.

## 8. Imported archive inventory

All 93 original ZIP entries are unpacked without edits under `ROM_CARTOGRAPHY_2026-12-29/`; the original archive remains at repository root.

- [EL19A_0EEDE_ENDPOINT_CLASSIFICATION_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_0EEDE_ENDPOINT_CLASSIFICATION_2026-12-29.md) — 2790 bytes
- [EL19A_0EEDE_ENDPOINT_CLASSIFICATION_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_0EEDE_ENDPOINT_CLASSIFICATION_2026-12-29.tsv) — 431 bytes
- [EL19A_f501_ETC_WITH_Z08_AXES_2026-12-29.xml](ROM_CARTOGRAPHY_2026-12-29/EL19A_f501_ETC_WITH_Z08_AXES_2026-12-29.xml) — 12117 bytes
- [EL19A_FIVE_TASK_AUTONOMOUS_ROM_MAPPING_PASS_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_FIVE_TASK_AUTONOMOUS_ROM_MAPPING_PASS_2026-12-29.md) — 3478 bytes
- [EL19A_FIVE_TASK_AUTONOMOUS_ROM_MAPPING_PASS_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_FIVE_TASK_AUTONOMOUS_ROM_MAPPING_PASS_2026-12-29.tsv) — 780 bytes
- [EL19A_FUEL_CHANNELIZATION_Z09_Z11_REGISTER_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_FUEL_CHANNELIZATION_Z09_Z11_REGISTER_2026-12-29.tsv) — 875 bytes
- [EL19A_FUEL_CHANNELIZATION_Z09_Z11_TRACE_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_FUEL_CHANNELIZATION_Z09_Z11_TRACE_2026-12-29.md) — 3884 bytes
- [EL19A_FUEL_CORRIDOR_Z09_Z11_PATH_REGISTER_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_FUEL_CORRIDOR_Z09_Z11_PATH_REGISTER_2026-12-29.tsv) — 1388 bytes
- [EL19A_FUEL_CORRIDOR_Z09_Z11_REFINEMENT_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_FUEL_CORRIDOR_Z09_Z11_REFINEMENT_2026-12-29.md) — 5422 bytes
- [EL19A_IGNITION_AXIS_QUERY_CONTRACT_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_IGNITION_AXIS_QUERY_CONTRACT_2026-12-29.md) — 4668 bytes
- [EL19A_IGNITION_AXIS_QUERY_CONTRACT_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_IGNITION_AXIS_QUERY_CONTRACT_2026-12-29.tsv) — 1622 bytes
- [EL19A_MODE06_DESCRIPTOR_READER_ANCHOR_TRACE_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_MODE06_DESCRIPTOR_READER_ANCHOR_TRACE_2026-12-29.md) — 1481 bytes
- [EL19A_MODE06_DESCRIPTOR_READER_ANCHOR_TRACE_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_MODE06_DESCRIPTOR_READER_ANCHOR_TRACE_2026-12-29.tsv) — 517 bytes
- [EL19A_MODE06_DESCRIPTOR_ROW_CONTRACT_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_MODE06_DESCRIPTOR_ROW_CONTRACT_2026-12-29.md) — 2669 bytes
- [EL19A_MODE06_DESCRIPTOR_ROW_CONTRACT_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_MODE06_DESCRIPTOR_ROW_CONTRACT_2026-12-29.tsv) — 831 bytes
- [EL19A_MODE06_READER_LITERAL_POOL_CORRECTION_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_MODE06_READER_LITERAL_POOL_CORRECTION_2026-12-29.md) — 1530 bytes
- [EL19A_MODE06_READER_LITERAL_POOL_CORRECTION_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_MODE06_READER_LITERAL_POOL_CORRECTION_2026-12-29.tsv) — 515 bytes
- [EL19A_MODE06_ROW_TRACE_STATUS_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_MODE06_ROW_TRACE_STATUS_2026-12-29.md) — 1552 bytes
- [EL19A_MODE06_ROW_TRACE_STATUS_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_MODE06_ROW_TRACE_STATUS_2026-12-29.tsv) — 555 bytes
- [EL19A_MODE06_ROW0_REFERENCE_SCAN_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_MODE06_ROW0_REFERENCE_SCAN_2026-12-29.md) — 1555 bytes
- [EL19A_MODE06_ROW0_REFERENCE_SCAN_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_MODE06_ROW0_REFERENCE_SCAN_2026-12-29.tsv) — 402 bytes
- [EL19A_MODE06_ROW0_TARGET_TRACE_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_MODE06_ROW0_TARGET_TRACE_2026-12-29.md) — 2348 bytes
- [EL19A_MODE06_ROW0_TARGET_TRACE_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_MODE06_ROW0_TARGET_TRACE_2026-12-29.tsv) — 808 bytes
- [EL19A_R01_PHYSICAL_NEIGHBORHOOD_ATLAS_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_R01_PHYSICAL_NEIGHBORHOOD_ATLAS_2026-12-29.md) — 2806 bytes
- [EL19A_R01_PHYSICAL_NEIGHBORHOOD_REGISTER_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_R01_PHYSICAL_NEIGHBORHOOD_REGISTER_2026-12-29.tsv) — 548 bytes
- [EL19A_R02_PHYSICAL_NEIGHBORHOOD_ATLAS_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_R02_PHYSICAL_NEIGHBORHOOD_ATLAS_2026-12-29.md) — 4553 bytes
- [EL19A_R02_PHYSICAL_NEIGHBORHOOD_REGISTER_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_R02_PHYSICAL_NEIGHBORHOOD_REGISTER_2026-12-29.tsv) — 907 bytes
- [EL19A_R03_R31_PHYSICAL_REGION_ATLAS_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_R03_R31_PHYSICAL_REGION_ATLAS_2026-12-29.md) — 7635 bytes
- [EL19A_R03_R31_PHYSICAL_REGION_REGISTER_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_R03_R31_PHYSICAL_REGION_REGISTER_2026-12-29.tsv) — 2823 bytes
- [EL19A_R11_R12_CALIBRATION_NEIGHBORHOOD_ATLAS_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_R11_R12_CALIBRATION_NEIGHBORHOOD_ATLAS_2026-12-29.md) — 4498 bytes
- [EL19A_R11_R12_CALIBRATION_NEIGHBORHOOD_REGISTER_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_R11_R12_CALIBRATION_NEIGHBORHOOD_REGISTER_2026-12-29.tsv) — 1542 bytes
- [EL19A_R12_ADDRESS_ORDERED_OBJECT_CENSUS_V1_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_R12_ADDRESS_ORDERED_OBJECT_CENSUS_V1_2026-12-29.md) — 4750 bytes
- [EL19A_R12_ADDRESS_ORDERED_OBJECT_CENSUS_V1_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_R12_ADDRESS_ORDERED_OBJECT_CENSUS_V1_2026-12-29.tsv) — 2010 bytes
- [EL19A_R12_AXIS_AND_SUPPORT_DISTRICT_DRILLDOWN_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_R12_AXIS_AND_SUPPORT_DISTRICT_DRILLDOWN_2026-12-29.md) — 4076 bytes
- [EL19A_R12_AXIS_AND_SUPPORT_DISTRICT_REGISTER_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_R12_AXIS_AND_SUPPORT_DISTRICT_REGISTER_2026-12-29.tsv) — 1449 bytes
- [EL19A_R12_DIRECT_INDEX_CALLER_CONTRACT_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_R12_DIRECT_INDEX_CALLER_CONTRACT_2026-12-29.md) — 1877 bytes
- [EL19A_R12_DIRECT_INDEX_CALLER_CONTRACT_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_R12_DIRECT_INDEX_CALLER_CONTRACT_2026-12-29.tsv) — 635 bytes
- [EL19A_R12_DIRECT_INDEX_RUNTIME_AXIS_WRITERS_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_R12_DIRECT_INDEX_RUNTIME_AXIS_WRITERS_2026-12-29.md) — 1664 bytes
- [EL19A_R12_DIRECT_INDEX_RUNTIME_AXIS_WRITERS_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_R12_DIRECT_INDEX_RUNTIME_AXIS_WRITERS_2026-12-29.tsv) — 490 bytes
- [EL19A_R12_DIRECT_INDEX_Y_AXIS_CLOSURE_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_R12_DIRECT_INDEX_Y_AXIS_CLOSURE_2026-12-29.md) — 1541 bytes
- [EL19A_R12_DIRECT_INDEX_Y_AXIS_CLOSURE_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_R12_DIRECT_INDEX_Y_AXIS_CLOSURE_2026-12-29.tsv) — 555 bytes
- [EL19A_R3_784_SOURCE_CHAIN_FOLLOWUP_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_R3_784_SOURCE_CHAIN_FOLLOWUP_2026-12-29.md) — 3235 bytes
- [EL19A_R3_784_SOURCE_CHAIN_FOLLOWUP_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_R3_784_SOURCE_CHAIN_FOLLOWUP_2026-12-29.tsv) — 887 bytes
- [EL19A_R3_784_SOURCE_CHAIN_TRACE_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_R3_784_SOURCE_CHAIN_TRACE_2026-12-29.md) — 3233 bytes
- [EL19A_R3_784_SOURCE_CHAIN_TRACE_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_R3_784_SOURCE_CHAIN_TRACE_2026-12-29.tsv) — 887 bytes
- [EL19A_REMAINING_ZONES_SYSTEMATIC_COMPLETION_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_REMAINING_ZONES_SYSTEMATIC_COMPLETION_2026-12-29.md) — 7542 bytes
- [EL19A_REMAINING_ZONES_SYSTEMATIC_COMPLETION_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_REMAINING_ZONES_SYSTEMATIC_COMPLETION_2026-12-29.tsv) — 1814 bytes
- [EL19A_ROM_CARTOGRAPHY_V3_CALIBRATION_PATHWAYS_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_ROM_CARTOGRAPHY_V3_CALIBRATION_PATHWAYS_2026-12-29.md) — 7474 bytes
- [EL19A_ROM_CARTOGRAPHY_V3_CALIBRATION_PATHWAYS_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_ROM_CARTOGRAPHY_V3_CALIBRATION_PATHWAYS_2026-12-29.tsv) — 2492 bytes
- [EL19A_ROM_MAPPING_HIGH_PAYOFF_PASS_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_ROM_MAPPING_HIGH_PAYOFF_PASS_2026-12-29.md) — 5019 bytes
- [EL19A_ROM_MAPPING_HIGH_PAYOFF_PASS_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_ROM_MAPPING_HIGH_PAYOFF_PASS_2026-12-29.tsv) — 1420 bytes
- [EL19A_Z01_WHOLE_ZONE_CARTOGRAPHY_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z01_WHOLE_ZONE_CARTOGRAPHY_2026-12-29.md) — 4110 bytes
- [EL19A_Z01_WHOLE_ZONE_REGISTER_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z01_WHOLE_ZONE_REGISTER_2026-12-29.tsv) — 1153 bytes
- [EL19A_Z02_SNAPSHOT_STATE_PREPARATION_DRILLDOWN_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z02_SNAPSHOT_STATE_PREPARATION_DRILLDOWN_2026-12-29.md) — 4549 bytes
- [EL19A_Z02_SNAPSHOT_STATE_PREPARATION_REGISTER_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z02_SNAPSHOT_STATE_PREPARATION_REGISTER_2026-12-29.tsv) — 1046 bytes
- [EL19A_Z02_WHOLE_ZONE_CARTOGRAPHY_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z02_WHOLE_ZONE_CARTOGRAPHY_2026-12-29.md) — 4746 bytes
- [EL19A_Z02_WHOLE_ZONE_REGISTER_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z02_WHOLE_ZONE_REGISTER_2026-12-29.tsv) — 1238 bytes
- [EL19A_Z03_WHOLE_ZONE_CARTOGRAPHY_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z03_WHOLE_ZONE_CARTOGRAPHY_2026-12-29.md) — 4094 bytes
- [EL19A_Z03_WHOLE_ZONE_REGISTER_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z03_WHOLE_ZONE_REGISTER_2026-12-29.tsv) — 1176 bytes
- [EL19A_Z04_ADC_SELECTOR_AND_CALLSITE_DRILLDOWN_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z04_ADC_SELECTOR_AND_CALLSITE_DRILLDOWN_2026-12-29.md) — 3669 bytes
- [EL19A_Z04_ADC_SELECTOR_MATRIX_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z04_ADC_SELECTOR_MATRIX_2026-12-29.tsv) — 1878 bytes
- [EL19A_Z04_DATAFLOW_REGISTER_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z04_DATAFLOW_REGISTER_2026-12-29.tsv) — 1059 bytes
- [EL19A_Z04_DEEP_CARTOGRAPHY_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z04_DEEP_CARTOGRAPHY_2026-12-29.md) — 6455 bytes
- [EL19A_Z04_FUNCTION_REGISTER_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z04_FUNCTION_REGISTER_2026-12-29.tsv) — 1385 bytes
- [EL19A_Z04_RESIDUAL_REGISTER_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z04_RESIDUAL_REGISTER_2026-12-29.tsv) — 902 bytes
- [EL19A_Z04_WHOLE_ZONE_CARTOGRAPHY_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z04_WHOLE_ZONE_CARTOGRAPHY_2026-12-29.md) — 4422 bytes
- [EL19A_Z04_WHOLE_ZONE_REGISTER_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z04_WHOLE_ZONE_REGISTER_2026-12-29.tsv) — 1186 bytes
- [EL19A_Z04A_ATU31_TIMER_EVENT_CARTOGRAPHY_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z04A_ATU31_TIMER_EVENT_CARTOGRAPHY_2026-12-29.md) — 3506 bytes
- [EL19A_Z04A_ATU31_TIMER_EVENT_REGISTER_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z04A_ATU31_TIMER_EVENT_REGISTER_2026-12-29.tsv) — 880 bytes
- [EL19A_Z05_WHOLE_ZONE_CARTOGRAPHY_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z05_WHOLE_ZONE_CARTOGRAPHY_2026-12-29.md) — 3306 bytes
- [EL19A_Z05_WHOLE_ZONE_REGISTER_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z05_WHOLE_ZONE_REGISTER_2026-12-29.tsv) — 1121 bytes
- [EL19A_Z06_WHOLE_ZONE_CARTOGRAPHY_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z06_WHOLE_ZONE_CARTOGRAPHY_2026-12-29.md) — 3976 bytes
- [EL19A_Z06_WHOLE_ZONE_REGISTER_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z06_WHOLE_ZONE_REGISTER_2026-12-29.tsv) — 1131 bytes
- [EL19A_Z07_Z11_ENGINE_CONTROL_CONSUMER_GRAPH_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z07_Z11_ENGINE_CONTROL_CONSUMER_GRAPH_2026-12-29.md) — 5996 bytes
- [EL19A_Z07_Z11_ENGINE_CONTROL_CONSUMER_GRAPH_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z07_Z11_ENGINE_CONTROL_CONSUMER_GRAPH_2026-12-29.tsv) — 1709 bytes
- [EL19A_Z08_IGNITION_CONTRACT_CLOSURE_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z08_IGNITION_CONTRACT_CLOSURE_2026-12-29.md) — 2507 bytes
- [EL19A_Z08_IGNITION_CONTRACT_CLOSURE_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z08_IGNITION_CONTRACT_CLOSURE_2026-12-29.tsv) — 747 bytes
- [EL19A_Z08_TIMER11_ENDPOINT_TRACE_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z08_TIMER11_ENDPOINT_TRACE_2026-12-29.md) — 2229 bytes
- [EL19A_Z08_TIMER11_ENDPOINT_TRACE_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z08_TIMER11_ENDPOINT_TRACE_2026-12-29.tsv) — 679 bytes
- [EL19A_Z10_Z11_COMMON_TO_CHANNEL_BOUNDARY_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z10_Z11_COMMON_TO_CHANNEL_BOUNDARY_2026-12-29.md) — 3470 bytes
- [EL19A_Z10_Z11_COMMON_TO_CHANNEL_BOUNDARY_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z10_Z11_COMMON_TO_CHANNEL_BOUNDARY_2026-12-29.tsv) — 423 bytes
- [EL19A_Z15_Z17_Z22_DIAGNOSTIC_CONSUMER_GRAPH_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z15_Z17_Z22_DIAGNOSTIC_CONSUMER_GRAPH_2026-12-29.md) — 4797 bytes
- [EL19A_Z15_Z17_Z22_DIAGNOSTIC_CONSUMER_GRAPH_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z15_Z17_Z22_DIAGNOSTIC_CONSUMER_GRAPH_2026-12-29.tsv) — 1089 bytes
- [EL19A_Z17_MONITOR_TO_DTC_MODE06_DRILLDOWN_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z17_MONITOR_TO_DTC_MODE06_DRILLDOWN_2026-12-29.md) — 3623 bytes
- [EL19A_Z17_MONITOR_TO_DTC_MODE06_DRILLDOWN_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z17_MONITOR_TO_DTC_MODE06_DRILLDOWN_2026-12-29.tsv) — 516 bytes
- [EL19A_Z20_SERVICE_RECORD_TO_HCAN1_DRILLDOWN_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z20_SERVICE_RECORD_TO_HCAN1_DRILLDOWN_2026-12-29.md) — 3404 bytes
- [EL19A_Z20_SERVICE_RECORD_TO_HCAN1_REGISTER_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z20_SERVICE_RECORD_TO_HCAN1_REGISTER_2026-12-29.tsv) — 1059 bytes
- [EL19A_Z20_WHOLE_ZONE_CARTOGRAPHY_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z20_WHOLE_ZONE_CARTOGRAPHY_2026-12-29.md) — 3701 bytes
- [EL19A_Z20_WHOLE_ZONE_REGISTER_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z20_WHOLE_ZONE_REGISTER_2026-12-29.tsv) — 1158 bytes
- [EL19A_Z21_PAYLOAD_CONSUMER_REGISTER_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z21_PAYLOAD_CONSUMER_REGISTER_2026-12-29.tsv) — 1063 bytes
- [EL19A_Z21_PAYLOAD_STAGING_TO_CONSUMER_DRILLDOWN_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z21_PAYLOAD_STAGING_TO_CONSUMER_DRILLDOWN_2026-12-29.md) — 3714 bytes
- [EL19A_Z21_WHOLE_ZONE_CARTOGRAPHY_2026-12-29.md](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z21_WHOLE_ZONE_CARTOGRAPHY_2026-12-29.md) — 4285 bytes
- [EL19A_Z21_WHOLE_ZONE_REGISTER_2026-12-29.tsv](ROM_CARTOGRAPHY_2026-12-29/EL19A_Z21_WHOLE_ZONE_REGISTER_2026-12-29.tsv) — 1196 bytes
