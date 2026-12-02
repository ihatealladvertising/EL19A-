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

**Checkpoint date:** 2026-12-02 (Montevideo local date)  
**Checkpoint base main HEAD:** `dbdb94d75dd76e53768cf9d7117ff1b29c630b3f`.  
**Current phase:** **Phase B — deterministic table-evidence assembly, with application context already implemented.** The MasterROM application-context graph/provider is published. The first table-candidate matcher is now implemented and CI-wired; the first production cohort run and model-level lineage graph remain outstanding.

### Completed foundations — do not repeat

- Phase A contract/source map: WO70108 and WO70109 CLOSED. Reuse `CONTROL/SH705X_CALIBRATION_INTELLIGENCE_MODEL.md` and `CONTROL/CROSS_ROM_CALIBRATION_SOURCE_MAP.tsv`.
- MasterROM application context: `lib/romtool/application_context.py`, typed provider, graph projection, exact-image observation attachment and CLI are implemented and published. MasterROM application membership is application context, not firmware or calibration equivalence.
- Exact 23710 part-number join: WO70120 CLOSED. Use the 2026-12-02 join report and current family index; do not repeat the 8,684/8,791 population investigation.
- MR18 function lineage: WO70100 CLOSED. It establishes a strong EL19A↔EL13A function-lineage lead and moderate EL19A↔8W83B / EL13A↔8W83B leads, not table-instance lineage.
- Canonical source population: S10 full-geometry objects = 155,276 rows / 541 images, SHA-256 `3ae7d3c7414b17ac43953ca7d44e0edfea32bfc8b9bc2c8f60274518c14c6623`. S11 XML crosswalk = 431,940 declaration/disposition rows / 319 documents, SHA-256 `071161397ee70478dbfa8f0e89b0153f54c2a9371abadab7fc88f897c346cdbf`. These are different denominators; do not add them or call crosswalk rows unique placements.
- The existing image-pair family relationship table is still structural/application evidence only. Candidate components are not engine families.

### ChatGPT-owned implementation increment — table candidate matcher

Published on `main`:

- `lib/romtool/calibration_lineage.py` — deterministic cohort-scoped table-pair candidate builder. It reads the existing full-geometry TSV.GZ and verifies its compressed SHA-256 before parsing.
- `tools/nissan_calibration_lineage.py` — CLI requiring an explicit cohort JSON; no implicit full-corpus run.
- `tests/test_calibration_lineage.py` — six synthetic regression cases.
- `.github/workflows/sh7058-scanner-tests.yml` — compile and synthetic-test wiring.

The matcher emits three distinct evidence classes:
1. Exact payload + compatible geometry.
2. Exact payload with geometry/representation conflict.
3. Same address + same storage geometry but changed payload (low-confidence candidate only).

Every pair remains a `hypothesis`; exact payload does not prove common role, and address/shape alone do not prove lineage. Duplicate source rows are preserved, same-ROM observations are never cross-linked, requested cohort images with no full-geometry rows are explicitly listed, and the summary explicitly records that semantic equivalence is not asserted. Pair outputs retain both source observations' addresses, extents, dimensions, storage type, byte order, axis-storage hints, conflict flags, source class and component ID.

**Validation status:** seven synthetic unit tests passed in the isolated implementation harness during this session. The files and CI wiring were fetched back from remote `main`. A full repository CI result and a production cohort run are **not yet claimed**.

**Important model boundary:** the full-geometry source rows do not themselves carry a proven address-domain/translation field. Do not instantiate v1.1 `calibration_instances` with a guessed `rom_ea` or `file_offset`. The current matcher intentionally emits source-row candidate observations only. Resolve address-domain provenance before adding canonical instance nodes to the v1.0 evidence graph.

### Current worker assignments

The live register assigns one independent bounded task to each available lane:

- WO70122 — Worker 1: exact MR18 image-to-full-geometry cohort join, source-backed metadata and first bounded matcher run if at least two cohort members have full-geometry rows.
- WO70123 — Worker 2: XML/A2L document-source independence audit; prevent inherited/copied definitions from being counted as independent evidence.
- WO70124 — Worker 3: select a provenance-clean multi-year engine/model cohort for Phase D using exact image identity and per-image table availability.

All three WOs are RESERVED and have no hard dependencies. Their results are inputs to ChatGPT's central integration; closing a child WO does not close Phase B, C or D.

### Publication and readback pins

- Matcher module: commit `540579de460c7c982bddd3d9c178cda2f652daf4`; blob `01b901af7d05653a19cd0394d16f3dafa02f699d`.
- Synthetic tests: commit `dbdb94d75dd76e53768cf9d7117ff1b29c630b3f`; blob `4474001813d06373856095f9718ff70ac4b07015`.
- CLI: commit `7cb78c2ca642bd6c66947ceb89dc4f01fa60eee0`; blob `a41523c662459bbef9d40e86ea824495f09c7216`.
- CI workflow: commit `c5b72f1cc901ab83730c6afc7be69d6620d81570`; blob `5e0560235a29026e1e15395760d117197f95c5da`.
- Worker reports: WO70122 blob `46cbb1c46a4cc11153fbecb7eae294760a84f2bf`; WO70123 blob `14273a94a1d00b3336feb775bfbb94621101ca0c`; WO70124 blob `e082a2760e6b20dfc1235dd2fc4aff7b95c44da7`.
- Live register assignment: commit `83ffe60ad945916a539ef560780815d810c1c5a5`; blob `e3179c1ecccced2b7cb27c69983e20e17c87353e`.
- Current checkpoint plan readback before this update: blob `a173b2ee88585138a34822d8d23e438fb1fbb3b8`. The integration gate was read as UNLOCKED; no publication lock is held. Combined status for the matcher code commit returned no status records, so CI completion remains unverified.

### Remaining implementation path

1. Reconcile WO70122/23/24 outputs against the source rows and hashes; do not accept aggregate counts without denominator reconciliation.
2. Extend the matcher to join exact per-image application metadata and produce the first engine/year/transmission comparison matrix, preserving raw year strings, metadata basis, ambiguity and missingness.
3. Integrate table candidates into the additive v1.1 evidence graph only after instance identity and address-domain provenance are explicit. Preserve v1.0 object IDs and all duplicate/conflicting observations.
4. Implement controlled evolution events: payload-only, axis-only, geometry/representation, relocation, conversion, reader/query, consumer, code-generation, metadata-only, patch/tune and unresolved. Year correlation is not chronology or causation.
5. Validate with negative controls, source-independence accounting and whole-ROM/family holdouts. Keep donor metadata separate from EL19A target proof.
6. Keep EL19A's independent definition-release path moving; this programme does not gate it.

**Next ChatGPT action:** after the worker cohort/source-independence outputs are published, inspect the actual table pairs and metadata joins, then implement the metadata-aware pair matrix and first evolution-event generator. Do not commission another broad inventory or rescan.

