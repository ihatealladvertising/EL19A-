# 2012 MR20DE / EL19A cross-generation comparison

**Schema:** `nissan-mr20-el19a-crosswalk-v1`  
**Generated:** 2026-12-12T22:58:47.076758+00:00  
**DAT archive SHA-256:** `b7e9804fe1663486fde61167c6803014c8fbb0116ffe78f05fc65b5115a23c9e`

## Scope and evidence rules

This report compares BB13D, 9AH3E, the three additional MR20DE DATs, the pinned EL19A Versa MR18DE target, and the 2006 Qashqai 1TRKH1HN6 donor. Every image is fingerprinted independently before byte/function comparison.

Exact byte identity, scanner-discovered lookup-table identity, helper-call profile similarity, and physical engine-control semantics are separate evidence layers. No function or calibration meaning is transferred from an exact payload or structural score alone. Missing bootblock/FID/CPU data is recorded as unresolved, not filled from vehicle model assumptions.

The project owner supplied a first-hand forum operating report that a Versa MR18 ECU starts and runs an MR20 engine and reportedly adapts the modest displacement/compression difference during roughly one or two days of driving. This is retained as user-supplied field context; it is not a binary-derived or OEM-documentation claim.

## Per-image identity and memory layout

| Image | Vehicle / engine catalogue lead | Decoded bytes | CPU/FID evidence | Helpers / calls / tables |
|---|---|---:|---|---:|
| BB13D | 2012 Qashqai MR20DE MT | 1,048,576 | SH705828N / 2TRKHB4N6 | 37 / 611 / 484 |
| 9AH3E | 2012 Sentra MR20DE CVT | 1,048,576 | SH705828N / 2TRKHB4N6 | 37 / 611 / 484 |
| 4ME6B | 2014 Sentra MR20DE CVT | 1,048,576 | SH705828N / 2XHK1Q4DP | 38 / 649 / 511 |
| 9SA1A | 2015 NV200 MR20DE CVT | 1,048,576 | SH705828N / 5X11MUNN0 | 38 / 651 / 521 |
| 3HN8A | 2016 Micra_K12 MR20DE MT | 1,048,576 | SH705828N / 4XH5EYFT3 | 37 / 599 / 480 |
| EL19A | 2008 Versa MR18DE MT | 1,048,576 | SH705822N / 8CMCKRN5 | 34 / 377 / 293 |
| 1TRKH1HN6 | 2006 Qashqai J10 MR20DE | 2,097,152 | SH705828N / 1TRKH1HN6 | 37 / 603 / 483 |
| 14ME6B_20180703 | 14ME6B-labelled Nissan ROM reference | 1,048,576 | SH705828N / 2XHK1Q4DP | 38 / 649 / 511 |
| 14ME6B_20180802 | 14ME6B-labelled Nissan ROM reference | 1,048,576 | SH705828N / 2XHK1Q4DP | 38 / 649 / 511 |

### External processor-family leads (not per-DAT CPU proof)

