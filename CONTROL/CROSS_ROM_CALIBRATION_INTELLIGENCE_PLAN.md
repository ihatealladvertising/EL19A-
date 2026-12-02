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

**Interruption checkpoint:** if work stops, resume from §14 after rereading this plan, `CONTROL/active_work_orders.md`, `CONTROL/WORKER_PROTOCOL.md`, `CONTROL/INTEGRATION_STATUS.md`, the current worker WOs named in the live register, and the one currently eligible ChatGPT-owned reserve-lane WO named in §14. Phase A contract/source-map work is complete; the current phase and exact next action are recorded in §14. Do not repeat completed catalogue scans, family-index builds or cohort inventories.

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

Worker work orders remain bounded, self-contained assignments for the worker slots in `active_work_orders.md`. Use them for discrete evidence gathering, source verification, fixture preparation, independent review or a narrowly separable adapter. ChatGPT's central implementation remains its own responsibility and must still be carried through to working code, tests and acceptance.

**User-directed coordinator work-order exception (2026-12-02):** the user has explicitly asked ChatGPT to create durable work orders for its own long-running research and implementation, because large, unbroken chat investigations have repeatedly failed at the context/stream boundary. For this purpose, ChatGPT may create a *serial, coordinator-owned reserve-lane chain* using owner `chatgpt-coordinator`, following the existing `WO90007` precedent. These records are durable execution specifications and checkpoints, not a second worker queue:

- Keep them outside `CONTROL/active_work_orders.md`; that file remains the sole assignment/FIFO authority for Worker 1, Worker 2 and Worker 3.
- Run no more than one ChatGPT-owned investigation at a time. Later coordinator WOs may be recorded as BLOCKED only on concrete outputs genuinely required to start.
- Each coordinator WO must have a narrow objective, frozen input/version references, small numbered steps, exact authorized paths, deterministic checks, explicit failure/unknown dispositions, acceptance and a stop condition, plus the exact next WO.
- Preserve raw lookup attempts and source claims append-only. A failed web lookup is an explicit unresolved disposition, never permission to remove the part number or infer a fitment.
- Compile source batches separately from acquiring them. Do not mix research, provider compilation and downstream calibration interpretation in one long work order.
- Do not create coordinator dashboards, a second live register, extra worker slots or synthetic dependencies between independent Worker 1/2/3 tasks.
- The current user-directed chain is WO90008 → WO90009 → WO90010 → WO90011 → WO90012. It does not reorder, reassign or block the existing Worker 3 WO70124. WO90012 must use the actual published WO70124 cohort result; it must not recreate that work.
- A child WO closing does not close its parent phase. ChatGPT must inspect outputs and update this plan's checkpoint after each meaningful stage.

This is a user-authorized continuity mechanism for ChatGPT's work only. It does not weaken the existing worker protocol, publication gate, findings policy or the programme's requirement that ChatGPT personally implement and integrate Phases B, C and D.

## 13. Mandatory continuation and interruption procedure

At the beginning of every continuation on this programme, ChatGPT must do the following before proposing or performing work:

1. Fetch the current `main` HEAD. Do not assume the last remembered commit is still current.
2. Read `CONTROL/CHATGPT_WORKPATH_CONTROL.md`, this plan, `CONTROL/active_work_orders.md`, `CONTROL/WORKER_PROTOCOL.md` and `CONTROL/INTEGRATION_STATUS.md`.
3. Read the current Phase A/B/C/etc. worker work orders and their output artifacts, plus the current serial ChatGPT-owned reserve-lane WO from the WO90008–WO90012 chain. Confirm lifecycle and publication/readback from remote `main`; `RESERVED` means assigned and available, not necessarily completed.
4. Compare the live repository with the latest checkpoint in §14. Treat a checkpoint as a navigation aid, not authority over newer repository state.
5. Identify the current phase, its exit conditions, what has actually been delivered, the single highest-value next action, and any genuine blocker. Reuse existing outputs; do not repeat completed scans, inventories or corpus builds.
6. Continue the central implementation responsibility in §12. For the user-directed coordinator chain, execute the current smallest eligible WO; do not jump to later WOs or stop at a status report. A WO is a recovery boundary, not a substitute for ChatGPT's implementation ownership.
7. After each meaningful ChatGPT-owned implementation increment, update the relevant technical artifact and replace §14 with a new concise checkpoint. Include exact commit, changed paths, content hashes where useful, tests and outcomes, known limitations, and the next concrete action.
8. Before any publication, follow `INTEGRATION_PROCEDURE.md`. Read back each published file from remote `main`; record the resulting commit and blob identities in the checkpoint.

