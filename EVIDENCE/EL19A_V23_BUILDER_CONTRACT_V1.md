# EL19A V23 Definition Builder Contract — Draft V1 (promotion gates blocked)

**Work order:** WO90306  
**Status:** Draft specification; not acceptance-complete  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH705822N  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Output boundary:** staging only; never write to `CALIBRATIONS/`.

## 1. Gate status — do not finalize promotion/rejection policy yet

The actual V22 XML, manifest and reader-source JSON exist on `main`. Direct inspection confirms the XML contains 374 top-level table roots. The manifest pins the target ROM hash. The V22 reader-source JSON declares schema `sh705x-tunable-v22-reader-source-v1`.

However, the corrected V2 inventory/reconciliation outputs required by WO90311 are not all present under their required names:
- `EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv` — NOT FOUND.
- `EVIDENCE/EL19A_DIRECT_READ_V22_RECONCILIATION_V2.tsv` — NOT FOUND.
- The available Phase B–E report/manifest refer to `EL19A_DIRECT_READ_V22_ACTUAL_RECONCILIATION_V1.tsv` and a 2,739-row input, not the required original 2,066-candidate reconciliation.
- The V2 release-pin report still records Phase A as PARTIAL_BLOCKED / V22 not found, despite later closeout text saying the V22 baseline was found.
- Axis counts are inconsistent across artifacts: 384 XML child-axis declarations in the V22 closeout, 152 axes in the direct-read summary / CFG loader path, and a 434-axis M4R master-tree inventory. These are not interchangeable counts.

Therefore this document defines the producer map, normalized record shape, provenance contract and staging outputs, but **does not freeze final promotion thresholds, final rejection rules, or a production-ready V23 builder contract**. Do not let WO90307 implement the builder until WO90311's missing/corrected V2 artifacts and axis-count reconciliation are supplied.

## 2. Producer schema map

| Producer | Current source shape | Useful fields | Limitations / treatment |
|---|---|---|---|
| Target ROM identity | V22 manifest JSON + target ROM | target SHA-256, size, FID, processor, endian | Mandatory identity pin; no fallback ROM |
| V22 definition | RomRaider XML | top-level table roots, nested X/Y axes, storage address/type/endian/dimensions/scalings | Baseline membership must come from corrected V2 inventory, not ad-hoc Release 1/V7 joins |
| V22 reader source | `sh705x-tunable-v22-reader-source-v1` JSON | normalized_observations, reader_id, call_pc, helper, axis addresses/order, basis | Inherited V21 observations and appended V22 observations must retain source provenance |
| Context-aware scan catalogue | `catalogue.json` | candidates, axes, observations, helpers, implicit_grids, leads, target_identity, manifest | Static register windows are candidates; do not infer full CFG/dataflow from them |
| Evidence dossier | `evidence_dossier.json` | candidate_evidence, conflicts, corpus_lead_reconciliation, sources, stages, warnings, unresolved_observations | Donor policy and per-row proof flags must be retained |
| Scan export | `scan_export.json` | calls, helpers, tables, layout, xml_comparison | Per-call evidence; helper/call relationships may be partial |
| Direct-read reconciliation | TSV, columns include address, classification, evidence_class, in_v22_root, in_v22_axis, v22_name/type, alias_overlap | Direct-read candidate membership and alias relationships | Current V1 output uses 2,739 rows; original 2,066-candidate reconciliation still needs separate reconciliation |
| CFG address reconciliation | TSV: address, classification, root/axis flags, V22 membership, V22 object identity, helper, call PC, dimensions, element type | Per-address target CFG join | Do not conflate unique addresses with call events |
| CFG query/context sweep | TSV: addr_type, address, call_pc, helper, helper_kind, dimensions, element type, axis addresses | Query/call candidate context | Query source, signedness, sink and semantic interpretation require separate target proof |
| Corpus payload join | 292-row TSV: role, address, byte extent, source metadata, payload SHA-256, join status/targets, evidence flags | Exact target payload/extent corroboration and exception handling | Every donor row remains donor evidence; is_target_proof=false |
| M4R absence quarantine | 109-row TSV | M4R root geometry, target raw diversity, evidence tier, Findings, weak donor leads | Relational leads only; M4R semantics cannot set target proof |

