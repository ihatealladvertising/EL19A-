# Evidence library index

Target: Nissan VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.

This file is the curated entry point for the evidence library. It is intentionally not a duplicate inventory of every historical output. Use the linked authoritative artifacts and their local manifests for current work; use the archive index for superseded snapshots.

## Current EL19A evidence
- [NATS / IMMU CAN1 communication path and ignition-link status, 2026-12-26](EL19A_NATS_IMMU_CAN1_PATH_AND_IGNITION_LINK_STATUS_2026-12-26.md) — identifies the target CAN1 receive/parser/buffer/dispatch path and adds the 2008 Versa factory distinction between key insertion, ACC, IGN ON and NATS authorization, plus the supported replacement-ECM re-communication/CONSULT-III recovery boundary. RECORD_ONLY.
- [V17 Z13 0x784 feedback source and state-refresh trace, 2026-12-26](EL19A_Z13_0784_FEEDBACK_SOURCE_AND_STATE_REFRESH_TRACE_V17_2026-12-26.md) — resolves the conditional fresh/retained selector for FFFF28D4, the FFFF9072 → FFFF8E28 → FFFF8F2E feedback chain, the FFFF8E8C/FFFF9234 selector gates and bounded consumers; confirms no new DTC-slot or actuator-register join and retains physical semantics as OPEN. Also corrects V16's lookup output address to FFFF1170. RECORD_ONLY.
- [V19 Z13 FFFF2408 first consumer and diagnostic fanout, 2026-12-27](EL19A_Z13_FFFF2408_FIRST_CONSUMER_AND_DIAGNOSTIC_FANOUT_TRACE_V19_2026-12-27.md) — resolves the first read at 0x6411A and the multiply-by-128 transform into FFFF8E72; distinguishes high-byte record staging from low-byte monitor qualification; traces FFFF8E73 through FFFF3712 / sub_95D62 / FFFFB5F2.bit6 to the conditional DTC slot updater sub_71F74 selector 0x8F (slot 143, third-byte address FFFFA223). Physical semantics and reporting state remain OPEN. RECORD_ONLY.
- [V18 Z13 sub_22F80 interpolation contract and query provenance, 2026-12-27](EL19A_Z13_SUB_22F80_INTERPOLATOR_AND_PRIOR_STATE_SOURCE_TRACE_V18_2026-12-27.md) — identifies sub_22F80 as a generic UWORD-axis/UWORD-vector 1D interpolator; pairs axis 0x0F982 with vector 0x1061C, traces query creation through FFFF8E10 / FFFF9076 / sub_21BE4, and records same-pass FFFF9072 consumers plus the FFFF8E28 feedback handoff. Physical signal, units and function remain OPEN. RECORD_ONLY.
- [V16 Z17 child RAM contracts and Z13 r3+0x784 re-trace, 2026-12-26](EL19A_Z17_CHILD_RAM_CONTRACTS_AND_Z13_R3_0784_RETRACE_V16_2026-12-26.md) — extracts the individual RAM inputs/outputs of sub_A05A4, sub_A0946, sub_A0CBA and sub_A1090; corrects the 0x09660/0x09662 reader attribution; separates the actual sub_644B2 record helper from the preceding FFFF8E22 writer; resolves r3+0x784 to FFFF28D4 and joins its raw lookup consumer while retaining physical-unit and endpoint caveats. RECORD_ONLY.
- [V15 Z17 task-bundle and Z13 producer trace, 2026-12-26](EL19A_ROM_CARTOGRAPHY_V15_Z17_TASK_AND_Z13_PRODUCER_TRACE_2026-12-26.md) and [path register](EL19A_ROM_CARTOGRAPHY_V15_Z17_Z13_PATH_REGISTER_2026-12-26.tsv) — historical predecessor for the sub_A6B30 orchestration and FFFF8E22 staging path; see V16 for the corrected writer-function attribution, individual Z17 child contracts and resolved r3+0x784 source.
- [V14 detailed zone-by-zone inspection, 2026-12-26](EL19A_ROM_CARTOGRAPHY_V14_DETAILED_ZONE_INSPECTION_2026-12-26.md) and [detailed zone register](EL19A_ROM_CARTOGRAPHY_V14_DETAILED_ZONE_REGISTER_2026-12-26.tsv) — second-pass review of all Z01–Z22, including entry points, RAM/ROM dependencies and cross-zone routes; corrects the Z01/Z02 122-callback attribution, the Z05/Z06 0x0FEE0 lookup caller and unsupported Z08 function labels. Z13/Z17 receive deeper pathway breakdowns. RECORD_ONLY.
- [V13 zone-by-zone pathway review, 2026-12-26](EL19A_ROM_CARTOGRAPHY_V13_ZONE_BY_ZONE_PATHWAY_REVIEW_2026-12-26.md) and [zone pathway register](EL19A_ROM_CARTOGRAPHY_V13_ZONE_PATHWAY_REGISTER_2026-12-26.tsv) — reviews all Z01–Z22 and deepens Z13's 8-point UBYTE curve/query path and Z17's ordered task fanout, mask/snapshot-to-DTC path, threshold monitors and SCI2 caller. Preserves zone boundaries and physical-semantic caveats; RECORD_ONLY.
- [V12 FFFF9916 source-block progression, 2026-12-26](EL19A_ROM_CARTOGRAPHY_V12_FFFF9916_SOURCE_BLOCK_TRACE_2026-12-26.md) and [field register](EL19A_ROM_CARTOGRAPHY_V12_FFFF9916_SOURCE_FIELD_REGISTER_2026-12-26.tsv) — traces the DTC/APS snapshot source block to service-selector byte writes, a 62-entry ATU31 interrupt task bundle, and separate TRAPA62 ADC/snapshot work. Resolves selected derived/ADC-backed fields while keeping FFFF991C open; explicitly separates the 62-entry dispatcher from sub_20DCE's separate 122-entry callback list.
- [V11 endpoint-inward progression map, 2026-12-26](EL19A_ROM_CARTOGRAPHY_V11_ENDPOINT_INWARD_PROGRESSION_2026-12-26.md) and [hop register](EL19A_ROM_CARTOGRAPHY_V11_ENDPOINT_HOP_REGISTER_2026-12-26.tsv) — organizes existing DTC and terminal-consumer evidence into an upstream, one-edge-at-a-time progression toward shared hubs. Seeds include injector/ignition timer sinks, DTC slot writers, snapshot aliases, Mode 01/06, CAN1, SCI1 and SCI2. No new scan or boundary changes.
- [V10 ROM cartography orientation atlas, 2026-12-26](EL19A_ROM_CARTOGRAPHY_V10_ORIENTATION_ATLAS_2026-12-26.md) — broad map of physical neighborhoods (R01–R31), functional zoning (Z01–Z22) and the main cross-zone/cross-region arteries (scheduler, snapshots, pedal/torque/throttle, fuel/spark/timers, DTC/reporting, CAN1, SCI2 and initialization). Synthesis only; no new scan, boundaries or semantics promoted.
- [V9 R21 RAM-extrema pointer-array trace, 2026-12-26](EL19A_ROM_CARTOGRAPHY_V9_R21_RAM_EXTREMA_ARRAY_TRACE_2026-12-26.md) — resolves the three R21 lists as 16-entry UBYTE-min, 16-entry UWORD-max and 9-entry UWORD-min pointer sets, their RAM accumulator vectors and compare directions; also finds a 3-entry UBYTE-max companion at 0x15060 in R20, making one logical group across the R20/R21 boundary. Physical signal meanings and reset lifecycle remain open.
- [V8 R22 second SCI2 helper trace, 2026-12-26](EL19A_ROM_CARTOGRAPHY_V8_R22_SECOND_SCI2_HELPER_TRACE_2026-12-26.md) — enters direct-reader helper sub_5D2AC and confirms a two-pass SCI2 request/response sequence derived from the lookup byte (2x, then 2x+1), distinct from guarded-path helper sub_5CD8C; response destination and external protocol remain unresolved.
- [V7 R22 direct-index limit trace, 2026-12-26](EL19A_ROM_CARTOGRAPHY_V7_R22_DIRECT_INDEX_LIMIT_TRACE_2026-12-26.md) — resolves the direct reader's counter to FFFF3851 (r12=FFFF34C1, offset 0x390), reconstructs both index formulas and the normal two-phase counter progression, but confirms the direct fetch precedes the max check; an invalid/stale counter can reach 0x155A6/0x155A7, so the residual tail and global array end remain unresolved.
- [V6 R22 phase-limit state trace, 2026-12-26](EL19A_ROM_CARTOGRAPHY_V6_R22_PHASE_LIMIT_STATE_TRACE_2026-12-26.md) — identifies FFFF9F15–FFFF9F17 as an alternate three-byte sequence-control record, with literal phase maxima 0x48/0x62 and selector 0/1, and verifies the guarded computed-index check; the separate direct-index branch at 0x999CA–0x999FC remains an upstream-bound caveat.
- [V5 R22 SCI2 sequence lookup trace, 2026-12-26](EL19A_ROM_CARTOGRAPHY_V5_R22_SCI2_SEQUENCE_TRACE_2026-12-26.md) — resolves the 0x154E0/0x15529 state gate as a two-phase indexed sequence, enters sub_5CD8C and traces the selected byte into an SCI2 transmit transaction; records the 73/99-byte guarded reader windows and retains the second caller's dynamic FFFF9F16 ceiling as an extent caveat.
- [V23 Other A2L / XDF donor-context register, 2026-12-26](EL19A_V23_OTHER_DONOR_CONTEXT_REGISTER_2026-12-26.md) — per-address coverage of all 184 current Other roots; separates donor-only semantic leads, target-side conflicts, rejected shape matches, VQ40 XDF contextual cross-references and next discriminators. Companion TSV preserves each root's full current V23 note; documentation-only, no XML/XDF edits.
- [V4 R20/R21/R22 cartography refinement, 2026-12-26](EL19A_ROM_CARTOGRAPHY_V4_R20_R22_2026-12-26.md) — separates the CID-like record bank, copied neighbor buffer and reader-backed lookup curves in R20; identifies the R21 16-entry inspection group and two tail curves; reclassifies R22 as mixed structured data with state-gated lookup bases, CAN receive pointer and OBD response-dispatch neighborhood. Includes logical-overlay and region TSVs.
- [V3 physical/logical ROM cartography refinement, 2026-12-26](EL19A_ROM_CARTOGRAPHY_V3_2026-12-26.md) — corrects zone nesting, refines mixed R13 and R23 classifications, models the DTC database as cross-region logical objects, identifies the mirror envelope beginning in R13, and separates Mode $06 reporting definitions from the R24 initialization copy-source block. Includes the logical-overlay TSV.
- [Refined whole-ROM cartography V2, 2026-12-26](EL19A_ROM_CARTOGRAPHY_V2_2026-12-26.md) — reconciles the 31-region structural partition with 22 more specific main-application functional zones; adds region/zone TSVs and a machine-readable JSON summary while preserving all prior boundaries and uncertainty caveats.
- [V23 Other-to-Main promotion review, 2026-12-26](EL19A_V23_OTHER_TO_MAIN_PROMOTION_REVIEW_2026-12-26.md) — records 11 target-backed and 3 provisional promotions, raw-scaling caveats, exclusions and synchronized XML/XDF manifest counts.
- [FFFF13D5 serial ingress, command-copy and zero-fill provenance, 2026-12-25](EL19A_FFFF13D5_SERIAL_INGRESS_COPY_AND_ZERO_FILL_PROVENANCE_2026-12-25.md) — narrows the earlier unresolved-writer statement to two static mutator paths (destination-controlled command 0x34 copy and gated broad RAM zero-fill); SCI1 ingress is traced, but no actual targeting packet or runtime execution was observed. Record-only; no calibration change.
- [Phase-reference / physical ignition-output crosswalk, 2026-12-25](EL19A_PHASE_REFERENCE_IGNITION_OUTPUT_CROSSWALK_2026-12-25.md) — records MR18DE firing order 1–3–4–2, ECM ignition outputs, the MEDIUM-confidence working mapping of FFFF3382 values 1–4 to physical cylinder numbers, the IME1E caveat, and corrected provisional phase-history labels; first-cylinder synchronization and Mode $06 producer bridge remain open.
- [WO90377 phase synchronization, selector lookup, and Mode $06 producer bridge, 2026-12-26](EL19A_WO90377_PHASE_SYNC_SELECTOR_MODE06_FOLLOWUP_2026-12-26.md) — records Path-B initial phase-state zero-fill, resolves the local `0x13C0F` lookup-to-`FFFF3382` store chain, corrects the earlier ROM-byte decoding error, and bounds the still-open first-cylinder sync and A2–A5 result-writer/EWMA bridge.
- [Per-cylinder misfire attribution trace, 2026-12-25](EL19A_PER_CYLINDER_MISFIRE_ATTRIBUTION_TRACE_2026-12-25.md) — records the candidate FFFF3382 selector, selector-indexed UWORD series under FFFF2D2C, the 1→3→4→2 interval consumer branches, and the still-open bridge to A2–A5 Mode $06 current/EWMA results; explicitly flags the unresolved 0x13C0F lookup-byte mismatch. Continued in WO90377.
- [OBD Mode $06 descriptor crosswalk and result-source map, 2026-12-25](EL19A_OBD_MODE06_CROSSWALK_AND_RESULT_SOURCE_MAP_2026-12-25.md) — identifies the 43-row `0x16750` result descriptor table, maps A2–A5 per-cylinder misfire counters (TID 0B ten-cycle EWMA; TID 0C current-cycle count), groups the remaining monitor families with explicit OEM/UDS caveats, and records the target-side MID 81 TID 80 percentage calculation. Diagnostic-only; no XML or work-order changes.
- [Stock-flat calibration runtime-effect dispositions, 2026-12-25](EL19A_STATIC_FLAT_OBJECT_RUNTIME_DISPOSITIONS_2026-12-25.md) — distinguishes active stock-flat arithmetic inputs, unity/zero contributions, bounded value-inert paths and branch-selected disabled sentinels; corrects the blanket `0xFFFE` classification for alternate rev-limiter thresholds `0x095DC/0x095E4`.

