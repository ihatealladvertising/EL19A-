# EL19A main application — first-pass functional-zone cartography (V1)

**Disposition:** RECORD_ONLY / broad functional-zone pass. No ROM bytes, LST, calibration definitions or runtime tool source changed.

**Target:** `VERSA f501.bin` · 1,048,576 bytes · FID `8CMCKRN5` · SH705822N · SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` · MD5 `46991697c502052752a2cabcb84c9e27`.

**Listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst` · SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## Scope and method

This pass subdivides the main executable body already isolated by WO90379, `[0x020404,0x0C2CC8)`, into 22 contiguous, non-overlapping regional envelopes. It uses the pinned LST code/data byte tags, `sub_`/interrupt entry labels, exact vector-table targets and already published target-side trace records. It does not re-decode instructions, rerun a calibration census, or force every region into a single subsystem identity.

The whole-image listing rows were re-parsed and validated: 334,938 in-image rows cover `[0x000000,0x100000)` exactly once, with no in-image overlaps or gaps. The main application span is 665,796 bytes and contains 592,392 LST-CODE bytes, 73,404 LST-DATA bytes and 1,694 `sub_` labels. These counts describe the listing and named entries, not proof that every byte is executable or every function label is complete.

## Functional-zone map

| Zone | Range `[start,end)` | Bytes | CODE | DATA | `sub_` labels | First-pass category | Confidence |
|---|---:|---:|---:|---:|---:|---|---|
| Z01 | `0x020404–0x021A9C` | 5,784 | 4,140 | 1,644 | 15 | Early interrupt/service routines and embedded constants | MEDIUM |
| Z02 | `0x021A9C–0x025D36` | 17,050 | 15,442 | 1,608 | 125 | Periodic state dispatcher, callback table, snapshots and common lookup/math helpers | HIGH |
| Z03 | `0x025D36–0x02A000` | 17,098 | 14,388 | 2,710 | 12 | Timer/interrupt acquisition, capture and event scheduling | MEDIUM_HIGH |
| Z04 | `0x02A000–0x031DAA` | 32,170 | 29,362 | 2,808 | 102 | ADC/input support, serial transmit and diagnostic request-state services | MEDIUM |
| Z05 | `0x031DAA–0x036A26` | 19,580 | 17,808 | 1,772 | 68 | DTC/status record readers and diagnostic response construction | HIGH |
| Z06 | `0x036A26–0x03B2B0` | 18,570 | 16,626 | 1,944 | 50 | Airflow/throttle-target signal conditioning and feedback state | MEDIUM_HIGH |
| Z07 | `0x03B2B0–0x040000` | 19,792 | 17,318 | 2,474 | 32 | Port/PFC output and mixed service, sensor and system support | MEDIUM_LOW |
| Z08 | `0x040000–0x04A784` | 42,884 | 37,674 | 5,210 | 118 | Engine signal calculation and ignition correction/scheduling preparation | MEDIUM_HIGH |
| Z09 | `0x04A784–0x04B498` | 3,348 | 2,950 | 398 | 13 | Four-channel fuel/injection-duration calculation and timer handoff | HIGH |
| Z10 | `0x04B498–0x052B6E` | 30,422 | 26,858 | 3,564 | 59 | Mixed engine-state, filtering, sensor and lookup calculations | LOW |
| Z11 | `0x052B6E–0x05D2AC` | 42,814 | 38,632 | 4,182 | 77 | Timer compare/output, fuel-shaping and mixed channel calculations | MEDIUM |
| Z12 | `0x05D2AC–0x05FA70` | 10,180 | 9,256 | 924 | 29 | SCI2 bidirectional serial plus separate timer/event services | MEDIUM |
| Z13 | `0x05FA70–0x0644B2` | 19,010 | 16,568 | 2,442 | 1 | Large mixed state/control routine with embedded lookup data | LOW |
| Z14 | `0x0644B2–0x070000` | 47,950 | 41,298 | 6,652 | 176 | Engine-state and signal-processing lookup consumers | LOW |
| Z15 | `0x070000–0x080000` | 65,536 | 57,806 | 7,730 | 141 | DTC fault handling and engine/diagnostic qualification | MEDIUM_HIGH |
| Z16 | `0x080000–0x090000` | 65,536 | 59,606 | 5,930 | 123 | Misfire/event-monitor and diagnostic state processing | MEDIUM |
| Z17 | `0x090000–0x0AE670` | 124,528 | 110,540 | 13,988 | 364 | Mixed engine, sensor, monitor and control routines | LOW |
| Z18 | `0x0AE670–0x0AFB1A` | 5,290 | 4,698 | 592 | 22 | Periodic callback cluster and conditional Channel-7 buffer-output path | MEDIUM |
| Z19 | `0x0AFB1A–0x0AFE5A` | 832 | 750 | 82 | 4 | HCAN1 overrun interrupt and adjacent controller/mailbox maintenance | MEDIUM_HIGH |
| Z20 | `0x0AFE5A–0x0B437E` | 17,700 | 15,964 | 1,736 | 62 | Service-record dispatcher with HCAN1 mailbox transmit request | MEDIUM_HIGH |
| Z21 | `0x0B437E–0x0B5818` | 5,274 | 5,008 | 266 | 23 | HCAN1 receive-message parser, buffer copies and status/ack interrupt handlers | HIGH |
| Z22 | `0x0B5818–0x0C2CC8` | 54,448 | 49,700 | 4,748 | 78 | Diagnostic/service reporting, Mode 01 and Mode $06 result construction with mixed application state | MEDIUM_HIGH |