**Minimum restart context:** this plan, §14, the live queue, current gate, and the active work orders named in the queue. The user must not need to restate the objective, remind ChatGPT of its implementation ownership, or reconstruct what was already completed in chat.

## 14. Current resumption checkpoint

**Checkpoint date:** 2026-12-02 (Montevideo local date)  
**Verified main HEAD:** `f69f57d711849b67e5892df958eb0f5976648d34` (WO90008–WO90012 publication sequence complete; plan update now follows).  
**Current programme phase:** **Phase B — existing MasterROM application-context graph/provider is implemented; deterministic table-candidate matcher is implemented; current work is to finish reliable catalogue coverage inputs, then join verified application context to bounded table-evolution evidence.** No model-wide calibration-evolution conclusion is yet established.

### Completed foundations — do not repeat

- Phase A contract/source map: WO70108 and WO70109 CLOSED. Reuse `CONTROL/SH705X_CALIBRATION_INTELLIGENCE_MODEL.md` and `CONTROL/CROSS_ROM_CALIBRATION_SOURCE_MAP.tsv`.
- MasterROM application context: the provider, graph projection, exact-image observation attachment and CLI are implemented. Reuse `lib/romtool/application_context.py`, `lib/romtool/external_nissan_catalogue.py` and `tools/masterrom_application_context.py`. External catalogue claims are application-context evidence only. They must never create/change MasterROM membership, FID/ECUID identity, ROM-image identity or technical family relationships.
- Exact 23710 join foundation: WO70120 CLOSED. Reuse `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/ROM_IMAGE_ECU_CATALOGUE_JOIN_2026-12-02.md` (blob `b5cb06f3ec137a8933b2128fa4eec0cbd83e633a`). It verifies exact suffix-to-UpRev-code lookup and explicit MasterROM follow-through. Do not repeat its parser implementation or broad path extraction.
- The denominator issue is **not closed**: previously reported figures have different grains. The older user baseline is 8,684 distinct P/Ns / 774 exact matches / 7,910 unmatched; the current application-context model cites 8,791 / 780 / 8,011; WO70120 reports 8,876 raw path extractions, 779 matching suffix extractions, 771 deduplicated part-number-only link rows and 13 images with an additional part-number basis alongside an existing link. These are not interchangeable counts. WO90008 must recompute every grain from current hash-pinned inputs.
- Current canonical external evidence ledger before the new acquisition batches: `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_external_catalogue_claims.tsv`, 695 data claims / 696 lines including header / 710,261 bytes / blob `3f99b561a2a91c2715d8e59b819c4158df683672`. It already holds PartSouq, NissanPartsDeal and Nissan/Infiniti service-bulletin claims. Treat it as append-only; do not redo the published starter lookups or rewrite old claims.
- The current post-2000 seed report is `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/POST_2000_NISSAN_ECM_CATALOGUE_SEED_2026-12-02.md`. It records the initial PartSouq/NissanPartsDeal/bulletin cohorts and explicitly states that bulk resolution of the remaining unmatched P/Ns has not yet occurred.
- WO70122 CLOSED: exact C11 MR18 matcher pilot includes EL19A (291 rows), EL13A (291) and 8W83B (290), 872 table observations and three ROM pairs. The output contains 1,792 exact-payload/compatible-geometry observation-pair candidates, but 1,065 are uniform constant-byte; only 727 are non-uniform candidate rows. There are 1,263 uniform constant-byte representation-conflict rows and 45 same-address/geometry changed-payload rows (41 non-uniform). None are confirmed logical calibration matches. Exact metadata remains conflicted/incomplete; this pilot does not establish a multi-year history.
- WO70123 CLOSED: `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/XML_DOCUMENT_SOURCE_INDEPENDENCE_2026-12-02.md` (blob `aab3f981249f8d47de44be5b95bbe051e07fb41a`) classifies 316 indexed XML documents: 73 independent, 71 inherited_xml, 164 near_duplicate, 4 copied_a2l and 4 unknown. The audited crosswalk has no independent A2L/XML evidence for the EL19A/EL13A/8W83B/EE310 MR18 cohort. Count provenance, not copied rows, as independence.
- The matcher remains cohort-scoped and emits hypotheses, not semantics. Preserve its existing source-row evidence and address-domain caution. Do not launch a new all-541-image run.
- The canonical full-geometry base remains 155,276 observations / 541 layouts; the XML crosswalk has its own declaration/disposition denominator. Never call crosswalk rows unique placements or combine the two source populations.

### Worker lane state and WO70124 cohort — refreshed 2026-12-02

