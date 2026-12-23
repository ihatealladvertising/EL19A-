# EL19A B-family misfire classification and M4R A2L reference — 2026-12-23

**Disposition:** Record the EL19A B-family as **misfire / rotational-roughness threshold and qualification maps** (working semantic classification; retain `[P]` in XML until the direct diagnostic endpoint is closed). The new target timer-capture evidence makes misfire the preferred interpretation over the earlier knock-count/protection hypothesis. This does **not** establish a one-to-one connection from the three maps to the P0300–P0304 status bytes.

**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N, 1 MiB, big-endian.  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

This is an additive evidence synthesis and records the user's selected working classification. It is not a new work order. No ROM, calibration data, XML, A2L or scanner/tool files are changed.

## 1. B-family objects and retained raw definition

| Target address | Working label | Geometry / storage | M4R semantic reference |
|---|---|---|---|
| `0x0B012` | Misfire detection threshold / qualification map A [P] | 16×16 UBYTE | `mCRCAT` — related misfire-criteria reference |
| `0x0B112` | Misfire detection threshold / qualification map B [P] | 16×16 UBYTE | `mCRCAT` — related misfire-criteria reference |
| `0x0B212` | Misfire detection threshold / qualification map D [P] | 16×16 UBYTE | `mCRCAT` — related misfire-criteria reference |

The A/B/D suffixes follow the three-way VQ40DE XDF structural bridge and remain donor-derived labels, not independently decoded EL19A mode names. The three target objects share axes `0x0E0BE` and `0x0E0E2`; retain their existing raw UBYTE cell interpretation and axis payloads. Do not transfer RPM/load semantics to the table queries: the reader consumes `U8[FFFF85A4]` and the high byte of `U16[FFFF8494]`, whose physical/event domains remain unresolved in the existing query records.

The B012/B112 alternatives are selected by `FFFF35BD.bit1`; B212 is a separate result. Do not name the selector as a mode or cylinder selector.

## 2. Target-side evidence favoring misfire / rotational roughness

The new discriminator is the combined timer-capture and rolling-history path:

1. **Pulse interval capture is configured in the target.** The setup path selects PA0 as ATU-II `TI0A` input, leaves it as an input, configures channel-0 input capture on a falling edge, and enables the channel-0 capture interrupt. The channel timer is started by a target `TSTR1` write.
2. **The capture ISR uses the timer capture value.** `INT_ATU02_ICI0A` reads `ICR0AH` at `0xFFFFF434`, retains the previous sample and calculates an absolute interval difference. The resulting sample/history is written through the `FFFF17D0` working structure.
3. **The B-family is evaluated against dynamic interval-derived thresholds.** `sub_7A4D8` and its helpers consume the `FFFF17D0` state to update dynamic threshold/state values including `FFFF2E04`, `FFFF2E0C` and `FFFF2E0D`. The B-family derived bytes are compared as unsigned threshold/sentinel operands; they are not converted into spark degrees or a timing-retard quantity.
4. **Qualifying results feed rolling event histories.** The downstream state routine updates bit 0 of `FFFF2D44`, `FFFF2D46` and `FFFF2D48` from the B-family qualification branches. `sub_79D38` popcounts the low byte of each history and retains the maximum recent count. `sub_79D9C` combines that event-count term with related state/counter values in the `FFFF2150+0x704/+0x706/+0x708` region.
5. **Interpretation.** A pulse-period / rotational-irregularity input, map-based event thresholds, rolling recent-event histories and a count-derived monitor state are consistent with a misfire / crank-speed-roughness monitor. This is a materially better fit than interpreting the maps as knock-retard correction tables.

The PA0/TI0A capture configuration establishes the ECU's timer input path, **not** the vehicle harness identity of the signal. Until board routing or harness evidence is available, call it a rotational pulse/interval source; do not state that the physical input has been proven to be the crank sensor.

## 3. M4R A2L association — `mCRCAT`

Use the V6 / X91 M4R reference A2L `EVIDENCE/64811000p2_m.a2l` (source inventory and pairing are recorded in WO65212 / WO65285) for semantic vocabulary.

- **Symbol:** `mCRCAT`
- **A2L description:** “Misfire judgement catalyst criteria”
- **Donor address:** `0x0000C921`
- **A2L object:** `CURVE`, `REC_UBYTE_C`, conversion `COMP_0074`
- **Axis:** five fixed points, indexed 0 through 4
- **A2L range:** 0 to 0.99609375
- **Function membership:** `KF7-500.26[17]`, “All range misfiring diagnosis”

This is the closest explicit table-like M4R misfire calibration symbol located in the A2L. Associate `mCRCAT` with all three EL19A B-family objects as a **semantic donor reference**, not an address or structure match. Its five-point curve is not the EL19A 16×16 map family. Do not copy the donor address, record layout, axis, conversion, units, range or values into the EL19A XML.

