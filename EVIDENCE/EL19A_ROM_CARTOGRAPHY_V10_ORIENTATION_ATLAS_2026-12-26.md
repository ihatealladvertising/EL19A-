# EL19A f501 ROM cartography — orientation atlas (V10)

Date: 2026-12-26  
Disposition: RECORD_ONLY / broad orientation synthesis. This is a navigation map over already-published target evidence, not a fresh exhaustive scan, new disassembly pass, or semantic relabeling exercise.

Target: Nissan VERSA f501.bin, 1 MiB, FID 8CMCKRN5, SH7058 / SH705822N.  
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
Pinned listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst; SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## 1. How to read this map

Use three separate layers, because they answer different questions:

- **Neighborhoods = physical regions R01–R31.** These are exact contiguous byte ranges in the flat BIN. They describe where data/code bytes are located, not flash erase sectors, silicon banks or a physical MCU memory map.
- **Zoning = functional code envelopes Z01–Z22.** These describe where coherent executable activity is concentrated. A zone is not a physical data owner and does not imply that every instruction in it belongs to one subsystem.
- **Arterial routes = cross-zone/cross-region data and control paths.** These connect code neighborhoods to tables, RAM state, interrupts, callbacks and reporting code. A logical object can cross a region boundary or be consumed by code many regions away.

The analogy is intentionally illustrative: a physical neighborhood may contain several unrelated buildings; one logical object may cross a street boundary; and an arterial road may connect distant neighborhoods without making them one district.

## 2. City-scale physical neighborhoods

The 1 MiB image has an exact R01–R31 partition. For orientation, the regions group into seven broad neighborhoods:

| Neighborhood | Physical span | Main character |
|---|---|---|
| Reset/startup and sparse islands | R01–R10, 0x000000–0x008200 | Primary vectors, startup/boot support, identity and patterned/fill islands |
| Configuration and calibration core | R11–R12, 0x008200–0x01135A | Checksum/identity/configuration/scalar controls followed by the main calibration and lookup bank |
| Calibration mirror / diagnostic data district | R13–R14, 0x01135A–0x012E38 | DTC option-word targets mixed with the beginning of the secondary/Trustful mirror envelope, then the main mirror continuation |
| DTC and service-directory district | R15–R22, 0x012E38–0x016678 | DTC records and pointer index, ECU metadata, Mode $22 CID directory, CID-like data, operational lookup/pointer islands and mixed service structures |
| Monitor-definition and initialization district | R23–R24, 0x016678–0x017118 | Mode $06 reporting definitions and a separate bulk ROM-to-RAM initialization source |
| Vector-to-application district | R25–R29, 0x017118–0x0C2CC8 | Erased gap, alternate vector tables, early runtime handlers and the main application executable envelope |
| Upper erased tail and trailer | R30–R31, 0x0C2CC8–0x100000 | Large all-FF tail followed by a 128-byte trailer candidate |

### 2.1 Important local neighborhoods

- **R11 (0x8200–0x9B00):** checksum, ECU identity/configuration and mixed scalar/control operands. Not one homogeneous scalar table.
- **R12 (0x9B00–0x1135A):** the principal contiguous calibration bank: axes, 1D curves, 2D/3D maps and operational lookup objects across fuel, ignition, MAF/airflow, ETC, torque, idle, cooling and related functions.
- **R13–R14 (0x1135A–0x12E38):** a deliberately mixed district. R13 contains the 198 descriptor/option-word targets in one window and the beginning of the secondary/Trustful mirror envelope. R14 continues the mirror relationship and contains the separate 84-byte static DTC group/subcode SupMask at 0x12844. Do not classify all of R13 or R14 as one data family.
- **R15–R17 (0x12E38–0x13A98):** one 198-slot DTC record array (198 × 12 bytes), a 198-entry BE32 pointer index and their pointed-to option words. This is one logical per-slot diagnostic graph spread across separate physical objects.
- **R18–R19 (0x13A98–0x144B0):** ECU identity/database/CPU metadata and a sparse Consult Mode $22 CID directory. The small phase-selector byte sequence embedded in R18 does not make the whole region phase data.
- **R20–R22 (0x144B0–0x16678):** mixed diagnostic/protocol/runtime structures, not one table family. Examples include a separate 144 × 4 CID-like bank, small lookup curves, the R20/R21 RAM-extrema pointer group, R22 SCI2 lookup sequences, a CAN1 receive staging pointer and an OBD response-dispatch neighborhood.
- **R23–R24 (0x16678–0x17118):** separate data neighborhoods. R23 includes the 43 × 0x20 Mode $06 reporting-definition rows; R24 is a 274-longword copy source initialized into RAM by sub_24EA8. Their adjacency is not ownership.
- **R25 and R30:** all-FF intervals. The checksum coverage crossing an erased interval does not turn it into calibration payload.
- **R26–R27:** alternate VBR vector slots; R28 is early interrupt/exception/runtime-entry code; R29 is the main runtime/application code envelope.

