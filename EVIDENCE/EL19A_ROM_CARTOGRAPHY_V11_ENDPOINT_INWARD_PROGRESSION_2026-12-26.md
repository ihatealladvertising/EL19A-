# EL19A f501 ROM cartography — endpoint-inward progression (V11)

Date: 2026-12-26  
Disposition: RECORD_ONLY / next-step progression map. This pass reuses established DTC, sensor, actuator, final-consumer, snapshot and functional-zone evidence. It does not launch a new whole-ROM scan, re-decode the listing, change calibration definitions or alter work-order lifecycle.

Target: VERSA f501.bin, 1 MiB, FID 8CMCKRN5, SH7058 / SH705822N.  
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
Pinned listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## 1. Strategy: walk inward from known leaves

Use the existing DTC writers and final-consumer endpoints as fixed starting nodes. For each starting node, move one edge upstream at a time:

1. **Terminal endpoint** — hardware register, software status record, or external diagnostic response buffer.
2. **Immediate writer/consumer** — exact routine and callsite that updates or feeds the endpoint.
3. **RAM handoff** — the argument, effective address, return value, counter or state field passed between routines.
4. **Upstream producer** — routine or copy path that creates that RAM value.
5. **Shared hub** — a scheduler, snapshot engine, state block, lookup helper, event/timer service or dispatcher reached by more than one independent branch.
6. **Upstream origin** — acquisition, timer/capture, ROM object, service input or initialization source.

Do not jump directly from a DTC name to a physical sensor, or from an output register to an external component. A hop is accepted only when its callsite/branch, effective RAM address or register transfer is evidenced. Shared address proximity, shared helper use or similar donor naming is not enough.

Every edge should be recorded as one of:
- **PROVEN:** exact target instruction/call/EA or copy relationship.
- **BOUNDED:** supported within a stated caller or address window; alternate paths may remain.
- **CANDIDATE:** useful convergence hypothesis, not yet a confirmed edge.
- **NEGATIVE:** a specific searched route did not produce the proposed connection.

## 2. Seed set already available

The existing evidence gives us more than one kind of terminal:

| Seed class | Known endpoint / leaf | Immediate upstream anchor |
|---|---|---|
| Injector delivery | ATUII DCNT8A–D compare words FFFFF640–FFFFF646, DSTR FFFFF666 | sub_28794, input base FFFF1276, fire mask FFFF100E |
| Ignition timing | ATUII GR5A/B FFFFF4E2/F4E4, GR11A/B FFFFF5C2/F5C4 | sub_27720, preceded by sub_470CC / sub_4410E |
| DTC event/status | FFFFA074 + 3*slot, 198 three-byte slots | sub_71F74 and related status helpers |
| DTC descriptor/listing | ROM records 0x12E38, pointer index 0x13780, option targets in R13, static group/subcode vector 0x12844 | Z05 readers/response construction and Z22 reporting/list builders |
| Mode 01 reporting | Caller-provided response buffer | sub_B89FE PID dispatcher in Z22 |
| Mode $06 reporting | R23 descriptor rows 0x16750–0x16CB0 | Z22 parser/formatter; monitor-result producers are separate |
| CAN1 receive | Seven-byte payload staged at FFFF3DBC | Z21 parser, destination pointer field 0x163A8 in R22 |
| SCI1 transmit | SCI1_TDR1 = FFFFF00B | sub_2C0EA and INT_SCI1_TXI1 |
| SCI2 transmit/transaction | SCI2_TDR2 = FFFFF013 | Z12 transfer helpers and INT_SCI2_TXI2; R22 sequences feed selected helper routes |

These are not all equivalent endpoints. A timer compare is a peripheral scheduling sink; a DTC status slot is a software-state sink; an OBD response buffer is an external-reporting sink.

## 3. First-hop map: terminal to next known node

### A. Injector branch — strongest end-to-end control spine

