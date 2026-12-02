# Cross-ROM Calibration Intelligence System

**Status:** REGISTERED — ADDITIVE PROGRAMME PLAN v1.1 (ownership and continuity amendment)  
**Date:** 2026-12-01  
**Repository:** `ihatealladvertising/EL19A-` · authority branch `main`  
**Parent programme:** SH705x ROM engineering toolkit + usable EL19A RomRaider definition  
**Operational authority:** `CONTROL/active_work_orders.md`, `CONTROL/WORKER_PROTOCOL.md`, `CONTROL/INTEGRATION_STATUS.md`

## 1. Objective and finish line

Build a read-only system that accepts an unknown Nissan ROM and returns:

1. ROM identity and application/family candidates with provenance.
2. A complete inventory of structurally discovered calibration candidates.
3. Cross-ROM candidate matches, grouped by calibration concept and related firmware neighbourhood—not just address or table shape.
4. Separate evidence for structure, payload, axes, reader/query, RAM dependencies, A2L/XML declarations, conversion and downstream use.
5. Calibration evolution histories across engine, model, year, transmission and firmware generations.
6. An explainable, evidence-tiered RomRaider definition preview plus a dossier of included, provisional, conflicting and unresolved objects.

The co-priority outcome is a progressively more complete EL19A / MR18DE MT definition. EL19A remains an independent target-ground-truth track; generic recognition work must not delay its existing release path.

## 2. Relationship to existing architecture — do not rebuild it

This programme is an additive semantic layer on the existing SH705x architecture. The following are already present and must be reused:

- `CONTROL/SH705X_ARCHITECTURE_RECONCILIATION.md`: reconciled shared-code boundaries and implementation decisions.
- `CONTROL/SH705X_DATA_MODEL_SPEC.md`: `spec:sh705x-datamodel-v1.0.0`, the existing interchange model for ROMs, addresses, symbols, calibration objects, axes/conversions, readers, evidence and runs.
- `lib/romtool/processors/sh705x.py` and `lib/romtool/profiles/nissan_sh705x.py`: processor/profile separation.
- `lib/romtool/evidence/`: typed, hash-validated optional evidence providers.
- `tools/nissan_rom_family_index.py` and `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/`: ROM/image/identifier/family/generation and payload-placement relationships.
- `tools/sh7058_cross_rom_scanner.py`, `tools/sh705x_discovery_v2.py`, `tools/nissan_sh705x_workbench.py`: lookup discovery, per-call exports, candidate catalogues and inspection.
- `tools/romraider_ref_index.py`, `tools/a2l_structural_matcher.py`, `tools/romraider_xml_export.py`: XML/A2L references, structural donor leads and definition output.
- Reader Trace, static access/GBR, semantic-context, scalar-alignment and Stage 3 tools: target-side data-flow and calibration evidence.
- Existing Findings, reconciliation, scope matrices and definition manifests: EL19A target knowledge and release disposition.

The v1.0 model and existing indexes remain authoritative for their current meanings. Add an extension; do not fork, replace, bulk-copy or rename them. Keep current commands independently executable. No duplicate scanner, A2L parser, ROM family index, address register, dossier or work-order system.

## 3. Core design: instances, concepts, lineages and claims

Keep four ideas separate:

- **ROM-specific instance:** an actual object observed in one decoded ROM at a particular address/extent/geometry with its own payload and source provenance.
- **Calibration concept:** a proposed logical role that may have different instances in different ROMs. It is not an address, symbol name or payload hash.
- **Lineage relationship:** an evidence-backed hypothesis or confirmed relationship between instances/concepts across ROMs. Relocation, changed values or changed geometry do not automatically break lineage; similarity alone does not prove it.
- **Evidence claim:** a source-attributed observation supporting, contradicting or qualifying a relationship.