## 3. Functional zoning: the 22 districts

Z01 is exactly R28. Z02–Z22 subdivide R29. The following grouping is a convenient city map, not a claim that these districts are isolated software modules.

| Functional grouping | Zones | Orientation |
|---|---|---|
| Entry, dispatch and time base | Z01–Z03 | Early service handlers, periodic scheduler/callback fan-out, timer capture/compare and engine-event timing |
| Acquisition and diagnostic plumbing | Z04–Z05 | ADC/input support, request-side serial services, DTC/status reads and diagnostic response assembly |
| Engine signal and command preparation | Z06–Z14 | Airflow/throttle conditioning, ignition preparation, fuel calculation/enrichment/shaping, SCI2, stateful lookups, pedal/torque/ETC/TVO paths |
| Monitor and event processing | Z15–Z17 | DTC qualification, sensor/rationality monitors, misfire/roughness history and a large mixed engine/sensor/control population |
| Callback output and vehicle communications | Z18–Z21 | Periodic Channel-7 buffer-output path, HCAN1 overrun, transmit-service dispatcher and receive parser |
| Diagnostic/reporting frontage | Z22 | Consult/OBD response handling, Mode 01 PID responses and Mode $06 result construction |

### 3.1 Zone-by-zone quick index

| Zone | Main role | Confidence / warning |
|---|---|---|
| Z01 | Early interrupt/exception service and runtime entry | Medium; separate from vector slots |
| Z02 | Central periodic scheduler, 122 callback slots, snapshots and shared math/lookup helpers | High; major hub |
| Z03 | Timer capture/compare, engine-event timing and spark scheduling | High for timer path; physical channel meaning qualified |
| Z04 | ADC/input support and serial/diagnostic request-side services | Medium; request service 0x06 is not OBD Mode $06 |
| Z05 | DTC/status readers and diagnostic response construction | High |
| Z06 | MAF/airflow conditioning, load-query preparation and ETC throttle-target feedback | High at path level; MAF-to-fuel join still open |
| Z07 | Port/PFC output plus mixed sensor/system support | Medium-low; no single actuator identity for the zone |
| Z08 | Engine operating signals, ignition correction and spark preparation | Medium-high; retain raw scaling where required |
| Z09 | Four-channel injector-duration calculation and timer handoff | High |
| Z10 | Fuel enrichment, coolant/load corrections and ADC-derived injector correction | Medium-high; physical units/timebase not fully established |
| Z11 | Per-channel fuel baseline/delta generation and pulse shaping | Medium-high; final hardware compare is elsewhere |
| Z12 | SCI2 bidirectional serial and adjacent timer/event services | Medium; serial peer/protocol unknown |
| Z13 | Large stateful lookup/qualification routine with embedded data | Low; not proven VVT |
| Z14 | Pedal demand, ETC, torque model, QH0 airflow and TVO conversion | High at pipeline level; mixed contents remain |
| Z15 | DTC fault qualification and OBD/sensor rationality monitoring | Medium-high |
| Z16 | Misfire/rotational-roughness event processing and cylinder history | Medium-high; synchronization and result-producer bridges remain open |
| Z17 | Mixed engine-state, sensor-monitor, correction and control population | Low; largest unresolved code envelope |
| Z18 | Periodic callback cluster and conditional Channel-7 buffer update | Medium; PFC/actuator identity unresolved |
| Z19 | HCAN1 overrun interrupt and controller/mailbox maintenance | High |
| Z20 | Service-record dispatcher and HCAN1 transmit-priority requests | High for controller path; peer/message semantics unknown |
| Z21 | HCAN1 receive parser, buffer copies and status/ack handlers | High for receive path; peer identity unknown |
| Z22 | OBD/Consult reporting, Mode 01 and Mode $06 result construction | High for formatting/reporting; monitor-result producer is separate |

