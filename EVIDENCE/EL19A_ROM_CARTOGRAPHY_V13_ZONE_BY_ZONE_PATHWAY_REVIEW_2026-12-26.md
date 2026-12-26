# EL19A functional-zone review — Z01–Z22, with Z13/Z17 deepened (V13)

Date: 2026-12-26  
Disposition: RECORD_ONLY / endpoint-and-pathway review. Existing zone and physical-region boundaries are preserved. This is not a new whole-ROM scan, not a compiler/module reconstruction, and not a calibration-semantic promotion.

Target: Nissan VERSA `f501.bin`, 1 MiB, FID `8CMCKRN5`, SH7058 / SH705822N.  
ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
Pinned listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`; SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Review scope and interpretation

This review walks the 22 functional envelopes in the main application, `[0x020404,0x0C2CC8)`, using the existing zone map and target listing. It revisits the prominent code/route anchors, adds bounded detail to Z13 and Z17, and records a concise pathway summary for every zone.

A zone is a useful executable neighborhood, not necessarily a standalone subsystem. A single routine may cross a zone border, and common helper functions, RAM state and tables can connect otherwise distant zones. Physical regions R01–R31 remain a separate byte-layout layer; neither layer implies flash sectors or MCU hardware banks.

The TSV companion records one row per zone. Confidence refers to the described software pathway, not the certainty of the physical sensor, actuator, engineering units, or OEM subsystem name.

## 2. All-zone walkthrough

| Zone | Executable span | Key features and pathways | Confidence / boundary |
|---|---|---|---|
| Z01 | `0x020404–0x021A9C` | Early interrupt and runtime service. The ATU31 IMI3A vector reaches `sub_209A6`, which status-gates grouped callback work, including the 62-entry list at `0x21760`. Its entries 24–28 form a coherent source-block calculation bundle for FFFF9916 fields. | HIGH for vector/dispatch mechanics; individual task semantics vary. Keep this 62-entry path distinct from Z02's 122-entry callback loop. |
| Z02 | `0x021A9C–0x025D36` | Central state/snapshot dispatcher. `INT_TRAPA62` enters `sub_20DCE`, which copies the 0xB7-byte FFFF9916 block to FFFF9860 and walks a separate 122-entry callback list at `0x2187C`. Shared interpolation, arithmetic and state helpers also live here. | HIGH for copy and dispatch. Callback ordering does not prove same-cycle freshness for every source. |
| Z03 | `0x025D36–0x02A000` | Timer capture/compare and engine-event scheduling. ATU interrupt paths feed event/timing logic; `sub_27720` prepares ignition timer compares and `sub_28794` converts four channel values into ATUII DCNT8A–D. | HIGH for register/dataflow endpoints; physical cylinder, coil and time-unit mapping remain qualified. |
| Z04 | `0x02A000–0x031DAA` | ADC/input acquisition support, serial request/transmit plumbing, and diagnostic request dispatch. `sub_2AA64` maps ADC selectors to ADC data registers. `sub_2C2C0` handles diagnostic service requests; its service 0x06 path returns unsupported `7F 06 11`. | MEDIUM. Do not confuse diagnostic service 0x06 with OBD Mode $06 result reporting in Z22. |
| Z05 | `0x031DAA–0x036A26` | DTC/status record readers and response assembly. `sub_31DAA` reads diagnostic status/record structures and `sub_33E18` appends response bytes. | HIGH for reader/formatter path; monitor trigger producers are elsewhere. |
| Z06 | `0x036A26–0x03B2B0` | MAF/airflow transfer and throttle-target feedback. `sub_36A26` uses the transfer curve at `0x0FEE0`; conditioned state reaches FFFF1840/FFFF1810, while `sub_36E02` compares target FFFF1810 with feedback FFFF1820. | MEDIUM-HIGH for software signal path. It does not prove a harness pin, motor driver, or complete MAF-to-fuel join. |
| Z07 | `0x03B2B0–0x040000` | Port/PFC output work mixed with sensor, service and system-state handling. This envelope contains real output-side code but does not collapse into one known actuator. | MEDIUM-LOW; retain the mixed classification. |
| Z08 | `0x040000–0x04A784` | Engine-signal and ignition preparation. `sub_472DC` selects/reads the Regular, High-Octane and Cold ignition-trim family; further correction/preparation reaches `sub_4410E`, `sub_46E42`, `sub_470CC` and Z03 timer programming. | MEDIUM-HIGH for map-to-timer path. Existing MBT-relative trim encoding and knock-window caveats remain. |
| Z09 | `0x04A784–0x04B498` | Four-channel injection-duration calculation. `sub_4A784` and `sub_4A912` consume channel state and prepare values for the shared timer conversion in `sub_28794`. | HIGH for command path; duration engineering units and cylinder/pin association are not inferred from the compare values alone. |
| Z10 | `0x04B498–0x052B6E` | Mixed engine-state, filter, sensor and lookup calculations. Enrichment/coolant/load/ADC correction feeders sit in this broad envelope, but it contains too many distinct calculations to name as one subsystem. | LOW as a single category; HIGHER only for individually traced subpaths. |
| Z11 | `0x052B6E–0x05D2AC` | Fuel shaping and timer compare preparation. `sub_5425C` closes the per-channel FFFF119C+2×channel producer; Z09 consumes this state and prepares the timer handoff. Other timer/output and channel calculations are interleaved. | MEDIUM for the fuel-channel chain; keep final timer sink in Z03 separate. |
| Z12 | `0x05D2AC–0x05FA70` | SCI2 setup/data/cleanup helpers plus separate timer/event routines. `sub_5CD8C` is the guarded lookup path; `sub_5D2AC` is the direct-index, two-pass exchange helper. Z17 callers select R22 byte sequences at `0x154E0`/`0x15529`. | MEDIUM for internal serial mechanics; remote device, protocol and response units remain unknown. |
| Z13 | `0x05FA70–0x0644B2` | One very large stateful calculation routine, `sub_5FA70`, with embedded lookup use and multiple shared-state/helper calls. A newly tightened path uses the 8-point UBYTE curve at `0x0EEDE), axis `0x0E04A`, and stores the result at FFFF2150+0x798. See §3. | HIGH for the specific lookup geometry/dataflow; LOW for its physical variable and VVT/VTC identity. |
| Z14 | `0x0644B2–0x070000` | Broad signal-processing and engine-state consumers, including record-field update helpers directly called from Z13. The wider atlas places pedal-demand progression, torque/QH0/flow and TVO conversion here; normalized APS state enters the progression path and feeds internal demand FFFF1000. | LOW for the whole envelope; individual pedal/torque/ETC subpaths are more strongly supported. Do not equate all Z14 code with one calculation. |
| Z15 | `0x070000–0x080000` | DTC monitor qualification, fault-state logic and diagnostic gating. Monitor roots update the 198-slot status graph through shared writer `sub_71F74`; one Z15 path calls Z17 `sub_ABD58` for a separate mask/snapshot-driven qualification pass. | MEDIUM-HIGH for software diagnostic paths; per-monitor physical identity and all gate conditions vary. |
| Z16 | `0x080000–0x090000` | Misfire/rotational-roughness event processing, capture history and cylinder-indexed state. Separate RAM-extrema sampling uses pointer lists in R20/R21 and min/max accumulators. | MEDIUM. Timer capture/history mechanics are stronger than physical event labels; Mode $06 result-writer bridge and cycle lifecycle remain open. |
| Z17 | `0x090000–0x0AE670` | Large mixed population of monitor predicates, DTC/status coordination, engine-state calculations and a proven SCI2 sequence caller. It contains an ordered internal task fanout, a static-mask/snapshot DTC path and threshold/state monitors. See §4. | HIGH for named cross-zone call edges; LOW for a single zone-wide subsystem name or many physical semantics. |
| Z18 | `0x0AE670–0x0AFB1A` | Periodic callback cluster. Callback 83 from Z02 reaches `sub_AE670`, whose Channel-7 state/output route writes ATUII BFR7B at FFFFF592. | MEDIUM for callback-to-register path; PFC/IVT/cam actuator identity is not proven. |
| Z19 | `0x0AFB1A–0x0AFE5A` | HCAN1 overrun interrupt and adjacent controller/mailbox maintenance. | HIGH for controller interrupt mechanics; bus-level cause/peer semantics remain open. |
| Z20 | `0x0AFE5A–0x0B437E` | Service-record dispatcher and HCAN1 transmit-request path. `sub_AFE5A` walks records at FFFF9A66 and writes HCAN1 TX priority/request registers FFFFD820/FFFFD822. `sub_B0A5C` separately decodes selector/payload bytes into selected FFFF9916 fields. | HIGH for register writes/selector stores; message meaning and remote peer are not inferred. |
| Z21 | `0x0B437E–0x0B5818` | HCAN1 receive interrupt, mailbox copies and frame parsing. `INT_HCAN1_RM1` services selected mailboxes; `sub_B5392` uses ROM pointer `0x163A8` to stage seven payload bytes at FFFF3DBC. | HIGH for receive/staging path; frame ID and peer identity remain open. |
| Z22 | `0x0B5818–0x0C2CC8` | OBD/Consult diagnostic response construction. Mode 01 PID builders and Mode $06 result formatting consume distinct reporting definitions; the 43-row Mode $06 descriptor table is at `0x16750–0x16CB0`. | HIGH for formatting/descriptor path; result producers live in monitor/control code, not in the formatter. |

