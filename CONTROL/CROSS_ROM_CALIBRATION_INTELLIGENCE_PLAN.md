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

**MasterROM application context is a first-class shared graph dimension:**
- MasterROM_ID identifies an UpRev catalogue application group, not a ROM image or firmware-equivalence class.
- Decoded ROM SHA-256 remains the ROM-image identity; source paths and filename-derived identifiers remain provenance-bearing aliases.
- A full Nissan 23710xxxxx ECM part number has its own namespace. Its five-character suffix joins to an UpRev ROM code only by exact token equality; the matched code row then resolves through its explicit MasterROM_ID.
- Master-code matches, variant-code matches, exact existing image-to-ROM-code links, and FID-to-ECUID-to-ROM-code links remain distinct. Prefix candidates never assign an application.
- Multiple code rows/applications, conflicting claims and unmatched part numbers remain visible. Tool observations attach first to their exact ROM image, then acquire application context through typed graph edges.
- Application co-membership never proves identical firmware or calibration semantics. Technical family, payload, geometry, code, function and reader evidence remain independent dimensions.

## 4. Evidence fusion: independent dimensions, not one similarity score

The recognition engine must preserve these dimensions separately:

1. Application/ROM identity: MasterROM_ID application membership; 23710 ECM part number; UpRev master/variant ROM code; FID; ECUID; model, engine code, transmission, year and their source provenance.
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
**Checkpoint base main HEAD:** 447b761760cb342549683dab8105ab5020a96298, immediately before this checkpoint update.  
**Current phase:** **Phase B — deterministic evidence-graph assembler with MasterROM application context.** The application-context provider, three exact resolution paths, full-corpus application relationship projection, graph snapshot and generic observation-attachment API are implemented. Broad tool-specific adoption and external catalogue expansion remain.

### Phase A — contract and source map: CLOSED

- WO70108 — additive calibration concept/lineage model: CLOSED; CONTROL/SH705X_CALIBRATION_INTELLIGENCE_MODEL.md remains a specification (DRAFT until implemented).
- WO70109 — source map and pilot cohorts: CLOSED; CONTROL/CROSS_ROM_CALIBRATION_SOURCE_MAP.tsv has 30 source rows / 19 columns.
- Reuse the existing family index, base-table observations, XML payload crosswalk, scanner exports, typed evidence providers and target traces. No duplicate family index, scanner, parser or work-order queue was created.

### Phase B — graph and application-context implementation

- Existing graph core: lib/romtool/evidence_graph.py retains duplicate source rows, deduplicates shared entity nodes, resolves typed references, records unmatched/unavailable/hash-mismatched sources and emits deterministic JSONL nodes/edges plus a hash-pinned manifest.
- New application provider: lib/romtool/application_context.py, schema nissan-masterrom-application-context-v1. It consumes the existing family-index image/code/group/identifier/relationship projections plus the vehicle and ECU/FID catalogues. It records application claims, code memberships, image memberships, relationship evidence and metadata conflicts.
- Three independent application-resolution paths:
  1. source_paths → full 23710xxxxx ECM part number → exact five-character suffix-to-UpRev-ROM-code match → matched code row's explicit MasterROM_ID;
  2. existing exact UPREV_ROM_CODE image identifier link → exact ROM-code row → explicit MasterROM_ID;
  3. exact image FID → ECU/FID inventory FID → inventory ECUID → exact ROM-code row → explicit MasterROM_ID.
