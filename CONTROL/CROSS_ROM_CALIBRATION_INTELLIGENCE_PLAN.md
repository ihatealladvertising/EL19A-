# Cross-ROM Calibration Intelligence System

**Status:** REGISTERED — ADDITIVE PROGRAMME PLAN v1.1 (ownership and continuity amendment)  
**Date:** 2026-12-01  
**Repository:** `ihatealladvertising/EL19A-` · authority branch `main`  
**Parent programme:** SH705x ROM engineering toolkit + usable EL19A RomRaider definition  
**Operational authority:** structured `CONTROL/WO*.md` records, `CONTROL/WORKER_PROTOCOL.md`, `CONTROL/INTEGRATION_STATUS.md`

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

Keep parent plan and current phase here. Keep task-specific findings and execution detail in each WO. Do not create a second queue, dashboard or coordinator ledger. `CONTROL/active_work_orders.md` is protected legacy material and is not an assignment authority. WOs in this programme reuse existing tools and indexes rather than rewriting them.

**Interruption checkpoint:** if work stops, resume from the latest checkpoint after rereading this plan, `CONTROL/WORKER_PROTOCOL.md`, `CONTROL/INTEGRATION_STATUS.md` and relevant `OPEN`/`IN_PROGRESS` WO records on current `main`. The protected `active_work_orders.md` is not a selector or assignment authority. The current independently claimable work set is recorded in §15. Do not repeat completed catalogue scans, family-index builds or cohort inventories.

## 11. Explicit exclusions

- No ROM editing, patching, checksum modification or flashing.
- No automatic transfer of donor names, units, axes, conversions or semantic labels to target ROMs.
- No replacement of the existing v1.0 model, family index, per-address catalogue, address register, Findings system, workbench or XML exporter.
- No graph database, cloud service, ML training dependency or third-party package at the start.
- No full-corpus rescan as a planning or discovery side effect.
- No delay to independently actionable EL19A definition work.


## 12. ChatGPT ownership and delivery accountability

**Role:** ChatGPT is the principal technical architect and integrator, and should implement, research, document and test as much as its available workspace/tools practically permit. It must not turn work into hand-offs merely because a local agent exists. Hand off only the individual execution tasks that genuinely require a complete local workspace or unavailable runtime/assets (for example, scanning local ROM/LST/A2L files, executing full-corpus jobs, or validating through desktop RomRaider). Local agents return reproducible execution evidence; ChatGPT reviews the result against source, acceptance criteria and main, then integrates it. A limitation on local execution does not limit remote source review, architecture, code/document edits, CI inspection or evidence reconciliation.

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

Work orders are bounded, self-contained tasks in one global `OPEN` pool. Use local-agent execution only for discrete operations that genuinely require a complete workspace, such as local ROM/LST/A2L scans, full-runtime builds or desktop RomRaider validation. ChatGPT continues practical research, architecture, source and code/document edits, CI review, work-order preparation, technical acceptance review and integration.

**User-directed flat work-order pool (2026-12-04):** All new tasks are published directly as `OPEN` work orders in `CONTROL/WO<ID>.md`. Any capable worker may claim any `OPEN` task regardless of ID namespace or historical owner. New WOs have an empty owner and `depends_on: []` unless a specific artifact is truly required before work can start. Do not create a serial coordinator chain, reserved lanes, worker FIFOs, leases, claim registry or administrative dashboard.

A claim is the WO's own lifecycle update: the worker refreshes `main`, changes the same WO to `IN_PROGRESS`, sets `owner` to its unique worker/session ID, commits and pushes normally to `main`. The task begins only after the claim is visible on `main`. The first successful fast-forward push wins. If a concurrent push is rejected, refresh `main`; when the same WO is now `IN_PROGRESS` under another owner, abandon the claim and choose another `OPEN` WO. Do not rebase a losing claim over the winning owner's assignment. `RESERVED` records are legacy and remain claimable during migration; do not create new ones. `CONTROL/active_work_orders.md` remains protected and is not a dispatch authority.