The current `CONTROL/active_work_orders.md` readback is blob `030fa14a3d2dc8d10f60ab95452346dc04eae818`; Worker 1, Worker 2 and Worker 3 FIFOs are now empty. Worker 3 completed WO70124 in commit `7d273c5bf96e60c9538cfb23908108fd9c3960e0` and removed it from its FIFO. The cohort files are published and read back:

- JSON: `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/MULTIYEAR_EVOLUTION_COHORT_2026-12-02.json`, blob `8a9a15a1fa183f9fd818c6cd6a774f34ad5c1a94`, 73,200 bytes.
- Report: `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/MULTIYEAR_EVOLUTION_COHORT_2026-12-02.md`, blob `3b9fe1a14ad2fce43b9f1741f3b5082b4810d64a`.

**Primary: G35 / VQ35DE.** Nine FULL_GEOMETRY image records, nine distinct decoded ROM hashes, three clean normalized model years (2003, 2004, 2006), and AT/MT transmissions. Five independent XML/A2L documents (CE806, CE810, CE811, CF000, CF42C) are attached as independent source references. Only four of the nine images have a conflict-free normalized year: 2003 has two ROM hashes, 2004 one and 2006 one; four other images preserve conflicting raw year formats and are excluded from normalized-year counts.

**Fallback: 350Z / VQ35DE.** Nineteen FULL_GEOMETRY images and nineteen decoded hashes, with two clean normalized years (2003 and 2006); other source year strings are conflicting. Fifteen independent XML/A2L documents include CF48D (197 indexed tables) and CF43D (163).

The selection does **not** prove chronology or calibration evolution; no matcher was run. Only 73 of 541 full-geometry images have an exact application link, and the 771 part-number-derived links remain SUMMARY_ONLY (zero are exact-link full-geometry images). Preserve these limitations in Phase D. WO70124's cohort dependency for WO90012 is now satisfied; WO90011's current provider build/test remains the only coordinator-chain prerequisite.

### ChatGPT-owned modular work orders

These files were created on `main` and individually fetched back successfully. They are intentionally outside the three worker FIFOs; `active_work_orders.md` was not changed.

| WO | State | Purpose | Start condition / output |
|---|---|---|---|
| [WO90008](WO90008.md) | CLOSED — BOUNDED COMPLETE | Offline reconciliation of all 23710 source-path P/Ns and deterministic ranked batch manifest. | 8,791 unique; 780 exact code matches; 8,011 unmatched; 401 batches published/read back. |
| [WO90009](WO90009.md) | CLOSED — BOUNDED COMPLETE / PAGE_UNAVAILABLE | PartSouq exact lookup attempts for batch 0001. | All 20 targets attempted; direct result pages inaccessible; zero positive claims; no fitment-negative inference. |
| [WO90010](WO90010.md) | CLOSED — BOUNDED COMPLETE / PAGE_UNAVAILABLE | NissanPartsDeal exact lookup attempts for the same batch. | Same 20 frozen targets; 20 explicit unavailable outcomes; zero direct-fitment or supersession claims. |
| [WO90011](WO90011.md) | BLOCKED — current coordinator task | Validate the unchanged 695-row ledger and rebuild/test the current MasterROM application-context provider. | Inputs and batch outcomes reconciled; current build/test cannot be executed or read back in the present runtime. |
| [WO90012](WO90012.md) | BLOCKED — WO70124 complete; waiting only on WO90011 | ChatGPT-owned application-aware matcher/matrix and first evolution-event integration on the selected cohort. | The G35/VQ35DE primary and 350Z/VQ35DE fallback cohort files are published; use them directly after the current provider build is available. |

Coordinator WO metadata uses the existing reserve-lane precedent `owner=chatgpt-coordinator`. Run only the current eligible coordinator WO; keep each lookup batch at no more than 20 unique part numbers. Later batches are a continuation of the same versioned manifest and should be added as small follow-on WOs only after batch 0001 compiles cleanly and the actual information gain is measured.

### Publication and current gate