The confirmed inward route is:

    ATUII DCNT8A..D
        <- sub_28794
        <- U16[FFFF1276 + 2*ch] and U8[FFFF100E]
        <- sub_4A784 / sub_4A912 / sub_543CC
        <- S16[FFFF119C + 2*ch], FFFF1D6E and channel state
        <- sub_5425C and sub_4E144/sub_4E034
        <- FFFF1C9A / FFFF1C9E / FFFF1C8C
        <- fuel-enrichment and correction branches

The earlier report's unresolved-producer statement for FFFF119C+2*ch is superseded: sub_5425C writes the signed channel value in its later block at 0x5433E–0x5436A. The enrichment trace also joins the separate correction branches at FFFF1C9E, converts to FFFF1C9A, and feeds sub_5425C.

**Next useful hop:** do not retread the established enrichment math. Follow the shared state inputs into FFFF1C9E/FFFF1C9A and the source blocks around FFFF1054; compare those same state fields against the ignition branch. The remaining unknowns are physical units, exact channel-to-cylinder/pin assignment, external EXTAL frequency and whether timer counts equal electrical on-time.

### B. Ignition branch — parallel timer spine, shared state neighborhood

The known route is:

    ATUII GR5/GR11 compare outputs
        <- sub_27720 and timer/event update paths
        <- sub_470CC
        <- sub_46E42 / sub_4410E / sub_472DC
        <- FFFF1992, FFFF85CB, FFFF108D..FFFF108F
        <- sub_472DC and 0x09B2E/0x09C2E/0x09DAE lookup outputs
        <- cam/crank and operating-state inputs

sub_472DC stores raw table outputs at FFFF1324/FFFF1325; sub_4410E masks bit 7 and derives downstream byte state; sub_46E42 produces FFFF1992; sub_470CC prepares FFFF85CB and calls sub_27720. The exact timer register route is established, but physical spark-degree conversion and external coil/pin assignments remain qualified.

**Next useful hop:** backtrace the cam/crank/event inputs feeding the sub_4B5B0 / 0x0DE5E and sub_472DC path, then compare with the capture/event structures used by P0300/P0340. This is a likely bridge from ignition timing to the Z03 timebase and Z16 roughness/misfire processing.

### C. DTC branch — use slot writers as junctions, not endpoints of the investigation

The stable DTC graph is:

    monitor-specific threshold/state path
        -> sub_71F74 / related status helpers
        -> FFFFA074 + 3*slot
        -> ROM record / descriptor-pointer / option-word graph
        -> Z05 diagnostic assembly and Z22 reporting/list paths

The per-slot record, descriptor pointer, pointed-to option word and three-byte RAM status are distinct objects. The static group/subcode vector at 0x12844 is another distinct object; its trigger polarity is proven for two particular DTCs and it also filters one selector-7 listing path. The 198-row matrix contains candidate joins, not 198 proven complete trigger controls.

**Next useful hop:** group DTCs by their first RAM input block and monitor root, not by P-code alone. Follow representative cohorts into producer families:
- APP/ETC: P2122/23, P2127/28 and P2135, using FFFF9860 snapshot operands and their FFFF9916 source counterparts.
- Airflow: P0101 versus P0102/P0103, preserving the distinction between the model-based monitor and ADC4 acquisition/airflow-conditioning route.
- Temperature: P0117/P0118/P0125 and probable IAT family, using FFFF84B4, FFFF84D4 and snapshot fields.
- EVAP: P0455/P0456, using the sub_A4664 branch family and its FFFF2150 / FFFF84B4 / FFFF9860 inputs.
- Misfire/cam/crank: P0300 and P0340, using FFFF3454, FFFFB5E6, FFFF1F9A, FFFF3370 and timer-capture/status inputs.
- Fuel correction: P0171/P0172, where the monitor state already touches fuel/control state around FFFF1054, FFFF2150, FFFF2F00 and FFFF1860.

For each cohort, separate diagnostic input, normal-control use, and fault response. Do not assume a DTC writer's existence proves an actuator fallback.