### Minimum input set for any future builder run

Required:
1. Exact target ROM with the V22 manifest SHA-256.
2. Actual V22 XML and its manifest.
3. V22 reader-source JSON.
4. Corrected V2 root/axis inventory and V2 direct-read reconciliation.
5. Corrected V2 CFG address/query/sink reconciliation outputs.
6. Scanner catalogue, dossier and scan export, each with a run manifest and source hashes.

Optional:
- M4R A2L/master-tree records, V6/CF48D anchors, Juke/EL13A/8W83B and wider corpus payload joins.
- Optional sources may add donor correlations, but cannot satisfy target-proof fields.

If a required source is missing, mismatched, stale, or unpinned, the run must stop before emitting an ordinary tunable object. Do not substitute Release 1, V7, V21, a prior scan, or the M4R master tree for the corrected V22 inventory.

## 3. Normalized candidate record

The accompanying JSON Schema is the normative structural shape for a V23 staging candidate.

### Identity and extent
A candidate is keyed by:
- target ROM SHA-256;
- address space (file_offset / rom_ea / ram_ea kept distinct);
- start address;
- exact byte extent;
- object role (table_root / axis / scalar / packed_subrange / unresolved_span).

The normalized record stores storage type, signedness, endian, element width, dimensions, byte length, exclusive end, bounds status and payload hash when available. Never merge objects on name, shape or address alone. Same-address geometry conflicts and overlaps are explicit relationships, not silent merges.

### Axes
Each axis link records:
- X/Y role;
- axis address and extent;
- storage type, endian and point count;
- static ROM / dynamic RAM / implicit-grid / unresolved source class;
- source reader/call PC and query evidence;
- confidence and provenance references.

A 2D implementation with a sample-index grid is not silently converted into a physical axis. Dynamic RAM axes retain their RAM address and writer/snapshot lineage separately from ROM addresses.

### Query and sink context
Query evidence is an array of call events, not one flattened per-table string. Each event records:
- helper and call PC;
- caller/function-boundary method and confidence;
- query source RAM address and width;
- signedness;
- arithmetic transformations and selector/gate conditions;
- axis arguments;
- immediate result destination;
- downstream consumers and sink status.

Preserve multiple callsites, branch-specific pointer alternatives, delay-slot effects, and unresolved call events. A helper call alone does not prove a physical meaning.

### Donor matches
Every donor relationship is an independent record with:
- donor image/document identity and exact source hash;
- FID/ECU/processor/application identity where known;
- symbol/name and donor address;
- payload hash and byte length, if directly available;
- geometry/representation comparison;
- match class (exact_payload_and_extent / geometry_only / address_only / symbol_only / unresolved);
- evidence class donor;
- `is_target_proof=false`;
- `semantic_equivalence_asserted=false`;
- physical-unit promotion false unless separately target-proven.

M4R is the preferred relational donor family in general. V6 is the required anchor source when specifically anchoring CF48D XML definitions. Neither preference changes the donor proof boundary.

## 4. Evidence classes and non-negotiable invariants

The schema supports these classes:
- `target_verified`: direct target-side evidence with exact target identity, extent, and the relevant reader/query/consumer proof.
- `sh7058_consensus_provisional`: multiple independent SH7058-native signals agree; remains provisional and `is_target_proof=false` unless target execution proof exists.
- `structural_raw_discovery`: target extent/geometry/reader structure established, but semantics or units unresolved.
- `constant_payload_candidate`: measured target payload is constant/flat over a defined extent. This is a payload property only, not proof of unused/non-tunable behavior.
- `unresolved`: missing extent, conflicting geometry, unresolved reader/query, or inadequate provenance.

Hard invariants that may be implemented now:
1. Donor-only evidence never sets `is_target_proof=true`.
2. Donor names, units, COMPU_METHODs and semantics are never copied into target fields solely by shape/address similarity.
3. `NOT_PROVEN` or out-of-bounds extents cannot become ordinary tunable tables.
4. Address-only joins never become exact-payload matches.
5. A constant payload does not automatically become `NON_TUNABLE` or `UNUSED`; consumer/control-flow evidence is required.
6. Physical units/conversions require target-side arithmetic and source evidence.
7. A target candidate with unresolved query, branch, axis or sink context remains raw/provisional.
8. All sources, row IDs, call PCs and hashes are retained in provenance.

