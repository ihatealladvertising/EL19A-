# EL19A f501 ROM cartography — refined structural and functional map (V2)

**Disposition:** RECORD_ONLY / broad taxonomy refinement, 2026-12-26. Existing region and zone boundaries are preserved; no ROM bytes, listing, calibration definitions, or tool source changed.

**Target:** `VERSA f501.bin` · 1,048,576 bytes · FID `8CMCKRN5` · SH7058 / SH705822N · SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` · MD5 `46991697c502052752a2cabcb84c9e27`.

**Listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst` · SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Map model

This V2 joins, but does not collapse, the two existing cartography layers:

1. **R01–R31: whole-ROM structural partition.** The 31 contiguous, non-overlapping regions cover exactly `[0x000000,0x100000)`. They distinguish vectors, code, erased fill, calibration/data pools, DTC structures, protocol directories, Mode $06 descriptors and the ROM trailer.
2. **Z01–Z22: main-application functional envelopes.** The 22 contiguous, non-overlapping zones cover `[0x020404,0x0C2CC8)`, wholly within structural region R29. They classify the broad code populations by their strongest currently documented functional roles.

The maps describe **regional envelopes**, not compiler sections or single-subsystem ownership of every byte. Function calls, shared helpers, callback dispatch, literal pools and data tables cross these boundaries. Confidence refers to the broad category, not every function or byte in the interval.

Whole-image accounting remains the validated V1 result: 334,938 in-image listing rows cover the full 1 MiB exactly once; listing labels total 613,376 CODE bytes, 435,118 DATA bytes and 82 UNDEFINED bytes. The raw image contains 314,385 bytes of `0xFF`; 311,265 of those were tagged DATA by the listing. Thus CODE/DATA tags remain a useful structural layer, not semantic ground truth.

## 2. Structural regions — full 1 MiB

| Region | Range `[start,end)` | Refined category | Confidence |
|---|---|---|---|
| R01 | `0x000000–0x0003A0` | Primary reset / exception vector dispatch | HIGH |
| R02 | `0x0003A0–0x005C94` | Low-address startup, boot support and peripheral initialization | HIGH |
| R03 | `0x005C94–0x005FE0` | Erased 0xFF gap | HIGH |
| R04 | `0x005FE0–0x006000` | Small active data island | LOW |
| R05 | `0x006000–0x006EFE` | Erased 0xFF gap | HIGH |
| R06 | `0x006EFE–0x006F2E` | Secondary ROM identity / metadata record | HIGH |
| R07 | `0x006F2E–0x008000` | Erased 0xFF gap | HIGH |
| R08 | `0x008000–0x008080` | Short 0xFF fill block | HIGH |
| R09 | `0x008080–0x008100` | Repeated 0xEE patterned island; operational meaning unassigned | HIGH |
| R10 | `0x008100–0x008200` | 0xFF fill before calibration/header area | HIGH |
| R11 | `0x008200–0x009B00` | Calibration preface, checksum, identity/configuration and scalar-control pool | MEDIUM_HIGH |
| R12 | `0x009B00–0x01135A` | Primary calibration and operational lookup bank | HIGH |
| R13 | `0x01135A–0x0119C4` | Pointer-referenced DTC descriptor payload pool | MEDIUM_HIGH |
| R14 | `0x0119C4–0x012E38` | Secondary / mirror calibration bank and paired lookup payloads | MEDIUM_HIGH |
| R15 | `0x012E38–0x012E44` | DTC record-array prefix / boundary fragment | MEDIUM |
| R16 | `0x012E44–0x013780` | DTC code/status record array (197 × 12-byte records) | HIGH |
| R17 | `0x013780–0x013A98` | DTC descriptor pointer index | HIGH |
| R18 | `0x013A98–0x013E94` | ECU identity, database/CPU metadata and static descriptor pointers | HIGH |
| R19 | `0x013E94–0x0144B0` | Consult Mode $22 CID descriptor directory | HIGH |
| R20 | `0x0144B0–0x0150A0` | Additional diagnostic/protocol lookup and service mapping data | LOW |
| R21 | `0x0150A0–0x0154E0` | Static RAM-address and descriptor pointer directory | MEDIUM |
| R22 | `0x0154E0–0x016678` | Mixed structured records, lookup vectors and pointer/command fragments | LOW |
| R23 | `0x016678–0x016CD0` | OBD Mode $06 monitor/test-result descriptor and index family | HIGH |
| R24 | `0x016CD0–0x017118` | Static initialization / bulk-copy source and descriptor block | MEDIUM_HIGH |
| R25 | `0x017118–0x020000` | Erased 0xFF gap before alternate vector table | HIGH |
| R26 | `0x020000–0x0203A4` | Alternate VBR exception/interrupt vector table | HIGH |
| R27 | `0x0203A4–0x020404` | Repeated default-handler vector slots / probable vector-table continuation | MEDIUM_HIGH |
| R28 | `0x020404–0x021A9C` | Early interrupt, exception-service and runtime-entry routines | MEDIUM |
| R29 | `0x021A9C–0x0C2CC8` | Main runtime/application code — 22 functional zones | HIGH |
| R30 | `0x0C2CC8–0x0FFF80` | Large erased/unpopulated upper ROM tail | HIGH |
| R31 | `0x0FFF80–0x100000` | ROM trailer / programming metadata candidate | LOW |