- [Snapshot alias and query physical-domain map](EL19A_SNAPSHOT_AND_QUERY_DOMAIN_MAP_V1.md) — RAM snapshot aliases, diagnostic/query chains and physical-domain conclusions.
- [Current ATU-II / timer / PA0-TI0A trace V8](EL19A_QUERY_RAM_PRODUCER_TRACE_V8.md) — latest additive hardware/software refinement.
- [V7 PA0/TI0A input-path refinement](EL19A_QUERY_RAM_PRODUCER_TRACE_V7.md) — retained because current work-order records cite this specific refinement.
- [Remaining active calibration surfaces](EL19A_REMAINING_ACTIVE_SURFACES_V1.md) — current sink-first EL19A/EL13A diff triage.
- [B-family misfire classification and M4R A2L reference, 2026-12-23](EL19A_MISFIRE_B_FAMILY_CLASSIFICATION_2026-12-23.md) — superseding target-side interpretation: PA0/TI0A pulse-interval capture correlates with B-family threshold qualification and rolling event histories; working misfire/rotational-roughness classification; M4R `mCRCAT` semantic reference only, no one-to-one map or P030x status link claimed.
- [Historical knock-count surface candidate register, 2026-12-22](EL19A_KNOCK_COUNT_SURFACE_CANDIDATE_REGISTER_2026-12-22.md) — preserves the earlier bounded comparison against Nissan SH7058 `mMKNKCPRT` and VQ40DE XDF misfire-threshold labels; its unresolved event-class ranking is superseded by the 2026-12-23 target timer-capture / rolling-history review.
- [Throttle-table pattern-match register, 2026-12-22](EL19A_THROTTLE_TABLE_PATTERN_MATCH_REGISTER_2026-12-22.md) — bounded candidate-family matching and elimination for pedal progression, QH0/flow, TVO conversion/limits, and ETC throttle-target conditioning; record-only, no XML or calibration edits.
- [Throttle / fuel-cut / VVT investigation sync, 2026-12-23](EL19A_THROTTLE_FUELCUT_VVT_INVESTIGATION_2026-12-23.md) — target-backed `mEXNFC` / `mEXNRC` 50-RPM/count display scaling with the historical address-crosswalk conflict retained; V23 raw-cell TVO upper-opening schedules with target-backed 25-RPM/count axes (not motor-rate limits); provisional raw conditional air-quantity candidates; unresolved single-intake-cam VVT review.
- [VVT and D/N air-quantity candidate classification, 2026-12-25](EL19A_VVT_DN_AIR_QUANTITY_CLASSIFICATION_2026-12-25.md) — classifies the `0x0EE08/0x0EE28` conditional pair without assigning D/N semantics or donor L/min/×4, retains `0x0EEDE` as an unconfirmed VTC-context lookup, and rejects unsupported VVT cross-matches.
- [350Z screenshot candidate review, 2026-12-25](EL19A_350Z_INTAKE_CAM_MAP_CORRELATION_2026-12-25.md) — downgrades the 0x0ADF2/0x0AF72 RPM×load VVT-pattern hypothesis after reconciling the RPM/400 query and A552-derived X state.
- [Channel 7 BFR7B state/output trace, 2026-12-25](EL19A_CHANNEL7_BFR7B_STATE_PATH_TRACE_2026-12-25.md) — corrects the timer destination to FFFFF592 (ATUII_BFR7B_W), traces the indexed source/snapshot ordering and keeps IVT pin/function assignment unresolved.
- [RAM bit-writer audit: FFFF9A0D / FFFF35CB, 2026-12-23](EL19A_RAM_BIT_WRITER_AUDIT_FFFF9A0D_FFFF35CB_2026-12-23.md) — instruction-level set/clear predicates for `FFFF9A0D.mask=0x02`, corrected indexed effective-address audit for `FFFF35CB`, and bounded unresolved writers for masks `0x02` / `0x04`.
- [APC PULS selector / Timer11 sequence trace, 2026-12-23](EL19A_APC_PULS_SELECTOR_TIMER11_SEQUENCE_TRACE_2026-12-23.md) — additive static reconciliation of the `FFFF1146`→`FFFF1154` selector paths, `FFFF133A` mirror handoff, one-hot PULS transition validation, and Timer5 A/B→Timer11 compare scheduling; cylinder mapping and exact APC byte/edge attribution remain unresolved.
- [Axis completion evidence](EL19A_AXIS_COMPLETION/) — reader query registers, map/curve axes, vectors and crosswalks; consult the highest numbered register version and its companion manifest.
- [Access-pattern coverage](EL19A_ACCESS_PATTERN_COVERAGE/) — target-side access classifications and coverage evidence.
- [Targeted map consumers](EL19A_TARGETED_MAP_CONSUMERS/) — consumer traces and map-specific sink evidence.
- [Direct-index structures](EL19A_DIRECT_INDEX_STRUCTURES/) — direct-index table geometry and access proofs.
- [Domain disposition](EL19A_DOMAIN_DISPOSITION/) — physical, fixed-query, raw and unresolved domain classifications.
- [Donor crosswalk](EL19A_DONOR_CROSSWALK/) — Nissan/MR18 donor comparisons; donor semantics remain quarantined unless independently proven on target.
- [M4R/MR18 family follow-up](M4R_MR18_FAMILY_FOLLOWUP/) — family analogue evidence and explicit quarantine boundaries.
- [Canonical 377-call reconciliation](CANONICAL_377_RECONCILIATION/) — production reader-trace reconciliation and per-call provenance.
- [V6 first-class donor package](V6_FIRST_CLASS_DONOR_2026-11-27/) — pinned V6 donor export and associated evidence.

