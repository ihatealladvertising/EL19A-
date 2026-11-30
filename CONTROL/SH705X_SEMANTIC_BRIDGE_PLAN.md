# SH705x Semantic Bridge — Modular Upgrade Plan and Manager Handoff

**Status:** USER-DIRECTED PRIORITY — ARCHITECTURE AUDIT COMPLETE; CORE IMPLEMENTATION TASK IDENTIFIED  
**Date:** 2026-11-30  
**Target reference image:** Nissan EL19A / VERSA `f501.bin`, 1,048,576 bytes, FID `8CMCKRN5`, decoded SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Authority:** `CONTROL/active_work_orders.md` and `CONTROL/WORKER_PROTOCOL.md`  
**Purpose:** Decompose the newly prioritised semantic-context / multi-ROM / A2L / XML integration into bounded, testable work packages. This is a planning/handoff artifact, not a work order and does not allocate or reorder a worker lane.

---

## 1. Coordinator decision

The first implementation priority is **not** a corpus-wide run of the current v0.2 adapter. The missing core bridge is **path-aware per-call state extraction** in the canonical SH-2 processor backend, followed by a batch driver that emits one evidence record per exact table/call/helper/flow variant.

The repository already contains most of the components, but they are not yet joined into a closed evidence path:

1. `sh705x_semantic_context.py` supplies a useful pure-binary discovery and classification layer.
2. `nissan_rom_family_index.py`, `romraider_ref_index.py` and `el19a_stage3_crossmatch.py` already provide family, payload, A2L/XML and cross-architecture candidate layers.
3. The reader-trace v0.2 schema and adapter exist, and `lib/romtool/processors/sh705x.py` has a bounded CFG builder.
4. The CFG builder does not yet expose the actual register/RAM state reaching each call. The v0.2 adapter therefore still populates `call_state.register_inputs`, `ram_inputs` and `result_destinations` from the older linear `full_rom_analysis()` per-call document. Its CFG and its call-state evidence are not yet one path-sensitive result.
5. Scalar candidates are not yet complete calibration objects. Candidate classification, storage width, exact extent/stride, semantic use, scaling and XML eligibility are distinct steps.

Build the bridge first, prove it on the two existing production anchors and a small multi-call target, then scale to the frozen target cohort. In parallel, reuse the existing multi-ROM and donor indexes rather than rebuilding their large corpora.

**Do not make another monolithic script.** Each pass should read a versioned artifact, emit a versioned artifact, retain exact hashes and evidence classes, and be independently testable.

---

## 2. What is verified on `main` now

### 2.1 Pure-binary semantic-context core exists and passes CI

- `tools/sh705x_semantic_context.py` is present on `main` (blob `fc94eac8ac58b290a83db14121a8b2c056a805ed`).
- Its synthetic tests are present (`tests/test_sh705x_semantic_context.py`, blob `6c9d5e8dff04acd0a28041cae78b554d1a92e21b`).
- Contract: `tools/sh705x_semantic_context.md`.
- Commit: `60849ef50c03db10afeafecee3e0fccec4337e6f`.
- GitHub Actions scanner/workbench workflow run #101 (run `46431533122`) completed **SUCCESS**; the run log reports **303 tests passed**, including all five new semantic-context synthetic tests.

This verifies that the module compiles and its synthetic behaviour passes. It does **not** independently reproduce Gemini's live EL19A counts. The reported 1,183 functions / 377 calls / 2,442 retained scalar candidates / 329 INDEX joins are retained as **external benchmark claims** until a deterministic, hash-pinned output JSON and manifest are produced and read back.

### 2.2 Semantic-context limitations that affect promotion

The module's current evidence is discovery-grade:

