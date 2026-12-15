# EL19A V23 Definition Builder Contract — V1 (WO90311 Gate Satisfied)

**Work order:** WO90306  
**Status:** Specification complete (`WO90311` CLOSED 2026-12-15; authorizes `WO90307` normalizer/ledger implementation only)  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH705822N  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Output boundary:** staging only; never write to `CALIBRATIONS/`.

## 1. Gate status — WO90311 prerequisite satisfied

All required `WO90311` corrected V22 baseline pins and reconciliations are now published and verified (`CONTROL/WO90311.md` CLOSED 2026-12-15):
- `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml`: SHA-256 `82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553` (`374` roots, `384` child axes).
- `CALIBRATIONS/EL19A_SH7058_tunable_v22_manifest.json`: SHA-256 `d6655c8344ac820fc8859de0777b0f3164b135868cf9f350511ce50ecfb089f4`.
- `CALIBRATIONS/EL19A_SH7058_tunable_v22_reader_source.json`: SHA-256 `e307fa1e9b1d9997243ce1d86255099ec4e01ce88baf497a7211eebe0a572728` (`sh705x-tunable-v22-reader-source-v1`).
- `EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv`: SHA-256 `33c5cd1a27dace7e1013024801c396ca353b66c6e4e7c33725031fef7eb5852d` (`758` rows = `374` roots + `384` direct child-axis elements: `47` `X Axis`, `156` `Y Axis`, `3` `Static X Axis`, `178` `Static Y Axis`; `203` addressed dynamic child axes, `181` `static_inline`). The historical `152` loader figure is preserved as legacy metadata only and is not substituted for `156` or `384`.
- Direct-reader baseline (`EVIDENCE/EL19A_WO90311_DIRECT_READER_REGENERATION_V1.md`): reproducible replacement population is `2,072` grouped candidates (`2,070` unique bases: `55` root numeric / `2` axis numeric / `17` alias overlap / `1,998` not represented). The historical `2,066`-row raw artifact remains `UNRECOVERABLE_MISSING_ARTIFACT` and must never be conflated with either the `2,072` direct-reader set or the separate `2,739` `scalar_candidates` set (`77` root / `1` axis / `14` alias / `2,647` not represented).
- CFG baseline (`EVIDENCE/EL19A_CFG_V22_ROLE_AUDIT_V2.json` and `EVIDENCE/EL19A_CFG_CANDIDATE_SCREENING_V2.tsv`): `589` observations covering `425` unique addresses (`289` `ROOT_MATCH`, `134` `AXIS_MATCH`, `1` `ROOT_ABSENT` at `0x0DAB6`, `1` `HOLD` at `0x0D8D6`), with both absent addresses retaining `candidate_table_status=NOT_ESTABLISHED` and `semantic_disposition=UNRESOLVED`.

Accordingly, this contract now freezes the final structural normalization, safety invariants, and promotion/rejection gates below, authorizing **only** `WO90307` (minimal candidate normalizer + ledger writer) and `WO90308` (safety/determinism unit tests). RomRaider preview XML serialization remains reserved for `WO90309` and independent audit for `WO90310`.

## 2. Producer schema map