- Original coordinator WO publication commits: WO90008 `6ef2ace223e1ac323249c41f96d9de86c9afa044`; WO90009 `7e40bdb0c584ee2640987afb48faad741c3e7fbf`; WO90010 `e25222d5ed9efaf2210fad19870ce0e09b52a387`; WO90011 `9a0304e7e03d6b4affc0ab282b05ae22feda2791`; WO90012 `f69f57d711849b67e5892df958eb0f5976648d34`.
- WO90008 closeout commit `a75202aad6fe28d9f6152648554b4fc2bb31e584`, report blob `b197df4bbb07ec8e01dafe22b5094f410ab365d7`.
- WO90009 PartSouq bounded attempt close commit `50152d4af1fa4ff7438fa5b21b476f561f96b648`, WO blob `03f40c51ed13f7199a8afb8aef46a9bf7bcf5170`. Attempt output: 20 rows, all `PAGE_UNAVAILABLE`; claims output has 0 positive rows. Attempts blob `cbfa9c340ee5fc0ed5b4c05ae9ab425b755edab2`; claims blob `8a77077876153273752c5609e76de07ff32ecb42`; source report blob `6f038112bc65639715d2e1f98191967232eab8a5`.
- WO90010 close commit `1e60cb7060ccd460de6919d09964bfa5e6362b39`, report blob `f1750358aa81e0583c593d0448c8668cfaa8bb65`. NPD claims blob `8a77077876153273752c5609e76de07ff32ecb42`; attempts blob `b1f91c76d69c4cac450d4ff78814a6868ad37870`; source note blob `3a87fd0ed03ee49125bf11603ca64c72e34b0cc2`. Its 20 attempts are all `PAGE_UNAVAILABLE`; zero positive claims.
- WO90011 partial checkpoint commit `fcc725e6d0341b786b31fc6b53bed5f501bd9495`, WO blob `4fbf137738c4ed3f922f8a83a742e023e4a5775b`; integration report commit `0dc6b6ebf6d2bddf579ff08c64dfcc1a9a45bb12`, report blob `5504bcfa7d0ff7ba121667d6cd592b7854da926e`. New non-propagation regression test commit `8b9528a1fc7ba1f651882ce596324886a40dbc9f`, test blob `b4455d4184e843f08dd80a70e7667a15293bf00d`.
- WO90011 blocker: local shallow clone failed DNS resolution; no workflow dispatch capability; older artifact 15570994537/run 46813396244 has no external-catalogue input pin and is from head `e8754367bb6b7169a730f1ba2b10f8219db186ad`, before the current family-index change and external adapter/ledger. It is retained only as a core graph baseline, not accepted as current provider output.
- Manifest output commits/blobs: TSV `1ee14b1d0f1cf13a06cac2740074d8f373981a1d` / `b7bc84b77d0dc383f1fdc84dab9eec2e6a6dd074`; JSON `9337f059d9c33dc40868761741e9f9d65f2812dd` / `fea9e440088eb15495b80918498af886b222e9f3`; Markdown `1bfc192cd9c899e2a7f1b44d6efe290c64e60f9a` / `22d13e476502bfedc13cdd0b99ea4ea4cbb673ad`. All three outputs were fetched from remote `main`; the TSV has 8,011 unique data rows and its first 20 targets exactly match JSON batch 0001.
- Base input population: 8,791 distinct 23710 P/Ns; 780 exact UpRev matches (624 master / 156 variant); 8,011 unmatched. Current basename extraction yields 8,879 P/N/path occurrences. Of unmatched targets, 367 map to FULL_GEOMETRY images (111,288 table observations), 533 already have 534 external claim rows, and 7,478 have no exact external claim. Deterministic rebuilds matched byte-for-byte; 401 batches cover the population once, maximum 20 targets, final batch 11.
- Integration gate: `CONTROL/INTEGRATION_STATUS.md` remains **UNLOCKED** (blob `274076b952fc506294fd80832bd4aa40d316ccc2`). Worker register blob `030fa14a3d2dc8d10f60ab95452346dc04eae818` has all three queues empty after WO70124 closed. WO70124 cohort readback pins are recorded above.

### Next exact action

WO90009 and WO90010 are closed with 20 explicit `PAGE_UNAVAILABLE` outcomes each and zero positive claims; the canonical 695-row external ledger is unchanged. **WO90011 remains the blocked coordinator task**: its input/batch reconciliation report is published at `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/MasterROM_CATALOGUE_BATCH_0001_INTEGRATION_2026-12-02.md`, but a current provider build and focused test run cannot be executed/read back in this runtime. A prior CI artifact is pre-external-catalogue and pre-current-family-index and must not be called the current build. Resume WO90011 only with a Python repository runtime or a verifiable current GitHub Actions run/artifact; run `python tools/masterrom_application_context.py build` and the two focused unittest modules, then read back the current context/manifest/graph and compare identity/family invariants. A non-propagation regression is added in `tests/test_external_nissan_catalogue.py` (commit `8b9528a1fc7ba1f651882ce596324886a40dbc9f`); its CI result is not yet verified. WO70124 is now CLOSED and its G35/VQ35DE primary and 350Z/VQ35DE fallback cohort files are published. WO90012 therefore remains blocked only on WO90011; do not recreate WO70124 or start the matcher before its current provider input is verified.