## 3. Z13 — one stateful routine, with a concrete curve path

### 3.1 Shape of the zone

The Z13 envelope contains one named `sub_` entry: `sub_5FA70`. It is called by the preceding Z12 routine at PC `0x5FA28`. Its prologue sets GBR to FFFF8E54 and reserves a 0x98-byte local workspace. The routine is therefore a large, stateful calculation body, not a small table reader or a self-evident hardware driver.

It makes repeated use of shared arithmetic/state helpers, especially `sub_21AC0` (34 calls), `sub_21BE4` (31 calls), `sub_644FE` (8 calls), and `sub_64522` (4 calls). Calls to `sub_644B2`, `sub_644FE` and `sub_64522` cross into Z14. Those Z14 helpers manipulate fields in a caller-supplied record-like pointer, including byte and word fields at offsets +2, +3, +4, +5, +6 and +8. This is a real code boundary crossing; it does not identify the record as a cam-control object.

The routine also reads and writes shared state around FFFF2150, FFFF1054, FFFF34B3, FFFF34C1 and its GBR-relative FFFF8E54 block. The zone's many state references and large stack workspace explain why the old broad label “stateful lookup/qualification” was safer than assigning one physical subsystem.

### 3.2 Target-proven 8-point UBYTE lookup

At PC `0x6259C), the routine loads the UWORD at FFFF8E22 and stages it at FFFF2150+0x784. A preceding branch can instead stage the current GBR-relative word at offset +0xDA into the same FFFF2150+0x784 state cell. The selected word is then passed through several indirect function-pointer transformations and bounded by `0x7F80`.

At PCs `0x62692–0x626A2`, it calls `sub_22EFC` with:
- curve base: ROM `0x0EEDE`;
- axis base: ROM `0x0E04A`;
- query: the bounded intermediate word shifted right by five before the helper's UBYTE conversion.

The stored axis bytes at `0x0E04A` are `00 04 08 0C 10 14 1C 28` (8 points). The curve bytes at `0x0EEDE` are `06 10 1B 26 30 3C 50 50` (8 points). `sub_22EFC` performs a byte-axis search through `sub_233CC` and interpolation through `sub_231C8`; the lookup is therefore structurally an 8-point UBYTE 1D curve, not an inferred 2D/3D map.

The result is shifted/staged as a UWORD at FFFF2150+0x798. That is the confirmed local path:

```
conditional source word (FFFF8E22 or GBR+0xDA)
    -> FFFF2150+0x784
    -> indirect transforms / bound at 0x7F80
    -> >>5 query
    -> 0x0EEDE curve against 0x0E04A UBYTE axis
    -> FFFF2150+0x798
    -> remaining sub_5FA70 state calculations