- Master and variant code matches remain distinct. Prefix candidates do not assign an application. Multi-row/ambiguous and unmatched cases remain visible. Decoded SHA-256 remains the ROM-image identity, never MasterROM_ID.
- Application dossiers carry source claims, ROM-code memberships, image memberships and image counts. Image dossiers carry exact membership evidence and unresolved/ambiguous disposition.
- Existing 62,653 ROM-family image-pair relationships are retained and mapped to application candidates at both endpoints. The derived MasterROM-pair matrix counts underlying image-pair evidence by type; it does not average, overwrite or replace technical similarity metrics. Ambiguous expansions and unresolved endpoints are explicit.
- Typed optional-evidence provider: lib/romtool/evidence/masterrom_provider.py; exported through lib/romtool/evidence/__init__.py. It returns unavailable for missing/hash-mismatched sources rather than a successful empty result. Added EVIDENCE_CLASS_CATALOGUE.
- Shared graph supports typed nodes/references for ROM images, MasterROM applications, ECM part numbers, UpRev ROM codes, FIDs and ECUIDs, as well as image-pair and MasterROM-pair edges.
- CLI: tools/masterrom_application_context.py build|query|attach. Queries support MasterROM_ID, 23710 part number, UpRev ROM code and image ID. The attach command annotates arbitrary JSONL tool observations using exact image_id and/or decoded_rom_sha256 only. It does not fall back to filename, source_path, model text, FID-like text or structural similarity. For a MasterROM filter, ambiguous assignments are excluded by default; --include-ambiguous opts in while preserving all candidate application IDs.
- Programmatic API: attach_application_context, resolve_image_application_context and attach_observations_to_masterrom are exported from lib.romtool.
- Contract: CONTROL/MASTERROM_APPLICATION_CONTEXT_MODEL.md.
- Regression coverage: tests/test_masterrom_application_context.py and tests/test_masterrom_provider.py. CI run 46813104552 (head e48513e8b9d4242a56107ef2e9e6e2f9b15cdfd1) independently passed 16 MasterROM tests (OK), including exact-image observation attachment, identity conflict rejection, ambiguity-preserving filters, direct ROM-code links, PN master/variant matching, FID/ECUID separation, relationship matrix aggregation, determinism and provider unavailable/hash-mismatch behaviour.
- The aggregate CI step ran 348 tests and still failed on three existing cases: two stale A2L formula-parity expectations (x*2-10 vs x*0.5+5) and one SH705x processor-profile golden-output parity mismatch. The MasterROM-specific step passed; no overall suite pass is claimed. WO70121 remains assigned to resolve those three cases.
- The full-catalogue build and artifact upload also succeeded in run 46813104552. The canonical data output is unchanged by the observation-attachment API; the verified full-corpus result below was produced by the preceding application-context snapshot run 46812455875 (artifact 15572160206, 32,229,873 bytes, archive digest 9f17139208674f5dcf8e48c27482e9bd81f8025e6e8bc9db08234bb989b7efb5).
- No ROM binaries, family-index similarity algorithms/edges, calibration Findings, A2L/XML declarations, released EL19A definitions or worker FIFO entries were modified.

### Full-corpus application-context result (canonical snapshot including exact existing ROM-code links)

Pinned inputs:
- EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_family_index.json: 55,022,612 bytes; SHA-256 09f57183786eef9077704e71169edccf42d8569fec0c6fc77d9f8a3c7ccde1eb.
- EVIDENCE/NISSAN_ROM_VEHICLE_CATALOG_2026-11-27.tsv: 424,306 bytes; SHA-256 6cd8bb07ccec966d843fca42f8c730792369dd7a65e5ae95f606ead93ce36ffd.
- EVIDENCE/NISSAN_ECU_FID_CATALOG_2026-11-27.tsv: 7,894 bytes; SHA-256 eaa5ff414069f511580e5b2caa28a5c07c59a04e72ecd6b00e81c8d5f3f4c09d.

Population and exact-link results:
- 11,294 decoded ROM images; 2,161 MasterROM application groups; 3,691 ROM-code rows; 2,161 vehicle catalogue rows; 43 ECU/FID rows.
- 8,879 part-number source-path occurrences; 8,791 distinct 23710 identifiers; 780 exact suffix-to-ROM-code matches (624 master-code / 156 variant-code); 8,011 without exact ROM-code match. No part-number-to-application multi-code ambiguity in this source crosswalk.
- 66 exact existing UPREV_ROM_CODE image-identifier application links; 580 FID→ECUID→ROM-code chain rows.
- 814 images have one exact application, 10 have multiple application candidates, and 10,470 have no exact application link.
- User-supplied baseline remains 8,684 / 774 / 620 / 154. Current parser yields 8,791 / 780 / 624 / 156: a difference of 107 distinct identifiers and six exact matches. It is not yet explained. WO70120 is to reconcile raw source-path population, filename/token extraction and cardinality; neither count set is silently substituted for the other.

