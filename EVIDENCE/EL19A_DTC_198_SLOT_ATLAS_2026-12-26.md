# EL19A 198-slot DTC Atlas — 2026-12-26

## Purpose and scope

This is a consolidated, row-preserving inventory of all 198 target DTC slots for VERSA f501 / FID 8CMCKRN5. It joins the existing DTC record and RAM-slot crosswalk, descriptor pointer/option metadata, group/subcode SupMask, indexed read/write access sites, numeric endpoint records, and already-completed monitor investigations.

**One row is one firmware DTC slot, not one unique P-code.** Duplicate P-codes remain separate because their record addresses, group/subcode selectors, RAM status slots, descriptor options, and writers can differ.

This is a navigation and evidence atlas. It is not a declaration that all 198 monitors are fully reconstructed, nor is it a calibration/tuning definition.

## Coverage snapshot

- 198 rows / 198 unique slots.
- 198 unique group/subcode selectors in the SupMask matrix.
- 939 indexed slot-array read/write access records joined to the slot crosswalk.
- 26 numeric/callsite endpoint records spanning 10 slots. The P0101 unrelated-control endpoint stays in `negative_control_endpoint_ids`; the P0455 anchor is positive evidence for its own slot 40, but explicitly excluded from attribution to P0456 slot 161.
- 100 slots have a target-routine or deeper monitor-family association in the current atlas TSV; this includes the shared sub_ABD58 transmission-oriented writer cluster, whose code-family semantics are provisional, and the newly resolved P0605 status-reader and trip-gate paths. The earlier snapshot count of 89 was stale and is superseded by this row-level count. This is a coverage flag, not a completeness claim.
- Current SupMask matrix dispositions: {"WRITER_FOUND_NO_EXACT_FIXED_MASK_TEST_JOINED":76,"NO_WRITER_SITE_IN_CROSSWALK":27,"MANUALLY_CONFIRMED_TRIGGER_GATE":11,"SAME_FUNCTION_MASK_TEST_AND_WRITER_CANDIDATE_REQUIRES_BRANCH_REVIEW":84}.

## Evidence layers and interpretation

1. **Record identity**: the 12-byte record starts at `0x12E38 + 12*slot`; the P-code is the U16_BE at +6. RAM status is `FFFFA074 + 3*slot` through `+2`.
2. **Record metadata**: `record_plus8_metadata_byte` is the literal byte at record +8 extracted from the pinned annotated listing. It is not the descriptor option word and is not by itself a global enable.
3. **Descriptor options**: `descriptor_pointer_entry_ea` indexes the 198-entry pointer list beginning at `0x13780`. The target UWORD metadata fields are retained as the existing crosswalk records them. These option bits have independent consumers and must not be treated as a single generic DTC mask.
4. **Static SupMask**: `supmask_rom_ea`, `supmask_bit`, and `supmask_stock_state` describe the group/subcode bit in the 84-byte vector at `0x12844`. `selector7_static_filter_result` refers only to the selector-7 enumeration filter; it is not a monitor-enable verdict.
5. **Writer/access references**: the crosswalk counts and site lists are indexed references. They are not proof of trip semantics, branch dominance, recovery, clearing, or completeness. The per-slot access PCs/functions are navigation aids. Exact group-bit reader/test PCs and same-function writer-gate candidate joins are also carried into the atlas from the mask matrix.
6. **Monitor-family annotations**: these are only assigned where a cited target-side trace connects a P-code/slot or group of slots to a concrete routine/input family. Group-level association does not override slot-level uncertainty; notes explicitly retain duplicate slots and open boundaries.
7. **Endpoint evidence**: endpoint IDs point to numeric/callsite operand records, not automatically to tunable calibration objects. Raw values/units remain qualified.
8. **System relations**: related system path IDs show overlap with MAF, injector, or ignition subsystem investigations. Shared subsystem context does not prove that a DTC changes normal control or causes a particular fault response.