Other M4R scalar names corroborate the same diagnostic vocabulary but are not map equivalents: `mMFNACD`, `mMFNAED`, `mMFNCTD` and `mMFNEMD` describe misfire-warning count judgement values for catalyst/emission criteria; `mMFNFTP` and `mMFTFTP` describe FTP-region misfire-diagnosis limits.

## 4. Boundaries and unresolved links

- The target has a separate P0300–P0304 diagnostic/status-monitor path. Existing DTC endpoint records associate P0300–P0304 with their own monitor slots and routines. No direct dataflow edge has yet been demonstrated from `FFFF2870/FFFF2871`, the B-family-derived values or the `FFFF2D44/46/48` histories into those P030x status slots. Treat the exact DTC handoff as **not proven**.
- The B-family first-consequential consumers remain threshold comparisons, status bits and rolling internal counters. This record adds the rotational-interval discriminator; it does not claim a fully recovered P030x final consumer.
- P0327/P0328 are knock-sensor circuit-voltage diagnostic paths. They are not evidence that these B-family maps are combustion-knock retard or knock-sensor amplitude tables.
- The exact PA0 board trace/harness signal, the selector producer for `FFFF35BD.bit1`, and the exact diagnostic status/counter handoff remain open.
- The M4R `mCRCAT` association provides a clear family name but not a direct target equivalence.

## 5. Classification and confidence

| Question | Disposition |
|---|---|
| Are the target B-family objects 16×16 UBYTE threshold/qualification surfaces? | **High confidence — target-backed** |
| Is their software role consistent with rotational-roughness / misfire event qualification? | **Preferred working classification — medium confidence** |
| Are they direct spark-retard / knock-correction maps? | **Rejected for the traced reader path** |
| Are they proven direct thresholds for P0300–P0304 DTC status bytes? | **Not proven** |
| Is `mCRCAT` a semantically relevant M4R A2L reference? | **High confidence for donor meaning** |
| Is `mCRCAT` structurally equivalent to any EL19A 16×16 map? | **No — five-point curve vs 16×16 surface** |

## 6. Effect on earlier evidence

This record **supersedes the candidate ranking**, not the historical target facts, in `EL19A_KNOCK_COUNT_SURFACE_CANDIDATE_REGISTER_2026-12-22.md`. That earlier record correctly bounded the then-reviewed B-family outputs as unsigned threshold/sentinel operands and documented the absence of a demonstrated P030x bridge. The new timer-capture / rolling-event-history correlation provides an additional event-domain discriminator and moves misfire/rotational roughness to the leading interpretation. Keep the earlier report for its detailed query, selector, donor-axis and consumer boundaries.

The earlier negative finding that the B-family values are not decoded as retard degrees remains valid. The separate knock-protection donor analogy `mMKNKCPRT` is no longer the preferred semantic label; it remains a donor-only alternative that is outweighed by the new target rotational-interval evidence and the M4R misfire terminology.

## 7. Source records

- `CONTROL/WO64830.md` — target B-family unsigned threshold comparisons, dynamic thresholds, rolling histories and internal counter/state consumers.
- `CONTROL/ARCHIVE/2026-12-13/WO65824.md` — bounded B-family sentinel/threshold consumer classification.
- `EVIDENCE/EL19A_WO90234_KNOCK_AND_CORRECTION_SINK_GRAPH_V2.md` and `EVIDENCE/ARCHIVE/2026-12-13/EL19A_WO90240_KNOCK_SLICE_SINK_TO_SOURCE_V1.md` — map readers, raw query inputs, first derived sinks and no-retard decode.
- `EVIDENCE/EL19A_QUERY_RAM_PRODUCER_TRACE_V8.md` — prior target ATU-II channel-0 / PA0-TI0A capture configuration and capture freshness boundaries. The current classification uses the additional ISR-to-`FFFF17D0` / rolling-history correlation reviewed on 2026-12-23.
- `EVIDENCE/EL19A_KNOCK_COUNT_SURFACE_CANDIDATE_REGISTER_2026-12-22.md` — superseded candidate ranking and retained historical negatives.
- `EVIDENCE/EL19A_DTC_SCALAR_ENDPOINTS_V1.tsv` and `CONTROL/ARCHIVE/2026-12-13/WO65242.md` — P0300–P0304 status-monitor records and the bounded OBD Mode $06 unsupported-response finding.
- `EVIDENCE/64811000p2_m.a2l`, `CONTROL/WO65212.md` and `CONTROL/WO65285.md` — V6/M4R A2L source provenance and `mCRCAT` semantic metadata.
- Pinned annotated target listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 8. XML / calibration disposition

No EL19A XML was modified in this update. Preserve raw UBYTE cells, dimensions, axis definitions and query-domain uncertainty. When the V23 naming change is made, use provisional misfire threshold/qualification descriptions and attach `mCRCAT` only as the semantic M4R donor reference; do not assign the donor scaling or imply a proven P030x consumer.
