# EL19A Evidence Reconciliation — WO90367 RAM Alias Accounting and WO90359 vs WO90360 Pattern-First Metrics

**Generated:** 2026-12-19  
**Status:** Evidence only. No implementation, threshold, XML, or benchmark-rerun changes.  
**Work orders:** WO90344, WO90359, WO90360, WO90367 remain OPEN.

## 1. Source identity

- Repository: `EL19A-` (primary worktree preserved).
- Branch: `fix/wo90344-cache-and-binding-metrics-20261218`
- Commit: `68882b34340f3c78843c9c44712c07a7b035140e` ("Add fresh WO90344 V2 benchmark and reconciliation; fix helper-first scan_strategy recording")
- ROM: `VERSA f501.bin`, 1,048,576 bytes, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

## 2. Key source and test file hashes

| File | SHA-256 |
|---|---|
| `lib/romtool/processors/sh705x_direct.py` | `b8ef180c753d082b1d9d51b28c52e1e53a69eac1a56b432c43a184f5dbebc0e9` |
| `lib/romtool/processors/sh705x.py` | `fa9a07e683bb0f2f2640879a458363c11a4b7e7de9bc5993fcd0aa8128a63e66` |
| `lib/romtool/context_scan.py` | `40128a78e726eea2cc5989ea9ba711b24fb2a7ac9ab3e14c17a94354cd68406b` |
| `lib/romtool/pattern_axis_discovery.py` | `4b90190b742aff48e107a003108f577767dd35e3673f4f348b3e408a9f0d58a4` |
| `lib/romtool/axis_isolation.py` | `5c6c5c933594149625bc4e743b41f2cc70d799e98c536794585160cc28bf274d` |
| `tools/context_aware_scantool.py` | `db6bef11e66918fe85c0e626ba5de9497ccb7226ef27971cdf187bb828a2bbea` |
| `tests/test_sh705x_direct_rom_reads.py` | `ae9abcca69744a895ebc96ef1bd8c12a0fb24406ef041a51cc195ec8d611603c` |

## 3. Artifact paths and manifest hashes

| Artifact | Path | SHA-256 |
|---|---|---|
| V1 benchmark JSON | `EVIDENCE/WO90344_PATTERN_FIRST_AXIS_BENCHMARK_V1.json` | `211080b6ed160712fa006956b4fdff0437d013635ea028c40d10ac6db2a63269` |
| V2 benchmark JSON | `EVIDENCE/WO90344_PATTERN_FIRST_AXIS_BENCHMARK_V2.json` | `1457b975f4c16f0cb9d9c9fdec41f392c28d64f5de815354cd3007ac74fea5f9` |
| V1 reconciliation JSON | `EVIDENCE/WO90344_RECONCILIATION_V1.json` | `13f40e22f9b5c3ab93b747e6da3858aba49b148832dc99f317af7c1555b7f729` |
| V2 reconciliation JSON | `EVIDENCE/WO90344_RECONCILIATION_V2.json` | `0266d2ac280c37f4d5511efbfef338bfbc6846c4426a026a45653b15322f8423` |
| Preserved pattern-first run manifest | `C:/Users/Vivian/AppData/Local/Temp/wo90344_fresh/el19a_pattern_first/run_manifest.json` | `12973d1a271531ee42d3292c6054794139f338e8931c1f646982f99c08599793` |
| Preserved pattern_axis_discovery | `C:/Users/Vivian/AppData/Local/Temp/wo90344_fresh/el19a_pattern_first/pattern_axis_discovery.json` | `02c84aa934714d748a5ae78bff801202c73f7fe576bddc0ffc8740abb434d5ba` |
| Preserved table_binding_decisions | `C:/Users/Vivian/AppData/Local/Temp/wo90344_fresh/el19a_pattern_first/table_binding_decisions.json` | `20722f0ea48926ea688eb20aef6d73447d128cde25361b9a15a3826fcf656ffa` |

## 4. Investigation A — WO90367 RAM alias event accounting

### Failing tests
- `test_verified_ram_alias_read_maps_to_file_offset_only_with_explicit_delta`
- `test_ram_alias_without_explicit_file_delta_stays_in_rom_ea_domain`

Both in `tests/test_sh705x_direct_rom_reads.py`. Both expect `ram_alias_mapped_read_event_count == 1`. Observed value: `2`.