| DAT | External catalogue / file lead | Evidence boundary |
|---|---|---|
| BB13D | [Alientech Powergate3 vehicle compatibility list](https://www.alientech-tools.com/docs/powergate3_list.pdf#page=267) | 2012 Qashqai J10 2.0 MR20DE listed with Hitachi MEC951; ECU micro field is blank; Exact model/year/engine platform lead, but does not identify MCU or the exact 23710-BB13D DAT |
| BB13D | [Alientech KESSv2 vehicle list](https://www.turmax.com/alientech/files/img_news/ksuite-list_3.32.pdf#page=654) | Older KESS vehicle list maps 2011-2013 Qashqai J10 2.0 MR20DE to Hitachi A56-876 (K-Line) / SH7055; Conflicting older platform listing; market/ECU part/version is not tied to this DAT |
| BB13D | [Hitachi SH705828N 2TRKH9RN5 2371-bb13d](https://www.chiptuning-files-service.com/nissan/qashqai/2-0-r4/278879-2trkh9rn5-2371-bb13d-1bb13d_2trkh9rn5) | SH705828N family lead for a Qashqai 2.0 ECU carrying hardware prefix 2371-BB13D; Separate ECU production/software identifier 2TRKH9RN5 / 1BB13D_2TRKH9RN5; not this exact BB13D DAT and not proof of its memory map |
| 9AH3E | [Alientech Powergate3 vehicle compatibility list and Nissan OE ECM parts listing](https://www.alientech-tools.com/docs/powergate3_list.pdf#page=267) | MEC90-xxx / SH7058 is catalogued for 2007-2012 Sentra B16 2.0 MR20DE; Model/platform compatibility evidence; exact 23710-9AH3E application is a catalogue lead. Independently, the correctly decrypted DAT carries FID 2TRKHB4N6 and embedded SH705828N metadata. |

### Matching definition XML metadata (donor leads only)

| DAT code | Child XML | Base reference | Child tables | Inherited base tables | Inherited storage-addressed |
|---|---|---|---:|---:|---:|
| 4ME6B | EVIDENCE/NissanDefinitions-master.zip::NissanDefinitions-master/Nissan Definitions/Sentra/4ME6B.xml | A2L | 0 | 331 | 0 |
| 4ME6B | EVIDENCE/side project/NissanDefinitions-master.zip::NissanDefinitions-master/Nissan Definitions/Sentra/4ME6B.xml | A2L | 0 | 331 | 0 |

The matching child XML's tables are distinguished from those inherited through its base reference. The XML remains a donor-definition lead until its addresses, types and consumers are checked against the binary.

These external records inform which processor-family hypotheses to test. They do not replace a CPU tag, boot/vector table, or instruction/control-flow proof from the exact DAT.

A helper-derived code/calibration split is explicitly heuristic. An erased/padded 0x00000–0x081FF prefix is an extraction property, not evidence of a particular MCU. The five MR20 application DATs contain embedded `DATABASE ... SH705828N` CPU metadata and FIDs after format-correct decryption. Their application transfers begin at 0x08200 and omit the bootloader; the 0xFF prefix is an analysis placeholder. Reset-vector/boot entry identification therefore remains open.

### Catalogue identity conflict

The 3HN8A internal index row maps the part-prefix to 2016 Micra_K12 / MR20DE / MT. Independent 2016 Micra documentation identifies HR16DE, while the K12 generation is earlier. The ECU code remains a valid archive identifier, but the claimed vehicle/engine association is explicitly disputed and is not used to classify it as an MR20 donor.

## Canonical SH-2 decoder / bounded CFG candidate scan

In addition to the legacy Nissan lookup-helper recognizer, this run uses the repository's `lib.romtool.processors.sh705x` instruction-support decoder and bounded CFG builder. Candidate entries are the most recurrent in-image direct-BSR targets after excluding long runs of the repeated decoded 32-bit word `0x40799E25`, plus explicit exploratory offsets for the application start, common suffix and post-fill transition. The repeated word is an observed fill pattern only; its erased-flash meaning is unproven. The DATs carry application FID/CPU metadata, but not the bootloader/reset-vector region. None of these exploratory candidates is asserted as the true reset path or a confirmed function entry.

| Image | Long 0x40799E25 runs | Non-fill halfwords scanned | Direct BSR targets | CFG candidates | Max candidate instructions | Candidates with memory events |
|---|---:|---:|---:|---:|---:|---:|
| BB13D | 0 | 507,648 | 2,922 / 2,254 | 35 | 95 | 8 |
| 9AH3E | 0 | 507,648 | 3,091 / 2,395 | 35 | 95 | 8 |
| 4ME6B | 0 | 507,648 | 2,641 / 2,137 | 35 | 87 | 10 |
| 9SA1A | 0 | 507,648 | 3,387 / 2,742 | 35 | 87 | 8 |
| 3HN8A | 0 | 507,648 | 2,908 / 2,167 | 35 | 87 | 7 |
| EL19A | 0 | 524,288 | 3,408 / 2,621 | 35 | 71 | 4 |
| 1TRKH1HN6 | 0 | 1,048,576 | 3,117 / 2,241 | 35 | 87 | 6 |
| 14ME6B_20180703 | 0 | 524,288 | 2,838 / 2,236 | 35 | 87 | 8 |
| 14ME6B_20180802 | 0 | 524,288 | 2,838 / 2,236 | 35 | 87 | 8 |

Every CFG row is labelled `CANONICAL_SH2_BOUNDED_CFG_CANDIDATE_ONLY`. The CFG builder models supported instruction families, delay slots, direct calls, PC-relative literal pools and bounded register/data-memory effects. Unsupported opcodes, unresolved indirect transfers, and back-edge fixpoints remain explicit boundaries. A candidate that decodes several instructions is still not a named engine function; semantic identity requires a validated code region, caller/callee context, state/dataflow and peripheral/actuator sinks.

The repeated `0x40799E25` runs and their boundaries are independently recorded per image. They are useful extraction/layout markers but are not treated as erased flash or a CPU signature.

## BB13D ↔ 9AH3E byte comparison

- Same-offset agreement including erased prefix: **98.185349%** over 1,048,576 common bytes.
- Agreement over active Consult payload only: **98.125867%** over 1,015,296 bytes beginning at 0x08200.
- Different same-offset bytes: **19,028** in 4,069 contiguous runs.
- First differing byte: `0x08200`; last differing run ends at `0x14692`.
- Identical same-offset suffix begins at `0x14692` and spans 964,974 bytes.
- Inferred-code-zone comparison (heuristic start): `0x20000–0x100000`; 100.0% byte agreement. This is not a verified executable boundary.

The first/last differing offsets and suffix agreement are byte observations only. They do not by themselves prove a calibration/code boundary, a common entry point, or that every identical byte belongs to executable code.

## Structural table and function-profile comparisons

- Exact nontrivial payload **and geometry** address-pair correspondences: 4338. These are limited to recognized helper tables and retain X/Y axis address lists; their semantics are not inherited.
- EL19A-to-1TRKH1HN6 and the two 14ME6B controls: 5208 ranked helper-call profile rows (three candidates per target profile per donor). The corrected per-file-key decoder exposes each 2012 application as SH705828N and the helper/call/table inventories are now generated from the plaintext image. Inspect the resulting candidate ledger and CFG exports; profile candidates remain structural, never semantic function proof.
- Function scores use lookup-call geometry/order, exact payload matches, literal calibration values and immediates. They are candidate rankings, not semantic function identifications or a substitute for CFG/interrupt/vector/peripheral tracing.

## Six-subsystem EL19A ↔ 2012 MR20 crosswalk

| Subsystem | EL19A evidence status | What to trace in 2012 pair | 2012 result status |
|---|---|---|---|
| Crank/cam synchronization and engine-state calculation | PARTIAL_TARGET_PATH; DONOR_FUNCTION_ID_UNRESOLVED | Find input-capture vector setup, timer register reads, edge/pulse validation, period history, missing-tooth/pulse state and the shared engine-speed/position state consumed by fuel and spark. | SH705828N app scanned; candidate CFG/helper/consumer tracing required |
| MAF and temperature sensor conditioning | ECT_IAT_PATH_PARTIAL; PHYSICAL_MAF_UNRESOLVED | Trace ADC channel configuration and scan order, filter/state buffers, NTC conversion callers, MAF frequency/voltage input, air-mass state and all consumers. Keep ECT, IAT and MAF separated. | SH705828N app scanned; candidate CFG/helper/consumer tracing required |
| Fuel calculations and injector scheduling | FOUR_CHANNEL_TIMER_SINK_PROVEN; PHYSICAL_QUANTITY_PARTIAL | Trace airflow/load and temperature inputs through base-fuel arithmetic, transient/enrichment corrections, per-cylinder allocation, injector offset and the final compare-register writes. | SH705828N app scanned; candidate CFG/helper/consumer tracing required |
| Ignition calculations and coil scheduling | TIMING_TO_TIMER_PATH_PROVEN; EXTERNAL_COIL_MAPPING_OPEN | Trace base advance, load/speed interpolation, temperature and knock corrections, dwell/charge scheduling, final timer compare writes and the external output routing. | SH705828N app scanned; candidate CFG/helper/consumer tracing required |
| Throttle, idle and VTC control | ETC_TARGET_LAG_PATH_PROVEN; IDLE_AND_VTC_IDENTITY_OPEN | Separate electronic throttle target/feedback from idle-speed control and cam-phaser control. Trace throttle actuator registers, idle target/state, cam sensor phase, VTC target/error and solenoid PWM. | SH705828N app scanned; candidate CFG/helper/consumer tracing required |
| Diagnostics and protection paths | REV_LIMIT_TO_INJECTOR_CUT_PROVEN; FULL_DTC_GRAPH_OPEN | Trace fault detection and DTC state producers, substitution/fallback values, rev/overspeed protection, cylinder cut masks, throttle protection and their final actuator/diagnostic sinks. | SH705828N app scanned; candidate CFG/helper/consumer tracing required |

The five DAT containers were decoded with the Hitachi ECM-CAN per-file-key path. A1 header sum8, 8B part-record sum8, every 80 frame CRC-16/X.25 and sum8, and the file CRC-16/XMODEM are validated. The key is independently recovered from repeated encrypted erased-flash words and disambiguated against the part-number/application header. Each decrypted image exposes its own embedded DATABASE/FID/SH705828N metadata. The bootloader is absent from the application transfer and remains explicitly unrecovered; the 0xFF prefix is not treated as a valid boot block.

The two 14ME6B controls carry SH705828N / FID 2XHK1Q4DP and agree with each other at 99.999332% (seven differing bytes). Their active-range same-offset agreement with the 4ME6B DAT is only 0.181622%, so they do not validate the DAT payload transform or prove 4ME6B equivalence.

The six rows are the trace contract. The SH705x helper recognizer found 37–38 helper signatures in each of the five corrected MR20 images, with 599–651 helper calls and 480–521 table objects. BB13D and 9AH3E each yield 37 helpers, 611 calls and 484 tables. Function-profile and bounded-CFG exports now include the corrected plaintext 2012 apps; all profile matches remain structural candidates, not semantic proof.

## Donor role

The 2006 Qashqai 1TRKH1HN6 is treated as an independently fingerprinted SH705828N structural donor. Its previously recorded exact calibration payload overlaps with EL19A are corroborative conservation evidence only; geometry, query mechanics and consumer roles must still be checked before semantic use.

Two additional 1 MiB 14ME6B-labelled Nissan ROM controls are included. Both carry embedded SH705828N / FID 2XHK1Q4DP metadata and have pinned decoded-image hashes. They are not assumed byte-identical to the 4ME6B DAT; their same-offset comparisons are a close MR20-family plaintext/layout cross-check, not proof of exact model or ECU-part equivalence.

## Generated artifacts

- `rom_inventory.json`: source identity, decoded hashes, embedded/external processor leads, memory-layout observations, heuristic SH-2 opcode census, scanner outputs and six-subsystem crosswalk.
- `decoded_dat_roms/`: five decoded 1 MiB DAT application images in the workflow artifact only, for independent disassembly; these are not committed to the repository as replacement source ROMs.
- `dat_ciphertext_images/`: addressed DAT transfer payloads before Feistel inversion, retained for independent decoder validation; not plaintext ROMs.
- `six_subsystem_crosswalk.tsv`: the six requested engine-control function groups, EL19A-side evidence, unresolved boundaries and 2012 trace objectives.
- `reference_roms/`: the two hash-pinned 14ME6B SH705828N / FID 2XHK1Q4DP comparison controls.
- `pairwise_diff_summary.tsv`: byte agreement, diff runs and heuristic code-zone comparisons for every image pair.
- `bb13d_9ah3e_diff_runs.tsv`: contiguous same-offset difference spans for the 2012 pair.
- `exact_table_payload_matches.tsv`: cross-image exact payload plus geometry joins.
- `function_profile_matches.tsv`: top-three structural helper-call profile candidates for every EL19A profile against each donor, with exact target sub_<address> labels and detailed call signatures where present.
- `el19a_listing_symbols.json`: listing archive/member hashes and symbol-to-line mapping used by the profile join.
- `canonical_backend_cfg_candidates.tsv`: per-image bounded SH-2 CFG candidate addresses, instruction support, call/return counts, literal-pool data and memory events.
- `donor_xml_leads.json`: matching RomRaider XML metadata for any of the five DAT identifiers found in the checked definition archives.
- `inherited_base_a2l_tables.tsv`: storage-addressed table metadata parsed from any A2L/base XML referenced by a matching ROM-specific XML stub.

## Reproducibility and stop conditions

The run validates the modern Hitachi ECM-CAN header, part records, frame CRC-16/X.25 and sum8 values, file CRC-16/XMODEM, and recovered per-file Feistel key, then fingerprints and scans all five decrypted applications. The bootloader is not transported by these application DATs; semantic closure requires function-local CFG/dataflow and peripheral-state tracing.
