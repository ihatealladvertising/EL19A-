# SH705x Reader Trace v0.2 — CFG and per-call provenance contract

**Spec ID:** `spec:reader-trace-v0.2-contract-v0.2.0`
**Graph schema:** `sh705x-reader-trace-graph-v0.2`
**Base interchange:** `sh705x-datamodel-v1.0.0` (unchanged)
**Authoritative v0.1 schema:** `sh705x-reader-trace-graph-v0.1` (`CONTROL/SH705X_READER_TRACE_GRAPH_SCHEMA.md`)
**Status:** Design/implementation contract only. It specifies a future implementation; it does not claim a control-flow tracer, a second SH-2 decoder, an independent re-decode or any physical calibration semantics.

This contract is authored under WO70070 against the source pins recorded in `CONTROL/WO70070.md`. Every cited field name, PC, helper EA, hash and boundary ID below comes from a pinned source in that report. Where a source does not establish a value, the value stays `unresolved`/`unavailable` with a reason; no donor name, unit, conversion or physical meaning is transferred to EL19A.

## 1. Authority and non-goals

1. `CONTROL/SH705X_DATA_MODEL_SPEC.md` remains canonical for artifacts, processor/profile identity, address spaces, symbols, calibration objects, axes/conversions, calls, evidence and analysis runs. The reader graph is a per-call extension that references those identities; it must not create a competing object model.
2. `CONTROL/SH705X_READER_TRACE_GRAPH_SCHEMA.md` and `tools/reader_trace_graph.py` remain the v0.1 structural authority. V0.2 is additive: all v0.1 required members and validator rules stay mandatory.
3. CPU/SH-2 semantics come only from `lib/romtool/processors/sh705x.py` (WO70069). ECU bands, layout eras, caller heuristics and EL19A identity/checksum data stay in `lib/romtool/profiles/nissan_sh705x.py`. V0.2 must not implement a second decoder or import profile constants into a processor module.
4. This contract does **not** modify reader-trace source, golden graphs, production-enriched graphs, ROM/LST/BIN, calibration XML, Findings, the address register, catalogue, workbench CLI, CI or any live work-order lifecycle.
5. Physical identity, units, conversions, actuator/output endpoints and donor equivalence are non-goals. A graph may stop at the first reported software consumer with `semantic_disposition.physical_identity = unresolved` and `promotion = not_supported`.

## 2. V0.1 gap catalogue and v0.2 disposition

Each limitation is recorded once with a disposition. `COVERED` means a numbered requirement below defines the representation and validation rule; `DEFERRED` means the contract explicitly declines the capability and states the reason. No limitation is silently dropped.