### Recovered instruction-level memory events

Synthetic ROM `_high_ram_reader_rom()` contains one read instruction at PC `0x0004` (`mov.b @r4,r5`, word `0x6540`). Its base register R4 is reassigned by two literal-pool loads:
- PC `0x0000`: `0xD40F` → pool at `0x0040` → `0x00000120` (direct ROM candidate, inside window `0x100..0x180`).
- PC `0x0002`: `0xD410` → pool at `0x0044` → `0xFFFF9000` (RAM alias source).

The read at PC `0x0004` therefore has base value `0xFFFF9000` and effective EA `0xFFFF9000`, which maps through alias `synthetic_ram_mirror` to file offset `0x100`.

Two routine seeds are produced because both literal loads are seeds:
1. `entry_pc = 0x00000` (from the first literal at PC `0x0000`).
2. `entry_pc = 0x00002` (from the second literal at PC `0x0002`).

Each routine CFG contains the read at PC `0x0004`, so two memory events are recorded.

### Event trace

| Field | Event 1 | Event 2 |
|---|---|---|
| `memory_event_id` | `memcfg:00000:00000:00004:entry-00000` | `memcfg:00002:00002:00004:entry-00002` |
| `function_entry_pc` | `0x00000` | `0x00002` |
| `block_start_pc` | `0x00000` | `0x00002` |
| `instruction_pc` (reader PC) | `0x0004` | `0x0004` |
| `path_state_id` | `entry-00000` | `entry-00002` |
| `incoming_edge_id` | `None` (entry) | `None` (entry) |
| `base_register_value_before_access` | `0xFFFF9000` | `0xFFFF9000` |
| `effective_data_ea` | `0xFFFF9000` | `0xFFFF9000` |
| `alias_id` | `synthetic_ram_mirror` | `synthetic_ram_mirror` |
| `source_ram_effective_ea` | `0xFFFF9000` | `0xFFFF9000` |
| `mapped base (file_offset)` | `0x100` | `0x100` |
| `mapped effective (file_offset)` | `0x100` | `0x100` |
| `address_space` | `file_offset` | `file_offset` |
| `translation_basis` | `explicit_rom_ea_to_file_offset_delta` | `explicit_rom_ea_to_file_offset_delta` |
| `observation_id` | `direct-read:55e8dc30402fc96f7cf06cf8` | `direct-read:ff11b683346e967198d6e2b6` |

### Root cause classification

This is **not** two distinct static read instructions (only one instruction at PC `0x0004`), **not** two CFG path states within one routine (different `function_entry_pc` and routine seeds), and **not** exact duplicate records (different `memory_event_id` and `path_state_id`).

It is a **routine-seed duplication counting behavior**: the same static read instruction is emitted once per routine seed that reaches it. Because both literal-pool loads (PC `0x0000` and `0x0002`) are accepted as function seeds, the read at PC `0x0004` is processed in two separate routine CFGs, and `ram_alias_mapped_read_events` increments per event. `ram_alias_mapped_candidate_count` stays `1` because candidate deduplication keys on `(base, width, mapped_space)`.

No code or assertion changes were made.

## 5. Investigation B — WO90359 vs WO90360 pattern-first edge discrepancy

### Metric reconciliation

| Metric | WO90359 (diagnostic repro) | WO90360 (binding run) | Explanation |
|---|---|---|---|
| `pattern_vector_count` | `16647` | `16,647` | Same metric: `pattern_res["summary"]["total_vectors_emitted"]` from `lib/romtool/pattern_axis_discovery.py`. Identical. |
| `association_edge_count` | `0` | `45,289` | Different stage. WO90359 measured vector discovery only (no table candidates / no association). WO90360 added the downstream `associate_vectors_to_tables` stage using `target_local_literal_descriptor` (512 table candidates), producing 45,289 edges. |
| `candidate_count` | `null` (helper candidates not applicable) | helper `candidates` = 0; table candidates = 512 | `stages["catalogue"]["candidate_count"]` = `len(cat["candidates"])` (helper candidates). In pattern-first mode helper scan is disabled, so helper candidate count is 0/null. Table candidates come from a separate provider (`target_local_table_candidate_summary.total_candidates_emitted` = 512). |