### D. Snapshot bridge — the most useful data-side hub to reach next

sub_20DCE is a high-value upstream hub because it performs scheduled RAM-to-RAM copies and scalar mirrors. One exact example copies 0xB7 bytes from FFFF9916 to FFFF9860. This makes several monitor-visible fields aliases of a live/source block, not independent acquisition results.

Confirmed examples include:
- FFFF9866 <- FFFF991C for P2122/P2123.
- FFFF986A <- FFFF9920 for P2127/P2128.
- FFFF9870/72/74/76/7A <- FFFF9926/28/2A/2C/30 for the P2135-related vector fields.
- FFFF9878 <- FFFF992E, the normalized APS value consumed by the pedal-progression path.

**Next useful hop:** start with source-side fields FFFF991C, FFFF9920, FFFF9926–FFFF9930; identify their writers and see whether acquisition or normal-control paths converge before the snapshot. Keep snapshot freshness/order separate from sensor identity.

### E. Mode 01/Mode $06 reporting — reporting fan-in after the monitor/control map

Mode 01 response construction fans into sub_B89FE and its PID-specific source reads. The reporting sink inventory includes 43 PID blocks. Do not trace all 43 independently at the outset: first cross-match the PIDs with RAM cells already found on the DTC and final-consumer paths (RPM, load, throttle/pedal, temperatures and fuel-equivalence operands), then trace only common source families.

Mode $06 definitions are a separate 43-row table in R23, parsed by Z22. The exact producer that populates each result value is not automatically the descriptor's adjacent source pointer; keep definition parsing and result production as two branches until a real bridge is found.

### F. CAN/SCI transport — two separate communication roads

- **CAN1:** R22 pointer 0x163A8 -> FFFF3DBC is consumed by Z21's seven-byte receive staging path. Start with the first code consumers of the staged buffer, then follow their state/message dispatch into Z20's service-record transmit side only where an explicit relation exists. Z19 is a controller/overrun maintenance branch, not the payload parser.
- **SCI1:** sub_2C0EA / INT_SCI1_TXI1 feed FFFFF00B; the current seed exposes FFFF810A, transmit index FFFF8210 and count/bound FFFF820E. The queue producers and complete TX/RX dispatch remain open.
- **SCI2:** several helpers feed FFFFF013; generic command/buffer transfers and the R22 two-phase lookup transactions are different caller branches. Continue the specific R22 route through the sub_5D2AC response destination/consumer before assigning external protocol meaning. The PCDR bit-4 transition around SCI2 is transfer-associated, but external pin/device identity is not established.

## 4. Candidate shared hubs and why they matter

| Hub | Role established | Why it is a convergence candidate | What not to assume |
|---|---|---|---|
| Z02 / sub_20DCE callback and snapshot path | 122 callback slots and scheduled snapshot/copy work | Sensor, monitor, and control paths share execution cadence and RAM aliases | One callback table does not mean all callbacks run at the same rate/order |
| sub_71F74 | Slot/event status writer and descriptor/handler dispatch | Many monitor roots converge on shared three-byte status handling | Not every DTC has the same caller gate or same fault response |
| FFFF1054-based state block | Fuel channel, ignition and operating-state accesses | Multiple control branches share stable GBR-relative state fields | Not a single fully decoded structure or one universal control bus |
| FFFF2150-based state/work area | Monitor intermediates, counters and control/diagnostic staging | Several DTC roots and lookup families touch the same base | Shared base does not make every offset one subsystem |
| sub_22xxx helper family | Interpolation, lookup, arithmetic and copy helpers | Many ROM tables and RAM queries converge on common computational utilities | A common helper is infrastructure, not proof of shared physical signal meaning |
| sub_28794 | ATUII DCNT8 compare scheduling | Terminal output convergence for the four-channel injector path | Does not by itself prove external injector pins or pulse duration |
| sub_27720 | Timer/event compare preparation and ATU-II updates | Terminal scheduling convergence for the ignition/event path | Do not merge all Timer1/5/11 writers into one function |
| sub_B89FE | Mode 01 PID dispatcher/response-buffer writer | Many monitor/control values converge at external reporting | A reporting read does not prove normal-control authority |
| Z20/Z21 | HCAN1 transmit request and receive parser | Transport-level convergence for internal CAN activity | No external BCM/NATS/peer semantics without payload/ID proof |