- Function candidates are found by a linear scan for the `0x4F22` prologue signature; function ends use next-prologue / maximum-length / `0xFFFF`-run boundaries.
- Function body processing is linear, not a CFG or dominance analysis.
- Lookup inputs are collected from a fixed pre-call window and recognized instruction patterns. Post-call R0 taint is bounded by a byte window and terminators.
- Scalar usage classification examines a short post-load window. It is a candidate classifier, not an exact object-extent/stride proof.
- Lookup and INDEX joins explicitly emit `is_target_proof=false`.

Use this module for ranking, family matching, scalar filtering and candidate generation. Do not promote its RAM adjacency, donor match, inferred width, PID proximity or heuristic usage class as a target physical meaning.

### 2.3 Reader-trace bridge exists, but its call-state path is incomplete

Verified source paths:

- `lib/romtool/processors/sh705x.py`: canonical shared SH-2 decoder and `build_bounded_cfg()`.
- `tools/reader_trace_static_flow_adapter.py`: v0.1→v0.2 adapter, exact static-flow call selection and CFG attachment.
- `tools/export_reader_trace_static_flow.py`: production static-flow export harness.
- `tools/build_static_indices.py`: existing listing parser and linear `full_rom_analysis()` producer.
- `tools/reader_trace_graph.py`, `tools/reader_trace_pipeline.py`, `tools/reader_trace_helper_profiles.py`: graph validation, enrichment and exact helper-profile reuse.
- `CONTROL/READER_TRACE_V0_2_CONTRACT.md`: v0.2 contract; it explicitly distinguishes design coverage from implemented capability.

Specific gap confirmed by source inspection:

- `build_bounded_cfg()` internally carries register values and origin strings across its bounded worklist and retains incoming alternatives at merges, but its returned document contains blocks, edges, merge references, transforms and boundaries—not the actual register/RAM state snapshots needed to resolve the query reaching each exact call.
- The current `_step_simple_state()` handles a limited set of immediates, pool loads, copies, extensions, shifts, adds, indexed-read markers and control-flow support. It does not yet provide a complete RAM read/write provenance model (including the relevant direct, displaced and GBR-relative memory access forms) suitable for a query/result dataflow contract.
- `build_v02_trace_graph()` calls `build_bounded_cfg()` and attaches its CFG, but fills call-state inputs and destinations from the separate static-flow document generated by `full_rom_analysis()`. CFG transforms are also added as unresolved function-level transform entries, not bound to a particular call path.
- The v0.2 adapter correctly requires an exact `(target_ea, call_pc, helper_ea)` match and does not fan out one call's evidence to other calls for the same table. Preserve this rule.
- `build_bounded_cfg()` has explicit limits (default 32 blocks / 64 instructions per block), unknown-callee boundaries, low-confidence conditional edges and unresolved loop back-edges. These limits must be reported as coverage boundaries, not silently treated as complete traces.

### 2.4 Existing batch-size and denominator ambiguity

The current workbench documentation reports the EL19A scan as **379 lookup calls**, with 364 resolved to **293 table bases**. Other current evidence work uses a **291-object target-candidate** population. These are not automatically interchangeable denominators: table bases, target candidates, source-only placements, overlays and per-call variants have different grains.

Before a batch trace, reconcile the exact input roster and publish counts at each grain:

- unique ROM table target addresses;
- target-candidate objects;
- source-only / unresolved references;
- call sites per target;
- distinct `(target_ea, call_pc, helper_ea)` keys;
- calls without exact target pointers / indirect or computed access;
- duplicate/alias/overlay placements.

Do not hard-code "291" as the number of traces or as the number of tables.

### 2.5 Existing modules to extend/reuse, not replace