| Producer | Current source shape | Useful fields | Limitations / treatment |
|---|---|---|---|
| Target ROM identity | V22 manifest JSON + target ROM | target SHA-256, size, FID, processor, endian | Mandatory identity pin; no fallback ROM |
| V22 definition & inventory | `EL19A_SH7058_tunable_v22.xml` + `EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv` | `758` rows (`374` roots, `384` child axes), `address_space`, dimensions, storage type, endian, scalings | Baseline membership must come from `EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv`, never ad-hoc Release 1/V7 joins |
| V22 reader source | `sh705x-tunable-v22-reader-source-v1` JSON | `normalized_observations`, `reader_id`, `call_pc`, `helper`, axis addresses/order, `basis` | Inherited V21 observations and appended V22 observations must retain source provenance |
| Context-aware scan catalogue | `catalogue.json` (`sh705x_discovery_v2.py` or `context_aware_scantool.py`) | `candidates` (`293`/`376`), `scalar_candidates` (`2,739`), `axes`, `observations`, `helpers`, `implicit_grids`, `target_identity`, `manifest` | Static register windows are candidates; do not infer full CFG/dataflow from them |
| Evidence dossier | `evidence_dossier.json` (`context_aware_scantool.py`) | `candidate_evidence`, `conflicts`, `corpus_lead_reconciliation`, `reader_trace_reconciliation`, `direct_reader_audit`, `warnings` | Donor policy and per-row proof flags must be retained (`is_target_proof=false`) |
| Scan export | `scan_export.json` (`context_aware_scantool.py`) | `calls`, `helpers`, `tables`, `layout`, `xml_comparison` | Per-call evidence; helper/call relationships may be partial |
| Direct-reader discovery & reconciliation | `EL19A_DIRECT_ROM_READ_DISCOVERY_V1.json` + `direct_reader_v22_reconciliation.tsv` (`el19a-direct-reader-v22-numeric-reconciliation-v1`) | `2,072` candidate rows (`2,070` unique bases), `discovery_class`, `width`, `resolved_read_count`, `classification`, `coordinate_join_status` | `coordinate_join_status=NUMERIC_ONLY_UNVERIFIED`; `extent_status=NOT_PROVEN`; keep `0x12E38`/`0x12E44` multi-width rows distinct; do not conflate with `2,739` scalars |
| Scalar reconciliation | `scalar_v22_reconciliation.tsv` / `EL19A_DIRECT_READ_V22_ACTUAL_RECONCILIATION_V1.tsv` | `2,739` rows, `classification` (`77` root / `1` axis / `14` alias / `2,647` absent), `ref_count` | Distinct population from direct-reader (`2,072`); `NOT_REPRESENTED` is not proof of code constant |
| CFG address reconciliation | `EL19A_CFG_V22_ACTUAL_ADDRESS_RECONCILIATION_V1.tsv` + `EL19A_CFG_CANDIDATE_SCREENING_V2.tsv` | `425` unique addresses (`289` root, `134` axis, `1` `ROOT_ABSENT`, `1` `HOLD`), width-aware `distinct_element_values` | Do not conflate unique addresses with `589` call rows; `0x0D8D6`/`0x0DAB6` extents remain unverified |
| CFG query/context sweep | `EL19A_CFG_1074_CONTEXT_SWEEP_V2_ACTUAL_V22.tsv` | `589` rows (`addr_type`, `address`, `call_pc`, `helper`, `helper_kind`, dimensions, element type, axis addresses) | Query source, signedness, sink and semantic interpretation require separate target proof |
| Corpus payload join | `EL19A_CORPUS_LEADS_SCANNER_JOIN_V2.tsv` (`292` rows) | role, address, byte extent, source metadata, payload SHA-256, join status/targets, evidence flags | Exact target payload/extent corroboration; every donor row retains `is_target_proof=false` |
| M4R absence quarantine | `EL19A_M4R_V22_ABSENT_QUARANTINE_V1.tsv` (`109` rows) | M4R root geometry, target raw diversity, evidence tier, `Findings`, weak donor leads | Relational leads only; M4R semantics cannot set target proof |

### Minimum input set for a V23 normalizer / builder run