The additive model must represent at least:
- calibration instance identity and its parent ROM image;
- concept identity, aliases and competing names without overwriting source declarations;
- typed instance-to-concept and instance-to-instance relationships;
- lineage edges with relationship type, direction, evidence links and unresolved/conflicting state;
- evolution/change events: payload, axis, geometry, conversion, reader/function, consumer, address relocation, code, metadata or unknown;
- a recognition candidate with separate evidence dimensions and explicit reasons for abstention.

Identity rules:
- Use decoded ROM SHA-256 as the image join key; preserve original container/source identity separately.
- Instance identity must distinguish ROM, address domain, location, extent, geometry and observed payload. It must not rely on a mutable display name.
- Concept identity must be stable independently of address, donor XML name, engine or year. A concept can have several competing candidate labels.
- Preserve file offset, ROM EA and RAM address as different domains.
- Never collapse duplicate declarations, multi-geometry observations, conflicting matches or many-to-many joins.

## 4. Evidence fusion: independent dimensions, not one similarity score

The recognition engine must preserve these dimensions separately:

1. Application/ROM identity: FID, ECUID, catalogue code, model, engine code, transmission, year and their source provenance.
2. Firmware lineage: exact code hashes, function fingerprints, structural-family relationships and processor/layout generation.
3. Structural table evidence: helper kind, element type, signedness, dimensions, extent, axes, byte order and address mapping.
4. Payload evidence: exact bytes, exact hash, value-pattern similarity and representation-aware normalized comparisons.
5. Function/neighbourhood evidence: matched caller/function, ordered lookup sequence, related curves/maps/scalars and table-neighbour graph.
6. Reader/query evidence: exact call PC, path alternatives, query source/transforms, axis selection and lookup mechanics.
7. RAM/consumer evidence: typed RAM references, staged results and downstream consumers.
8. Donor metadata: A2L symbols, XML names, FUNCTION/GROUP, RECORD_LAYOUT, COMPU_METHOD/TAB/VTAB, units and declared axes.
9. Target semantic evidence: what target firmware proves about the role, axis domain, units and conversion.
10. Variant/evolution evidence: controlled differences across model, year, engine, transmission, firmware and stock/tuned states.

Do not turn these into an opaque weighted sum. Return a reasoned candidate profile showing support, contradiction, unavailable evidence and source independence for each dimension. An optional overall rank may order review work, but must never overwrite the evidence vector or satisfy a target-proof requirement.

Donor and target facts remain separate. A2L/XML names, units, conversions, shape matches and payload matches are donor evidence until target-side evidence establishes their meaning. A correct raw/provisional target structure may still be included under the standing definition-progress policy.

## 5. Recognition beyond single-table matching

Prioritise **calibration neighbourhoods**. A function and its related lookup sequence may jointly identify a subsystem more reliably than an isolated 1D/2D payload.

A neighbourhood may include:
- one or more map/curve instances;
- shared or inverse axes;
- scalar thresholds, factors and limiters;
- the matched reader/caller function;
- query and RAM-variable relationships;
- downstream result/consumer paths;
- donor A2L FUNCTION/GROUP and XML category relationships.

Recognise both individual objects and candidate groups such as ignition, fuel, idle, throttle, torque, boost and temperature compensation. Names are hypotheses until supported. Keep group membership and object identity separate.

Payload comparison must be representation-aware. Require compatible extents/geometry and record type, signedness, endianness and conversion assumptions. Use exact-byte matches where possible; use normalized-value/shape/correlation comparisons only with their transform and limitations recorded. Penalise padding, fill, flat data, code, checksum fields and non-calibration regions. Never infer physical axes from a common shape alone.

## 6. Engine/year and calibration evolution

Treat application metadata as attributed observations, not ground truth. Preserve raw year strings (for example `06`) and normalized year separately; do not silently coerce two-digit years. Separate model year, production year, ROM software/build date and file date. Engine code and transmission must come from a cited source, not model-name inference.

Generate comparisons at multiple levels:
- same engine, different years;
- same engine/year, different transmission;
- same model, different engine;
- same engine, different vehicle;
- same firmware lineage, different application;
- same application, different ROM revision;
- controlled stock/tuned or feature-on/off pairs.