| Existing module | Reuse boundary |
|---|---|
| `nissan_rom_family_index.py` | Existing image identity, structural profiles, payload and high-specificity family components. Add a separately typed function-profile similarity lead; do not replace the component rules or merge a family from weak shape similarity alone. |
| `a2l_structural_matcher.py` | Existing function-profile matching. Integrate semantic-context features and function/measurement relations; do not build another standalone A2L matcher. |
| `romraider_ref_index.py` | Canonical relational A2L / RomRaider XML parsing, inheritance, COMPU_METHOD, COMPU_TAB, CHARACTERISTIC, AXIS_PTS, MEASUREMENT, FUNCTION and GROUP metadata. Reuse parsed records and source hashes. |
| `el19a_stage3_crossmatch.py` | Existing four-axis ranker: target conservation, XML, WO70046 bracket, and cross-architecture M4R shape. Extend its evidence inputs and breakdown rather than creating a second ranker. |
| `reader_trace_static_flow_adapter.py` / `reader_trace_graph.py` | Existing exact-call graph model and validator. Extend the shared processor state model and adapter additively. |
| `romraider_xml_export.py` | Existing preview generation and XML validation/audit. Add a separate, evidence-gated 1D path; do not replace the existing 2D/3D output path. |

---

## 3. Evidence model — non-negotiable join rules

Every output must preserve the following evidence classes as separate fields. Never collapse them into one confidence score or a single "matched" flag.

| Class | What it can establish | What it cannot establish alone |
|---|---|---|
| EL19A target bytes / target ROM structure | Address, raw bytes, bounds, storage extent where independently validated, exact target object identity | Physical name, engineering unit or runtime role |
| EL19A target code / per-call CFG | Exact call site, arguments, RAM source, branch alternatives, lookup result flow and first software consumer to the bounded stop | Vehicle-level response or a physical actuator endpoint unless separately proved |
| EL19A INDEX/ diagnostic/MMIO records | A named RAM address/PID/DTC/MMIO relationship in the pinned target index and its own coverage/provenance | Lookup-result causality from simple address equality or proximity |
| MR18 sibling/function profile | Similar code/helper/call structure in a related ROM; function-family candidate | Same calibration values, axes, physical units or exact semantic name |
| V6/Juke A2L | Donor names, formulas, functions/groups, RAM measurement names and local address-order prior | EL19A address mapping or transferred scale/meaning |
| CF48D / NissanDefinitions XML | Donor table names, geometries, scaling and axes; exact payload correspondence where independently verified | EL19A calibration role without target-side corroboration |
| M4R / EMS3110 cross-architecture | Shape/curve correlation and human-readable description as a tie-break/prior | SH705x addresses, opcodes, endian, axis orientation or EL19A conversion |

### Specific guardrails

1. **No low-bit or address-space conflation.** Keep `rom_ea`, `file_offset`, `ram_ea` and donor addresses typed and distinct.
2. **Exact A2L/ROM identity first.** A donor A2L pairing must be independently linked to its own decoded ROM. WO70046's ordering statistic is a donor-local prior, not a substitute for the V6 HEX/A2L pairing boundary recorded elsewhere.
3. **Alphabetical ordering is not a universal linker law.** WO70046 measured reverse-direction local order: unique-address ascending adjacency 99.79% (V6) / 99.88% (Juke), and all-declaration 97.38% / 97.25%, with shuffle tests. The same WO explicitly confines this to a provisional local donor alignment prior. Use it only to rank a bounded candidate interval between independently valid same-donor anchors; preserve duplicates, gaps, region and alias classes. Never assign an EL19A symbol from alphabetic bracketing alone.
4. **No component merge from weak similarity.** Function-profile similarity is a lead/edge with feature-level score and counter-evidence. Keep exact shared code-region hash, high strict-layout overlap, same-FID, exact payload and address-ignored shape relationships distinct.
5. **No physical promotion by score.** Ranker output is a candidate queue. Only target-side call/query/axis/transform/consumer evidence can upgrade EL19A semantic confidence.
6. **COMPU_METHOD must be compared to target instructions.** Retain donor raw formula, coefficients, table reference and unit. Compare against target storage width, signed/unsigned extension, shifts, multiplies/divides, offsets, saturation/clamp and axis order. A formula mismatch is a rejection, not a warning to ignore.
7. **No XML inclusion from scalar pool hits alone.** A pointer, constant, flag or array base is not automatically a scalar calibration. Require target-backed element width, count/stride, extent, non-overlap/integrity and a defensible object class.
8. **Keep practical tuneability separate from structural inclusion.** A structurally valid object may be included raw/provisionally; "tuneable" needs defensible selection/operating region and meaningful response relationship.
9. **No blanket exhaustiveness claims.** Every batch reports input coverage, unsupported cases, no-direct-reference cases, duplicate paths and precise unresolved boundaries.