```

**What this proves:** the target ROM contains an active 8-point UBYTE curve at `0x0EEDE`, a concrete query path, and a stored result state. **What it does not prove:** the physical identity of FFFF8E22, the engineering units/scaling, or that this curve is VVT/VTC timing or cam phasing. The previous VVT-context lead remains a hypothesis only. Do not promote a physical label from the axis/curve shape alone.

### 3.3 Z13 disposition

- **HIGH:** function entry, GBR/local workspace, ROM table addresses and byte geometry, helper call, result destination.
- **MEDIUM:** conditional source selection and intermediate transformation path.
- **LOW / OPEN:** physical source signal, output unit, role in the wider control strategy, and any VVT/VTC interpretation.

## 4. Z17 — split the large envelope into independent pathway clusters

Z17 is the largest mixed functional zone: `[0x90000,0x0AE670)`, with 364 `sub_` labels in the existing zone census. It is not one monitor or one sensor subsystem. The review identifies at least five useful internal clusters.

### 4.1 SCI2 sequence caller — the clean Z17 → R22 → Z12 route

`sub_9908A` in Z17 is the direct-index state machine for the R22 lookup sequences at `0x154E0` and `0x15529`. It derives the sequence index from runtime state under FFFF34C1, uses FFFF9F15–FFFF9F17 phase state, then passes the selected byte to Z12 helper `sub_5D2AC`. That helper performs its two-pass SCI2 exchange with request indices 2×byte and 2×byte+1 and assembles the two received bytes into a word through its output pointer.

This path is already traced in V5–V8 and is not re-opened here. The important zoning result is that the caller is Z17, the sequence payload is R22 data, and the serial transaction engine is in Z12. The 73/99-byte phase windows describe the guarded normal phases; the separate direct fetch still has the previously recorded stale-counter caveat. The external device/protocol and response meaning remain unknown.

### 4.2 Static group/subcode mask + snapshot → DTC slot writer

Z15 code at PC `0x70856–0x70858` calls Z17 routine `sub_ABD58`. The routine sets GBR to FFFF9860 (the diagnostic snapshot bank) and separately points to static ROM mask data at `0x12844`.

Its initial qualification checks read selected mask bytes, including offsets +0x0A, +0x0B, +0x14, +0x2F, +0x2E, +0x15 and +0x41, and combine those predicates with snapshot bytes and runtime state. Qualifying branches repeatedly call Z15's shared `sub_71F74` status writer with explicit slot identifiers. The confirmed calls include a contiguous family `0x10–0x1E` and additional slots in the `0x2B–0x35` range, with further entries elsewhere in the routine.

This is a concrete cross-zone DTC path:

```
Z15 monitor/control caller at 0x70856
    -> Z17 sub_ABD58
       <- static group/subcode mask at 0x12844
       <- diagnostic snapshot bank FFFF9860
    -> Z15 sub_71F74(slot, status update)
       -> shared 3-byte runtime DTC status slot