## 4. Arterial routes — the main connections worth remembering

### A. Scheduler and callback trunk

R26/R27 vector slots lead to runtime handlers, with R28/Z01 providing early service code. Z02 is the central periodic scheduler: its callback table fans work out to code elsewhere in the application. It also performs scheduled snapshot copies and supplies shared arithmetic/interpolation helpers used by multiple control and monitor paths. Callback 83 is one confirmed branch into Z18's periodic output-buffer path.

    reset/interrupt entry -> Z01 -> Z02 dispatcher/callback fan-out
                                      |-> signal/control callbacks
                                      |-> diagnostic/monitor callbacks
                                      -> Z18 callback-83 output path

### B. Sensor acquisition, state staging and snapshots

The acquisition side is spread across Z02/Z04 and signal-specific code; it is not a single monolithic ADC block. A confirmed example is the MAF acquisition path: ADC0 ADDR4 is sampled through the acquisition helper, staged at FFFF17B6 and then appears in the FFFF848E/FFFF8484 state path. Separately, sub_20DCE copies a 0xB7-byte block from FFFF9916 to FFFF9860, producing a periodic diagnostic-visible snapshot. The snapshot operands are not necessarily the live producer cells.

    ADC / input acquisition -> raw or conditioned RAM state
                                    |-> normal control consumers
                                    -> scheduled snapshot -> monitor consumers

Keep the normal-control MAF/airflow path separate from model-based P0101 plausibility monitoring until a direct join is proven.

### C. Pedal demand, torque, airflow and throttle trunk

One of the clearer control arteries begins with a normalized APS value produced at FFFF992E. The periodic snapshot places it at FFFF9878. The pedal-progression path consumes it through the ROM curves at 0x10206 and 0x10CC2, with axis 0x109B4 and Q15 weighting/blend logic, and stages the result toward internal pedal demand at FFFF1000. Z14 contains the larger pedal/torque/QH0/TVO conversion population; Z06 contains airflow/throttle-target conditioning and feedback.

    APS producer -> FFFF992E -> snapshot FFFF9878
                              -> pedal progression / blend maps
                              -> internal pedal demand FFFF1000
                              -> Z14 torque / QH0 / TVO calculations
                              -> Z06 throttle-target feedback

This is a control-state path, not proof that every intermediate quantity is a physical pedal percentage, torque unit or throttle angle.

### D. Fuel and spark output-preparation trunk

The current zone map supports a broad fuel route: Z10 composes enrichment and coolant/load/ADC-derived corrections; Z11 builds per-channel baselines and deltas and performs pulse shaping; Z09 calculates the four injector-channel durations and prepares the handoff to timer logic in Z03. This is a functional route across zones, not a claim that every fuel branch follows one strictly linear sequence.

    enrichment/correction Z10 -> per-channel baseline/delta and shaping Z11
                              -> four-channel duration calculation Z09
                              -> timer/event preparation Z03

The parallel spark route is: ignition correction/preparation in Z08, including the known regular/high-octane/cold trim family, then scheduling through Z03. Raw MBT-relative trim scaling and knock-window interpretation remain specific to their existing calibration evidence.