- [Runtime data-block investigation: `0x16678`, 2026-12-24](EL19A_RUNTIME_DATA_BLOCK_16678_INVESTIGATION_2026-12-24.md) — confirms executable consumers and distinct indexed access patterns around `0x16678`/`0x16728`; records the 17-entry `0x16D94` RAM-pointer array and adjacent mixed sequences, while explicitly leaving record stride, field meanings, and ID-to-consumer mapping unresolved.
- [DTC navigation layer / MAF consumer census, 2026-12-24](EL19A_DTC_NAVIGATION_LAYER_MAF_CONSUMER_CENSUS_2026-12-24.md) — additive synthesis separating ADC4/P0102-P0103, the distinct P0101 monitor and its shared normal-control lookup path, ETC consumers, PID 0x10 reporting, and the unproven MAF-to-normal-fuel edge.

## Reader-trace working set

Current reader-trace working material remains in the following locations:

- [Path-aware batch](READER_TRACE_BATCH_PATH_AWARE/)
- [Current batch](READER_TRACE_BATCH/)
- [V0.1 working evidence and later WO70130–WO70137 helper extracts](READER_TRACE_V0_1/)
- [V0.2 call-state alternatives](READER_TRACE_V0_2/)
- [V32 baseline](READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V32/)
- [V34 baseline](READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V34/)
- [V35A helper-effect stage](READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V35A/)
- [V35B helper-effect stage](READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V35B/)
- [V35C helper-effect stage](READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V35C/)
- [V36 current helper proof](READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V36/)