Required:
1. Exact target ROM (`VERSA f501.bin`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`).
2. Actual V22 XML (`CALIBRATIONS/EL19A_SH7058_tunable_v22.xml`), manifest, reader-source JSON, and `EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv` (verified against expected SHA-256s).
3. At least one supported candidate discovery/reconciliation input with matching schema and ROM identity (e.g., `catalogue.json` / `scan_export.json` / `evidence_dossier.json`, `scalar_v22_reconciliation.tsv`, `direct_reader_v22_reconciliation.tsv`, `EL19A_CFG_V22_ACTUAL_ADDRESS_RECONCILIATION_V1.tsv`, `EL19A_CFG_1074_CONTEXT_SWEEP_V2_ACTUAL_V22.tsv`, `EL19A_CFG_CANDIDATE_SCREENING_V2.tsv`). Missing or schema-mismatched explicit inputs must fail closed.

Optional:
- M4R A2L/master-tree quarantine (`EL19A_M4R_V22_ABSENT_QUARANTINE_V1.tsv`), PID audits (`WO90302`/`WO90303`), `EL19A_CORPUS_LEADS_SCANNER_JOIN_V2.tsv`, and reader-trace JSONs (`EVIDENCE/READER_TRACE_V0_2/`).
- Optional sources may add donor correlations or target-trace attachments, but donor records can never satisfy `is_target_proof`.

If a required baseline file is missing, hash-mismatched, or fails schema validation, the run must stop cleanly (fail closed) before writing staging ledgers or preview outputs. Do not substitute Release 1, V7, V21, stale V1 baseline comparisons, or the M4R master tree for the pinned V22 inventory.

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

### Final promotion and rejection gates (`WO90311` closeout-enabled)

1. **Gate 0 — Input & Schema Integrity (Hard Stop):** Target ROM, V22 XML, V22 manifest, V22 inventory TSV, and explicit producer files must match required hashes and schemas; unknown/unsupported schemas or missing baseline inputs terminate the run with non-zero status and emit no ledgers or preview outputs.
2. **Gate 1 — V22 Immutability & Existing Coverage Preservation:** Candidates matching an existing V22 root (`374`) or addressed axis (`203` / `384`) carry explicit V22 membership provenance. Any audited V22 discrepancy (e.g., `0x0C0D6` swapped X/Y `0x0FBF0`/`0x0FB02` axis-scaling evidence vs `WO90301`) is recorded as an explicit review/conflict entry rather than silently mutating V22 or promoting unverified corrections.
3. **Gate 2 — Promotion Gate (`PROMOTION_PENDING_GATE` vs quarantine/hold):**
   A candidate may enter `PROMOTION_PENDING_GATE` (eligible for candidate table serialization in `WO90309` staging preview after `WO90307`/`WO90308`) **only** when **all** of the following hold:
   - `evidence.class == "target_verified"` and `evidence.is_target_proof == true`;
   - `object.extent.bounds_status == "IN_BOUNDS"` with proven `byte_length > 0` and non-`UNKNOWN` `geometry.object_type`;
   - `quarantine.active == false` and no active geometry/overlap conflict at the same ROM extent;
   - every linked axis has `status == "VERIFIED"` (or `source_class == "implicit_grid"` proven for that helper);
   - at least one `query_context` entry has `query_status == "TARGET_TRACED"` and `sink_status == "TRACED"` (unless documented as a verified target structural constant-consumer case).
   Promotion threshold for physical names/units (`physical_units_or_conversions_promoted == true`): additionally requires target-side scaling/conversion arithmetic and LST/trace provenance (`WO90302`/`WO90303`/`WO90232` style closure); never satisfied by donor strings or COMPU_METHODs.
4. **Gate 3 — Mandatory Hold / Quarantine / Rejection Routing (No Silent Drops):**
   - `QUARANTINED_DONOR_ONLY`: donor-only or M4R-only or cross-architecture lead (`is_target_proof == false`), including `EL19A_M4R_V22_ABSENT_QUARANTINE_V1.tsv` rows lacking target proof.
   - `HOLD_EXTENT_UNVERIFIED`: `bounds_status in ("NOT_PROVEN", "OUT_OF_BOUNDS")` (covers all `2,072` raw direct-reader bases, `0x0D8D6`, `0x0DAB6`, and `2,647` unrepresented scalars until separately closed with proven extent).
   - `HOLD_GEOMETRY_CONFLICT`: conflicting widths/extents at the same base address (e.g., `0x12E38`, `0x12E44` multi-width direct-reader candidates or `CONFLICT` bounds).
   - `HOLD_QUERY_UNRESOLVED` / `STAGING_RAW`: extent/geometry structurally proven (`IN_BOUNDS`) from SH7058-native helper calls, but caller query/sink or physical units remain unresolved.
   - `CONSTANT_PAYLOAD_REVIEW`: flat/constant payload over proven or bounded extent awaiting consumer verification; never auto-classified `NON_TUNABLE`/`UNUSED`.
   - `REJECTED_WITH_TARGET_PROOF`: permitted **only** when target control-flow/dataflow explicitly proves non-calibration use (e.g., pointer/code-constant/dead-data rejection with cited caller PC).
   - Every candidate processed must appear in **either** `promotion_ledger.tsv` (`PROMOTION_PENDING_GATE`) **or** `rejection_quarantine_ledger.tsv` (all other dispositions), so ledger totals equal normalized `candidate_records.jsonl` rows (`0` silent drops).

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

## 6. Resolution of prior WO90311 prerequisites

All five prerequisites previously listed here are now resolved (`CONTROL/WO90311.md` CLOSED 2026-12-15):
1. Corrected V2 root/axis inventory is published and CI-verified at `EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv` (`758` rows).
2. Direct-reader reconciliation is regenerated and hash-pinned (`2,072` replacement baseline in `out/el19a-repro/direct-reader/direct_reader_v22_reconciliation.tsv`; distinct `2,739` scalar reconciliation in `scalar_v22_reconciliation.tsv` / `EL19A_DIRECT_READ_V22_ACTUAL_RECONCILIATION_V1.tsv`; historical `2,066` figure formally documented as `UNRECOVERABLE_MISSING_ARTIFACT` without blocking V23 progress).
3. The `152` vs `203` vs `384` axis-count discrepancy is reconciled (`152` historical loader figure vs `203` non-static addressed X/Y children vs `384` total direct child-axis elements including `181` static axes).
4. V22 release-pin discrepancy is closed (`EL19A_V22_RELEASE_PIN_V2.md` & manifest aligned to actual V22 XML bytes).
5. `WO90311` hash labels and source identities are audited (`EL19A_WO90311_DIRECT_READER_REGENERATION_V1.md`, `EL19A_CFG_V22_ROLE_AUDIT_V2.json`, `EL19A_CFG_CANDIDATE_SCREENING_V2.tsv`).

## 7. Source files reviewed

- `CONTROL/WO90306.md`, `CONTROL/WO90311.md`, `CONTROL/WO90296.md`, `CONTROL/WO90298.md`, `CONTROL/WO90300.md`.
- `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml`, `EL19A_SH7058_tunable_v22_manifest.json`, `EL19A_SH7058_tunable_v22_reader_source.json`.
- `EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv`, `EVIDENCE/EL19A_V22_RELEASE_PIN_V2.md` and companion manifest.
- `EVIDENCE/EL19A_WO90311_DIRECT_READER_REGENERATION_V1.md`, `EVIDENCE/EL19A_WO90311_PHASE_B_E_RECONCILIATION_V1.md`.
- `EVIDENCE/EL19A_DIRECT_READ_V22_ACTUAL_RECONCILIATION_V1.tsv` and summary, `EVIDENCE/EL19A_DIRECT_READ_TRIAGE_SLICE_01_V2.tsv`.
- `EVIDENCE/EL19A_CFG_1074_CONTEXT_SWEEP_V2_ACTUAL_V22.tsv`, `EVIDENCE/EL19A_CFG_V22_ACTUAL_ADDRESS_RECONCILIATION_V1.tsv`.
- `EVIDENCE/EL19A_CFG_V22_ROLE_AUDIT_V2.json`, `EVIDENCE/EL19A_CFG_CANDIDATE_SCREENING_V2.tsv`, `EVIDENCE/EL19A_CFG_CANDIDATE_QUARANTINE_V2_ACTUAL_V22.tsv`.
- `EVIDENCE/EL19A_V22_NAMED_AXIS_AUDIT_V1.tsv` and report, `EVIDENCE/EL19A_CORPUS_LEADS_SCANNER_JOIN_V2.tsv`, `EVIDENCE/EL19A_M4R_V22_ABSENT_QUARANTINE_V1.tsv`.
- `EVIDENCE/EL19A_V23_CANDIDATE_SCHEMA_V1.json`.

## 8. Status and stop boundary

This specification is **acceptance-complete** under `WO90306`. It authorizes **`WO90307`** (minimal candidate normalizer and deterministic ledger writer) and **`WO90308`** (safety and determinism tests). RomRaider XML generation (`WO90309`) and independent preview audit (`WO90310`) remain separately gated and require staging-only paths outside `CALIBRATIONS/`.