## Important correction: do not overstate the sub_ABD58 result

An earlier narrative described all 30 slots with `sub_ABD58` writer calls as individually confirmed SupMask trigger gates. That was too strong. The per-slot matrix now records 11 manually confirmed gates: P1217 slot 2, P1212 slot 5, P1610–P1615 slots 31–36, and P0605 slots 82–84. The other `sub_ABD58` rows remain candidates or writer-only joins unless their own branch/callsite proof is completed. A writer call inside `sub_ABD58` is not by itself a confirmed trigger gate.

## Selected high-value clusters

- **Misfire**: slots 6–10 (P0304–P0300). `sub_70D1A` direct status writes and the separate `sub_795AE` four-UWORD threshold classifier are both recorded. Classifier-to-each-writer branch identity and UWORD producer/units remain separate open work.
- **APP / ETC**: slots 166–169 and 176 cover two paired low/high snapshot operands and a multi-field P2135 correlation path. APP-track meaning is provisional; physical circuits and units are not assigned.
- **MAF / pressure**: P0101 slot 132 is distinct from ADC4 P0102/P0103 slots 133/134. P0106–P0108 use a candidate ADC5 pressure path, but FFFF852C and ADC5 dataflow have not been joined.
- **Transmission-oriented writer cluster**: 30 P07xx/P17xx/P08xx slots share `sub_ABD58` writer paths. This is a target routine cluster with provisional code-family semantics; it does not establish that each slot has a complete, exclusive SupMask trigger gate.
- **EVAP**: slots 38–41, 148/149, 157/158, 160/161 include multiple monitor branches. P0447 is duplicated (slots 41 and 160); P0455 slot 40 and P0456 slot 161 are distinct.
- **Ignition / synchronization**: P0031/P0032 slots 186/187, P030x, P0335/P0340 and P0350 retain separate monitor/capture/driver questions.
- **Temperature**: coolant circuit-low/high, coolant plausibility and probable IAT monitors remain raw-byte/UWORD interpretations until acquisition and engineering scaling are proven.

## Key field semantics

| Field group | Meaning |
|---|---|
| `record_group_byte`, `record_subcode_index` | Record +0/+1; group/subcode used to index static SupMask |
| `record_plus8_metadata_byte` | Record +8 metadata byte; separate from pointed-to descriptor word |
| `descriptor_pointer_entry_ea`, `descriptor_word_ptr` | Pointer-list entry and its UWORD target |
| `descriptor_flag_byte_at_ptr`, `descriptor_w0_prefix`, `descriptor_w1_flags`, `descriptor_w4_flags` | Values as catalogued by the existing slot crosswalk; not a single semantic mask |
| `mask_to_writer_disposition` | Matrix disposition, preserved without optimistic promotion |
| `writer_sites` | Direct writer PCs and indexed helper caller sites |
| `indexed_read_access_pcs`, `indexed_write_access_pcs` | PCs from the access index; access kind is still available in the source access index |
| `monitor_family`, `monitor_root_or_path` | Cited family assignment and root navigation, with confidence in `target_evidence_grade` |
| `open_gaps` | Explicit source/branch/units/driver boundaries still unresolved |

## Source artifacts and pinned hashes