---

## 4. Modular workstream plan — manager-ready task boundaries

The stages below are technical packages, not new WOs. The manager should assign IDs/owners and add explicit dependencies through the normal registry procedure. Existing WOs 70090–70094, 70088 and 70095–70096 remain authoritative and must be reused rather than duplicated.

### Stage A — Path-aware per-call state in the canonical SH-2 backend (FIRST / CORE)

**Question:** Can the existing bounded CFG prove the actual query and result path for one exact table call, including delay-slot arguments and branch alternatives, without using the legacy linear tracker as the call-state authority?

**Reuse:**
- `lib/romtool/processors/sh705x.py` and its existing `decode_instruction()`, `instruction_support()`, `classify_delay_slot()`, pool resolution and `build_bounded_cfg()`.
- `CONTROL/READER_TRACE_V0_2_CONTRACT.md`.
- Existing production anchors for `0x0F10E @ 0x85B2E / sub_22E10` and `0x10F8A @ 0x648D8 / sub_22FAC`.

**Implementation boundary:**
1. Add typed symbolic RAM reads/writes to the shared processor state stepper for supported direct, displaced, indexed and GBR-relative access forms. Every record must carry PC, RAM EA/address space, width, register, access kind and source/origin.
2. Capture an immutable state snapshot at each exact call PC, with pre-call and post-delay-slot registers distinguished. SH-2 delay-slot loads can be part of the helper arguments; do not sample only the instruction before the call.
3. Retain multiple incoming path states for the same call site. Each alternative must identify its predecessor edge/path and retain branch/merge confidence. If alternatives disagree on query origin or selector, keep them separate/unresolved; never choose a convenient state.
4. Track helper return provenance only where an exact helper-effect contract supports it. Keep intermediate copies, clamps, shifts and stores linked by the actual source register. Near stores remain heuristic and never become result causality.
5. Expose `call_site_states[]` / typed snapshots from the backend; do not infer the values from CFG block proximity or from merged call summaries.
6. Extend `build_v02_trace_graph()` to build `call_state` from the exact CFG state alternatives. The older linear static-flow document may be retained as a separate corroborating or conflicting evidence source, but cannot silently overwrite the CFG state.
7. Record max-block/instruction exhaustion, unknown callee effects, unsupported opcodes, loops, conflicting merges and missing source inputs as explicit coverage boundaries.

**Tests required before batch:**
- Register/RAM loads from PC-relative pointer pools, direct and displaced RAM, GBR-relative RAM, and correct byte/word/long widths.
- JSR delay-slot query argument (including `mov` / `extu` in slot); confirm helper receives post-slot argument.
- One call site reachable through two branch paths with same query (agreed) and with different queries (two alternatives / conflicting; no collapse).
- Exact helper effect vs unknown helper: unknown invalidates relevant state and terminates at a boundary.
- Lookup return copied/shifted/clamped before RAM store; exact source register and transformation chain retained.
- A near-call write without taint remains heuristic.
- Loops, unsupported instruction and CFG limit boundaries; stable deterministic IDs/order.
- No second SH-2 decoder and no golden v0.1 mutation.

**Exit:** On the production anchors, call-site query inputs and result destinations are sourced from the CFG state model and exact evidence refs; any remaining uncertainty is explicit. The adapter proves exact call identity and does not fan out across calls.

### Stage B — Batch per-call production harness + INDEX/ join