| ID | Verified v0.1 limitation (source anchor) | Disposition | V0.2 requirement / reason |
|---|---|---|---|
| L01 | No general CFG; single linear listing pass with label-keyed equal-state merge; no loops, back-edge fixpoint, dominance or path enumeration (`CONTROL/WO70041.md`; reuse map `gap/path-sensitive` row) | COVERED | R-CFG-01…R-CFG-08 define blocks, typed edges, merge alternatives and explicit unsupported transitions; loop fixpoint itself remains an explicit boundary under L10. |
| L02 | Delay slot processed as an ordinary instruction; branch state applied after the slot; `last_instruction_falls_through` derived from branch type rather than the actual successor (`CONTROL/WO70041.md`; reuse map `register_tracking` delay-slot row) | COVERED | R-CFG-03, R-STATE-02 use `classify_delay_slot()` and make the slot a separate edge with its own evidence and successor. |
| L03 | Only `sub_22E10` has a call-effect summary (R0–R7 clobbered; GBR and R8–R14 preserved); every other call wipes registers/provenance/pointer state/GBR (`CONTROL/WO70041.md`; reuse map `gap/call clobber` row; `tools/reader_trace_helper_profiles.py`) | COVERED | R-HELP-01…R-HELP-04: proven set is exactly the registered summary; all other callees produce `unknown-callee-effects-<pc>` and terminate. |
| L04 | Query/axis transforms not reconstructed; indexer propagates `add`/`sub`, tracker propagates a shift set; query capture is a fixed post-call window at TTL 22/28/32, explicitly “proximity, not dataflow” (`CONTROL/WO70041.md`; reuse map `result_provenance` taint row; `CONTROL/SH705X_READER_TRACE_GRAPH_SCHEMA.md`) | COVERED | R-STATE-04 represents `shift`/`scale`/`clamp`/`index` as typed, evidence-linked candidates with `status: unresolved` unless target evidence proves parameters; no value is inferred from proximity. |
| L05 | First tainted store attributed; otherwise the first RAM write becomes `near` and is only a lead (`CONTROL/WO70041.md`; reuse map taint row; schema §75–104) | COVERED | R-EVID-03 keeps taint-proven stores `derived` and `near` stores `heuristic`/`low` with an unresolved boundary; near is never lookup-result causality. |
| L06 | Two independent decoders (`rom_access_indexer.run_indexer`, `build_static_indices.full_rom_analysis`) already disagree on group-4 shifts/pointer handling (`CONTROL/WO70041.md`; reuse map `gbr_ram_access` and `gap` rows) | COVERED | R-DEC-01 requires the single WO70069 processor backend; legacy outputs may be consumed as evidence but never as a second decode authority. |
| L07 | ROM/listing identity constants are EL19A-only and not parameterised; non-EL19A input needs a test-only escape hatch (`CONTROL/WO70041.md`; reuse map `result_provenance` profile row) | DEFERRED | Changing reader-tool configuration/CLI is outside WO70070's design-only scope and would require a separately authorised implementation WO. V0.2 consumes only profile-pinned inputs already supplied by the caller and refuses unmatched profiles. |
| L08 | No `sh705x-datamodel-v1.0.0` envelope in the v0.1 indexer/tracker; missing `run_id`, `deterministic_id`, `artifact_id`, file-offset vs EA distinction and duplicate-symbol identity; `# Run date:` defeats byte determinism (`CONTROL/WO70041.md`; reuse map envelope row) | COVERED | R-ENV-01…R-ENV-04 require the canonical envelope fields, disjoint address records, relocation-stable IDs and a date-free canonical dump. |
| L09 | Two address spellings (`0x%X` in the indexer versus `0x%05X` in the static tracker) (`CONTROL/WO70041.md`) | COVERED | R-ENV-02 stores integers in address records and leaves display spelling to a derived renderer; no matching/join uses formatted text. |
| L10 | Unsupported families: loops, FPU, `movca.l`, `movt`, `mova`, `trapa`, `div0`/`div1`, `rot*`, `shld`/`shad`, `tas` (reuse map `gap/unsupported` row) | DEFERRED | Implementing these families is outside the design-only scope and not needed for the two production acceptance cases. V0.2 must emit `unsupported_transition` with the decoded word, reason and `instruction_family_not_modelled_by_sh705x_backend`, never a guessed effect. |
| L11 | Golden audit independently recomputed only ROM identity and the 16-byte payload; EA→offset mapping, object boundary and call/helper/consumer instructions stayed `reported_observation`; no instruction edge promoted (`CONTROL/WO70040.md`; `EVIDENCE/READER_TRACE_V0_1/WO70040_0F10E_graph_audit.tsv`) | COVERED | R-EVID-01/R-EVID-02 preserve basis separation; a report hash never becomes a listing hash and a report-sourced edge is never upgraded to `direct_observation`. |
| L12 | Golden caveats preserved: 224 vs derived 240 endpoint conflict, missing Stage-16 LST hash in the golden graphs, physical function/units, gate-bit producers and donor equivalence unresolved (`CONTROL/SH705X_READER_TRACE_GRAPH_SCHEMA.md` §114–116; `CONTROL/WO70040.md`; `EVIDENCE/READER_TRACE_V0_1/READER_TRACE_V0_1_TEST_RESULTS.txt`) | COVERED | R-BND-01/R-PROD-02 carry every unresolved boundary forward; production call-site validation may resolve only listing provenance for the exact call and never upgrades semantic or physical claims. |

## 3. Minimal CFG representation (R-CFG)

### 3.1 Required member

A v0.2 graph MAY contain a `cfg` object. When present it MUST have:

```
cfg: {
  "schema": "sh705x-reader-cfg-v0.2",
  "entry_target_ea": <integer>,
  "entry_call_pc": <integer>,
  "helper_ea": <integer>,
  "blocks": [ <block> ],
  "edges": [ <cfg_edge> ],
  "merges": [ <merge> ],
  "unknown_transitions": [ <unresolved_transition> ],
  "unsupported_transitions": [ <unresolved_transition> ]
}
```

`block` fields: `block_id` (unique, relocation-stable), `start_pc`, `end_pc_exclusive` (half-open), `instructions` (ordered `{pc, word_hex, decode_status, fields, delay_slot_of_pc}`), `predecessors`, `successors`, `exit_kind` (`conditional`, `unconditional`, `call`, `return`, `rts`, `unknown`, `unsupported`) and `evidence_refs`.

`cfg_edge` fields: `edge_id` (unique), `from_block`, `to_block`, `kind` (`conditional_true`, `conditional_false`, `unconditional`, `fallthrough`, `delay_slot`, `call`, `return`, `unknown`, `unsupported`), `basis`, `confidence`, `relation`, `evidence_refs` and optional `branch_condition_node`. `basis` and `confidence` reuse the v0.1 vocabularies (`direct_observation|reported_observation|derived|heuristic|unresolved`; `high|medium|low|unknown`). Non-`unresolved` asserted edges require at least one existing evidence reference, exactly as in v0.1.

### 3.2 Rules

- **R-CFG-01** Every instruction fetch and decode MUST come from `decode_instruction()` / `instruction_support()` in the shared processor backend. `fields` carries `word`, `top`, `n`, `m`, `imm8`, `imm12`; an unsupported word returns `status: unsupported` with `reason: instruction_family_not_modelled_by_sh705x_backend` and a typed `unsupported_transition`.
- **R-CFG-02** Basic blocks are maximal straight-line runs between control-flow boundaries. Boundaries are conditional/unconditional branches, `bsr`/indirect JSR, `rts`, and unknown/unsupported words. `end_pc_exclusive` is half-open; no inclusive-end spelling is introduced.
- **R-CFG-03** A delay slot is a distinct instruction edge from the branch/call block to its actual successor, classified by `classify_delay_slot(rom, call_pc, call_form)`. When the backend returns `status: unavailable` (`delay_slot_out_of_bounds`), the graph emits an `unknown` transition with that reason. The slot's register effects are applied on the slot edge, not after it as an untyped side-effect.
- **R-CFG-04** Calls emit both `call` (to helper/fall-through) and `return` (to the exact post-call PC) edges; helper identity is an integer EA plus an exact `sub_<hex>` symbol, never a name-only or nearby-address match. PC-relative pools are resolved only by `resolve_pc_relative_pool()` with its historical alignment/sign rules.
- **R-CFG-05** At a merge, every incoming state is retained as an alternative. `merges[]` entries contain `merge_id`, `at_pc`, `alternatives` (`state_id`, `incoming_edge_id`, register/RAM state refs, `basis`, `evidence_refs`) and `resolution_status` (`agreed`, `conflicting`, `unresolved`). The graph MUST NOT select a convenient path or drop a disagreeing state; conflicting states stay as variants with their provenance.
- **R-CFG-06** Conditional branches emit both `conditional_true` and `conditional_false` edges. If a condition node cannot be tied to pinned evidence, both successor edges are `heuristic`/`low` and an unresolved boundary is recorded.
- **R-CFG-07** Back-edges and loops are represented as edges to an earlier block but do not claim a fixpoint. A loop whose state cannot be shown stable is marked `resolution_status: unresolved`; this is the explicit boundary for deferred L10 fixpoint work.
- **R-CFG-08** `unknown_transitions[]` and `unsupported_transitions[]` record `at_pc`, `word_hex` (when available), `reason`, `required_evidence` and `status: unresolved`. A graph terminates at such a boundary instead of guessing successor state.

## 4. Per-call state propagation (R-STATE)

### 4.1 Required member

```
call_state: {
  "call_site_id": <relocation-stable id>,
  "target_ea": <integer>,
  "call_pc": <integer>,
  "call_form": "indirect_jsr" | "bsr" | ...,
  "helper_ea": <integer>,
  "helper_symbol": "sub_<hex>",
  "register_inputs": [ {register, value_origin, address_ref, basis, evidence_refs} ],
  "ram_inputs": [ {address_ref, width, value_origin, basis, evidence_refs} ],
  "argument_contract": {helper_effect_id, argument_registers, basis, evidence_refs},
  "transforms": [ {kind, parameters, status, basis, evidence_refs} ],
  "result_destinations": [ {ram_address, width, write_pc, source_register, taint, basis, evidence_refs} ],
  "consumer_refs": [ <node id> ]
}
```

