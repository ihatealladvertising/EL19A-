# EL19A main application — functional-zone refinement V2

**Date:** 2026-12-28  
**Disposition:** RECORD_ONLY; structural cartography refinement.  
**Target:** Nissan VERSA `f501.bin`, 1 MiB, FID `8CMCKRN5`, SH7058 / SH705822N.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Result and method

This V2 refinement preserves all **22 top-level functional-zone boundaries** and the exact V1 partition of `[0x020404,0x0C2CC8)`. It adds a structural sub-zone overlay for Z07, Z10, Z13, Z14, Z15–Z17 and Z20–Z22, along with refreshed confidence descriptions.

The read-only sweep correlated the target ROM, resolved listing, the 198-slot DTC atlas, the 122-entry callback list at `0x2187C`, and the noncanonical V24 preview. The pointer join uses 32-bit `.data.l` references and excludes 16-bit immediate collisions. A structural pointer/reference join supports code/data association, but does not alone prove physical sensor identity, engineering units, a complete DTC trip gate, an external ECU peer or an actuator output.

The 122-entry list at `0x2187C` is invoked by `sub_20DCE` in **Z01**; the interrupt-side caller is in Z02. Callback membership is evidence of scheduled reachability into a zone, not zone ownership or proof that the whole destination zone is one subsystem.

## 2. Refreshed top-level zone table

The existing address ranges and V1 byte/code/data/function counts remain unchanged. Confidence here reflects the best-supported structural grouping, not every physical interpretation within the zone.

| Zone | Range `[start,end)` | Refined functional description | Confidence |
|---|---|---|---|
| Z01 | `020404–021A9C` | Interrupt/task dispatch implementation, including 122-entry callback loop and separate 62-entry ATU31 task group. | HIGH |
| Z02 | `021A9C–025D36` | Interrupt-side entry, snapshot caller, shared arithmetic/lookup helpers and status predicates. | HIGH |
| Z03 | `025D36–02A000` | Timer capture/compare, event scheduling and shared four-channel `DCNT8A–D` scheduler. | MEDIUM_HIGH |
| Z04 | `02A000–031DAA` | ADC acquisition, SCI1 RX/TX/TEI and diagnostic request dispatch. | MEDIUM |
| Z05 | `031DAA–036A26` | DTC/status record readers and response assembly; Z05 tail initiates `0x0FEE0` transfer-curve lookup consumed by Z06. | HIGH |
| Z06 | `036A26–03B2B0` | Airflow/throttle-target conditioning, filtering, ADC-derived correction and feedback state. | MEDIUM_HIGH |
| Z07 | `03B2B0–040000` | Knock-control option/scalar support, idle/start-up coolant curves and idle-air feedback, with timer/ADC/SCI2 bridges. | MEDIUM |
| Z08 | `040000–04A784` | Ignition calculation, mode-dependent correction and spark/timer preparation. | MEDIUM_HIGH |
| Z09 | `04A784–04B498` | Four-channel fuel-duration calculation and timer handoff. | HIGH |
| Z10 | `04B498–052B6E` | Engine-load/coolant correction, ramp limiting, enrichment and cranking-fuel candidate paths. | MEDIUM_HIGH |
| Z11 | `052B6E–05D2AC` | Per-channel fuel baseline/delta generation, shaping and mixed timer/channel logic; selected SCI2 calls. | MEDIUM |
| Z12 | `05D2AC–05FA70` | SCI2 transaction helpers plus separate timer/event service; caller into Z13. | MEDIUM |
| Z13 | `05FA70–0644B2` | Dominant stateful routine `sub_5FA70`, shared RAM-state calculations, embedded lookup family and Z14 record-helper calls. | MEDIUM structural; LOW physical semantics |
| Z14 | `0644B2–070000` | APS/TPS, ETC torque, QH0/ADNV flow conversion, gear/ASCD inputs and throttle-progressivity stages. | MEDIUM_HIGH overall; HIGH for mapped subpaths |
| Z15 | `070000–080000` | Central DTC status writer and MAF, misfire, fuel-trim and other monitor families. | HIGH for DTC mechanics; gates vary per slot |
| Z16 | `080000–090000` | Distributed speed, integrity, throttle, cam, overheat, cruise/CAN, crank/cam, input-speed and A/F monitor clusters plus event/history support. | MEDIUM_HIGH |
| Z17 | `090000–0AE670` | Nine mapped emissions/sensor/EVAP/ETC/transmission/serial-diagnostic districts with three explicit gaps. | MEDIUM_HIGH structural; semantics remain monitor-specific |
| Z18 | `0AE670–0AFB1A` | Periodic callback and Channel-7 BFR7B state/output route; lookup outputs remain distinct from the output path. | MEDIUM |
| Z19 | `0AFB1A–0AFE5A` | HCAN1 overrun interrupt and adjacent controller/mailbox maintenance. | MEDIUM_HIGH |
| Z20 | `0AFE5A–0B437E` | Service-record dispatcher and HCAN1 transmit-priority/request path. | MEDIUM_HIGH |
| Z21 | `0B437E–0B5818` | HCAN1 receive interrupt, frame parser, payload staging and status/ack handling. | HIGH for receive/parser mechanics |
| Z22 | `0B5818–0C2CC8` | Diagnostic/reporting builders, including Mode 01 and Mode $06 construction. | MEDIUM_HIGH |