Classify evolution events independently: unchanged, payload-only, axis-only, geometry/representation, conversion-only, relocation, reader/query change, consumer change, code-generation change, metadata-only, patch/tune change, or unresolved. Do not interpret year correlation as chronology or causation. Sparse or confounded comparisons must be labelled accordingly.

Use controlled variant pairs as natural experiments only when their exact image identities and changed regions are verified. Stock/tuned and no-rev-hang pairs are useful for distinguishing calibration changes from code/patch/checksum changes; they are not automatically model-year evidence.

## 7. Validation and leakage controls

Build a leave-one-ROM-out benchmark before automatic promotion. Hold out complete ROM images and, where possible, complete firmware-family components—not random table rows. Prevent leakage from duplicate binaries, near-duplicate ROMs, inherited XML, copied A2Ls and multiple definitions for the same image.

For each held-out ROM, compare predictions with its withheld known definition/A2L and independently known target evidence. Measure at least:
- top-1 and top-3 precision;
- recall by table/concept class;
- geometry and extent accuracy;
- axis recognition accuracy;
- label/semantic accuracy separately from structural accuracy;
- conversion accuracy;
- abstention and false-promotion rates.

Keep negative controls: unrelated engines/MCUs, common-shape false matches, padding/flat blocks, checksum areas, copied donor metadata and near-duplicate donors presented as separate records. Track donor independence through the family/identity graph.

EL19A is a separate target validation set. Use only independently supported target facts as gold labels. A donor match must never validate itself.

## 8. Phased delivery

**Phase A — Evidence contract and corpus map (starting now).**
- Add an additive calibration concept/instance/lineage extension to v1.0.
- Map existing evidence sources, exact join keys, hash/availability rules, coverage and pilot cohorts.
- No new broad scans and no new parallel index.

**Phase B — Deterministic evidence graph assembler.**
- Read existing, hash-validated providers and canonical exports.
- Emit a bounded graph snapshot (JSONL/JSON plus manifest) for a small pilot cohort.
- Preserve every source row, duplicate, unmatched key, conflict and unavailable provider.
- Produce per-ROM/per-concept dossiers; no semantic promotion.

**Phase C — Recognition engine.**
- Add representation-aware table fingerprints, function/neighbourhood matching, independent evidence dimensions and reasoned candidate ranking.
- Start with a small set of recurrent, well-labelled calibration concepts; expand only after benchmark evidence.

**Phase D — Evolution engine.**
- Produce engine/year/transmission/firmware comparison matrices and explicit change-event histories.
- Separate application chronology from software chronology and control for near-duplicate/family dependence.

**Phase E — Blind benchmark and definition bridge.**
- Run whole-ROM/family holdouts, negative controls and confidence calibration.
- Emit target-only release dispositions, XML preview, build manifest and unresolved evidence dossier.
- Keep EL19A incremental definition work moving in parallel throughout.

**Phase F — Evidence acquisition loop.**
- Rank unresolved questions by expected information gain and cross-object impact.
- Recommend the smallest useful next trace/inspection; do not automatically launch expensive scans or edit protected data.

## 9. First pilot and next implementation boundary

The initial pilot should be small but deliberately varied:
- C11 MR18DE manual/CVT/AT relatives (including EL19A, EL13A and 8W83B) for controlled application/transmission comparisons;
- the older EE310 MR18DE MT image where exact identity and metadata are verified;
- Tiida/Juke and V6 ROM+A2L pairs as distinct-layout donor/function examples, never assumed to be the same engine family;
- one well-labelled 1 MiB Nissan XML family (for example the 350Z/G35 or CF48D corpus) for year/evolution analysis if the source map confirms sufficient independent years and exact ROM/A2L/definition links.

The first cohort is a validation set for joins and neighbourhoods, not a claim that all listed images are interchangeable. Source-map work must confirm exact decoded hashes, ECU identifiers, engine/year/transmission provenance and usable definitions before selection.