### 4.2 Rules

- **R-STATE-01 (identity separation)** `target_ea`, `call_pc`, `helper_ea`, `helper_symbol`, query origin and result destination are separate fields. Enrichment attaches a per-call record only when all three identities (`target_ea`, `call_pc`, `helper_ea`) match the graph call exactly; a mismatch rejects the row and never fans out to another call for the same target. This preserves the v0.1 exact-match gate.
- **R-STATE-02** Register inputs and RAM inputs name their origin (`rN<-FFFFxxxx`, `U16[FFFFxxxx]`, literal, or `unknown`) and carry evidence references. `track_register_window()` may supply a static-window candidate but is explicitly not a dataflow proof; its output must be labelled `derived`/`low` until a CFG path proves the value.
- **R-STATE-03** Query provenance token semantics are those already implemented by the v0.1 static-flow adapter: `rN<-FFFFxxxx` is a derived RAM→register→call relationship, `transform_unresolved: true` by default. Multiple origins are retained; no flattening to a single "the query".
- **R-STATE-04** Transforms use only these typed kinds: `shift`, `scale`, `clamp`, `index`. Parameter values and ordering are `unresolved` unless pinned target-side evidence establishes them. A donor A2L name, conversion or grid statement never fills a parameter. The 224 vs 240 endpoint conflict stays an unresolved boundary; v0.2 does not choose a winner.
- **R-STATE-05** Taint-proven stores are `derived`, use the actual source register parsed from the byte-concordant store instruction, and are never assumed to be R0. Intermediate copy/transform instructions remain unreconstructed unless separately proven. `near` stores are `heuristic`/`low`, get an unresolved boundary and are never linked as lookup-result causality.
- **R-STATE-06** The first software consumer is a node reference only. It does not assert a physical output, actuator, unit or donor equivalence.

## 5. Helper-effect set (R-HELP)

| Effect ID | Helper | Scope | Established content | Status |
|---|---|---|---|---|
| `HE-22E10` | `sub_22E10` @ EA `0x22E10` | register clobber | R0–R7 clobbered; GBR and R8–R14 preserved (`CONTROL/WO70041.md`; reuse map `pointer_promotion` row; `tools/reader_trace_helper_profiles.py`) | `proven` |
| `HE-22FAC` | `sub_22FAC` @ EA `0x22FAC` | lookup contract only | 32-point explicit-axis UWORD contract from the pinned catalogue/graph (`CONTROL/SH705X_READER_TRACE_GRAPH_SCHEMA.md` §106–112; `CONTROL/WO70044.md`) | `reported`, register effects `unknown` |
| `HE-22B44` | `sub_22B44` | lookup contract only | two-axis UBYTE map profile (`CONTROL/SH705X_READER_TRACE_GRAPH_SCHEMA.md` §106–112) | `reported`, register effects `unknown` |
| `HE-22DF8` | `sub_22DF8` | lookup contract only | 8-point implicit UBYTE profile (`CONTROL/SH705X_READER_TRACE_GRAPH_SCHEMA.md` §106–112) | `reported`, register effects `unknown` |

- **R-HELP-01** The initial register-effect set is exactly `HE-22E10`. No clobber summary is invented for other helpers.
- **R-HELP-02** A helper profile is keyed by `(processor_family, decoded_rom_sha256, helper_ea)`. Name-only, nearby-address, cross-ROM and cross-CPU fallback is forbidden.
- **R-HELP-03** An unknown callee terminates with an unresolved boundary `unknown-callee-effects-<call_pc-hex>`; register, pointer, taint and GBR state are invalidated rather than guessed.
- **R-HELP-04** Attaching a reported lookup-contract profile never upgrades `reported_observation` to `direct_observation` and never promotes physical semantics.

## 6. Address domains, envelope and evidence (R-ENV, R-EVID, R-BND)

