# WO70107 — Path-specific CFG call-state alternatives (Reader Trace v0.2)

**Status:** Implemented and locally verified 2026-12-01
**Work order:** `WO70107` (Worker 2, lane `aistudio`)
**Findings disposition:** NOT REQUIRED — processor-state/evidence integration only; no physical-semantic promotion.

## 1. Purpose

This bundle records the path-specific call-state evidence now exposed by
`tools/reader_trace_static_flow_adapter.py` from the bounded SH-2 CFG. The
existing immutable v0.2 production graphs in this directory are **not**
rewritten; the new fields are additive and independently addressable.

Primary state source: `call_state.cfg_state_alternatives`, derived from
`call_site_states[]` emitted by `lib/romtool/processors/sh705x.py`.
Corroborating source: the linear static-flow document, preserved verbatim under
`call_state.static_flow_corroboration` with an explicit status.

## 2. Inputs

| Input | SHA-256 |
|---|---|
| `VERSA f501.bin` | `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` |
| `EVIDENCE/READER_TRACE_V0_1/EL19A_F501_0F10E_static_flow_calls.json` | `d50e2cc991f326fb987ac720d15953bbd85692826ac1225c3134d261f37ca463` |
| `EVIDENCE/READER_TRACE_V0_1/EL19A_F501_10F8A_static_flow_calls.json` | `10ec51a93ba5ab6892cf4373cf5e0c42959e34e32da62a48e528b9a16630e76c` |

## 3. Immutable v0.2 artifacts (unchanged)

| Artifact | SHA-256 |
|---|---|
| `EL19A_F501_0F10E.reader_trace.v0_2.json` | `6c19aefeef95c56e86fc9ccebc67d291b432079301d51948c7fbbc7aaf4c66c0` |
| `EL19A_F501_10F8A.reader_trace.v0_2.json` | `d61c359d9eb2a5468eb94e3c1a207ca5f68c7105eee564fb33947e477744d612` |

These hashes match the pre-existing published artifacts; this work order only
adds `WO70107_CALL_STATE_ALTERNATIVES.json` and this report.

## 4. Results

| Target | Call PC | Helper | CFG status | Consensus | Alternatives | Resolved inputs |
|---|---|---|---:|---:|---:|---:|
| `EL19A_F501_0F10E` | `0x85B2E` | `0x22E10` | `processor_resolved_exact_match` | `single_path` | 1 | 2 |
| `EL19A_F501_10F8A` | `0x648D8` | `0x22FAC` | `processor_resolved_exact_match` | `single_path` | 1 | 3 |

### 4.1 `EL19A_F501_0F10E`

- Retained path: `callpath-85B2E-entry-85B2A`; predecessor `None` (entry path);
  edge basis `derived`, confidence `high`; no merge.
- Delay-slot-adjusted helper-entry arguments (CFG):
  - `R2 = 0x00022E10` — `pool_u32@0x85B2C=0x00022E10`
  - `R4 = 0x0000F10E` — `pool_u32@0x85B2A=0x0000F10E`
- Linear static-flow corroboration (`selected_exact_call`) separately records the
  query projection `R5 <- FFFF84B8`. It is retained as corroborating evidence and
  is not merged with the CFG argument set.

### 4.2 `EL19A_F501_10F8A`

- Retained path: `callpath-648D8-entry-648CC`; predecessor `None` (entry path);
  edge basis `derived`, confidence `high`; no merge.
- Delay-slot-adjusted helper-entry arguments (CFG):
  - `R2 = 0x00022FAC` — `pool_u32@0x648D6=0x00022FAC`
  - `R4 = 0x00010F8A` — `pool_u32@0x648CE=0x00010F8A`
  - `R5 = 0x0000F712` — `pool_u32@0x648D2=0x0000F712`
- The linear static-flow document has no `q_inputs` for this call; the existing
  `register-origin-unknown` boundary is retained as the static-flow projection
  status, while the CFG alternatives independently prove the three pool origins.

## 5. Implementation notes

- `lib/romtool/processors/sh705x.py`
  - `call_site_states[]` records now include `predecessor_block_id`,
    `branch_condition_node`, `merge_id`, `merge_at_pc`,
    `merge_resolution_status`, `merge_confidence` (agreed→high,
    conflicting→low, unresolved→unknown), plus immutable
    `pre_call_snapshot` / `post_delay_slot_snapshot` and separate
    `pre_call_memory_events` / `delay_slot_memory_events` / `memory_events`.
  - `merges[]` records now carry `confidence` and `alternative_count`; every
    incoming path remains a distinct alternative.
- `tools/reader_trace_static_flow_adapter.py`
  - `call_state.cfg_state_alternatives` retains each CFG path with predecessor
    identity, branch condition, merge status/confidence, delay-slot-adjusted
    `helper_entry_arguments`, and memory-event counts.
  - `call_state.cfg_resolved_inputs` groups proven arguments while preserving
    every `path_variant_ids` identity; `cfg_state_consensus` reports
    `single_path` / `agreed` / `conflicting` / `unresolved` / `cfg_unavailable`.
  - `call_state.state_sources` labels the CFG alternatives as the primary
    path-specific observation and the linear static-flow document as separate
    corroborating evidence.
  - A `cfg-call-state-conflict-0x<PC>` unresolved boundary is added when retained
    paths disagree; no winning path is selected.
  - When no linear static-flow document is supplied, `register_inputs` is
    populated from the CFG alternatives only; when static flow is present its
    schema-pinned projection is left byte-identical.

## 6. Synthetic coverage

`tests/test_reader_trace_batch.py::ReaderTraceCallStateSnapshotTests` adds:

1. Conflicting two-path call site — both snapshots retained, merge `conflicting`
   / confidence `low`, two distinct predecessor paths, conflict boundary emitted.
2. Agreed two-path call site — one consolidated input with both path identities,
   merge `agreed` / confidence `high`, no conflict boundary.
3. Unknown callee effects — unresolved indirect target does not fabricate helper
   identity or helper-entry values.
4. Delay-slot arguments and taint chains — `unmapped_data_read` origin flows
   through a delay-slot `mov r5,r6` into the helper-entry snapshot.
5. CFG limits — `max_blocks` and `max_instructions_per_block` truncation never
   emits a call-state row for an unreached call.

## 7. Verification

- `python -m unittest tests.test_reader_trace_batch` → 21/21 OK
- `python -m unittest tests.test_reader_trace_v02` → 33/33 OK
- `python -m unittest tests.test_sh705x_core_regression tests.test_sh705x_processor_profile_split` → 36/36 OK
- `python tools/wo_registry.py validate` → PASS