Do not begin with a 138-image ad hoc rebuild. Reuse the published family index, base-table observations, XML payload crosswalk, scanner exports, donor reference index and target traces. Expand to the full corpus only after the small cohort is deterministic.

## 10. Work-order design and interruption recovery

Every WO must be executable in one sitting by a modest coding model:
- one clear objective and one principal deliverable;
- exact inputs and paths, with source pins captured at execution;
- explicit allowed paths and forbidden changes;
- numbered tasks with small outputs;
- deterministic commands/tests or a report-only stop condition;
- acceptance checklist and one unambiguous stop condition;
- explicit unavailable/conflicting handling;
- no broad "analyse the repo" instruction, no hidden prerequisite and no dependency on chat history.

Keep parent plan and current phase here. Keep task-specific findings and execution detail in each WO. Do not create a second queue, dashboard or coordinator ledger. Preserve current Worker 2 FIFO and the EL19A release track. WOs in this programme should reuse existing tools and indexes, not rewrite them.

**Interruption checkpoint:** if work stops, resume by reading this plan, `CONTROL/active_work_orders.md`, the two current WOs for this programme, their named sources and latest integration gate. Do not repeat completed source scans. The first checkpoint is Phase A: schema extension + source map. Phase B is not authorized until both outputs are reviewed and reconciled.

## 11. Explicit exclusions

- No ROM editing, patching, checksum modification or flashing.
- No automatic transfer of donor names, units, axes, conversions or semantic labels to target ROMs.
- No replacement of the existing v1.0 model, family index, per-address catalogue, address register, Findings system, workbench or XML exporter.
- No graph database, cloud service, ML training dependency or third-party package at the start.
- No full-corpus rescan as a planning or discovery side effect.
- No delay to independently actionable EL19A definition work.


## 12. ChatGPT ownership and delivery accountability

**Role:** ChatGPT is the principal technical architect, implementer and integrator for this programme. It is not merely a planner or work-order generator. The workers provide bounded source research, independent checks and discrete supporting work; ChatGPT remains accountable for joining that work into a functioning, tested system.

The following ownership is explicit:

| Phase | ChatGPT owns and must personally deliver | Appropriate worker support | Required completion evidence |
|---|---|---|---|
| **A — contract and source map** | Review both Phase A outputs against the real repository; resolve conflicting assumptions; approve the smallest implementable first slice; update this plan's checkpoint. Do not simply accept a worker report without checking its joins and source pins. | WO70108: additive data-model contract. WO70109: source map, population reconciliation and pilot selection. | Reconciled model/source map, selected pilot hashes, known unavailable inputs and a written Phase B boundary. |
| **B — graph assembler** | Design the implementation boundary and interfaces from the reconciled contract; implement the deterministic assembler and serialization/manifest path in the existing architecture; preserve duplicates, unmatched rows, conflicts and unavailable providers; write and run regression tests; inspect the actual pilot outputs. | Workers may independently verify joins, review fixtures or test a bounded adapter. They do not replace ChatGPT's responsibility for the assembler or its integration. | Executable command/module, tests, hash-pinned pilot graph snapshot, manifest, per-source reconciliation and explicit loss/coverage report. |
| **C — recognition engine** | Implement representation-aware fingerprints and candidate comparison; construct the independent evidence vector; implement support/contradiction/unavailable reasons, source-independence handling and abstention; validate negative controls. | Workers may assemble a small labelled comparison set or independently audit a specific feature family. | Reproducible candidate outputs, feature-level evidence, false-match/abstention results and no donor-to-target semantic promotion. |
| **D — evolution engine** | Implement controlled pairwise comparison and change-event classification for payload, axes, geometry, conversions, relocation, reader/function, consumer, code, metadata and tune/patch changes; preserve raw metadata and ambiguity. | Workers may verify the provenance of a selected ROM pair or independently check a reported difference. | Reproducible evolution matrix and event records with image hashes, provenance, control/confounding notes and unresolved cases. |
| **E — benchmark and definition bridge** | Design and run whole-ROM/family holdouts and negative controls; report class-specific precision/recall, geometry/axis/conversion accuracy, semantic accuracy, abstention and false-promotion; integrate only evidence-eligible results into a preview-first definition path. | Workers may prepare blind fixtures or conduct a second-person review of a bounded benchmark result. | Pinned benchmark inputs, predictions and truth sources, metrics, leakage controls, XML preview/build manifest and target-only disposition. |
| **F — evidence acquisition loop** | Implement or specify the review-priority calculation using uncertainty, expected information gain, cross-object impact and investigation cost; produce actionable next-inspection recommendations without launching scans automatically. | Workers may execute individually authorized traces/inspections and return their evidence. | Reproducible ranked investigation list with reasons, expected value, prerequisites and explicit no-auto-execution behaviour. |