```

The mask is a static eligibility/qualification input to this particular path; it is not by itself a universal runtime DTC-disable switch. The runtime slot writer, descriptor option words, the static 84-byte group/subcode mask, and the remaining unresolved request/status gates must stay separate. No physical sensor identity is inferred from this routine's slot numbers.

### 4.3 Ordered internal monitor/state task fanout

The Z17 routine `sub_A6B30` is called from the Z17 caller path at PC `0x9D598` (the preceding caller block begins around `0x9D4F6`), after the caller has executed `sub_9CE90` and `sub_9D230` and evaluated state/mask conditions.

`sub_A6B30` sets GBR to FFFF34B0. It first checks the static mask byte at `0x12844+0x39` (bit 7) and several runtime gates, including FFFF3628-related state and fields under FFFF9BC4/FFFF9B40. Depending on those gates, it executes an explicit ordered set of internal routines. The confirmed sequence includes:

```
sub_9FE60 -> sub_A04FE -> sub_A05A4 -> sub_A0946
 -> sub_A0CBA -> sub_A1090 -> sub_A1DBE
 -> [conditional sub_A14F0 / sub_A1F70]
 -> sub_A1A88 -> sub_A1D9E -> sub_A250A -> sub_A2594
 -> sub_A2BB0 -> sub_A333A -> sub_A2E84 -> sub_A31CC
 -> sub_A3942 -> sub_A6650 -> sub_A3A88 -> sub_A3B98
 -> sub_A4664 -> sub_A659E -> sub_A58AE