The strongest common **software-control neighborhood** currently visible is the combination of Z02 scheduling/snapshot work plus shared RAM state blocks. The strongest **terminal output hubs** are separate by output family: sub_28794 for Timer8 injector scheduling and sub_27720 for the ignition/event timer path.

## 5. Suggested progression order

This is the order that maximizes cross-link yield while minimizing repeated work:

1. **APP/ETC snapshot source block** — trace FFFF991C, FFFF9920, FFFF9926–FFFF9930 upstream from the known P212x/P2135 monitor and APS normal-control aliases. This should connect DTC roots to acquisition and pedal control without re-opening the monitor comparisons.
2. **Fuel/ignition shared state neighborhood** — use FFFF1054 as the join between the closed injector route and the ignition route. Resolve only fields read by both, and identify the producer/callback for each; do not decode the whole region as a struct.
3. **DTC cohort source blocks** — temperature, EVAP, airflow and misfire/cam-crank in that order, each with one representative positive path plus a negative/control path. Grow only when another root reaches the same source or producer.
4. **Timebase and event hub** — correlate Z03 capture/compare sources with P0300/P0340 and the ignition timer sinks. Keep capture inputs, software event counters, and timer compare outputs as distinct node types.
5. **Reporting and communication fan-in** — cross-match Mode 01 PID inputs with already mapped RAM, follow CAN RX buffer consumers, and finish the R22 SCI2 response destination. Defer unrelated PID/packet enumeration until it shares an upstream node with a known branch.

### Stop / expand rule

At every hop, ask: does this node (a) explain a previously unknown source, (b) connect two known branches, or (c) identify a real scheduler, acquisition, state, timer or reporting hub? If not, log the bounded result and stop. Expand a node only when a second independent branch lands on it, or when its output is a required input to a known terminal path.

## 6. Supersession and evidence hygiene

The FFFF119C+2*ch injector producer is **closed** by EVIDENCE/WO90366_OPEN_EDGE_RESOLUTION_V1.md and the fuel-enrichment/injector trace. Older wording in the original sink-first endpoint row and its earlier summary that says this producer remains unmapped is stale. This V11 map uses the later dual-write result: sub_5425C writes both the gated baseline FFFF15C8+2*ch and the signed per-channel value FFFF119C+2*ch.

The older DTC/endpoint files remain useful as navigation indexes, but later trace checkpoints supersede their open-gap summaries where explicitly stated. In particular:
- EL19A_DTC_SIGNAL_ACTUATOR_ENDPOINT_PATHS_V1.tsv is a route index, not the latest status of every row.
- WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md has a supersession note and must be read with WO90366_OPEN_EDGE_RESOLUTION_V1.md.
- The 198-row DTC mask-to-writer matrix contains candidate joins and two manually confirmed trigger gates; candidate rows are not completed proofs.

## 7. Immediate next unit of work

Start with the source-side FFFF9916 block. The DTC evidence already gives exact snapshot aliases, and the APP/ETC operational path gives a second independent consumer of the same source block (FFFF992E -> FFFF9878 -> pedal progression). Trace only the source writers for the identified offsets and their immediate callers. That is the highest-value first convergence check: it can join sensor acquisition, normal-control processing, periodic dispatch and DTC monitoring without a fresh full-image scan.

Disposition: RECORD_ONLY. No ROM bytes, listing, XML/XDF, calibration scaling, tool source, physical-region boundaries, functional-zone boundaries or work-order lifecycle were changed.