**Depends on:** Stage A.

**Question:** Can the new call-state bridge cover the full, reconciled EL19A call inventory as one deterministic, auditable batch?

**Reuse:** `export_reader_trace_static_flow.py`, `build_static_indices.parse_listing()` only for exact listing/ROM byte-concordance where appropriate, current per-call export formats, v0.1 graph validator/migration and INDEX/ maps.

**Required work:**
1. Freeze and hash the exact target ROM, Stage-16 listing archive/member, scanner/candidate roster and INDEX/ source files.
2. Reconcile table candidates, helper-resolved addresses and actual per-call tuples before running. Report both object and call denominators; explain the 291 vs 293 table-base discrepancy and 377 vs 379 call counts rather than selecting one by assumption.
3. Enumerate all supported direct and helper-backed calls. Use one record per `(target_ea, call_pc, helper_ea, path_variant)`; computed/indirect cases without a proven target are separate unresolved access records, not silently dropped.
4. Cache function CFG/state analysis by exact ROM SHA + function-entry PC + processor profile; emit an individual graph/trace row per call-site/path alternative. Do not run a full function CFG from every table address.
5. Join every RAM query/result operand to INDEX/ by exact typed RAM EA, exact target ROM SHA and source index hash. Keep PID, Consult CID, DTC, MMIO and ordinary RAM context as separate relations. Address match alone does not prove table causality or physical semantics.
6. Produce deterministic JSONL/TSV plus a manifest with source hashes, counts, coverage states, per-call identities, unresolved/unsupported paths and representative graph links.
7. Validate full input/output readback and produce exact target cohort coverage, not just successful trace counts.

**Exit:** Every roster entry has a direct per-call trace, explicit non-helper/direct-index disposition, or a named unresolved reason. All call variants remain separate. No output reports a RAM/PID join as a physical calibration meaning.

### Stage C — MR18-family code/profile lineage enrichment

**May run in parallel with A/B once Step 1 report pins are fixed.**

**Reuse:** `nissan_rom_family_index.py`, its image identities, current strict family relationships, semantic-context reports from Stage 1, scanner per-call exports, EL13A/EL19A/8W83B/EE310 and available Versa/Tiida/C12W variants.

**Required work:**
1. Build an exact input inventory of the available MR18/Versa/Tiida sibling images, recording decoded SHA, FID/ECUID, CPU/layout, source path, loader/checksum and scan coverage.
2. Generate semantic-context v1 reports for each eligible image with exact input hashes and tool version.
3. Compare function profiles using multiple independent features: normalized instruction sequence/profile, helper-call order or bag, table geometry sequence, RAM/GBR access pattern, code bounds and exact code-region hash where available.
4. Keep exact code identity, high strict-layout overlap, function-profile similarity, same FID, exact payload conservation and generic shape similarity as separate relation types.
5. Function-profile similarity adds a candidate relationship, not an automatic family-component union. Calibrate thresholds against known EL19A/EL13A and held-out negative pairs.
6. Preserve split/merge/relocation/variant-specific table relationships. A matching function does not imply unchanged calibration values.

**Exit:** EL19A is linked to supported MR18 sibling profiles where evidence justifies it, or remains explicitly standalone with reasons. The report contains precision/negative controls; no donor semantics are transferred.

### Stage D — Dense donor A2L function-profile and bounded address-bracket enrichment

**Depends on:** Stage C for profile evidence; can reuse current WO70046 and reference index immediately.

**Reuse:** `a2l_structural_matcher.py`, `romraider_ref_index.py`, WO70046 per-symbol adjacency artifact and summary, paired ROM/A2L identity evidence where independently available.