### ChatGPT's implementation obligations

1. Personally carry the central Phase B, C and D implementation through to working code and tests. Do not convert these phases into a succession of work orders that leave ChatGPT only coordinating.
2. Own the integration and acceptance of Phases E and F. Worker output is input to this work, not a substitute for it.
3. Reuse the canonical loader, family index, per-address catalogue, relational A2L index, typed evidence providers, dossier conventions, scanner exports and existing test/CI path. Do not create competing indexes, parsers, scanners, registries or work-order queues.
4. Choose exact code and test paths only after the Phase A contract/source map and current architecture are reconciled. New shared code belongs under `lib/romtool/`; existing proven commands remain in `tools/`, in accordance with `SH705X_ARCHITECTURE_RECONCILIATION.md`.
5. Keep every implementation increment narrow enough to inspect and resume. Preserve a working, tested checkpoint before expanding cohort size or feature scope.
6. Report what was actually authored, executed, tested, published and read back separately. If the available execution environment prevents a test or local repository run, state that limitation and use the existing CI route where possible; never infer a passing test from a successful file write.
7. Keep the EL19A definition path moving independently. Do not modify Worker 2's queue or make cross-ROM milestones a prerequisite for its release work.

### Work-order boundary

Worker work orders remain bounded, self-contained assignments for the worker slots in `active_work_orders.md`. Use them for discrete evidence gathering, source verification, fixture preparation, independent review or a narrowly separable adapter. ChatGPT's own central implementation is recorded in the artifacts it produces and in the checkpoint below; do not create a parallel coordinator queue or put ChatGPT-owned implementation behind worker FIFO.

A child WO closing does not close its parent phase. ChatGPT must evaluate the phase exit evidence in this plan and update the checkpoint only after inspecting the actual output.

## 13. Mandatory continuation and interruption procedure

At the beginning of every continuation on this programme, ChatGPT must do the following before proposing or performing work:

1. Fetch the current `main` HEAD. Do not assume the last remembered commit is still current.
2. Read `CONTROL/CHATGPT_WORKPATH_CONTROL.md`, this plan, `CONTROL/active_work_orders.md`, `CONTROL/WORKER_PROTOCOL.md` and `CONTROL/INTEGRATION_STATUS.md`.
3. Read the current Phase A/B/C/etc. work orders and their output artifacts. Confirm their lifecycle and publication/readback from remote `main`; `RESERVED` means assigned, not necessarily started or completed.
4. Compare the live repository with the latest checkpoint in §14. Treat a checkpoint as a navigation aid, not authority over newer repository state.
5. Identify the current phase, its exit conditions, what has actually been delivered, the single highest-value next action, and any genuine blocker. Reuse existing outputs; do not repeat completed scans, inventories or corpus builds.
6. Continue the central implementation responsibility in §12. Do not stop at a status report or create a new work order merely because resuming requires reading files.
7. After each meaningful ChatGPT-owned implementation increment, update the relevant technical artifact and replace §14 with a new concise checkpoint. Include exact commit, changed paths, content hashes where useful, tests and outcomes, known limitations, and the next concrete action.
8. Before any publication, follow `INTEGRATION_PROCEDURE.md`. Read back each published file from remote `main`; record the resulting commit and blob identities in the checkpoint.