Keep each task independent where possible. The order of a roadmap is user guidance, not a synthetic `depends_on` chain. ChatGPT should continue useful work directly and create a local-agent handoff only for the bounded operation requiring the complete workspace. A completed WO does not close a broader deliverable; ChatGPT reconciles the artifacts and updates the parent roadmap.
## 13. Mandatory continuation and interruption procedure

At the beginning of every continuation on this programme, ChatGPT must do the following before proposing or performing work:

1. Fetch the current `main` HEAD. Do not assume the last remembered commit is still current.
2. Read `CONTROL/CHATGPT_WORKPATH_CONTROL.md`, this plan, `CONTROL/WORKER_PROTOCOL.md` and `CONTROL/INTEGRATION_STATUS.md`. Do not use the protected empty FIFO artifact as a work selector.
3. Read the current `OPEN` and `IN_PROGRESS` work orders relevant to the user's priorities, including any legacy `RESERVED` tasks being continued. Confirm lifecycle, source pins and publication/readback from remote `main`; do not assume that a roadmap order is a hard prerequisite.
4. Compare the live repository with the latest checkpoint in §14. Treat a checkpoint as a navigation aid, not authority over newer repository state.
5. Identify the current phase, its exit conditions, what has actually been delivered, the single highest-value next action, and any genuine blocker. Reuse existing outputs; do not repeat completed scans, inventories or corpus builds.
6. Continue the central implementation responsibility in §12: do as much as practical directly, and hand off only local-workspace-dependent execution. Do not stop at a status report when a useful implementation or source-reconciliation step is possible. A WO is a recovery boundary, not a substitute for ChatGPT's implementation ownership.
7. After each meaningful ChatGPT-owned implementation increment, update the relevant technical artifact and replace §14 with a new concise checkpoint. Include exact commit, changed paths, content hashes where useful, tests and outcomes, known limitations, and the next concrete action.
8. Before any publication, follow `INTEGRATION_PROCEDURE.md`. Read back each published file from remote `main`; record the resulting commit and blob identities in the checkpoint.

**Minimum restart context:** this plan, §14, the live queue, current gate, and the active work orders named in the queue. The user must not need to restate the objective, remind ChatGPT of its implementation ownership, or reconstruct what was already completed in chat.

## 14. Current resumption checkpoint

**Checkpoint date:** 2026-12-05 (Montevideo local date)  
**Authority branch:** main  
**Current main HEAD:** `38b292af8b83212778558b8dca8cf4bebf3f7485`  
**Integration gate:** UNLOCKED  
**Current technical phase:** Phase A accepted; Phase B adapter source/tests accepted; actual graph bundle publication is still pending.

### Phase A — accepted

- The additive model contract and 30-row source map are published. Model blob: `ec98c5ab690c9be05b3cacb5c6a8e8f2c804257d`; dated source-map refresh overlay: `4208634477d3501ec14ab3dd175ba4470ec6261e`.
- The model retains five entity types and five top-level entity arrays. Instance identity is a stable ROM/address-domain/address/extent/geometry/payload locator; mutable resolution/evidence/status is excluded. Concept-instance relations are many-to-many. Evidence links use v1.0 `ev_id` and carry source-independence metadata per link.
- The source map is a 30-row inventory snapshot with exact pins, grain, join classification, evidence class, coverage and cannot-prove boundaries. It is not a live path authority; use the dated refresh overlay for changed sources.

### Phase B — deterministic adapter implemented; output package pending

Use the existing WO90015 evidence package only. Do not rerun scans or regenerate candidate populations.