| Source | Blob SHA |
|---|---|
| `EVIDENCE/EL19A_DTC_198_SLOT_ATLAS_2026-12-26.tsv` | 8206e6b49f7fefe6dcc00ef44e26e69e84683613 |
| `INDEX/dtc_198_crosswalk.tsv` | dd4f006ff58381bfc052cdc9f5aad11b3a1df045 |
| `INDEX/dtc_198_and_writers.tsv` | 6aac415fed6eb2bf1c5f02943b81d6f6d9bcc9b6 |
| `EVIDENCE/EL19A_DTC_MASK_TO_WRITER_MATRIX_2026-12-26.tsv` | a16d56d5bd670244f1e6377ceaf1a15e46e5080e |
| `EVIDENCE/EL19A_DTC_SCALAR_ENDPOINTS_V1.tsv` | 9aad9a77edafce4d08792d68f11e88f43cc7af41 |
| `EVIDENCE/EL19A_DTC_SENSOR_ACTUATOR_DEEP_TRACE_2026-12-25.md` | 4dc8aea6062bd3274f0387a19d99fc9b0fbec0d4 |
| `EVIDENCE/EL19A_DTC_P030X_MISFIRE_CLASSIFIER_TRACE_2026-12-25.md` | 297b3842e07783f9dafd881ae12daf1f49df8624 |
| `EVIDENCE/EL19A_DTC_SUPMASK_DESCRIPTOR_TRACE_2026-12-26.md` | d7b76f6738664146fb13638af6d9f1d8bcea4beb |
| `EVIDENCE/EL19A_DTC_SIGNAL_ACTUATOR_ENDPOINT_PATHS_V1.tsv` | e3d56a3d09abd9540493a98fd15d83c6507fe7e6 |

Record +8 byte extraction used the pinned annotated listing SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549` and confirmed complete coverage of the 2,376-byte record extent.

## Non-changes and use boundary

No ROM bytes, calibration XML, XDF, or DTC mask values were modified. This atlas is for investigation and evidence navigation. It must not be used as a blanket instruction to clear SupMask bits or disable diagnostic functions. A slot-specific suppression decision still requires accounting for all fault-trip writers and alternate monitor roots, and separating trip, status-maintenance, clear/recovery, enumeration and reporting behavior.


## 3.2 Six additional confirmed SupMask trigger gates: P1610–P1615

A shared periodic routine resolves six of the previously candidate rows. The periodic service sequence at `0x70946–0x7094A` calls `sub_AE4CA`, which branches to `loc_AE428`. That routine sets GBR to `FFFF99F4`, reads SupMask byte `0x12851`, and tests bits 0–5 individually. Each bit test branches around its matching `sub_71F74` call when the bit is clear. A second GBR-relative qualifier bit must also be clear before the writer is reached. The writer delay slots supply slot IDs 36, 35, 34, 33, 32 and 31 for P1615 through P1610 respectively. Exact addresses and per-slot qualifier bits are in [the dedicated trace](EL19A_DTC_SCI2_SERIAL_DTC_TRIGGER_TRACE_2026-12-27.md).

This upgrades six matrix rows from candidate to manually confirmed static trigger gates. It does not identify the runtime qualifier bit producers or the precise serial protocol fault causes. The proof is local to this cohort, not a global statement about all DTC monitors.


## 3.3 P0605 duplicate slots: status bitmap versus trigger gates

Five separate P0605 slots (64, 68, 82, 83 and 84) are read by `sub_9908A` through `sub_228F0` as pre-existing status. The helper computes `FFFFA074+3×slot`, reads status byte +1, tests bit 7, and returns the inverse Boolean. The packed destinations are slot 64 → `FFFF9CEC+0xBB.bit3`, slot 68 → `+0xBB.bit2`, slot 82 → `+0xBD.bit6`, slot 83 → `+0xBD.bit5`, and slot 84 → `+0xBD.bit4`. This is status aggregation, not the P0605 fault detector.

Independent trip writers are now confirmed for slots 82–84. These are indirect `sub_71F74` tail-jumps at `0x82D0C` (`r4=0x52`), `0x82DBE` (`r4=0x53`), and `0x8289C` (`r4=0x54`). Each tests its corresponding bit in `0x12865`; in all three paths, a set bit branches around the writer. Runtime qualifiers, difference calculations, raw thresholds and marker-byte checks are detailed in [the dedicated P0605 trace](EL19A_DTC_P0605_STATUS_BITMAP_AND_TRIGGER_TRACE_2026-12-27.md). Thresholds `0x51E`, `0x64` and `0x38` remain raw, with physical inputs and engineering units unresolved.