### Structural interpretation

- **R11 is the calibration preface/control pool**, including checksum/identity and scalar/configuration candidates. It is not a homogeneous parameter block.
- **R12 is the primary calibration/lookup bank**: the densest continuous collection of maps, curves, axes and operational lookups.
- **R14 is a secondary/mirror bank**, not generic unidentified data. It contains many Main↔Mirror/Trustful table partners. The strongest established pairs include pedal progressivity and Q15 scaling, torque/QH0/TVO families, and their secondary copies. The previous 27/27 byte-identical pair result applies to the tested family set, not every object in R14.
- **R13 and R15–R17 are diagnostic structure**, especially the DTC descriptor payloads, DTC record array and descriptor pointer table. **R18 is the ECU identity/database/CPU metadata and pointer directory.** A five-byte sequence at `0x13C0F` inside R18 (`00 04 03 02 01`) is also read by the phase-selector path; PC `0x262E4` stores its selected result to `FFFF3382`. R18 therefore contains a small reused lookup field with a runtime phase-state consumer.
- **R19–R22 are protocol/service directories and mixed structured data**, not part of the tuneable map bank.
- **R23 is the Mode $06 definition/result-descriptor family**. The 43 records at `0x16750–0x16CAF` have a `0x20` stride. This is reporting metadata; it is separate from the runtime producers of the monitor values.
- **R24 is a copy/initialization source block**, including the verified `dword_16CD0` copy-source role.
- **R29 is the main application code envelope**. Its useful subsystem map is Z01–Z22 below.

## 3. Main-application functional zones — refined taxonomy

| Zone | Range `[start,end)` | Refined role | Confidence |
|---|---|---|---|
| Z01 | `0x020404–0x021A9C` | Early interrupt/exception service and pre-dispatch runtime support | MEDIUM |
| Z02 | `0x021A9C–0x025D36` | Central periodic scheduler, callback fan-out, state snapshots and shared math/lookup helpers | HIGH |
| Z03 | `0x025D36–0x02A000` | Timer capture/compare interrupts, phase-selector/event timing and ignition/injector scheduling sinks | HIGH |
| Z04 | `0x02A000–0x031DAA` | ADC acquisition support and serial/diagnostic request-side services | MEDIUM |
| Z05 | `0x031DAA–0x036A26` | DTC/status storage readers and diagnostic-response assembly | HIGH |
| Z06 | `0x036A26–0x03B2B0` | MAF/airflow signal conditioning, load-query preparation and ETC throttle-target feedback | HIGH |
| Z07 | `0x03B2B0–0x040000` | Port/PFC output handling plus mixed sensor, service and low-level actuator-state support | MEDIUM_LOW |
| Z08 | `0x040000–0x04A784` | Engine operating-signal calculations and ignition correction/spark scheduling preparation | MEDIUM_HIGH |
| Z09 | `0x04A784–0x04B498` | Four-channel injector pulse-duration calculation and timer-handoff preparation | HIGH |
| Z10 | `0x04B498–0x052B6E` | Fuel-enrichment composition, coolant/load corrections and ADC-derived injector correction | MEDIUM_HIGH |
| Z11 | `0x052B6E–0x05D2AC` | Per-channel fuel baseline/delta generation, pulse-shaping and event/timer preparation | MEDIUM_HIGH |
| Z12 | `0x05D2AC–0x05FA70` | SCI2 serial communications and adjacent timer/event service routines | MEDIUM |
| Z13 | `0x05FA70–0x0644B2` | Large stateful lookup/qualification routine with embedded data and mixed application state | LOW |
| Z14 | `0x0644B2–0x070000` | Main ETC/pedal-demand, torque-model, QH0 airflow and TVO conversion pipeline | HIGH |
| Z15 | `0x070000–0x080000` | DTC fault qualification and OBD/sensor rationality monitoring | MEDIUM_HIGH |
| Z16 | `0x080000–0x090000` | Downstream misfire/rotational-roughness processing and cylinder-attribution history | MEDIUM_HIGH |
| Z17 | `0x090000–0x0AE670` | Mixed engine operating-state, sensor-monitor, correction and control population | LOW |
| Z18 | `0x0AE670–0x0AFB1A` | Periodic callback cluster and conditional Channel-7 BFR7B buffer update | MEDIUM |
| Z19 | `0x0AFB1A–0x0AFE5A` | HCAN1 overrun interrupt and controller/mailbox maintenance | HIGH |
| Z20 | `0x0AFE5A–0x0B437E` | Service-record dispatcher with HCAN1 transmit-priority requests | HIGH |
| Z21 | `0x0B437E–0x0B5818` | HCAN1 receive-mailbox handling, frame parser and status/ack interrupts | HIGH |
| Z22 | `0x0B5818–0x0C2CC8` | OBD/Consult diagnostic reporting, Mode 01 PID responses and Mode $06 result construction | HIGH |