The companion TSV provides per-zone raw-FF and non-FF counts, anchor details and caveats. The JSON carries the exact range partition, target/listing pins and machine-readable CAN1 cross-cut evidence.

## Strongly supported functional paths

### Periodic dispatcher and common helpers
- `sub_20DCE` is an interrupt-triggered state-update routine entered from `INT_TRAPA62`. It copies multiple RAM blocks and invokes 122 callbacks through the pointer table at `0x2187C`; the callback at table entry 83 points to `sub_AE670` (`0xAE670`).
- The nearby `sub_21xxx` arithmetic and `sub_22xxx`/`sub_23xxx` lookup helpers are shared infrastructure. Their address proximity does not establish one engine subsystem.

### Timer, ignition and injector endpoints
- Timer/event support includes the `INT_ATU02_ICI0A` and `INT_ATU12_IMI1AE` paths, `sub_27720` and the four-channel `sub_28794` conversion into ATUII `DCNT8A–D` (`FFFFF640–FFFFF646`).
- The ignition path uses `sub_472DC` to read the target ignition map family `0x09B2E/0x09C2E/0x09DAE`, then `sub_4410E`, `sub_46E42` and `sub_470CC` prepare a value consumed by `sub_27720`. Spark-angle conversion and external coil/cylinder mapping remain unresolved.
- The four-channel fuel path includes `sub_4A784`, `sub_4A912` and `sub_4B498`. `sub_5425C` (in a later zone) writes the signed per-channel delta at `FFFF119C+2*channel`; `sub_4A784` reads it, prepares `FFFF1276+2*channel`, and hands it to `sub_28794`. Existing endpoint analysis grades the timer command path as injector-command-endpoint verified, while physical time units and the engineering meaning of contributing operands remain open.

### Airflow/throttle-target conditioning
- `sub_36A26` reads the target transfer curve at `0x0FEE0`; the conditioned path reaches `FFFF1840` and filtered `FFFF1810`. `sub_36E02` compares target `FFFF1810` with `FFFF1820` and updates internal feedback state.
- This is a software signal/feedback path, not a confirmed physical throttle motor driver, MAF harness pin or external actuator endpoint. No complete MAF-to-normal-fuel join is established.