## 3. Sub-zone overlay

The entries below are mapped clusters/windows, not a new partition. Where a zone is only partly mapped, all other bytes remain within the original mixed envelope.

### Z07 — knock, idle/start-up coolant and idle-air feedback

- `0x3BAB0–0x3DAB0`: integrator limits, knock-control scalar/option candidates and idle/start-up coolant curves. Relevant objects include `0x08231`, `0x082E0/0x082E1`, `0x08CD1`, `0x087CB`, `0x0EDD8`, `0x0EDE8`, `0x0F146`; callback #35 is associated with this area.
- `0x3E2B0–0x3FAB0`: option gate, idle/start-up coolant and idle-air feedback curves/state, including `0x08542`, `0x0EDC8/0x0EDD8`, `0x0EE08`, `0x0EE28`, `0x0EFC4`, `0x0EFDC`; callback #36 and Z03 timer/ADC support are associated.
- Upgrade from MEDIUM_LOW to MEDIUM is justified for the mapped clusters. The knock input's physical pin and the meaning/units of individual coolant objects remain separate questions.

### Z10 — load/coolant/ramp and enrichment/cranking

- `0x4B498–0x4D498`: load `0x0E0A2`, coolant multiplier `0x0DE5E`, timing clamp `0x0AC12`, signed ramp limiters `0x0829A/0x0829E/0x0829F), with Z03 helper routes.
- `0x4D498–0x50498`: high-ECT enrichment `0x09272`, target AFR `0x092F2`, combined fuel/ECT `0x0950A`, cranking fade `0x09276`, and injector latency/battery candidates `0x08578/0x08E64`. Other lookup tails include `0x850C`, `0x87A8`, `0x8840`, `0x8D34`, `0x8ECA` and `0x9508`.
- `0x50498–0x52B6E`: internal enrichment/state helpers and shared ADC support, including the terminal Z04 `sub_2AA64` helper route.
- Twelve callback associations support scheduled use. Z10 remains heterogeneous; `0x08578/0x08E64` remain candidates until query, scaling and unit contracts are closed.

### Z13 — stateful calculation with no direct DTC-writer callsite

Z13 is dominated by `sub_5FA70`, entered from Z12 at `0x5FA28`. It uses RAM clusters `FFFF8E22–FFFF8E54`, `FFFF9056–FFFF9274` and shared state including `FFFF1054`, `FFFF1C6C`, `FFFF1C78`, `FFFF1D99`, `FFFF2150`, `FFFF34B3`, `FFFF8494`, `FFFF84B4` and `FFFF84D4`. Embedded lookup references include `0x0E032`, `0x0E03A`, `0x0E04A`, `0x0E520`, `0x0E668`, `0x0EEDE`, `0x0F8BE`, `0x0F962`, `0x0F9C2` and `0x0FF00`. It calls the Z14 record helpers `sub_644B2/sub_644FE/sub_64522`.

No direct `sub_71F74` or `sub_A6E1C` DTC-writer callsite is present inside this Z13 routine body. The P0181 / slot `0x8F` writer association is in Z17 `sub_960A8`; do not relocate that writer to Z13. Z13's query/clamp structure is established, while VVT/VTC, EVAP/purge or other physical assignments remain unproven.

### Z14 — APS/TPS, ETC torque, QH0/ADNV, gear/ASCD and progressivity

Thirty-five of the 122 callback entries (about 28.7%) are reported as associated with Z14. Six working address windows are:

| Address range | Structural cluster | Anchors |
|---|---|---|
| `0x644B2–0x664B2` | APS/TPS limits, target throttle opening and IAC command preparation. | `0x10F8A`, `0x0EFFC`, P2101 association at `sub_65EBA`. |
| `0x664B2–0x684B2` | Knock-enable/raw-vector gates and ETC torque/blend work. | `0x087CB`, `0x091EE`, `0x10286`, `0x102E6`, `0x121C4`, `0x123C4`, `0x090CC`. |
| `0x684B2–0x6A4B2` | QH0 / ADNV throttle-flow conversion. | `0x10AC4/0x10AE4`, `0x10EEA`, `0x10F2A`, `0x1100A`, `0x0B622`, `0x08F67`. |
| `0x6A4B2–0x6C4B2` | Gear-ratio estimation, ASCD/cruise road-load/speed and QH0 blend. | `0x10BA4`, `0x095A6`, `0x10BC8`, `0x0971A`, `0x10D12`, `0x10D6A`. |
| `0x6C4B2–0x6E4B2` | Torque-to-throttle surface family and P1212 hook. | `0x0C756/0x0C956/0x0CB56/0x0CD56`, `sub_6DF26`. |
| `0x6E4B2–0x70000` | ETC threshold, pressure compensation and APS progressivity. | `0x0AB62`, `0x0C2D6`, `0x10206/0x10226/0x10246`, `0x0C3D6`. |

`0x0C3D6` remains specifically a Q15 pedal-progressivity blend weight, not a generic torque-compensation scalar. `FFFF84EA` is connected to service-populated state and PID 0x21/0x31 distance-counter paths, but its physical identity and units remain unresolved. These software stages do not prove the physical throttle-motor drive path.

### Z15 — DTC writer and monitor families

The central writer `sub_71F74` updates the three-byte status record at `FFFFA074 + 3×slot`. The 198-slot atlas distinguishes record identity, descriptor options, static SupMask, writer sites and gate evidence.

- **MAF:** P0101 slot 132 is a model-based monitor path through `sub_76736`; P0102/P0103 slots 133/134 are separate ADC4 circuit-monitor paths. Do not merge P0101 with the direct ADC4 monitors or normal PID-0x10 airflow calculation.
- **Misfire:** P0300–P0304 slots 6–10 have direct writer paths in the `sub_70D1A` family and a separate threshold classifier `sub_795AE`. The exact classifier-to-each-writer branches and raw input units remain open.
- **Fuel trim:** P0171/P0172 slots 152/151 are associated with `sub_7C55C → sub_7C9EC → sub_71F74`; the normal injector-control path remains separate.
- Park/neutral and downstream oxygen/heater monitors occupy additional Z15 clusters; a writer hit is not a complete trip/clear-gate reconstruction.

Atlas gate dispositions remain distinct: 11 manually confirmed trigger gates, 84 same-function mask/writer candidates requiring branch review, 76 writer-bearing rows without an exact fixed-mask join, and 27 rows with no writer site in the crosswalk. These counts do not imply equal confidence or completeness.

### Z16 — distributed diagnostic clusters

| Address window | Structural cluster | Anchors and caveat |
|---|---|---|
| `0x808BC–0x81540` | Vehicle-speed/transmission-speed and ROM/EEPROM integrity. | `sub_808BC`, `sub_80EB6`, `sub_80F32`, `sub_81350`, `sub_81440`; P0500/P0720/P0603/P0605 associations. |
| `0x816FE–0x82C00` | TPS2, intake-cam diagnostic, transmission and overheat. | `sub_825AC` P0011/P0075-associated path, `sub_82660` P1700, `sub_828D0` P0217. Diagnostic identity does not prove an actuator pin/output. |
| `0x82DF8–0x84500` | ASCD/cruise switches, speed and CAN-communication diagnostics. | `sub_82DF8/sub_831DC/sub_83B2C`; U1000/U1001/U1010 family. External peer identity remains open. |
| `0x84FB2–0x86670` | CKP/CMP synchronization, intake-cam and input/turbine-speed monitors. | `sub_84FB2/sub_85190/sub_8531E/sub_8566C/sub_862D4`; P0335/P0340/P0011/P1715 associations. |
| `0x86900–0x8A300` | Upstream A/F and heater monitor population. | Mode 01 / MID 41-related paths and P013x/P2A00 family; not every slot-specific writer/gate is closed. |

These are mapped windows, not a complete contiguous partition of Z16. The 15 callback entries reported as entering Z16 strengthen scheduled-monitor classification. Event/history support remains part of the zone.

### Z17 — nine mapped districts and three explicit gaps

The mapped districts cover **94.98%** of Z17. Retain the three unmapped gaps rather than interpolating.

| District | Address range | Structural classification |
|---|---|---|
| 1 | `0x090000–0x0928FA` | Pre-catalyst/cold-start/emissions diagnostics; `sub_91AD0` writer associations include slots `0xC3` P1421 and `0xC2` P1422. |
| 2 | `0x0928FA–0x094200` | Catalyst-efficiency / P0420 family with MID-21 association; `sub_9293A/sub_92B7E/sub_93DDE` have slot-11 references, but the complete slot-specific monitor gate is not established. |
| 3 | `0x094200–0x098A00` | Idle, knock, IAT, fuel-temperature, ECT, VSS, APP and TPS plausibility suite. Includes P0506/P0507, P0327/P0328, P0112/P0113/P0127, P0181/P0182/P0183, P0125/P0116/P0117/P0118, P0500, APP P212x/P2138 and TPS P022x/P012x associations. `sub_960A8` is the P0181 slot-143 writer. |
| 4 | `0x098A00–0x09D390` | Z17→Z12 SCI2 caller, brake-switch and integrity diagnostics, including P1805/P0605/P0448 associations. `sub_9908A` calls the Z12 SCI2 helper path. |
| 5 | `0x09D390–0x0A4E30` | MAP, EVAP, fuel-level and tank-pressure diagnostic family, with P0106/P0107/P0108, P044x/P045x and P0460–P0463 cohorts. Purge/vent actuator output is not inferred. |
| — | `0x0A4E30–0x0A5090` | **Unassigned gap:** `0x260` bytes. |
| 6 | `0x0A5090–0x0A8E00` | EVAP task/state orchestration and thermostat/P0128 monitor cluster; `sub_A5090/sub_A58AE/sub_A6B30/sub_A6E1C`, `sub_A8252/sub_A8736`. |
| — | `0x0A8E00–0x0A9700` | **Unassigned gap:** `0x900` bytes. |
| 7 | `0x0A9700–0x0AB050` | ETC/throttle, pressure/temperature option and power-steering-pressure diagnostics; P0120/P0643/P2101/P2119/P0122/P0123/P1225/P1226/P2103/P0550 associations. |
| — | `0x0AB050–0x0ABD58` | **Unassigned gap:** `0xD08` bytes. |
| 8 | `0x0ABD58–0x0AC300` | Transmission-oriented `sub_ABD58` DTC relay/writer cluster. The atlas indexes 30 writer calls here; the proposed 27-code family list is not proof of 27 individually reconstructed SupMask gates. |
| 9 | `0x0AC300–0x0AE670` | Accel/decel fuel-compensation references, SCI2 serial-diagnostic cohort and P1610–P1615. `sub_AE258` has six individually confirmed static SupMask and secondary runtime-qualifier gates; peer/protocol and fault causes remain unknown. |

**Corrected gap arithmetic:** `0x0AB050–0x0ABD58 = 0xD08` bytes (not `0x708`). Total gaps are `0x260 + 0x900 + 0xD08 = 0x1868` (6,248 bytes). Z17 spans `0x1E670` (124,528 bytes); mapped regions total `0x1CE08` (118,280 bytes), or **94.98%**. Unassigned gaps remain explicitly open.

### Z20–Z22 — transport, callback descriptors and reporting

- **Z20:** `sub_AFE5A` walks service records and writes HCAN1 transmit-priority/request registers. This proves controller request mechanics, not a specific external peer or payload identity.
- **Z21:** `INT_HCAN1_RM1` services receive mailboxes 30/29/27; `sub_B437E` parses frame length/type; `sub_B5392` stages seven payload bytes through the ROM pointer field at `0x163A8` into `FFFF3DBC`. Receive/parser staging is target-proven; peer and message semantics are not.
- **Z22:** Mode 01 response construction and Mode $06 result formatting/reporting are established; they are not necessarily the monitor inputs or result producers.

**Descriptor boundary:** WO65026 establishes `0x163A4` as a U32 pointer selector for RAM callback-record bases (`FFFF3BA4` / `FFFF3DBC`) and ROM descriptor records rooted at `0x163B0`, with a 24-byte stride and observed fields at `+0x10` / `+0x14`. Legal index domains and complete extents remain unresolved. This does **not** establish the proposed full `0x41–0x49` / `0x50–0x7E` service-code-to-handler map.

Keep `0x165F0` as a separate byte-array lookup until the Z21 parser's index computation and the lookup's downstream consumer are traced. Do not merge it with the `0x163A4` pointer selector or promote the supplied service-code map. The map remains **UNVERIFIED / NOT PROMOTED**.

## 4. Confidence and interpretation rules

1. DTC identity is slot-specific; duplicate P-codes remain separate records in the 198-slot atlas.
2. A writer association is not a complete monitor. Keep confirmed gates, same-function candidates and writer-only rows separate.
3. MID/Mode $06 descriptor/reporting associations do not prove the upstream monitor input, threshold or normal-control path.
4. Calibration references are structural anchors, not unit proof. V23 remains the canonical working XML/XDF; V24 is a noncanonical label-only preview and is not independent target proof for new table semantics.
5. `FFFF85D1`, `FFFF1E68` and `FFFF84EA` occur as `.res.b` declarations rather than direct `.data.l` pointer objects. A missing literal pointer hit is not evidence of no use; GBR-relative fields and structure offsets require their own producer/consumer traces.

## 5. Next bounded discriminators

- **Z07:** close idle/start-up coolant query/consumer contracts and keep knock-input pin mapping separate.
- **Z10:** close `0x08578/0x08E64` query and scaling contracts; separate enrichment, cranking and battery correction.
- **Z14:** trace `FFFF84EA` producer/consumer and the remaining `FFFF85D1/FFFF1E68` chains without assuming physical units.
- **Z15–Z17:** continue slot-specific branch/gate checks for open catalyst, EVAP, APP/TPS and transmission paths; do not repeat already confirmed P1610–P1615 or P0605 gate work.
- **Z20–Z22:** trace the Z21 parser index into `0x165F0`, identify the lookup output and follow its consumer separately from the `0x163A4/0x163B0` callback structures.

## 6. Sources and non-changes

- V1 exact 22-zone partition: `EL19A_MAIN_APP_FUNCTIONAL_ZONES_V1.md`
- V14 detailed zone inspection: `EL19A_ROM_CARTOGRAPHY_V14_DETAILED_ZONE_INSPECTION_2026-12-26.md`
- DTC atlas: `EL19A_DTC_198_SLOT_ATLAS_2026-12-26.md`, row TSV and mask-to-writer matrix
- WO65026 callback/descriptor reconstruction; WO90380 first-pass cartography; WO90383 flash-script capability boundary
- Z06 ADC, Z08 thermal/timing, Z14 pedal, Z16/Z17 and Z18 spot-checks; Z13 V19/V20 evidence notes
- V24 Nissan ignition symbol label-only preview evidence

**Disposition:** RECORD_ONLY. No top-level boundary, ROM byte, LST, A2L, XML/XDF, calibration value, axis/scaling, tooling or work-order lifecycle changed. This is a functional sub-zone overlay, not a new ROM partition or release validation.