### E. Monitor and DTC state/reporting trunk

DTC monitor producers are distributed across Z15–Z17. Their shared slot-oriented state is separate from the reporting definitions:

- ROM records: 198 × 12 bytes at 0x12E38.
- Per-slot BE32 descriptor-pointer index: 0x13780–0x13A98.
- Pointed-to option-word population: R13 window 0x113CC–0x116F4.
- Runtime status: FFFFA074 + 3 × slot, 198 × 3 bytes.
- Static group/subcode SupMask-like vector: 84 bytes at 0x12844, consumed by certain trigger paths and a selector-7 list path; it is not a universal global DTC switch.

Z05 reads/assembles diagnostic responses; Z22 handles OBD/Consult reporting. Mode $06 definitions are in R23 and parsed by Z22, but result producers remain separate monitor/control paths.

    Z15/Z16/Z17 monitor paths -> DTC slot writer/status RAM
                              -> record + descriptor/option graph
                              -> Z05 diagnostic assembly
                              -> Z22 OBD/Consult reporting

Do not equate a monitor's existence, a static mask bit, descriptor options, runtime status and report-list eligibility. They are separate gates/objects.

### F. CAN1 transport trunk

The CAN1 path is one of the cleanest communication districts:

    Z20 service-record dispatcher -> HCAN1 transmit-priority registers
    CAN1 receive interrupt/parser Z21 -> 7-byte payload staging at FFFF3DBC
                                             ^
                                             |
                               ROM pointer field 0x163A8 in R22

Z19 is the HCAN1 overrun interrupt/maintenance neighborhood. The internal controller and buffer path is well supported; external peer identity and message semantics are not mapped.

### G. SCI2 lookup/transaction trunk

Z17 contains the caller-side state machine that selects the two R22 lookup windows at 0x154E0 and 0x15529. The bytes feed two distinct Z12 helper paths: guarded sub_5CD8C and direct-index sub_5D2AC. The latter uses a two-pass exchange derived from the selected byte (2x, then 2x+1), with response bytes assembled into a word written through a RAM pointer. The lookup windows describe normal phase progression, not a guaranteed global bound under stale/corrupt state. External serial peer, protocol and response units remain unknown.

    Z17 state/phase logic -> R22 byte-sequence lookup -> Z12 SCI2 helper
                                                   -> RAM response destination

### H. Initialization and state seeding

Z02's sub_24EA8 copies 274 BE32 longwords from R24 [0x16CD0,0x17118) into RAM [FFFFB61C,FFFFBA64). R24 is therefore a real initialization source for a RAM state block; it is not a continuation of the adjacent Mode $06 rows. The exact consumer semantics of every copied word are not established by the copy alone.

## 5. Cross-neighborhood structures that explain why the map needs overlays

| Logical structure | Physical objects joined | Functional connection |
|---|---|---|
| Main / secondary calibration relationship | R12 plus mirror envelope beginning in R13 and continuing through R14 | Selected Z06/Z08/Z14 control paths consume paired Main/Trustful objects; 27/27 tested payloads matched, not a whole-bank census |
| DTC slot graph | R13 option targets + R15/R16 record rows + R17 pointer index + RAM FFFFA074 status | Distributed monitor writers and Z05/Z22 readers use the shared slot index |
| Consult Mode $22 directory | R19 | Z22 reporting/dispatch neighborhood; do not merge with R20 CID-like rows |
| CID-like four-byte bank | R20 [0x14664,0x148A4) | Reader/semantics not established; do not label it a SupMask |
| Runtime extrema sampler | R20/R21 [0x15060,0x15160) + RAM FFFFA69A–FFFFA6F9 | Z16 routine at 0x815B0 samples selected RAM byte/word values into min/max accumulators |
| SCI2 sequence lookup | R22 [0x154E0,0x1558C) + Z17 callers + Z12 helpers | Two distinct serial transaction routes |
| CAN receive staging | R22 pointer at 0x163A8 + FFFF3DBC RAM buffer + Z21 parser | Receive payload handoff |
| Mode $06 reporting | R23 [0x16750,0x16CB0) + Z22 parser/formatter | Report definitions are separate from the runtime test-result producers |
| Bulk initialization copy | R24 [0x16CD0,0x17118) + FFFFB61C–FFFFBA64 RAM | Z02 copy routine initializes a separate RAM block |

