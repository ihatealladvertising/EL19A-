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

**Checkpoint timestamp:** 2026-12-02 (Montevideo local date)  
**Checkpoint base `main` HEAD:** `84454bcf0ac031898384ea9d5f9d3b93fcca3406` (WO70121 assigned to Worker 2; this checkpoint update follows).  
**Current phase:** **Phase B — deterministic evidence-graph assembler.** The first reusable core increment is implemented; the exact-hash pilot source adapter/configuration, per-ROM/per-concept dossiers and actual pilot snapshot remain unfinished.

### Phase A — contract and source map: CLOSED

- WO70108 — additive calibration concept/lineage model: CLOSED; `CONTROL/SH705X_CALIBRATION_INTELLIGENCE_MODEL.md` remains a specification (DRAFT until implementation).
- WO70109 — source map and pilot cohorts: CLOSED; `CONTROL/CROSS_ROM_CALIBRATION_SOURCE_MAP.tsv` has 30 source rows / 19 columns.
- Reuse existing family index, base-table observations, XML payload crosswalk, scanner exports, typed evidence providers and target traces. Do not rebuild the corpus or create parallel indexes.

### Phase B — first implementation increment

- Added `lib/romtool/evidence_graph.py`: deterministic source/record/entity nodes; provenance-bearing edges; explicit unmatched references; unavailable-source and hash-mismatch states; duplicate source rows retained while shared entity nodes are deduplicated; canonical JSONL output with atomic writes and a manifest pinning each output's byte count and SHA-256.
- Added `tests/test_evidence_graph.py` for deterministic identity, duplicate preservation, unresolved references, hash mismatch/unavailable provider states, and serialized-output hashes.
- Wired the module and test into `.github/workflows/sh7058-scanner-tests.yml`.
- CI run `46806817760` on commit `77cc00eb28ec4e674ee53ef4de4d619bd24ed94f` executed 332 tests. All six `tests.test_evidence_graph` tests passed, including duplicate-row preservation, unmatched references, unavailable/hash-mismatched providers and deterministic serialized output. The full suite still has three existing failures: two A2L formula-parity expectations after WO70118's RAT_FUNC correction, and one SH705x processor-profile golden-output parity mismatch. No overall CI pass is claimed.
- **WO70121 RESERVED — Worker 2 FIFO head:** reconcile those three CI failures without rolling back the standards-correct RAT_FUNC parser or blindly regenerating the golden fixture.
- This increment is not Phase B completion: there is not yet a source-configured pilot run, full typed-provider adapter, per-ROM/per-concept dossier output or loss/coverage report.

### Six-step EL19A workbench upgrade — current bridge

| Step | Current position | Remaining gap |
|---|---|---|
| 1. Pure-binary semantic context | Implemented with contract, tests and CI. | One hash-pinned full benchmark run manifest still desirable. |
| 2. MR18 / multi-ROM function lineage | WO70100 CLOSED; 21 ROM pairs; EL19A↔EL13A 1,176 shared exact function bodies, EL19A↔8W83B 283. | Independent lineage signal only; no semantic transfer. |
| 3. Dense A2L function anchors | WO70101 CLOSED; V6 156 and CF48D 29 anchors. | 263/2,502 bracket accuracy (10.5%); provisional narrowing only. |
| 4. Stage 3 ranker | WO70103 CLOSED; five additive dimensions. | Integrate lineage, anchors, WO70117 reader evidence and WO70118 corrected conversions as separate provenance-bearing signals; rerun 291 candidates. |
| 5. COMPU_METHOD verifier | WO70102 and WO70118 CLOSED. | Inspect corrected verifier output and reconcile the two stale compatibility expectations; donor conversions remain source-specific. |
| 6. 1D preview | WO70103 implemented; 246 candidates held, zero eligible. | Rerun after evidence integration; do not force promotion. |

### Reader Trace production bridge

- WO70099 CLOSED: 377 canonical calls, 292 distinct target addresses, 337 unresolved, 193 exact catalogue matches, 408-row denominator reconciliation; these are distinct populations.
- WO70107 CLOSED: path-aware CFG state implementation.
- WO70117 CLOSED and read back: path-aware CFG applied to all 377 canonical calls; 377/377 records accounted for with explicit CFG status and one retained path alternative per call. Outputs are under `EVIDENCE/READER_TRACE_BATCH_PATH_AWARE/`. Reader evidence does not establish physical calibration semantics.

### Metadata coverage and worker assignment

- WO70119 CLOSED: on 11,294 images, 48 normalized model years (9 two-digit), 85 engine codes and 85 model labels; 17 conflicting year sources and 11,209 missing years. Pair endpoint engine labels: 2,864 on A / 2,028 on B; normalized years: 633 on A / 816 on B.
- The remaining bottleneck is the image-to-catalogue-code join. The `source_paths` / `MasterROM_ID` → `23710 + MasterROM_ID` relationship is a hypothesis to verify against exact source rows, not a blind conversion.
- **WO70120 RESERVED — Worker 1 FIFO head:** expand exact ROM-image to Nissan ECU catalogue joins, preserve identifier namespaces and alias conflicts, and quantify before/after coverage. Assigned, not yet executed.

### Current worker queues

- Worker 1: `WO70120`.
- Worker 2: `WO70121`.
- Worker 3: empty.

### ChatGPT-owned next implementation

1. Finish the Phase B vertical slice: source-configured adapters for the selected exact-hash cohort, typed-provider availability/hash checks, deterministic per-ROM/per-concept dossiers, manifest and explicit reconciliation of every source row/unmatched/conflicting state.
2. Run the pilot on a small verified cohort selected from the source map; inspect output counts and hashes; add a regression fixture from the real pilot and report source-to-output conservation. Do not claim full Phase B until this is reproducible.
3. Integrate WO70100 lineage, WO70101 anchors, WO70117 path-aware reader evidence and WO70118 corrected formula outputs into Stage 3 as separate evidence dimensions. Rerun 291 candidates and the 1D preview in a new version; do not modify the released EL19A 1.2 XML or manifest.
4. Continue recognition/evolution/benchmark only after the pilot is lossless and deterministic. Keep EL19A definition work independent.

### Publication/readback baseline

- WO70120 report: commit `0c9cf5f8e35fc59cd727bc9f2d92ec69e6485bb5`, blob `6fdbbb1338448067b76c7f2c9711bfbe6d2c4cda`.
- Worker 1 FIFO update: commit `17a1238d15bceb7d3d9a73f8acd5198035b13c99`, register blob `e657285c43abf39f2954472cf7783b81ff5383b5`.
- Graph core: `lib/romtool/evidence_graph.py`, latest blob `6c3526c6dbee06de58808c8e7e74757bba9770cb`; test `tests/test_evidence_graph.py`, blob `0b1fd57b9988680ad69b733577f63301887a8927`; workflow `.github/workflows/sh7058-scanner-tests.yml`, blob `b83847650ec90d395a1c6e23bc89b544a6f2b87d`.
- CI for commit `a5b0b8d175990e90465c61e6d1817022e51a020c` is the current validation run; no passing result is claimed.
- Integration gate was re-read as UNLOCKED before this checkpoint update. Read back the updated plan and live queue after publication.