Older caller-entry diagnostic snapshots V2–V21 were relocated byte-for-byte to [the dated archive](ARCHIVE/2026-12-05/reader-trace-diagnostics/README.md). V1 remains at its original location as the configured output path of the legacy generator; V22–V36 remain at their original locations because later records or comparison tools still use them.

## Cross-ROM, XML and toolchain evidence

- [Non-EL19A RomRaider XML conventions survey](NON_EL19A_ROMRAIDER_XML_CONVENTIONS_SURVEY_V1.md)
- [RomRaider XML conventions register](ROMRAIDER_XML_CONVENTIONS_REGISTER_V1.md)
- [M4R master-tree reproducibility](EL19A_M4R_MASTER_TREE_REPRODUCIBILITY_2026-12-04.md)
- [Nissan ROM family index](NISSAN_ROM_FAMILY_INDEX/)
- [Nissan base table set](NISSAN_BASE_TABLE_SET_2026-11-27/)
- [SH7058 cross-ROM scans](SH7058_CROSS_ROM_SCANS_V1/)
- [Toolchain audit](TOOLCHAIN_AUDIT/)

- [EL19A f501 ROM logic/data region map V1](EL19A_ROM_LOGIC_DATA_MAP_V1.md) — first-pass non-overlapping 31-region partition, with boundaries, coarse classes and confidence.