## 6. Districts deliberately left fuzzy

These are not failures of the map; they are the places where a broad orientation map should stop rather than invent a street:

1. **Z17 (0x90000–0xAE670)** is the largest mixed executable envelope. It needs subdivision by repeated caller/callee/dataflow clusters, not address-size heuristics.
2. **Z13 (0x5FA70–0x644B2)** remains a low-confidence stateful lookup/qualification routine. It is not proven VVT.
3. **R13** is mixed and contains unresolved prefix/gap bytes as well as DTC options and mirror objects.
4. **R20** has distinct CID-like, copied-buffer and operational lookup objects; the complete role of the CID-like bank is not established.
5. **R21 [0x15160,0x154D0)** remains mixed/unclassified. The R21 extrema lists are resolved; the rest of the region is not.
6. **R22** is mixed structured data, not a vector/command table as a whole. Its SCI2 tail overrun/stale-state caveat remains.
7. **R23 Mode $06** is a well-defined reporting-definition family, but names/units for every test and the producer bridge remain incomplete.
8. The CAN1 and SCI2 internal routes are mapped farther than their external networks: peer, application protocol and payload meanings remain open.
9. R04, R09 and R31 are active/pattern/trailer islands without reliable semantic owners.

## 7. Suggested use of this atlas

For orientation, start at the neighborhood table, then pick a zone and follow one arterial to its data overlay and RAM endpoints. Do not resume whole-image scanning just to improve the picture. The most efficient next broad pass is a **small set of pathway cards**—one page each for (1) scheduler/snapshots, (2) pedal/torque/throttle, (3) fuel/spark/timer, (4) monitor/DTC/reporting, and (5) CAN/SCI2. Each card should name its source, transformation, state handoff, output/consumer, confidence and missing bridges. Only trace a local gap when the connection changes the route map.

## 8. Sources reused

- EVIDENCE/EL19A_ROM_CARTOGRAPHY_V3_2026-12-26.md — physical/logical model, regions, Main/Mirror relationship, DTC slot graph and Mode $06/initialization split.
- EVIDENCE/EL19A_ROM_CARTOGRAPHY_V4_R20_R22_2026-12-26.md and EVIDENCE/EL19A_ROM_CARTOGRAPHY_V4_REGIONS.tsv — R20–R22 object map.
- EVIDENCE/EL19A_ROM_CARTOGRAPHY_V4_LOGICAL_OVERLAYS.tsv — L17–L29 lookup, extrema, SCI2, CAN1 and OBD overlays.
- EVIDENCE/EL19A_ROM_CARTOGRAPHY_V9_R21_RAM_EXTREMA_ARRAY_TRACE_2026-12-26.md — resolved cross-region extrema sampler.
- EVIDENCE/EL19A_MAIN_APP_FUNCTIONAL_ZONES_V1.md/.tsv — Z01–Z22 functional zoning and confidence.
- EVIDENCE/EL19A_DTC_SUPMASK_DESCRIPTOR_TRACE_2026-12-26.md — DTC records, descriptors, options and static group/subcode mask.
- EVIDENCE/EL19A_DTC_SENSOR_ACTUATOR_DEEP_TRACE_2026-12-25.md — selected sensor/monitor and normal-control relationships.
- EVIDENCE/EL19A_RUNTIME_DATA_BLOCK_16678_INVESTIGATION_2026-12-24.md — R23/R24 adjacent data distinction and unresolved schemas.

Disposition: RECORD_ONLY. This atlas changes no physical region boundary, functional-zone boundary, logical overlay address, ROM byte, listing, calibration definition/scaling, scanner/tool source or work-order lifecycle.