**Required work:**
1. Join target function profiles to A2L `FUNCTION`, `GROUP`, `MEASUREMENT`, `CHARACTERISTIC`, `AXIS_PTS` and `COMPU_METHOD` relations using multiple target query/result RAM anchors and profile evidence.
2. Expand anchors beyond exact payload hits only when function-profile evidence is independently validated; keep each anchor's basis and confidence.
3. Use WO70046 alphabetical adjacency only as a local prior between two valid anchors in the same independently paired donor A2L/ROM and address region. Retain alternate candidates, duplicate-address groups, gaps and region boundaries.
4. Record bracket candidates as donor-side hypotheses. An EL19A address is not a donor address; no exact target symbol is assigned by interpolation in the donor address list.
5. Hold out known anchors and test whether the expander recovers a narrow, correct candidate interval without inversion. Report precision/recall and false-bracket cases.

**Exit:** A deterministic bracket artifact with exact A2L hashes, ROM-pair identity status, anchor provenance, interval, candidate slice, confidence and explicit limitations. No symbol/unit promotions.

### Stage E — XML/reference dictionary and cross-architecture correlation bridge

**Can run alongside C/D; reuse Worker 3's existing WO70094 donor crosswalk.**

**Reuse:** `romraider_ref_index.py`, resolved RomRaider XML inheritance, CF48D XML, NissanDefinitions XML corpus, WO70094, M4R/RD96C000/RD9A0200/RD89C000 metadata and existing Stage 3 shape artifacts.

**Required work:**
1. Consume existing parsed/indexed reference records instead of reparsing the corpus where source hashes match.
2. Bind each donor XML/A2L to a ROM only through explicit identity evidence. Preserve unlinked and ambiguous source documents.
3. Join donor symbols to EL19A candidate objects by independent signals: exact payload + length, geometry/storage/axis signature, target reader/function profile, bounded A2L bracket and donor function/group metadata.
4. Keep M4R/TriCore evidence typed `cross_arch_donor`, `sh705x_compatible=false`, `is_target_proof=false`. Endian-normalized shape correlation is a ranking/tie-break signal only.
5. Record positive and negative matches, source IDs/hashes, conflicting symbols and all alternative candidates. No winner by name alone.

**Exit:** A versioned donor-candidate crosswalk with signal breakdown and identity limitations; existing donor/target evidence classes preserved.

### Stage F — Scalar / one-dimensional object recovery and classification

**Depends on / must reuse:** Existing Worker 2 WOs 70090 (direct-index structures), 70091 (scalar/1D extents) and 70092 (computed/indirect access paths). Do not create duplicate sweeps.

**Reuse:** semantic-context scalar candidate output, `romraider_scalar_alignment.py`, `romraider_ref_index.py`, the pinned scalar audit inputs and target-side per-call/CFG traces from A/B.

**Required work:**
1. Reconcile raw pool hits, literal-pool words, MOV.W immediates, pointer/header candidates, direct-index arrays, flags, threshold operands and genuine scalar values.
2. For every promoted 1D object establish exact target address, width, signedness, element count, stride, half-open extent, overlap, references and payload hash.
3. Keep `scalar_compare`, `scalar_bitmask`, `scalar_arith`, direct-read, array, pointer/deferred and unknown-width as usage classes, not user-facing semantic names.
4. Link scalar references to the exact function/call/CFG path and INDEX relationships where proven.
5. Join A2L bracket/formula candidates as hypotheses only. Keep unknown-width and 4-byte conversion ambiguity unresolved.
6. Preserve rejected arrays, struct headers, constants and diagnostic/monitor fields as explicit non-calibration/excluded/unresolved classes.

**Exit:** A bounded 1D object inventory with exact extents and independent structural/semantic/tuneability states. Raw candidate count is not reported as a count of scalars.

### Stage G — Target transform vs donor COMPU_METHOD verifier

**Depends on:** A/B for target instruction transforms; D/E for donor formulas; F for scalar storage facts.