| Input | Git blob SHA-1 | Records / use |
|---|---|---|
| `EVIDENCE/wo90015/NONUNIFORM_CANDIDATE_EVIDENCE_JOIN_2026-12-04.tsv` | `82260f6be1ab3200f87fb40327099fcf8440b371` | 1,471 candidate pair rows |
| `EVIDENCE/wo90015/NONUNIFORM_CANDIDATE_ENDPOINT_EVIDENCE_2026-12-04.tsv` | `6193cb7d7839192486cf71fcb7cbe0750dd6621c` | 1,091 distinct observations |
| `EVIDENCE/wo90015/NONUNIFORM_CANDIDATE_XML_DECLARATION_LINKS_2026-12-04.tsv` | `87a25efa149c8a9ccf75ea51d26b3cb44438b136` | 9,517 exact XML declaration links |
| `EVIDENCE/wo90015/NONUNIFORM_CANDIDATE_EVIDENCE_SUMMARY_2026-12-04.json` | `ee101a7e10f02c19a44fc788947fb1c7cf403fc1` | Coverage, denominators and limitations |

The seven decoded images are the four G35 hashes `5de214416c9fabd9e4ec337a31607a6c7d56290db6de7a900b2f1548d1afa3f0`, `6c1fd6d397e2fc5e472920c827a4d18c04defe2476aec97b8cf3296c232d05b2`, `7d73a8d939ee5c7d6e77d07ce46cd16f3f478eeb02b94ac5af41d53eee9d75b9`, `d52a9d7d0c5e145189e2897842cb13d0a08f75ea1601b421944e95b80da14eef`; and MR18 hashes `50acb08f0e913a048d96846b0a87da633e787627b33dfea29110bd8b5d1af54a`, `b515a81f80bb32993b3ccf7376792f612fc19fec2421ac462a3eceb89ef23606`, `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

Implemented source:
- `lib/romtool/evidence_graph.py`: blob `305cdec0911f61ee6364447f4968a27caeb52496`.
- `tests/test_evidence_graph.py`: blob `45bef6dbd9f9830976f56a69d0744f902cf749de`.
- `lib/romtool/calibration_intelligence.py`: blob `b416a81a14e40a6aaf1722056c3454780d5dafac`.
- `tests/test_calibration_intelligence.py`: blob `463d26f6fff5769df6202d54c1bcb49a8194cfb7`.

The adapter validates all four Git blob pins, builds ROM-scoped instances and symmetric peer-pair candidates, preserves row multiplicity and source independence, and emits separate support/contradiction/unavailable evidence dimensions. It does not infer query/donor roles, create supported concepts/lineages/change events, or promote semantics. The pilot preserves 577 axis-storage descriptors but zero raw axis bytes, decoded axis values or axis-placement evidence.

**CI:** broad scanner/workbench run `47462252390` on `904f9012fade6b68632243882a0e3cc99f0cc508` passed; all four real-input adapter tests passed in 12.816 seconds. The output graph bundle is not yet published. WO90074 is OPEN for a local worker to execute twice, publish the bundle/manifest/graph JSONL and verify readback. WO90073 remains IN_PROGRESS until that package is integrated.

### EL19A scanner and definition track

- WO90067 CLOSED: local current-workspace validation report and machine summary are published/read back. It reports 17/17 tests, four successful run modes, 291 candidates, 377 call observations, 146 axes, 11 implicit grids, 362 resolved and 15 unresolved calls, with hash-reconciled artifacts and deterministic replay.
- WO90071 CLOSED: missing transitive-source/import failures now produce an explicit failure manifest instead of aborting before `main()`.
- WO90066/68/69 CLOSED: source audit, metadata compatibility repair and synthetic listing fixture correction.
- WO90064 CLOSED: target trace rules out the proposed EL19A MBT Flame Speed/Fresh Air Rate counterparts at the donor locations. Its 0x0AB62/0x0AB72 result is recorded in FND-000040/REC-000042.
- WO90063 CLOSED: ignition-family outputs remain raw UBYTE intermediate modifiers; no degrees conversion is proven. WO90076 is OPEN to reconcile the remaining FFFF1C79 path against the earlier FND-000003 wording.
- Current additive RomRaider definition: `CALIBRATIONS/EL19A_release1_conservative_v16.xml`, blob `4af3438b98de20148c5d3df326a815ab98d593ab`. v16 corrects the internal XMLID and stale 254-object comment; v15 and earlier releases remain preserved.
- WO90077 CLOSED: FND-000040/REC-000042 and additive v15 corrected the unsupported Fuel Cut labels on 0x0AB62/0x0AB72 while retaining both raw objects.
- WO90078 CLOSED: v16 XML identity correction and repeatable release validator published. Broad CI run `47464556918` and metadata validation `47464751595` passed. No RomRaider GUI import is claimed.
- WO90051 remains IN_PROGRESS as the parent context-aware façade deliverable. Its current-main run package is still pending WO90072.

### Current work orders — flat shared pool

| Work order | State | Executor / purpose |
|---|---|---|
| WO90051 | IN_PROGRESS | ChatGPT parent façade integration; await current-main run package |
| WO90072 | OPEN | Unclaimed local task: fresh current-main minimal EL19A façade run and five-file package |
| WO90073 | IN_PROGRESS | ChatGPT Phase B adapter; source/tests complete, output publication pending |
| WO90074 | OPEN | Unclaimed local task: execute and publish deterministic WO90015 graph bundle |
| WO90075 | OPEN | Unclaimed local task: triage the 15 unresolved Reader Trace call observations |
| WO90076 | OPEN | Unclaimed local task: reconcile FFFF1C79 with the ignition-family raw map path |

No local worker claim is currently visible for WO90072/74/75/76. These are independent OPEN tasks in the flat pool; there are no worker lanes, FIFO dispatch or artificial dependency chain. The integration gate is UNLOCKED.

**Next exact actions:** local workers may claim any OPEN workspace-intensive WO. ChatGPT continues independent source/architecture work and integrates each result when returned. Do not close WO90051 until the current-main run package is published and read back; do not close WO90073 until the actual graph bundle is published and read back.


## 15. Flat claiming and context-aware scanner continuation — 2026-12-04
## 16. User interaction, ChatGPT-led execution and agent handback — 2026-12-04

The user's normal interaction is expected to focus on the current work-order queue and overall programme progress, supplemented by outside evaluations of high-impact workpaths. ChatGPT refreshes main and reports live status/ownership when asked. When an outside evaluation arrives, ChatGPT reconciles it against current code, artifacts, findings and WOs, then updates existing tasks or creates only genuinely new, bounded tasks.

**In the absence of a new outside evaluation, ChatGPT continues useful work itself.** It selects the highest-value available work under user priorities and performs remote research, architecture, source reconciliation, code/document changes, test work that can be run, CI inspection and integration wherever practical. Browser/local-workspace limitations are scoped to the individual operation that requires the complete workspace; they do not turn ChatGPT into a passive coordinator.

**Every substantial ChatGPT increment is work-order bounded.** Reuse a matching existing WO. Otherwise create the smallest useful WO, publish it as OPEN, claim it as IN_PROGRESS with the ChatGPT executor ID, then work. Maintain exact checkpoints, source pins, changes, outputs, tests, limits and the next executable action. Do not perform substantial untracked investigations outside this recovery structure. Trivial status responses do not need their own WO.

**Local-agent handoff and ChatGPT resumption:** delegate only the exact ROM/LST/A2L/runtime/desktop operation that needs the complete local workspace. Give that operation its own bounded WO, with exact revision, inputs, authorized outputs, commands, acceptance and stop condition. The return must contain commands/working directory/exit codes, tests, input/output hashes, artifacts, warnings and unresolved issues. ChatGPT then reads the outputs, reviews provenance and technical correctness, integrates what it can, and continues the parent objective through the next ChatGPT-owned bounded increment. A worker's WO closure is not parent-objective closure. Separate source, execution and integration verification; never infer one from another.

This does not add a queue, dependency chain, manager gate or second registry. The six active continuation tasks in §15 remain independently claimable, with current ownership read from each WO on `main`. A local-agent task is not duplicated by ChatGPT while its owner is active; ChatGPT can work on a different, non-overlapping OPEN task if the user priorities warrant it.


This addendum supersedes older §12–§14 wording that described a serial ChatGPT reserve-lane chain, worker FIFO dispatch, or a requirement that ChatGPT stop at hand-off planning.

**Claim protocol:** new WOs are `OPEN` and ownerless. The first normal fast-forward claim push to `main` that changes one WO to `IN_PROGRESS` and names its owner wins. A rejected same-WO claim is abandoned after refreshing `main`. Normal task pushes are also fast-forward-only: after unrelated main movement, refresh/rebase, resolve only the affected authorized paths, rerun relevant tests and retry once. No force push, separate claim lock or claim registry.

**Current continuation set (all independently claimable; no `depends_on` chain):**
- `WO90048` — restore default-path MasterROM application-context queries and publish the default snapshot/manifest.
- `WO90049` — make the 441-object EL19A/M4R master-tree base plus existing reader overlay reproducibly generatable without changing the committed XML.
- `WO90050` — normalize existing MR18 cohort/function-lineage schemas to the lineage tool's `image_ids` interface with source provenance.
- `WO90051` — provide the thin `context_aware_scantool` façade over the existing scanner, identity, A2L/XML, MasterROM, cross-ROM and evidence modules, including one run manifest and evidence dossier.
- `WO90052` — implement generalized explainable recognition and calibration-evolution records without donor-to-target semantic promotion.
- `WO90053` — implement whole-ROM/family holdout and false-match controls plus a ranked, non-executing evidence-acquisition review loop.

These tasks are available independently. Priority labels help the user select work; they do not create execution dependencies. WO90052/53 may reuse currently executable modules and must not wait for WO90051 merely because the façade has a roadmap position.

**ChatGPT/local-agent division:** ChatGPT continues remote source inspection, research, architecture, documentation, practical code edits, CI review, work-order preparation, technical result review and integration wherever possible. A local agent receives only the specific operation requiring the complete workspace. Its handoff must return: exact main/workspace revision; commands and working directory; exit codes and test output; exact input/output paths and hashes; generated artifacts; warnings/failures; unresolved items; and one next action. State separately whether each result is source-verified, execution-verified and integration-verified.

**Current technical continuation:** WO90047 remains its own active, bounded `IN_PROGRESS` investigation unless its owner releases or closes it. The new OPEN scanner/application tasks do not supersede or duplicate its FFFFB2E2 trace scope.


### Live continuation state — refreshed 2026-12-05

The historical six-task list above is superseded by current structured WO metadata on main. Relevant current records: WO90064 is IN_PROGRESS under its existing local owner (EL19A MBT/fresh-air counterpart investigation); WO90067 is OPEN and ownerless (full-workspace scanner validation, available to any local worker); WO90051 remains IN_PROGRESS as the parent context-aware façade deliverable; WO70130 remains legacy CLAIMED under `chatgpt-coordinator` and requires checkpoint/owner recovery before any takeover. WO90066, WO90068 and WO90069 are CLOSED. WO90070 is the current ChatGPT-owned Phase A reconciliation task. The protected legacy FIFO is not used for dispatch.


### Live continuation state — refreshed after WO90067 / WO90071 (2026-12-05)

- **WO90051:** IN_PROGRESS parent façade deliverable. Source, synthetic tests, current-workspace validation and a current-main published run package are being integrated; do not close until the pinned manifest/dossier package is present and read back.
- **WO90064:** IN_PROGRESS under its existing local owner; MBT/fresh-air target counterpart investigation. Do not duplicate.
- **WO90067:** CLOSED. Full local validation report and machine-readable summary are published and read back. It reports 17/17 unit tests, four successful runs, 291 candidates / 377 observations / 146 axes / 11 implicit grids, 362 resolved / 15 unresolved calls, hash-reconciled artifacts, and content-deterministic replay. One import-time required-source failure was found and is corrected by WO90071.
- **WO90070:** CLOSED. Phase A model/source reconciliation complete.
- **WO90071:** CLOSED. Import-time missing dependency failures now produce a failure manifest; broad scanner CI and metadata validation passed.
- **WO90072:** OPEN, local workspace-intensive handoff to publish one fresh minimal EL19A run package from current main, including all five façade outputs and their verified hashes.
- **WO90073:** IN_PROGRESS, ChatGPT-owned Phase B graph adapter. It reuses the existing evidence graph core rather than creating a second graph engine.
- **WO90051 parent integration remains IN_PROGRESS;** WO90072 and WO90073 are independent child increments, not execution lanes or FIFO dependencies.


### Phase B output publication handoff

- **WO90074** is OPEN for a local worker to execute the committed adapter and publish the deterministic seven-image graph bundle and graph JSONL outputs. This is a bounded execution/publication handoff, not a worker lane or a prerequisite chain.
- The adapter implementation and four real-input tests are already on main. Scanner regression CI passed on commit `904f9012fade6b68632243882a0e3cc99f0cc508`; work-order metadata validation for the subsequent model/plan update is pending.


### Phase B implementation checkpoint — CI and source readback (2026-12-05)

- `lib/romtool/evidence_graph.py` blob `305cdec0911f61ee6364447f4968a27caeb52496`
- `tests/test_evidence_graph.py` blob `45bef6dbd9f9830976f56a69d0744f902cf749de`
- `lib/romtool/calibration_intelligence.py` blob `b416a81a14e40a6aaf1722056c3454780d5dafac`
- `tests/test_calibration_intelligence.py` blob `463d26f6fff5769df6202d54c1bcb49a8194cfb7`
- CI broad scanner/workbench workflow `47462252390`, commit `904f9012fade6b68632243882a0e3cc99f0cc508`: SUCCESS. Four real-input calibration-intelligence tests passed in 12.816 s, including pin validation, 1,471/1,091/9,517 denominators, 577/0/0/0 axis-evidence counts, all four XML independence classes, non-promotion and deterministic output hashes.
- Metadata validation `47462456381` on commit `a5d44d555f2a96399744390102b2d3f4f832bdf0`: SUCCESS.
- **WO90074** is OPEN for local execution/publication of the actual bundle and graph files; WO90073 remains IN_PROGRESS until those artifacts are read back.
- **WO90075** is OPEN for local triage of the 15 unresolved Reader Trace call observations from the current façade run. This is a separate scanner-quality task; it must not duplicate the active WO90064 MBT/fresh-air trace or closed ignition/fueling work.


### Phase B contract review and artifact replay checkpoint — 2026-12-05

The graph adapter remains the single Phase B graph engine. Directional `query_instance`/`donor_instance` references are now supported in the generic registry, and tests cover directional matched/unmatched references, many-to-many concept-instance cardinality, duplicate source rows, XML independence classes, and explicit retention of unavailable axis evidence. Broad CI on commit `9a5e77869c0c1ffcbf41ec2461b4e87e6f0725c3` passed 503 tests (2 skipped); the pinned pilot suite passed 5/5.

Two CI graph artifacts from runs `47465082274` and `47523845067` produced byte-identical six-file output sets and identical pilot/graph deterministic IDs. This is corroborating reproducibility evidence only. **WO90074 remains the authoritative local replay/publication/readback handoff** and is currently `IN_PROGRESS`; do not close WO90073 until its six repository files and exact hashes are fetched back.


### Phase B pilot closeout — 2026-12-05

**WO90073 and WO90074 are CLOSED.** The seven-image WO90015 calibration-intelligence bundle and graph are published under `EVIDENCE/calibration_intelligence/pilot_wo90015/`. Two local executions produced identical output hashes; all six files and the execution report were read back from main. Broad CI on `9a5e77869c0c1ffcbf41ec2461b4e87e6f0725c3` passed 503 tests (2 skipped), including 5/5 pinned pilot tests.

The pilot retains 1,471 unresolved symmetric peer candidates across seven images, 1,091 instances and 9,517 XML declaration links. It promotes no physical semantics and emits no concepts, lineage edges or change events. 577 axis-storage descriptors exist, but raw axis bytes, decoded knots and axis placement remain absent. The output is a deterministic structural evidence graph, not a calibration equivalence decision.

The graph files are 55.4 MB nodes and 63.9 MB edges; downstream consumers should stream JSONL rather than load the complete graph into memory by default.


### WO90051 parent façade closeout — 2026-12-05

**WO90051 is CLOSED.** WO90072 published and read back the five-file fresh EL19A minimal run package and report. The pinned run exits 0 and reproduces the 291-candidate / 377-observation / 146-axis / 11-grid / 34-helper / 377-call / 362-resolved / 15-unresolved baseline. The run manifest and evidence dossier are now directly inspectable in the repository. Import-time failure reporting is covered by WO90071. The remaining 15-call triage is separately OPEN as WO90075 and does not block the façade deliverable.


### Live work-order status after scanner and Phase B closeouts — 2026-12-05

- **CLOSED:** WO90051 façade parent; WO90072 fresh EL19A run package; WO90073 Phase B adapter/integration; WO90074 Phase B local replay/publication; WO90052 generalized recognition/evolution; WO90053 holdout/acquisition controls; WO90047 FFFFB2E2 trace; WO90063 ignition conversion trace; WO90064 MBT/fresh-air counterpart trace.
- **IN_PROGRESS:** WO90075 unresolved 15-call triage (ChatGPT-owned worker identity `chatgpt-worker-wo90075-2026-12-05`); WO90076 FFFF1C79 versus ignition-map output-path reconciliation (local worker `aistudio-sh705x-worker2-wo90076`).
- These are independent scopes. No lane/FIFO/dependency restriction is implied. WO90075 must exclude WO90063/64/65 scope overlaps; WO90076 must preserve the distinction between raw map output and downstream signed/high-byte path until the exact dataflow relation is established.


### WO90079 closeout and additive v17 handoff — 2026-12-05

Current v16 coverage is 187/291 scanner candidates. The other 104 are 102 matrix-ready RAW/PROVISIONAL candidates and two structural overlap holds. The WO65324 strict preview contains the exact 102 ready additions plus the 187 candidates already in v16, but omits 86 XML-only v16 objects. The correct successor is additive: preserve all 273 v16 objects, add 102 preview-backed candidates, keep both holds out, yielding 375 unique calibration objects.

WO90079 is CLOSED with a 291-row coverage TSV/report. **WO90080 is OPEN** for any local worker to implement and validate the additive v17 merge. No lane/FIFO restrictions apply. The 102 additions include 76 constant stock payloads and 26 non-constant payloads; constant stock data are not excluded solely for being constant. No donor semantics are transferred.


### WO90075/WO90076 integration and next bounded work — 2026-12-05

WO90075 and WO90076 are now CLOSED and their reports are read back. WO90075 enumerates all 15 unresolved calls; its four proposed scanner rules improve 11/15 classifications (two existing GBR-relative bases, five new-base call observations yielding six new addresses, two duplicates and two non-ROM statuses). Three ignition calls remain owned by WO90063; one indirect base remains a four-way runtime ambiguity. WO90081 is OPEN for a local worker to implement those narrow scanner rules and a fresh pinned scan.

WO90076 proves the two-feed FFFF1C79 writer and separates it from the WO90063 staged-byte path. WO90082 is IN_PROGRESS for the additive FND-000003/REC-000043 and conversion-trace-v2 correction. WO90080 remains OPEN for the additive v17 XML merge. No worker lanes or FIFO dependencies apply.