Conclusion: **not a genuine inconsistency or defect.** The counts measure different pipeline stages:
- `16647` = pattern vector discovery (stage: `pattern_axis_discovery`).
- `45289` = association edges (stage: `associate_vectors_to_tables`), produced only after table candidates exist.
- `0` / `null` = absence of the downstream association/table-candidate stage in the earlier diagnostic.

### Representative vector trace

Representative verified EL19A axis: `CD-C001` — `uint8` ×16 at ROM EA `0x0ED64`, payload SHA-256 `5f10be93be97bcf72194ca716d16d04d9a4730738c15d94ea2c149409aedbe6c`.

1. **Pattern vector discovery** — `lib/romtool/pattern_axis_discovery.py`. Emits pattern vector `patvec:bfe037e8e6c3:file_offset:0x0ED64:16:int16:big_endian:5f10be93be97` (raw bytes identical; int16 ×8 interpretation of the same 16 bytes). `total_vectors_emitted` = 16,647.
2. **Descriptor extraction** — `tools/context_aware_scantool.py` `discover_target_local_table_candidates` → 512 `target_local_literal_descriptor` table candidates (e.g., `pattern-table:...:file_offset:0x22E10:literal_descriptor`). Extraction diagnostics: `raw_descriptors_emitted` = 512, `descriptors_after_merge` = 512.
3. **Address and extent compatibility** — `associate_vectors_to_tables` in `lib/romtool/pattern_axis_discovery.py`. Edge example: `edge:pattern-table:...:file_offset:0x0ECDE:literal_descriptor:axis1:patvec:...:file_offset:0x0ED64:...` with `address_or_extent_link` = `exact_linked_axis_address_and_extent`, `type_compatibility` = `exact_storage_type_match` / `no_table_axis_type_declared`, `count_dimension_compatibility` = `exact_axis_count_match` / `matches_table_dim1`.
4. **Association edge generation** — 45,289 edges total (`association_summary.edge_count`). Edges are proposals, not accepted bindings.
5. **Dimension adjudication** — `adjudicate_table_dimensions` in `lib/romtool/axis_isolation.py`. For the representative vector: `disposition` = `provisional`, `status` = `selected`, reason codes `provisional_structural_evidence`, `dimension_role_order_unconfirmed`, `geometry_provisional`. Accepted count = 0 for pattern-first.

### Exact divergence point

Counts diverge at the boundary between `pattern_axis_discovery` (vector discovery, 16,647) and `associate_vectors_to_tables` + `adjudicate_table_dimensions` (association/adjudication, 45,289 edges / 0 accepted). Code locations:
- Vector count: `tools/context_aware_scantool.py` line ~847 (`"pattern_vector_count": len(pattern_res["vectors"])`) and `lib/romtool/context_scan.py` line ~1050.
- Edge count: `tools/context_aware_scantool.py` line ~904 (`"association_edge_count": assoc_res["summary"]["edge_count"]`) and `lib/romtool/context_scan.py` line ~1052.
- Table candidates: `discover_target_local_table_candidates` (called in `context_aware_scantool.py`).
- Adjudication: `adjudicate_table_dimensions` in `lib/romtool/axis_isolation.py`.

No defect demonstrated; the 0-edge figure predates the table-candidate provider.

## 6. Strongest candidate for subsequent consumer-derived table-binding investigation

The strongest existing candidate is the **exact-address structural link** between a pattern vector and a `target_local_literal_descriptor` table candidate, as seen in the representative trace:
- `address_or_extent_link` = `exact_linked_axis_address_and_extent`
- `type_compatibility` = `exact_storage_type_match`
- `count_dimension_compatibility` = `exact_axis_count_match`
- `evidence_class` = `exact_structural_link`, score 0.75

This is a candidate only. It remains `is_target_proof=false`, `semantic_equivalence_asserted=false`, and `geometry_provisional=true`. Dimension role (X vs Y) is unconfirmed (`role_order_confirmed=false`), and adjudication is `provisional`, not `accepted`. No binding is promoted on shape, proximity, or selected dimension resolution alone.

## 7. Portability and precision limits

- Held-out SH705x portability: UNVERIFIED.
- No adjudicated negative set; precision not claimed.
- All work orders remain OPEN. No code, threshold, XML, or benchmark changes were made. No benchmark reruns were performed.