**Required work:**
1. Support explicit verifier records for the parsed donor COMPU_METHOD conversion type, raw expression/coefficients, unit and referenced COMPU_TAB where present.
2. Extract target-side signed/unsigned loads, extension, shifts, multiplication/division, add/subtract offsets, clamps, masks and table interpolation in the exact call path.
3. Compare storage width/type, input/output domains and axis orientation separately. A matching formula with a contradictory width or axis assignment must fail.
4. Outcomes: `MATCH_TARGET_ARITHMETIC`, `PARTIAL_MATCH_MISSING_FACTOR`, `CONTRADICTED`, `DONOR_ONLY`, `UNAVAILABLE`. Preserve raw equations and every missing factor.
5. Add synthetic positive, coefficient mismatch, signedness, offset, truncation, wrong axis, COMPU_TAB and missing-evidence cases.

**Exit:** Only complete, exact, target-backed formula matches become firmware-verified candidates. Partial factors remain conditional/raw.

### Stage H — Unified multi-signal ranker and evidence-tiered XML preview

**Depends on:** A/B and C–G as relevant; does not wait for generic workbench refactoring or Worker 1's general WO70096 inventory.

**Reuse:** Extend `el19a_stage3_crossmatch.py`'s current four-axis score breakdown and `romraider_xml_export.py`'s existing preview/validator. Do not create a parallel ranker/exporter.

**Required work:**
1. Add explicit fields for target CFG call/query/result evidence, INDEX joins, MR18 profile lineage, donor A2L bracket, XML exact/sibling match, COMPU_METHOD verification and cross-architecture curve shape.
2. Avoid double-counting correlated signals (e.g. the same underlying A2L alignment appearing via both crosswalk and bracket). Make each contribution inspectable.
3. Emit ranked candidates with alternative matches and contradictions. Never convert rank into semantic truth.
4. Add a separate 1D preview-export path for verified scalar/threshold/bitmask objects, while retaining 2D/3D maps and existing axes. Include only exact target structures with supported storage/count/extent.
5. Define explicit tiers:
   - `FIRMWARE_VERIFIED`: target reader/CFG and target arithmetic support the relevant structure/conversion/role;
   - `HIGH_CONFIDENCE_CROSS_FAMILY`: multiple independent family/donor signals, but target physical semantics remain provisional;
   - `PROVISIONAL_RAW`: exact target structure, generic/raw axis/scaling/name;
   - `EXCLUDED_OR_HELD`: concrete integrity/domain conflict or non-calibration classification.
6. Generate only into a new preview/output directory. Never overwrite `CALIBRATIONS/EL19A_1.2.xml` or any existing baseline. Run the canonical XML validator/audit and produce an unresolved audit manifest.

**Exit:** Reproducible evidence-tiered preview XML + manifest; 1D/2D/3D objects validate; no donor-only physical name/scale is emitted as confirmed; RomRaider GUI import remains explicitly UNVERIFIED unless actually performed.

---

## 5. Recommended critical path and parallelism

**Critical path for trustworthy semantic integration:**

`Stage A (path-aware call state)` → `Stage B (batch production trace + INDEX joins)` → `Stage G (COMPU_METHOD verifier)` → `Stage H (ranker/export preview)`

**Parallel discovery/enrichment path:**

`Stage C (MR18 profile lineage)` → `Stage D (A2L brackets)` → `Stage E (XML / M4R donor crosswalk)`

**1D structure path:**

Reuse `WO70090 → WO70091 → WO70092` and then `Stage F`; do not start a parallel 2,739-address scalar sweep.

### What should start first

The highest-difficulty, highest-dependency task is **Stage A**. It is the prerequisite for making the other signals more than candidate ranking. Without actual path-specific state at each helper call, batch results can be voluminous but still cannot safely prove which RAM input reached which table call or which store was caused by the lookup.

Suggested first implementation acceptance anchors:

1. `0x0F10E @ 0x85B2E → sub_22E10` — confirm the delay-slot query path and both known tainted result stores without treating the two destinations as physical units.
2. `0x10F8A @ 0x648D8 → sub_22FAC` — confirm the exact call is separated from the four other reader variants for the same target address; retain its unresolved query identity and downstream physical domain.
3. One synthetic call site reached through two branches with different query origins — ensure the graph exposes both path alternatives and does not collapse or select one.
4. An unsupported/unknown-callee path — prove the trace stops with an explicit boundary rather than guessing.

Only after Stage A passes these anchors should Stage B be authorized for the full roster.

---

## 6. Manager handoff: proposed bounded task packages

When generating WOs, the manager should allocate separate tasks for:

1. **CFG call-state model and per-call path provenance** (Stage A; core first).
2. **Batch trace orchestration, cohort reconciliation and INDEX join** (Stage B; depends on 1).
3. **MR18 code/function-profile family enrichment** (Stage C; independent once semantic-context reports and image manifest are pinned).
4. **A2L function-profile anchor expansion and local bracketing** (Stage D; depends on 3 and exact donor identity gates).
5. **XML/A2L donor reference bridge and cross-architecture tie-break integration** (Stage E; reuse WO70094).
6. **1D scalar/array object reconciliation** (Stage F; depends on / reuses WO70090–70092; do not duplicate those WOs).
7. **Target transform / donor COMPU_METHOD verifier** (Stage G; depends on 1, 2, 4/5 and 1D structure where applicable).
8. **Stage 3 ranker integration and isolated 1D-capable XML preview** (Stage H; depends on the evidence artifacts it consumes).

Each WO must name its exact inputs and blob/SHA pins, authorized output paths, no-repeat boundaries, tests, acceptance gates and a stop condition. Every output should carry a schema version and deterministic source manifest. Do not create one umbrella WO spanning the eight tasks.

**Existing queue protection:** Do not alter Worker 1's WO70077/70095/70096 FIFO, Worker 2's WO70084–70092 FIFO, Worker 3's WO70093/70094/70097/70098 FIFO, or the existing coordinator-owned EL19A axis history. Reuse current queue tasks as dependencies; do not duplicate them.

---

## 7. Current manager decision

- Accept the pure-binary semantic-context module as an available discovery core, with the limits above.
- Do **not** accept its reported live benchmark counts as independently reproduced until a hash-pinned report/manifest exists.
- Prioritize Stage A before a 291/293-table batch.
- Keep the five evidence layers separate and make every join reversible and source-attributed.
- Preserve EL19A 1.2 as the current release. Any new XML is a separate preview/release decision, not an automatic result of ranking.
- DTC/CID, diagnostic, immobilizer and monitor scope remains governed by the existing programme and work orders; this plan does not expand those scopes.

**Handoff complete:** the technical architecture, critical gap, first acceptance anchors, modular task boundaries and no-repeat queue constraints are now documented here. No new worker assignment is made by this plan.


## 8. Execution addendum — 2026-11-30

The reserve-lane work orders were published as `WO90000`–`WO90006`. The two foundational implementation packages are now bounded-complete in code and synthetic CI:

- `WO90000`: per-call CFG register snapshots with branch alternatives and explicit pre/post delay-slot state; three synthetic call identity/path tests passed in the 306-test suite.
- `WO90001`: typed SH-2 data-memory events carried through path alternatives into call snapshots; signed byte/word loads, stores, indexed/displaced/GBR addressing, pointer updates and branch-history separation are covered in the 310-test suite.

Both changes preserve the single shared SH-2 decoder, leave old production v0.1/v0.2 artifacts unchanged, and do not infer physical semantics. The v0.2 supplement specifies the event schema and limitations. Production F501 trace export remains unavailable on GitHub Actions because `EVIDENCE/VERSA f501.bin` is not present in the runner; no production memory-event counts are claimed. `WO90002` remains dependency-gated behind WO90001 and the ROM availability gate. `WO90003` is the parallel READY lineage task. Existing Worker 1/2/3 FIFOs were not reassigned.