```

This is strong evidence of a task-bundle/orchestration role rather than one sensor reader. Several routines are conditional; the order is the static call order on the active branch, not proof every call executes on every entry. The list's actual internal functions need to be partitioned by their RAM inputs/outputs before subsystem labels are assigned.

### 4.4 Example threshold/state monitor: sub_A4664

`sub_A4664` uses GBR FFFF34B3 and compares a selected UWORD state from FFFF2150+0x338 against a ROM threshold word at `0x9352`. It also compares a snapshot byte from FFFF9860+0x90 with FFFF866B and FFFF866A, and checks selected fields in FFFF84B4 and FFFF84D4 against ROM values. On the qualifying path it calls `sub_71F74` with slot `0x28`, calls `sub_9807C` with pointer `0x157B0`, updates FFFFA378 state, and adjusts local status bits.

This is an example of a Z17 condition monitor converging on the shared DTC writer and a separate state/history structure. Its threshold mechanics are clear; the physical meaning of the snapshot byte and threshold fields is not.

### 4.5 Larger predicate chain: sub_A58AE

`sub_A58AE` is a large, multi-stage state qualification routine. Its entry calculates signed differences using FFFF84B4 and FFFFA324+0x24, checks FFFF35CB+0x1F and FFFF35A4 flags, then gates on FFFF3628 state. The routine proceeds through repeated boolean/numeric helper calls (`sub_224EC`, `sub_22588`, `sub_229D0`, `sub_2251A`, etc.) using different selectors/operands, with an early exit path on a failed predicate.

This looks like a consolidated multi-condition evaluator. It is not safe to assign a specific DTC, sensor, or physical subsystem until its individual predicate arguments are mapped to their producers and consumers.

### 4.6 Shared state hubs are convergence points, not semantic labels

Z17 repeatedly uses FFFF2150, FFFF34C1, FFFF34B3, FFFF84D4, FFFF3628, FFFFA378, FFFF1054 and related state neighborhoods. Those references help partition the zone into dataflow cohorts, but a common base address does not mean the whole block has one owner or a single physical interpretation. Likewise, high use of helpers such as `sub_224EC`, `sub_228F0` and `sub_71F74` represents shared predicate/state/DTC infrastructure, not one common monitor.

### 4.7 Z17 disposition

- **HIGH:** Z17 SCI2 caller placement, cross-zone calls, explicit DTC writer invocations, and the ordered `sub_A6B30` call sequence.
- **MEDIUM:** broad cluster roles (task fanout, monitor predicate evaluator, mask-driven DTC qualification).
- **LOW / OPEN:** physical signals behind most shared state, exact semantic names for all internal tasks, execution cadence and same-cycle ordering, and the meaning of each individual DTC slot beyond its software identifier.

## 5. The wider arterial map

The review keeps these independent routes visible:

1. **Interrupt/snapshot trunk:** Z01 ATU31 task group and Z02 TRAPA62 snapshot/callback group are separate dispatch mechanisms. The 62-entry group at `0x21760` must not be merged with the 122-entry list at `0x2187C`.
2. **Input-to-control:** Z04 ADC/input support and distributed acquisition state feed signal conditioning and monitor paths. No single acquisition block explains every sensor/control branch.
3. **Airflow/throttle:** Z06 target/feedback conditioning feeds the larger Z14 pedal/torque/flow/TVO population; the physical motor interface remains unproven.
4. **Spark/timer:** Z08 ignition calculation and correction feeds Z03 timer programming; trim encodings and physical coil assignment retain their existing qualifications.
5. **Fuel/timer:** Z10 correction/enrichment and Z11 channel-shaping state feed Z09 duration calculation and Z03 timer compare programming.
6. **SCI2:** Z17 state/phase logic selects R22 sequence bytes and Z12 performs the serial exchange.
7. **DTC:** Z15 monitor paths plus Z17 mask/snapshot qualification converge on Z15 `sub_71F74` and the shared slot-state graph; Z05 reads status and Z22 formats reports.
8. **CAN1:** Z20 requests transmit priority, Z21 parses received frames/stages payload, and Z19 handles overrun maintenance. External peer/payload semantics are still unknown.
9. **Reporting:** Z22 formats Mode 01/Mode $06 data; it is not the producer for every underlying monitor result.

Do not join two routes only because they use the same helper or RAM base. Join them when the target callsite, pointer, effective address or register transfer proves the shared edge.

## 6. Highest-value next hops

1. **Z13:** trace the producers for FFFF8E22 and the alternate GBR+0xDA source; resolve the indirect function-pointer transforms feeding the `0x0EEDE` lookup. Then test the VVT/VTC hypothesis against the query producer and downstream use, not table shape.
2. **Z17:** split the `sub_A6B30` sequence into task clusters by each routine's input/output RAM and caller state gates. The best starting pair is `sub_A4664` and `sub_A58AE`, because they show different styles of qualification.
3. **Z17 DTC:** map the remaining `sub_ABD58` mask-byte predicates to the exact status slot/status polarity, while preserving the static-mask vs runtime-mask distinction.
4. **Zone boundary review:** only move Z13/Z14 or Z16/Z17 boundaries if repeated code/dataflow evidence shows a coherent envelope crossing the current cut. The current address boundaries remain useful and are not being changed in this pass.
5. **Cross-zone:** continue endpoint-inward on the open source for FFFF991C and on sensor/actuator producers that converge on FFFF2150/FFFF34C1; do not run another broad scanner.

## 7. Sources and preservation

This report reuses the existing:
- `EVIDENCE/EL19A_MAIN_APP_FUNCTIONAL_ZONES_V1.md/.tsv` — zone boundaries, initial functional descriptions and counts.
- `EVIDENCE/EL19A_ROM_CARTOGRAPHY_V10_ORIENTATION_ATLAS_2026-12-26.md` — physical/logical/functional overlays and arterial paths.
- `EVIDENCE/EL19A_ROM_CARTOGRAPHY_V11_ENDPOINT_INWARD_PROGRESSION_2026-12-26.md` and hop register — sink-first progression method.
- `EVIDENCE/EL19A_ROM_CARTOGRAPHY_V12_FFFF9916_SOURCE_BLOCK_TRACE_2026-12-26.md` and field register — ATU31 vs TRAPA62 distinction and snapshot source block.
- `EVIDENCE/EL19A_ROM_CARTOGRAPHY_V5` through `V8` — R22 SCI2 sequence/phase/reader/helper traces.
- `EVIDENCE/EL19A_DTC_SUPMASK_DESCRIPTOR_TRACE_2026-12-26.md` — static 84-byte mask vs DTC record/descriptor/runtime status distinctions.
- Pinned annotated target LST at the exact addresses cited above.

**No** ROM, LST, A2L, XML/XDF, calibration cells/scalings, scanner/tool source, CI scripts, physical-region boundaries, functional-zone boundaries or work-order lifecycle were changed. V13 is RECORD_ONLY.