### Diagnostic and service construction
- `sub_31B88` dispatches diagnostic response selector values to `sub_31DAA` and adjacent builders; `sub_31DAA` reads the target DTC/status structures and `sub_33E18` appends response bytes.
- `sub_2C2C0` is a request-side service dispatcher. Its bounded service `0x06` path calls `sub_2DE10` and returns negative response `7F 06 11` (service-not-supported). This must not be confused with the separate Mode $06 monitor-result reporting path.
- In the higher-address diagnostic/reporting group, `sub_B89FE/sub_B8A8C` build Mode 01 PID responses; `sub_BADE4` parses the 43-descriptor Mode $06 source table and `sub_BACF2` builds Mode $06 result records. The descriptor family is stored at `0x16750–0x16CB0` in the separate data region.

## HCAN1 / CAN1 communication evidence — discontiguous cross-cut

The main application contains real target-side CAN1 activity; it is not appropriate to classify the communication area as SCI-only. The evidence is a cross-cut across startup initialization, a service-record dispatcher, and three active HCAN1 interrupt vectors:
- **Startup/configuration:** low-address startup code around `0x000984`, `0x000C4C` and `0x002478–0x002552` writes HCAN1 mailbox interrupt mask, BCR1, RX-priority and mailbox configuration registers. This is outside the main-app address span but establishes early controller setup.
- **Vector table:** alternate vector entries `0x020398`, `0x02039C` and `0x0203A0` point to `INT_HCAN1_OVR1` (`0xAFB1A`), `INT_HCAN1_RM1` (`0xB56F0`) and `INT_HCAN1_SLE1` (`0xB5674`). Nearby HCAN0 OVR/RM/SLE entries and HCAN1 ERS1 default to `alt_Poweron_Reset`; this supports active HCAN1 rather than a symmetric, fully populated HCAN0 interrupt set.
- **Transmit request:** `sub_AFE5A` walks the 30 records at `FFFF9A66`; within that routine, `0xB0020` loads `HCAN1_TXPR1_W` (`FFFFD820`), `0xB0024` writes its word and `0xB0028` writes `HCAN1_TXPR0_W` (`FFFFD822`). This is target proof of controller transmit-priority/request register writes. It does not, by itself, identify the message IDs, payload semantics or peer ECU.
- **Receive:** `INT_HCAN1_RM1` at `0xB56F0` reads `HCAN1_IRR_W` (`FFFFD808`) and `HCAN1_RXPR1_W` (`FFFFD840`), then services flagged mailbox data at `FFFFDCC8`, `FFFFDCA8` and `FFFFDC68` (mailboxes 30, 29 and 27). It copies 8-byte frame buffers through `sub_B57D8` and routes selected frames into `sub_B437E` and `sub_B5392`.
- **Message parsing / RAM staging:** `sub_B437E` checks the 8-byte length and branches on message-type nibbles. `sub_B5392` validates an 8-byte message, uses the ROM field at `0x163A8` (the `+4` pointer from `off_163A4`) to obtain RAM destination `FFFF3DBC`, and copies seven message bytes into that buffer while updating `FFFF3DB2/FFFF3DAC` state. `INT_HCAN1_SLE1` also reads `HCAN1_TXACK1_W` (`FFFFD830`).

**Boundary:** this confirms HCAN1 transmit-request and receive-message handling in the target firmware, plus a target-used CAN receive staging pointer in the previously unclassified data range. It does **not** prove that any message is specifically from the BCM, that an ID belongs to NATS, or that the message gates starter/engine authorization. Those are separate unresolved dataflow links and remain within the scope of WO90378.

## Other mixed and unresolved areas

- `0x4B498–0x52B6E` remains a broad mixed engine-state/filter/lookup area; no one subsystem label is justified.
- `0x5FA70–0x644B2` contains one labelled routine start spanning a large mixed body. Its `0x0EEDE` lookup has a query at `0x0E04A`, but the query producer and physical VTC/VVT identity remain unresolved (WO90375).
- `0x644B2–0x70000` and `0x90000–0xAE670` remain broad signal, sensor, monitor and control populations without a single supported category.
- The `0xAE670` callback contains a Channel-7 state/output path that writes `ATUII_BFR7B_W` at `FFFFF592`; the physical PFC route and IVT/VVT function remain unresolved. Do not call this a proven cam actuator.
- `0x3D2DC` contains a read/use path for scalar candidate `0x8D9C` and copies it into RAM state, but NATS authorization and the BCM relationship remain unproven. The discovery of an HCAN1 path elsewhere does not close the immobilizer trace.
- This is a regional envelope map. Function groups, interrupt services, data pools and common helpers can cross the displayed boundaries; the boundaries are useful starting borders, not compiler section boundaries or one-subsystem-per-range claims.