- **R-ENV-01** Every address-bearing record uses the data-model object fields `ea`, `file_offset`, `ram_address`, `address_domain`, `translation_provenance`, `resolution_status`. At least one of `ea`/`file_offset` is present; both may be null only for a pure register node.
- **R-ENV-02** `file_offset`, ROM `ea` and RAM `ram_address` are never silently equated or joined by low bits. WO70065's global EA-to-offset identity remains unresolved; joins must state provenance and keep `conflicting`/`unresolved` states explicit. Matching uses integers, not formatted spellings.
- **R-ENV-03** Analysis runs carry `run_id`, `output_schema_version`, `deterministic_id = sha256(run_id + canonical_dump(output))`, tool source hash, Python version and exact argv. Canonical JSON keeps sorted keys, indent 2, `ensure_ascii=False` and a trailing newline; no wall-clock header field is included in hashed content.
- **R-ENV-04** Duplicate declarations at one address remain separate records with separate IDs; relocation-stable IDs survive cross-ROM comparison. Unknown fields from minor versions are ignored by consumers, never treated as conflicts.
- **R-EVID-01** Evidence basis remains distinct from confidence. `direct_observation` requires bytes/instructions independently inspected by the extraction producing the graph; `reported_observation` stays reported even when its source hash is pinned. A Git blob SHA-1 is not a file SHA-256 and a report hash is not a listing hash.
- **R-EVID-02** Every evidence row keeps `evidence_id`, explicit `hash_algorithm`, `source_hash`, `source_path`, `anchor`, `evidence_class`, `status` and `extraction_method`; asserted non-`unresolved` edges require existing evidence refs.
- **R-EVID-03** Taint-proven results are `derived`; `near` results are `heuristic`/`low`; downstream reads are read-site observations only. No relationship gains causality from proximity.
- **R-BND-01** Every boundary keeps `boundary_id`, `reason`, `required_evidence`, optional `at_node`, and `status`. Branch merges with conflicting alternatives, unsupported words, unknown callees, unresolved transforms and address-domain conflicts all produce explicit boundaries rather than silent selection.
- **R-BND-02** `resolved_boundaries[]` may be populated only by a later pinned extraction that satisfies the exact reason, identity and hash conditions. Resolution is per boundary and per call; it never resolves physical identity, units or donor equivalence.

## 7. Compatibility and migration (R-MIG)

1. `schema_version` becomes `sh705x-reader-trace-graph-v0.2`; `data_model_version` stays `sh705x-datamodel-v1.0.0`. Migration is a minor additive version: all v0.1 members and validator rules remain required and unchanged in meaning.
2. New members (`cfg`, `call_state`, `helper_effects`, `migration`, plus `path_alternatives`/`address_records` when needed) are optional. A consumer that understands only v0.1 ignores them; a v0.2 consumer MUST apply the new rules only when the member is present.
3. `tools/reader_trace_graph.py::validate_trace_graph()` (or its future versioned successor) remains the single structural validator. V0.2 adds checks without replacing v0.1 checks; it still validates structure and provenance, not instruction truth or physical semantics.
4. A migration record contains `from_schema`, `to_schema`, `source_graph_sha256`, `derived_graph_sha256`, `additive_members`, `dropped_members: []`, `golden_immutable: true` and `evidence_refs`. Migration never rewrites, regenerates or rehashes a v0.1 golden artifact in place.
5. Golden v0.1 graphs remain the untouched oracle:
   - `EVIDENCE/READER_TRACE_V0_1/EL19A_F501_0F10E.reader_trace.json` (23 nodes / 24 edges / 4 evidence / 5 boundaries / 1 warning),
   - `EVIDENCE/READER_TRACE_V0_1/EL19A_F501_10F8A_32PT_UWORD.reader_trace.json` (17 nodes / 16 edges / 3 boundaries),
   - `EVIDENCE/READER_TRACE_V0_1/EL19A_F501_0AFF2_2AXIS.reader_trace.json`.
6. Production-enriched v0.1 graphs are additive examples, not replacements: `0x0F10E` gains 7 nodes/7 edges/2 evidence/1 extension with five boundaries retained; `0x10F8A` gains 3 nodes/3 edges/2 evidence/1 extension and resolves only `listing-provenance-10f8a`.