**Minimum restart context:** this plan, §14, the live queue, current gate, and the active work orders named in the queue. The user must not need to restate the objective, remind ChatGPT of its implementation ownership, or reconstruct what was already completed in chat.

## 14. Current resumption checkpoint

**Checkpoint timestamp:** 2026-12-01 (Montevideo local date)  
**Checkpoint base `main` HEAD:** `7be532268c5341d1530b04197b0af81627084db6` (new cross-ROM WOs and queue already published; this checkpoint update follows).  
**Current phase:** **Phase B — bounded deterministic evidence-graph assembler is the next ChatGPT-owned implementation increment. Phase A is complete.** The graph assembler, recognition engine and evolution engine have not yet been implemented under this programme.

### Phase A — contract and source map: CLOSED

Both required Phase A deliverables are now present on remote `main`; the older checkpoint below that said they were missing is superseded.

- **WO70108 — additive calibration concept/lineage model:** CLOSED. `CONTROL/SH705X_CALIBRATION_INTELLIGENCE_MODEL.md` is published (Git blob `9b12ad4612e498eb14a39fe485b62b892617a261`). It is a specification/contract, intentionally marked DRAFT as a model awaiting implementation; WO70108's specification deliverable is complete, not the graph software.
- **WO70109 — source map and pilot cohorts:** CLOSED. `CONTROL/CROSS_ROM_CALIBRATION_SOURCE_MAP.tsv` is published (Git blob `0813af9297897ed9989a39d6e7bed338e4620826`); it has 30 source rows and 19 columns, with exact artifact pins and explicit join/caveat classes.
- Reuse the current family-index evidence; do not rebuild it. Its populations remain distinct: 541 full-geometry images / 155,276 object observations; 319 XML documents / 431,940 crosswalk rows / 26,969 exact payload placements; and the separate 129,481-object independent-layout base corpus. Do not add unlike grains or count near-duplicate EL19A/EL13A images as independent evidence.

### Six-step EL19A workbench upgrade — reconciled status

| Step | Current position | Remaining gap |
|---|---|---|
| 1. Pure-binary semantic context | Implemented in `tools/sh705x_semantic_context.py`, with contract, synthetic tests and CI wiring. | The reported live benchmark still needs one hash-pinned semantic-context output/manifest to reproduce the whole set of reported metrics as a single run. |
| 2. MR18 / multi-ROM function lineage | WO70100 CLOSED; 21 ROM pairs compared. EL19A↔EL13A has 1,176 shared exact function bodies (strong lead); EL19A↔8W83B has 283 (moderate lead). | Keep this as a separate lineage layer. Do not merge structural components or transfer calibration names, dimensions, units or conversions on function similarity alone. |
| 3. Dense A2L function anchors | WO70101 CLOSED; 156 V6 and 29 CF48D candidate anchors generated. | Combined nearest-group bracket accuracy is only 263/2,502 (10.5%); Juke has no non-empty function groups. These are provisional candidate-narrowing signals, not reliable symbol assignments or target proof. |
| 4. Unified Stage 3 evidence ranker | WO70103 CLOSED; five additive evidence dimensions were added (call-site state, typed RAM access, consumer path, exact donor identity and target-transform agreement). | The new MR18 function-lineage and A2L-anchor evidence are not yet integrated as independent, provenance-bearing signals; the full path-aware production batch is also outstanding. |
| 5. COMPU_METHOD verifier | WO70102 CLOSED; 109 verification records published. Current dispositions: 0 full target arithmetic matches, 2 partial, 1 donor-only and 106 unavailable. | The parser's affine RAT_FUNC expression disagrees with the standard normal form for 71 methods. This is now assigned to WO70118; do not trust affected donor conversions until corrected and retested. |
| 6. Evidence-tiered XML / 1D preview | Implemented by WO70103; deterministic, structurally valid preview, released EL19A 1.2 baseline unchanged. | 246 one-dimensional candidates are held and zero are preview-eligible. Do not force candidates through the evidence gate; rerun after the reader/conversion inputs improve. |