- [EL19A main application functional zones V1](EL19A_MAIN_APP_FUNCTIONAL_ZONES_V1.md) — 22 evidence-led application envelopes, exact CODE/DATA counts and HCAN1 transmit/receive paths.
- [Functional-zone boundary TSV](EL19A_MAIN_APP_FUNCTIONAL_ZONES_V1.tsv) · [machine-readable summary](EL19A_MAIN_APP_FUNCTIONAL_ZONES_V1.json)

- [Gemini-path residual ROM and V23 gap adjudication, 2026-12-26](EL19A_GEMINI_PATH_RESIDUAL_AND_V23_GAP_ADJUDICATION_2026-12-26.md) — records target-reader proof for the constant 8×8 lookup at 0x09ADE, the branch-selected 4×4 UBYTE family at 0x0AFC2/0x0AFD2/0x0AFE2, the D8D6/DAB6/DAD6 selector-zero overlap correction, DTC SupMask/descriptor distinctions, and residual non-promotions. [Address-level TSV](EL19A_GEMINI_PATH_ROM_OBJECT_ADJUDICATION_2026-12-26.tsv).
- [DTC descriptor / option word / static SupMask trace, 2026-12-26](EL19A_DTC_SUPMASK_DESCRIPTOR_TRACE_2026-12-26.md) — 198-entry descriptor pointer list resolves to UWORD data, and the 84-byte static group/subcode SupMask is distinct from the still-unlocated runtime/request status mask.

## Archive policy

- Archive superseded outputs only after checking current code, workflow and active-document references.
- Preserve Git blobs byte-for-byte; do not regenerate, normalize, or delete source evidence as part of archival.
- Keep current authoritative artifacts, pinned inputs, source ROMs, disassemblies, donor files and active comparison baselines in their working locations.
- Every archive batch must include a dated README and a machine-readable manifest mapping original paths to archived paths and original Git blob SHAs.
- Git history remains the recovery path; the manifest makes file-level restoration deterministic.

See [ARCHIVE](ARCHIVE/) for dated archival batches.

- [`sub_480A4` fuel-cut state-machine polarity correction, 2026-12-25](EL19A_SUB_480A4_FUELCUT_POLARITY_CORRECTION_2026-12-25.md) — target-listing erratum for entry `TST` branch predicates, the `0x0EB30`-derived bit-4 enable, bit-5 hysteresis, and exact routine return polarity.