## 8. Production acceptance anchors (R-PROD)

| Target | Golden call | Helper | Query / result evidence | Boundaries that must survive |
|---|---|---|---|---|
| `0x0F10E` (EA `61710`, 16×1 UBYTE, 16 bytes, payload SHA-256 `366fa16a…3f74b113003605`) | call PC `0x85B2E` (`547630`), `indirect_jsr` | EA `0x22E10` (`142864`) | exactly one per-call row at EA/PC/helper; `q_inputs ["r5<-FFFF84B8"]`; tainted `mov.b` stores to `FFFF29F6` @ `0x85B3A` and `FFFF37AE` @ `0x85B40` from source register R2 | `listing-provenance`, `beyond-first-consumer`, `physical-function-and-units`, `precondition-bit-meaning`, `grid-endpoint-wording` (224 vs derived 240) |
| `0x10F8A` (EA `69514`, 32×1 UWORD, 64 bytes, payload SHA-256 `55319d90…4761dfed1b`) | call PC `0x648D8` (`411864`), `indirect_jsr` | EA `0x22FAC` (`143276`) | five raw rows preserved; attach only `0x648D8`/`sub_22FAC`; `q_inputs []` in the selected row; tainted `mov.w` store to `FFFF170C` @ `0x648DC` from R6; axis EA `0x0F712` | `forward-query-operand-identity`, `physical-input-output-domain`; `listing-provenance-10f8a` may be resolved only by exact call-site validation |

Common production gates: decoded ROM SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` (MD5 `46991697c502052752a2cabcb84c9e27`, 1,048,576 bytes), Stage-16 archive SHA-256 `8f88f711…6cc42`, member SHA-256 `148385bb…f4549`, catalogue blob `e8ee9f257e4cd114624cfc26dd08caecccdd59f7`. These are reported pins inherited from WO70043/WO70044; the binary inputs themselves were **not consumed** by this design-only work order and remain `UNAVAILABLE` in the worktree. `independent_redecode_performed` stays `false` even after call-site validation; the check is a byte-concordant source-row check by `build_static_indices.parse_listing()`, not a second SH-2 decode.

## 9. Acceptance fixtures and validation order

- `EVIDENCE/WO70070_reader_trace_v02_acceptance.tsv` is the authoritative case list. Synthetic cases cover CFG construction, delayed slots, merge alternatives, exact-call identity, transforms, helper effects, envelope/determinism, migration, evidence basis, no-second-decoder and no-semantic-promotion. Production cases pin the two golden targets above.
- Implementation order for a future authorised change: (1) decode through the shared backend; (2) build CFG/merge alternatives; (3) attach exact per-call state; (4) attach only proven helper effects; (5) migrate additively; (6) run the single structural validator; (7) compare golden hashes before and after. No step may write a golden graph or a live register.
- Determinism: repeated runs from identical pinned inputs and argv must produce byte-identical canonical JSON and the same `deterministic_id`; source hashes and runtime version fields are recorded as metadata, not used to invent evidence.

## 10. Stop condition and disposition

Every L01–L12 item is either `COVERED` by a numbered requirement or `DEFERRED` with an explicit reason (L07 and L10 only). The schema can be implemented without a second SH-2 decoder because all decode, pool, delay-slot and helper-call semantics are delegated to the WO70069 processor backend with profile data supplied separately. No physical semantics are asserted.

**FINDINGS DISPOSITION: NOT REQUIRED.** No materially new target-side calibration interpretation was established, no existing Findings interpretation was contradicted, and no donor name, unit, conversion or physical meaning was transferred to EL19A. Any future Findings change must follow the additive ID-neutral draft and integration procedure.


## Implementation supplement — WO90000/WO90001 (2026-11-30)

The original design contract above remains the v0.2 baseline. Additive implementation capability is recorded in [READER_TRACE_V0_2_MEMORY_PROVENANCE.md](READER_TRACE_V0_2_MEMORY_PROVENANCE.md): WO90000 adds path-specific call-entry register snapshots, and WO90001 adds bounded typed memory-access histories carried by those call paths. These implementation fields do not promote a data-space EA to RAM/ROM/file offset and do not establish calibration semantics. Production F501 data was not available in the GitHub runner during synthetic verification.