### Reader Trace production bridge

- **WO70099 CLOSED:** the canonical production batch contains 377 per-call records, 292 distinct target addresses, 337 unresolved cases, 193 exact catalogue matches and a 408-row denominator reconciliation. These counts are different populations; an exact address/catalogue match is not a proven PID-to-calibration causal chain.
- **WO70107 CLOSED:** path-aware CFG call-state snapshots, predecessor alternatives, immutable pre-call/post-delay-slot observations and typed path-bound memory events are implemented and tested. WO70107 deliberately did not rerun the production batch.
- **Outstanding bridge:** apply WO70107's CFG state to every canonical WO70099 call, preserve path alternatives and join query/result RAM to INDEX by exact address/domain. This is assigned to WO70117. Its report must preserve the 291/293 target/base and 377/379 call-inventory distinctions where present in the source records, plus WO70099's existing 408-row reconciliation; do not choose one denominator and discard the others.

### Current worker assignments

The live register is the sole queue authority. New work is appended behind, not ahead of, the existing EM43A/UpRev investigations.

- **Worker 1:** `WO70112 → WO70115 → WO70118`. WO70118 corrects the RAT_FUNC parser and reruns the 109-record verifier after the two existing assignments.
- **Worker 2:** `WO70114 → WO70113 → WO70117`. WO70117 applies path-aware CFG state to the canonical 377-call batch after the two existing host/target UpRev investigations.
- **Worker 3:** `WO70110 → WO70111 → WO70116`.

**WO70117 and WO70118 are RESERVED (assigned), not started or completed.** Their work-order files and the queue update were published on `main`; no execution is claimed.

### ChatGPT-owned integration and exact next actions

The ownership rule in §12 remains in force: central Phase B/C/D implementation and Phase E/F integration belong to ChatGPT; workers provide bounded evidence, fixtures and independent reviews. Do not create a separate worker WO for ChatGPT-owned Stage 3 integration.

1. **Start Phase B with a minimal pilot graph snapshot** using the completed model contract and source map. Use a small exact-hash cohort, preserve every source row and all unmatched/conflicting/unavailable states, and emit a deterministic manifest plus per-ROM/per-object dossiers. Reuse v1.0 loaders, typed evidence providers, family index, source map and existing reader/A2L exports; no new scanner, index, parser or queue.
2. Integrate WO70100 lineage, WO70101 anchors, WO70117 path-aware reader evidence and WO70118 corrected formula outputs into Stage 3 as **separate evidence dimensions**. Keep low-accuracy anchors and donor conversions provisional; never allow them to override missing target proof.
3. Rerun the 291-target Stage 3 ranking and evidence-gated 1D preview in a new preview/evidence version. Report which candidates gain evidence, which remain held and why. Do not edit the released EL19A 1.2 XML or its manifest.
4. After the pilot is lossless and deterministic, proceed to the broader recognition/evolution/benchmark work. Keep the EL19A definition-release path independent.

### Publication and verification baseline

- WO closeouts and evidence cited above were fetched from remote `main`.
- New worker files: `CONTROL/WO70117.md` (commit `54ee9f317b8bafe5bc5c52f2aa0f0bf1b8f9e606`) and `CONTROL/WO70118.md` (commit `93053734627e385d9bc7f65f5f71a207b750c057`).
- Queue update: `CONTROL/active_work_orders.md` (commit `7be532268c5341d1530b04197b0af81627084db6`).
- Integration gate was UNLOCKED when the work orders, queue and checkpoint updates were published. Re-read it immediately before any subsequent publication.