### Zone-level reading guide

**Runtime infrastructure and input/timer foundation — Z01–Z07.** Z02 is the central periodic scheduler/callback and snapshot layer; Z03 owns timer/capture/event timing and the final compare-building helpers; Z04/Z05 separate request-side services and DTC response construction; Z06 is the best-defined airflow/ETC feedback conditioning area; Z07 remains a mixed port/PFC and system-support envelope.

**Normal engine calculations — Z08–Z14.** Z08 contains the best-established ignition correction and spark-scheduling preparation path. Z09 is the compact four-channel fuel-duration calculation handoff. Z10 contains warm/cold enrichment and ADC-derived injector correction. Z11 contains per-channel fuel baseline/delta generation and shaping. Z12 is serial/timer support. Z13 remains a large, low-confidence stateful lookup/qualification routine, not a proven VVT block. Z14 is now specifically recognizable as the pedal/ETC/torque/QH0/TVO pipeline.

**Fault monitoring and event attribution — Z15–Z17.** Z15 is the DTC/monitor qualification population, including P0101 plausibility work; Z16 is misfire/rotational-roughness event processing and cylinder attribution. Z17 remains a large mixed population and is intentionally not forced into a single subsystem.

**Callback and communications — Z18–Z22.** Z18 holds a callback-driven Channel-7 BFR7B update, but no IVT/VVT actuator identity is established. Z19–Z21 form the strongest contiguous HCAN1 service path: overrun, transmit request, receive/parser/ack. Z22 holds OBD/Consult reporting, including Mode 01 and Mode $06 result construction.

## 4. Cross-zone relationships that matter more than local adjacency

| Flow | Functional path | Present boundary |
|---|---|---|
| Scheduler to callback | Z02 `sub_20DCE` / callback table `0x2187C` → Z18 `sub_AE670` | Callback selection is verified; Channel-7 physical actuator meaning is not. |
| MAF/airflow conditioning | Z06 `0x0FEE0` → `FFFF1840` → filtered `FFFF1810` → ETC feedback compare | Software conditioning/feedback is supported; connector/net and physical airflow conversion remain unresolved. |
| P0101 monitor | Z15 `sub_76736` → load-query lookup pair `0x10A84/0x10AA4` also used by normal Z06 path | Shared lookup usage does not make monitor-side values identical to MAF reporting values. |
| Ignition | Z08 `sub_472DC` / `sub_4410E` / `sub_46E42` / `sub_470CC` → Z03 `sub_27720` timer scheduling | Calculation-to-timer path established; final spark-angle and coil/cylinder interpretation remain separate. |
| Fuel enrichment and injector output | Z10 enrichment/latency terms + Z11 per-channel `sub_5425C` delta → Z09 `sub_4A784` → Z03 `sub_28794` / ATUII DCNT8A–D | Software injector-command timer path established; physical milliseconds and injector pin/on-time are not assumed. |
| Misfire attribution/reporting | Z03 phase-selector writer (ROM 0x13C0F → FFFF3382) → Z16 per-cylinder history/readers → descriptors in R23 → Z22 Mode $06 formatter | Per-cylinder descriptor semantics are strong; first-cylinder phase anchoring and the runtime current-cycle/EWMA result-writer bridge remain open. |
| HCAN1 transmit/receive | Z20 TX request ↔ Z21 RX/parser/ack, with startup setup in R02 and vectors in R26–R27 | Controller activity is target-proven; external peer, CAN-ID semantics, BCM/NATS and starter-authorization claims are not. |

## 5. Important separations and corrections

