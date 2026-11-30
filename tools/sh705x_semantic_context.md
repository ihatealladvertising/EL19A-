# `sh705x_semantic_context.py` — Step 1 Core Module & 6-Step Workbench Upgrade Spec

## Purpose

`tools/sh705x_semantic_context.py` is **Step 1 (Core Engine)** of the 6-step modular upgrade to unify Nissan/Renault SH705x multi-ROM scans, `V6`/`Juke`/`M4R` A2L dictionaries, `CF48D`/`NissanDefinitions` XMLs, and EL19A `INDEX/` diagnostic maps around `VERSA f501.bin` (`EL19A`) and cross-variant ROM families.

Instead of relying on an IDA disassembly listing (`.lst`) to inspect GBR bases, RAM inputs/outputs, or scalar usage, Step 1 recovers that semantic context directly from pure decoded SH-2 ROM bytes.

## Schema (`sh705x-semantic-context-v1`)

1. **`functions[]`** — Per-`0x4F22` function structural & dataflow context:
   - `func_ea`, `func_hex`, `end_pc`, `byte_length`, `insn_count`, `pool_byte_count`
   - `gbr_bases_hex` (`ldc rN, gbr`)
   - `unique_ram_reads_hex`, `unique_ram_writes_hex` (GBR, GBR+R0 bitops, direct `@Rm`, displaced `@(d, Rm)`)
   - `code_shape_sha256` (normalized instruction stream immune to `mov.l`/`mov.w` literal-pool displacement shifts)
2. **`lookup_calls[]`** — Per-table lookup call flow (`evidence_class="binary_static_flow"`, `is_target_proof=False`):
   - Pre-call RAM reads and register transforms (`shll*`/`shlr*`/`ext*`/`mul*`/`add`/`cmp`)
   - Post-call `R0` taint-tracked RAM writes bounded by `rts`/`rte`/`bsr`/`jsr`
   - Optional hash-validated `INDEX/` joins (`obd_mode01_pid_map.tsv`, `consult_mode22_pid_map.tsv`, `dtc_198_and_writers.tsv`, `sh7058_mmio_census.tsv`) marked `evidence_class="index_pid_join"`, `is_target_proof=False`
3. **`scalar_candidates[]`** — Literal-pool-filtered 1D calibration scalar/bitflag classifier (`evidence_class="binary_scalar_classification"`, `is_target_proof=False`):
   - Filters false opcode hits inside literal pools (`inside_literal_pool`), un-dereferenced `mov.w` immediate constants (`mov_w_immediate_constant`), and low un-dereferenced constants (`below_min_cal_addr`)
   - Traces post-load usage into `scalar_bitmask`, `scalar_compare`, `scalar_arith`, `scalar_direct_read`, `unhelpered_array`, and `pointer_or_deferred`

## Modular 6-Step Work Order Handoff Map

- **Step 1 (Completed Core — `tools/sh705x_semantic_context.py`)**: Pure-binary function `code_shape_sha256`, GBR/RAM flow, scalar/bitmask classifier, and hash-gated `INDEX/` PID/DTC/MMIO joins -> emits `sh705x-semantic-context-v1`.
- **Step 2 (Versa/Tiida MR18 Intra-Family Timeline Indexer)**: Batch-run `sh705x_semantic_context.py` + `nissan_rom_family_index.py` across Versa/Tiida/MR18/EL13A/V6/C12W/Juke `.bin`/`.dat` sets to link `EL19A` (`VERSA f501.bin`) via helper signatures, `code_shape_sha256`, and table geometry sequences.
- **Step 3 (Dense A2L Function-Profile & Monotonic Bracket Expander — `tools/a2l_structural_matcher.py`)**: Align donor `64811000p2_m.a2l` (V6) and `RFCC_2XHK19BDF1.a2l` (Juke) calibration structs + function call/GBR/PID profiles to tighten monotonic address-order brackets for both 2D/3D maps and `0x08200–0x097FF` scalars.
- **Step 4 (Unified Multi-Signal Stage 3+ Ranker — `tools/el19a_stage3_crossmatch.py`)**: Combine Step 1 semantics (`usage_class`, RAM/PID/DTC joins), Step 2 Versa/Tiida lineage, Step 3 A2L brackets, `CF48D.xml`/`NissanDefinitions` exact/sibling hits, and `M4R EMS3110` numeric curve correlation into deterministic ranked leads for tables, axes, and 1D scalars.
- **Step 5 (Batch Transform & `COMPU_METHOD` Verification Engine)**: Cross-check caller bit-shifts/extensions/scaling + OBD/Consult PID units against donor A2L `COMPU_METHOD` formulas and lock `X`/`Y` axis orientation before promotion.
- **Step 6 (Evidence-Tiered RomRaider XML Export with `1D` Scalars — `tools/romraider_xml_export.py`)**: Emit validated `1D` `<table/>` entries (bitflags, thresholds, constants under `--include-scalars`), verified `COMPU_METHOD` scalings/axes, and confidence tiers without altering `CALIBRATIONS/` baselines.