## Cross-zone relationships to preserve

| Path | Producer / calculation zone | Consumer / endpoint zone | Boundary status |
|---|---|---|---|
| Periodic callbacks | `sub_20DCE` / `0x2187C` (Z02) | `sub_AE670` / Channel-7 state (Z18) | Callback relation verified; physical actuator unknown. |
| Ignition timing | `sub_472DC`, `sub_4410E`, `sub_46E42`, `sub_470CC` (Z08) | `sub_27720` timer programming (Z03) | Target calculation-to-timer path established; spark-degree and coil mapping open. |
| Injector duration | `sub_5425C` / `FFFF119C` (Z11) and `sub_4A784` (Z09) | `sub_28794` timer bank (Z03) | Injector command endpoint verified; physical units remain open. |
| CAN1 frame reception | `INT_HCAN1_RM1` / `sub_B437E` / `sub_B5392` (Z21) | RAM `FFFF3DBC` and parser status | Byte-copy/staging path target-proven; peer/ID semantics unresolved. |
| CAN1 transmit request | `sub_AFE5A` service-record loop (Z20) | `HCAN1_TXPR1/TXPR0` (`FFFFD820/D822`) | Request-register writes target-proven; exact peer/payload meaning unresolved. |

## Stop boundary / next useful work

This closes only the broad functional-zone map of the main application body. The highest-value refinements are (1) trace the HCAN1 transmit-request source records and `sub_B5392` receive-ID/payload dispatch far enough to identify message types without assuming BCM/NATS, (2) finish the per-cylinder misfire aggregation/Mode $06 boundary owned by WO90377, and (3) subdivide the largest mixed envelopes only when a concrete trace family supplies better borders. No CAN/BCM authorization claim, VVT claim, or new calibration semantic is promoted here.

## Sources reused

- `EVIDENCE/EL19A_ROM_LOGIC_DATA_MAP_V1.md` / WO90379 — whole-image region partition.
- `EVIDENCE/EL19A_WO90265_STRUCTURAL_UNBLOCK_V1.md` / WO90265 — SCI1/SCI2, ADC, timer, port/PFC and HCAN register observations.
- `EVIDENCE/EL19A_WO90233_FUEL_TIMER_SINK_TRACE_V1.md` and `EVIDENCE/WO90366_OPEN_EDGE_RESOLUTION_V1.md` — injector timer sink and `FFFF119C` producer correction.
- `EVIDENCE/EL19A_DTC_SIGNAL_ACTUATOR_ENDPOINT_PATHS_V1.tsv` / WO90354 — MAF, injector and ignition endpoint traces.
- `EVIDENCE/EL19A_CHANNEL7_BFR7B_STATE_PATH_TRACE_2026-12-25.md` and `CONTROL/WO90375.md` — callback/Channel-7 output and VTC query boundaries.
- `EVIDENCE/EL19A_OBD_MODE06_CROSSWALK_AND_RESULT_SOURCE_MAP_2026-12-25.md` and archived `CONTROL/ARCHIVE/2026-12-13/WO65242.md` — Mode $06 result descriptors vs unsupported OBD service 0x06 distinction.
- `EVIDENCE/EL19A_MR18_MR20_SIGNAL_PATH_ATLAS_V1.md` — 30-entry service record walk at FFFF9A66 and separate service-fed branches.

**Findings disposition:** RECORD_ONLY. No formal FND/REC required; no target calibration interpretation changed. HCAN1 is a newly consolidated regional communication classification, but BCM/NATS semantics remain outside this bounded map.