1. **Checksum span is not calibration extent.** The cal16 checksum at `0x08200–0x08201` covers `[0x08202,0x20000)`, including the fully erased `[0x17118,0x20000)` span. Do not describe the whole checksum interval as a calibration region.
2. **Primary and mirror calibration banks remain distinct.** R12 and R14 are separate storage regions. A mirror pair must be assigned from the target call path, not inferred from matching values or adjacency alone.
3. **Mode $06 is not diagnostic service $06.** Z04's request-side unsupported-service branch is distinct from the Mode $06 monitor-result descriptor and reporting pipeline in R23/Z22.
4. **The P0101 monitor is not the normal MAF conversion.** The P0101 path and the normal load/airflow calculation share some table/helper infrastructure, but the MAF-to-fuel relationship remains incomplete.
5. **Timer/coil/injector boundaries are not physical-unit proof.** Reaching ATUII compare registers establishes a software scheduling/command endpoint; actual EXTAL, coil pin, injector on-time and physical cylinder assignment each retain their own evidence boundary.
6. **Channel 7 is not a proven VVT actuator.** `ATUII_BFR7B_W` at `FFFFF592` is the resolved register destination; timer channel/pin mux and IVT/VVT function are separate unresolved questions.
7. **Misfire Mode $06 reporting is not yet fully connected to the event producer.** Z16 phase/event attribution and R23 descriptor formatting are both mapped, but the runtime current-cycle counters and ten-cycle EWMA writers are still a separate open bridge.

## 6. Highest-value cartography refinements still available

The broad pass intentionally leaves a small set of areas coarse rather than guessing:

- **Z17 `0x090000–0x0AE670`:** largest remaining mixed functional envelope. Subdivide only from published callgraph/dataflow clusters (e.g., coherent DTC, sensor-monitor, scheduler, or engine-control families), not from routine-name or address density alone.
- **Z13 `0x05FA70–0x0644B2`:** large stateful routine and lookup path; identify its internal stages only when the call/branch structure supports them. The `0x0EEDE` VTC-context hypothesis remains unproven.
- **R20/R22 and R14 subranges:** protocol/record sub-structures and exact mirror-family sub-boundaries could be better mapped, but no current need to force those into calibration labels.
- **R04/R09/R31:** tiny active/pattern/trailer islands remain structural observations with no useful semantic owner.

No ROM decode, broad new scanner, whole-listing rewrite, or calibration census is proposed by this V2. It is a taxonomy update over the established pinned partition.

## 7. Evidence links

- [V1 whole-image region map](EL19A_ROM_LOGIC_DATA_MAP_V1.md), [region TSV](EL19A_ROM_LOGIC_DATA_MAP_V1.tsv), [region JSON](EL19A_ROM_LOGIC_DATA_MAP_V1.json).
- [V1 main-application functional zones](EL19A_MAIN_APP_FUNCTIONAL_ZONES_V1.md), [zone TSV](EL19A_MAIN_APP_FUNCTIONAL_ZONES_V1.tsv), [zone JSON](EL19A_MAIN_APP_FUNCTIONAL_ZONES_V1.json).
- [V23 Other-to-Main promotion review, 2026-12-26](EL19A_V23_OTHER_TO_MAIN_PROMOTION_REVIEW_2026-12-26.md).
- [0x65xxx–0x6Fxxx ETC/Torque/QH0 batch](EL19A_0x65XXX_0x6FXXX_ETC_BATCH_SOLVE_V1.md).
- [Fuel enrichment / injector latency trace](EL19A_FUEL_ENRICHMENT_LATENCY_TARGET_TRACE_V1.md).
- [VVT / conditional air-quantity classification](EL19A_VVT_DN_AIR_QUANTITY_CLASSIFICATION_2026-12-25.md).
- [Phase sync / selector / Mode $06 follow-up](EL19A_WO90377_PHASE_SYNC_SELECTOR_MODE06_FOLLOWUP_2026-12-26.md).
- [OBD Mode $06 descriptor crosswalk](EL19A_OBD_MODE06_CROSSWALK_AND_RESULT_SOURCE_MAP_2026-12-25.md).
- [Stock-flat calibration runtime-effect dispositions](EL19A_STATIC_FLAT_OBJECT_RUNTIME_DISPOSITIONS_2026-12-25.md).
- [Channel-7 BFR7B state/output trace](EL19A_CHANNEL7_BFR7B_STATE_PATH_TRACE_2026-12-25.md).

## 8. Reproducibility and artifact scope

- Source boundaries and byte counts are preserved from the V1 R31 and Z22 partitions.
- The machine-readable region and zone TSVs retain original numeric byte counts and offsets, with added taxonomy, evidence-anchor and caveat columns.
- The JSON summary is a convenience index; the TSVs and pinned V1 structural source remain the detailed audit trail.
- This pass is **RECORD_ONLY**. No ROM, LST, A2L, XDF, XML, calibration bytes, scanner/tool code, workbook, Finding/Recommendation or work-order lifecycle changed.