Application relationship matrix and graph:
- 62,653 source ROM-family relationship rows retained.
- 189 rows have uniquely resolved application context at both endpoints; 169 have ambiguous endpoint candidate expansion; 62,295 have at least one unresolved application endpoint.
- 306 MasterROM application-pair matrix cells.
- Relationship-type evidence counts: 598 SHAPE_PROFILE_SIMILARITY_LEAD, 55 HIGH_STRICT_LAYOUT_OVERLAP, 53 REPEATED_EXACT_PAYLOADS_AT_SAME_ADDRESS, 45 CATALOGUE_MASTER_ROM_GROUP, 34 SAME_PRIMARY_FID_GROUP. Counts overlap across types; they are not unique-pair totals.
- Graph: 125,394 nodes; 329,438 edges; 178,036 resolved references; zero unmatched references. Deterministic graph ID 5c49aeb1dd983a45478bf7a74ac417268e2c04cc4035fa7c552e9b060e0bd919.
- Context content SHA-256 535b371031ff8d8d195861cd59e485c44e85aafb22f22f8550ad441422c25d68; output JSON SHA-256 fba827e912662f22eeb8eb24dee747cc75f2d24d8c5846f2b2f036d0c4162b92.
- Graph output SHA-256: nodes.jsonl e91e1b998941e3ebb65a3e4159994fc5b4c78df3d8dd4c5dda6020b138d353ea; edges.jsonl 42ca6bc96426c85a65b9f2f1605865bd8a421c76436d91dbf5055361a48fd5f1; unmatched_references.jsonl e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855. Manifest values were verified against the downloaded artifact.
- High unresolved endpoint coverage reflects lack of exact application links for much of the 11,294-image corpus. Do not interpret unresolved image pairs as unrelated applications or as absence of technical relationships.

### Metadata baseline and worker assignments

- WO70119 CLOSED: 11,294 images; 48 normalized model years (9 two-digit); 85 engine codes and 85 model labels; 17 conflicting year sources and 11,209 missing years. Pair endpoint engine labels: 2,864 on A / 2,028 on B; normalized years: 633 on A / 816 on B.
- WO70120 RESERVED — Worker 1 FIFO head: independently reconcile 8,684 vs 8,791 PN population and 774 vs 780 exact-match baseline, then expand sourced ECU/FID/vehicle claims. Preserve every alias, source row, ambiguity and namespace.
- WO70121 RESERVED — Worker 2 FIFO head: resolve the three existing aggregate CI failures without rolling back correct RAT_FUNC handling or blindly regenerating the golden fixture.

### Current worker queues

- Worker 1: WO70120.
- Worker 2: WO70121.
- Worker 3: empty.

### ChatGPT-owned next implementation

1. Connect the generic attach API to selected existing scanner, A2L/XML and reader-trace output formats where their exact image identity is available. Keep each tool observation unchanged apart from additive context.
2. Add workbench query/filter entry points by MasterROM_ID without changing scanner logic or source observations.
3. Work with WO70120's independent audit to reconcile the part-number population and expand OEM/public vehicle/ECM catalogue claims with exact source fields, URLs and retrieval dates.
4. Improve application coverage only through exact repository/public evidence. Do not infer application from model-name resemblance, prefix candidates or structural-family proximity.
5. Once application and technical relationships are sufficiently covered and benchmarked, feed the application matrix into Phase C recognition and Phase D evolution. Keep EL19A definition work independent.

### Publication/readback baseline

- Application-context implementation files, tests, graph extensions, typed provider, workflow, CLI and model contract are published on main and individually read back. Principal paths: lib/romtool/application_context.py; lib/romtool/evidence/masterrom_provider.py; lib/romtool/evidence/provider.py; lib/romtool/evidence/__init__.py; lib/romtool/__init__.py; lib/romtool/evidence_graph.py; tools/masterrom_application_context.py; tests/test_masterrom_application_context.py; tests/test_masterrom_provider.py; .github/workflows/sh7058-scanner-tests.yml; CONTROL/MASTERROM_APPLICATION_CONTEXT_MODEL.md.
- Latest main before this plan update: 447b761760cb342549683dab8105ab5020a96298.
- Integration gate was re-read as UNLOCKED before this checkpoint update. Read back the updated plan and worker queue after publication.