**Final promotion/rejection thresholds remain BLOCKED** until the corrected V2 inventory and reconciliations are published and their counts/identity are reconciled. The above are safety invariants, not a substitute for the missing final gate.

## 5. Deterministic staging outputs

A future implementation should write only under a fresh run-specific directory, e.g. `out/v23_staging/<run_id>/`:

| Output | Purpose |
|---|---|
| `preview.xml` | Candidate-only RomRaider preview; not a release artifact |
| `promotion_ledger.tsv` | Every candidate considered for promotion, its gate result, and evidence references |
| `rejection_quarantine_ledger.tsv` | Every held/rejected/donor-only/constant/unresolved candidate and reason |
| `candidate_records.jsonl` | Normalized one-record-per-candidate data |
| `build_manifest.json` | Target identity, baseline hashes, producer hashes, code hash, command line, counts, outputs and deterministic run ID |

Requirements:
- No writes to `CALIBRATIONS/`.
- No mutation of V22 or historical XML.
- Stable sort by address space, numeric address, role and extent.
- Stable IDs derived from target SHA + address space + address + extent + role.
- Hash every input and output; record both Git blob SHA-1 and file SHA-256 as different fields.
- Record skipped/invalid rows and reasons; never silently drop candidates.
- Re-running with identical inputs and code must produce byte-identical outputs, excluding timestamps from deterministic payloads or storing timestamps outside the hashed deterministic manifest.
- The preview XML must carry an unmistakable staging identifier and must not be described as tune-ready.

## 6. Unresolved prerequisites before WO90307

1. Publish the actual corrected V2 root/axis inventory at the required path.
2. Publish the corrected V2 direct-read reconciliation that explicitly reconciles the original 2,066-candidate dataset with the later 2,739-candidate dataset.
3. Resolve the 152-vs-384 axis count discrepancy by defining the counting convention and reporting both only if they represent different populations.
4. Resolve the conflict between the WO90311 Phase A PARTIAL_BLOCKED pin artifact and the later COMPLETE execution summary.
5. Reconcile WO90311's hash labels and source identities before treating the V2 package as immutable.

Until these are resolved, V23 can be specified structurally but must not be implemented as an auto-promoting builder.

## 7. Source files reviewed

- `CONTROL/WO90306.md`, `CONTROL/WO90311.md`, `CONTROL/WO90296.md`, `CONTROL/WO90298.md`, `CONTROL/WO90300.md`.
- `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml`, `EL19A_SH7058_tunable_v22_manifest.json`, `EL19A_SH7058_tunable_v22_reader_source.json`.
- `EVIDENCE/EL19A_V22_RELEASE_PIN_V2.md` and companion manifest.
- `EVIDENCE/EL19A_WO90311_PHASE_B_E_RECONCILIATION_V1.md` and companion manifest.
- `EVIDENCE/EL19A_DIRECT_READ_V22_ACTUAL_RECONCILIATION_V1.tsv` and summary.
- `EVIDENCE/EL19A_CFG_1074_CONTEXT_SWEEP_V2_ACTUAL_V22.tsv`.
- `EVIDENCE/EL19A_CFG_V22_ACTUAL_ADDRESS_RECONCILIATION_V1.tsv`.
- `EVIDENCE/EL19A_CFG_CANDIDATE_QUARANTINE_V2_ACTUAL_V22.tsv`.
- `EVIDENCE/EL19A_V22_NAMED_AXIS_AUDIT_V1.tsv` and report.
- `EVIDENCE/EL19A_CORPUS_LEADS_SCANNER_JOIN_V2.tsv`.
- `EVIDENCE/EL19A_M4R_V22_ABSENT_QUARANTINE_V1.tsv`.

## 8. Status and stop boundary

This is a draft producer/schema/staging contract. It does not authorize builder implementation, XML generation, promotion, rejection or release. WO90306 remains IN_PROGRESS pending the corrected V2 artifacts and axis-count reconciliation. WO90307 must remain blocked until WO90306 is acceptance-complete.

