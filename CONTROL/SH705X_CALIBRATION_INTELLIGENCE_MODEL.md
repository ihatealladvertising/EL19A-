# SH705x Calibration Intelligence Model — Additive Concept and Lineage Contract

**Spec:** `spec:sh705x-cal-intel-model-v1.1.0` — additive extension to `spec:sh705x-datamodel-v1.0.0`  
**Status:** DRAFT — Phase A contract, not yet implemented  
**Owner:** Worker 3 (`aistudio-sh705x-worker3`) — WO70108  
**Branch:** `main`  
**Parent plan:** `CONTROL/CROSS_ROM_CALIBRATION_INTELLIGENCE_PLAN.md`

## 1. Purpose and standing

This document is a specification task only. It adds four additive concepts to the existing
`spec:sh705x-datamodel-v1.0.0` envelope so the cross-ROM calibration-intelligence system can
represent:

- a **calibration concept** — a logical role independent of any single ROM address, payload,
  engine, year or donor symbol;
- a **calibration lineage edge** — a typed, evidence-backed relationship between instances or
  concepts;
- a **calibration change event** — an observed difference between related instances;
- a **recognition candidate** — a proposed match with separate evidence dimensions, support,
  contradiction and unavailable reasons.

No v1.0 field is renamed, removed or redefined. v1.0 consumers silently ignore the new top-level
keys (`calibration_concepts`, `calibration_lineage_edges`, `calibration_change_events`,
`recognition_candidates`), satisfying backward compatibility. No Python code, JSON Schema,
database, graph engine or network dependency is introduced by this specification.

## 2. Entities reused from v1.0 (as-is, not duplicated)

Every v1.0 identity and field is referenced by its existing ID format; none is re-specified:

| v1.0 entity | Identity format | Reused field(s) |
|---|---|---|
| ROM artifact / image | `rom:<basename>#<sha256>` | `artifact_id`, `decoded_sha256`, `container`, `source_path`, `loader`, `byte_order` |
| Address space | `ea` / `file_offset` / `ram_address` | `address_domain`, `translation_provenance`, `resolution_status` |
| Symbol | `sym:<name>#<sha256>` | `name`, `kind`, `address_ea`, `declaring_artifact`, `aliases`, `duplicate_at` |
| Calibration object | `obj:<artifact_id>#<sha256-of-extent>` | `obj_id`, `artifact_id`, `table_address`, `ea`, `storage_type`, `element_type`, `dim1`, `dim2`, `byte_extent`, `payload_sha256`, `reader_backed` |
| Axis / conversion | `conv:<obj_id>#<sha256>` | `axis`, `convert_to`, `convert_from`, `formula_text`, `interp_method`, `query_domain` |
| Reader / lookup / consumer | `call:<artifact_id>#<call_pc>` | `call_pc`, `call_form`, `helper`, `arguments`, `lookup_behavior`, `consumer`, `consumer_role` |
| Evidence | `ev:<sha256-of-source>` | `ev_id`, `source_path`, `source_hash`, `evidence_class`, `extraction_method`, `observation`, `confidence`, `status`, `links` |
| Analysis run | `run:<tool>#<version>#<input_sha256>` | `run_id`, `tool_name`, `tool_version`, `timestamp`, `input_artifacts`, `output_schema_version`, `deterministic_id`, `arguments` |

Rule: new entities never invent a replacement ID for an existing v1.0 identity. A
`CALIBRATION_CONCEPT` references instances by their existing `obj_id`, never by re-deriving an
address or payload hash.

## 3. New entity: CALIBRATION_CONCEPT

A calibration concept is a proposed logical role that may have different instances in different
ROMs. It is not an address, symbol name or payload hash. Concept identity is stable independently
of address, donor XML name, engine or year. A concept may carry several competing candidate
labels; none is promoted to target fact by donor agreement.

### 3.1 Fields

| Field | Type | Required | Description |
|---|---|---|---|
| `concept_id` | string | yes | Globally unique, format `calcon:<sha256-of-proposal-payload>`. Must not be derived only from a display name, address or donor A2L symbol. |
| `label` | string | yes | Primary human-readable label; a hypothesis, not a target fact. |
| `aliases` | string[] | no | Competing or historical names for the same concept. |
| `description` | string | no | Free-text scope of the proposed role; does not assert units or consumer. |
| `evidence_class` | enum `target`, `donor`, `cross_arch`, `heuristic` | yes | Source class of the concept proposal; donor proposals are never target proof. |
| `source_links` | object | yes | Links to WO, finding, reconciliation or scan records that proposed this concept. |
| `instances` | object[] | no | Zero or more `calibration_instance` entries linking this concept to ROM-specific instances. |
| `status` | enum `proposed`, `supported`, `conflicted`, `unresolved`, `rejected` | yes | Current evaluation status of the concept. |
| `abstention_reason` | string | no | Explicit reason when status is `unresolved` or `rejected` (e.g. insufficient target evidence). |

### 3.2 Identity rules

- `concept_id` = `sha256(canonical_json({label, aliases, description, evidence_class, source_links}))`.
- Two proposals with identical content produce the same `concept_id`; differing labels or aliases
  produce different IDs (competing concepts are preserved, not merged).
- A concept ID must not rest on absolute addresses, donor names or payload hashes alone.

### 3.3 Cardinality

- One concept may link to zero or more instances across many ROMs.
- One instance may link to zero or more concepts (many-to-many preserved).
- Competing labels for the same logical role remain separate concepts with explicit
  `status` and `abstention_reason`; no winning label is selected.

## 4. New entity: CALIBRATION_INSTANCE (links concept to instance)

A calibration instance is a ROM-specific object observed in one decoded ROM at a particular
address/extent/geometry with its own payload and source provenance. The instance entity is the
join key between a v1.0 calibration object and a `CALIBRATION_CONCEPT`.

### 4.1 Fields

| Field | Type | Required | Description |
|---|---|---|---|
| `instance_id` | string | yes | Globally unique, format `calinst:<sha256-of-instance-payload>`. |
| `obj_id` | string | yes | References the existing v1.0 `obj:<...>` calibration object identity. |
| `concept_id` | string | no | References a `calcon:<...>` concept, or absent when no concept is proposed. |
| `address_domain` | enum `file_offset`, `rom_ea`, `ram_ea` | yes | Explicit address domain; never defaulted to `rom_ea`. |
| `translation_provenance` | string | yes | How the address was derived (e.g. `helper-relative`, `scanner-offset`, `unknown`). |
| `resolution_status` | enum `resolved`, `unresolved`, `conflicting` | yes | Whether the instance has a single consistent identity. |
| `payload_sha256` | string | yes | Copied from the v1.0 object; immutable payload identity. |
| `evidence_links` | object[] | no | Links to `ev:<...>` records supporting this instance. |
| `status` | enum `observed`, `duplicate`, `conflicting`, `unresolved` | yes | Instance-level status. |

### 4.2 Identity rules

- `instance_id` = `sha256(canonical_json({obj_id, address_domain, translation_provenance, resolution_status, payload_sha256}))`.
- The same `obj_id` observed in two different ROMs produces two different `instance_id`s (ROM
  scope is part of identity through `obj_id`, which embeds `artifact_id`).
- Two records with identical instance content produce the same `instance_id`; duplicates are
  retained as separate records with the same ID, never collapsed.

### 4.3 Cardinality

- One instance belongs to exactly one ROM artifact (through `obj_id` → `artifact_id`).
- One instance links to at most one concept (`concept_id` is optional and single-valued).
- One concept links to zero or more instances.

## 5. New entity: CALIBRATION_LINEAGE_EDGE

A lineage relationship is an evidence-backed hypothesis or confirmed relationship between
instances or concepts across ROMs. Relocation, changed values or changed geometry do not
automatically break lineage; similarity alone does not prove it.

### 5.1 Fields

| Field | Type | Required | Description |
|---|---|---|---|
| `edge_id` | string | yes | Globally unique, format `caledge:<sha256-of-edge-payload>`. |
| `source` | string | yes | Source identity: `calcon:<...>`, `calinst:<...>` or `obj:<...>`. |
| `target` | string | yes | Target identity: `calcon:<...>`, `calinst:<...>` or `obj:<...>`. |
| `relationship_type` | enum `relocation`, `payload_change`, `axis_change`, `geometry_change`, `conversion_change`, `reader_change`, `consumer_change`, `code_change`, `metadata_change`, `patch_change`, `tune_change`, `unknown_change`, `candidate_match`, `alias`, `duplicate_declaration`, `negative_evidence` | yes | Typed relationship. |
| `direction` | enum `directional`, `symmetric` | yes | Whether the relationship has a defined source→target direction. |
| `status` | enum `hypothesis`, `supported`, `conflicted`, `rejected`, `unresolved` | yes | Evaluation status of the edge. |
| `evidence_links` | object[] | yes | Links to `ev:<...>` records supporting this edge; at least one required. |
| `confidence` | enum `high`, `medium`, `low`, `unknown` | yes | Confidence in the relationship. |
| `abstention_reason` | string | no | Explicit reason when status is `unresolved` or `rejected`. |

### 5.2 Identity rules

- `edge_id` = `sha256(canonical_json({source, target, relationship_type, direction, status, confidence}))`.
- Source and target are ordered for directional edges; swapping them produces a different edge ID.
- For symmetric edges, source/target ordering is canonicalized (lexicographic) so the same pair
  produces one edge ID regardless of input order.

### 5.3 Status values

| Status | Meaning |
|---|---|
| `hypothesis` | Proposed relationship, evidence not yet sufficient. |
| `supported` | At least one hash-validated evidence record supports the edge. |
| `conflicted` | Evidence supports and contradicts the edge; both preserved. |
| `rejected` | Evidence explicitly contradicts the edge; reason recorded. |
| `unresolved` | No evidence available either way; abstention reason recorded. |

## 6. New entity: CALIBRATION_CHANGE_EVENT

An observed difference between related instances (payload, axes, geometry, storage/representation,
conversion, reader/function, consumer, relocation, code, metadata, tune/patch or unresolved).

### 6.1 Fields

| Field | Type | Required | Description |
|---|---|---|---|
| `event_id` | string | yes | Globally unique, format `calevent:<sha256-of-event-payload>`. |
| `edge_id` | string | yes | References the `caledge:<...>` this event is observed on. |
| `event_type` | enum `payload_only`, `axis_only`, `geometry_representation`, `conversion_only`, `relocation`, `reader_query_change`, `consumer_change`, `code_generation`, `metadata_only`, `patch_tune`, `unresolved` | yes | Classified change type. |
| `before_instance` | string | yes | `calinst:<...>` identity of the earlier instance. |
| `after_instance` | string | yes | `calinst:<...>` identity of the later instance. |
| `description` | string | yes | Free-text description of the observed difference; no causal claim. |
| `evidence_links` | object[] | yes | Links to `ev:<...>` records documenting the change. |
| `chronology_asserted` | boolean | yes | `false` unless a cited source establishes year/ordering; year correlation is not chronology. |

### 6.2 Identity rules

- `event_id` = `sha256(canonical_json({edge_id, event_type, before_instance, after_instance, description}))`.

### 6.3 Cardinality

- One edge may have zero or more change events.
- One change event references exactly one edge and exactly two instances (before/after).
- The same before/after pair observed for different change types produces separate events.

## 7. New entity: RECOGNITION_CANDIDATE

A proposed match with separate evidence dimensions, support, contradiction and unavailable
reasons. Donor comparisons are selective and test a concrete discriminator; address matching or
donor-name agreement alone is insufficient.

### 7.1 Fields

| Field | Type | Required | Description |
|---|---|---|---|
| `candidate_id` | string | yes | Globally unique, format `calrec:<sha256-of-candidate-payload>`. |
| `query_instance` | string | yes | `calinst:<...>` identity of the instance being matched. |
| `donor_instance` | string | yes | `calinst:<...>` or `obj:<...>` identity of the candidate match. |
| `match_basis` | string | yes | Exact basis (e.g. `exact_payload`, `same_geometry`, `address_order_prior`, `donor_symbol_join`). |
| `evidence_dimensions` | object | yes | Ten separate evidence dimensions (see §8), each with `support`, `contradiction`, `unavailable` and `source_independence`. |
| `overall_rank` | string or null | no | Optional ordering for review work only; never overwrites evidence vectors or satisfies target-proof. |
| `is_target_proof` | boolean | yes | `false` unless target-side evidence establishes the match; donor matches are never target proof. |
| `status` | enum `supported`, `weakened`, `rejected`, `unresolved` | yes | Evaluation status of the candidate. |
| `abstention_reason` | string | no | Explicit reason when status is `unresolved` or `rejected`. |

### 7.2 Identity rules

- `candidate_id` = `sha256(canonical_json({query_instance, donor_instance, match_basis, evidence_dimensions}))`.
- Address matching or donor-name agreement alone produces `status: unresolved` with an explicit
  `abstention_reason`.

## 8. Evidence dimensions (kept separate, never collapsed into one score)

Each `RECOGNITION_CANDIDATE.evidence_dimensions` contains ten named dimensions. Each dimension
has three sub-fields: `support` (string[] of evidence IDs), `contradiction` (string[] of evidence
IDs) and `unavailable` (boolean with reason). No dimension is synthesized into a single
similarity score.

| # | Dimension | Source examples |
|---|---|---|
| 1 | Application / ROM identity | FID, ECUID, catalogue code, model, engine code, transmission, year with source provenance |
| 2 | Firmware lineage | Code hashes, function fingerprints, structural-family relationships, processor/layout generation |
| 3 | Structural table evidence | Helper kind, element type, signedness, dimensions, extent, axes, byte order, address mapping |
| 4 | Payload evidence | Exact bytes, exact hash, value-pattern similarity, representation-aware normalized comparisons |
| 5 | Function / neighbourhood | Matched caller/function, ordered lookup sequence, related curves/maps/scalars, table-neighbour graph |
| 6 | Reader / query | Exact call PC, path alternatives, query source/transforms, axis selection, lookup mechanics |
| 7 | RAM / consumer | Typed RAM references, staged results, downstream consumers |
| 8 | Donor metadata | A2L symbols, XML names, FUNCTION/GROUP, RECORD_LAYOUT, COMPU_METHOD/TAB/VTAB, units, declared axes |
| 9 | Target semantic evidence | What target firmware proves about role, axis domain, units, conversion |
| 10 | Variant / evolution | Controlled differences across model, year, engine, transmission, firmware, stock/tuned |

Rule: donor and target facts remain separate. Dimension 8 (donor metadata) may never populate a
target name, unit, axis or scaling (see D11 in `SH705X_ARCHITECTURE_RECONCILIATION.md`).

## 9. Evidence-independence metadata

Duplicate or near-duplicate ROMs, inherited XML and copied A2Ls cannot count as independent
votes. Each `evidence_link` carries:

| Field | Type | Description |
|---|---|---|
| `evidence_id` | string | `ev:<sha256-of-source>` reference. |
| `source_independence` | enum `independent`, `near_duplicate`, `inherited_xml`, `copied_a2l`, `unknown` | Whether this source is an independent observation. |
| `independence_reason` | string | Explanation of the independence classification. |

Rule: when computing support or contradiction for a dimension, near-duplicate sources sharing a
decoded ROM SHA-256 are counted once; inherited XML and copied A2Ls are marked
`inherited_xml` / `copied_a2l` and excluded from independence counts.

## 10. Deterministic IDs and cardinality summary

| Entity | ID format | Key components | Never derived from |
|---|---|---|---|
| CALIBRATION_CONCEPT | `calcon:<sha256>` | label, aliases, description, evidence_class, source_links | display name, address, donor symbol |
| CALIBRATION_INSTANCE | `calinst:<sha256>` | obj_id, address_domain, translation_provenance, resolution_status, payload_sha256 | mutable display name |
| CALIBRATION_LINEAGE_EDGE | `caledge:<sha256>` | source, target, relationship_type, direction, status, confidence | similarity alone |
| CALIBRATION_CHANGE_EVENT | `calevent:<sha256>` | edge_id, event_type, before_instance, after_instance, description | year ordering |
| RECOGNITION_CANDIDATE | `calrec:<sha256>` | query_instance, donor_instance, match_basis, evidence_dimensions | donor-name agreement |

Cardinality rules:
- One concept ↔ many instances (many-to-many, preserved).
- One instance → at most one concept.
- One edge → exactly one source and one target; directional or symmetric.
- One edge → zero or more change events.
- One candidate → exactly one query instance and one donor instance.
- Duplicate declarations, multi-geometry observations, conflicting matches and many-to-many
  joins are never collapsed.

## 11. Relationship and status values (explicit)

Relationship types: `relocation`, `payload_change`, `axis_change`, `geometry_change`,
`conversion_change`, `reader_change`, `consumer_change`, `code_change`, `metadata_change`,
`patch_change`, `tune_change`, `unknown_change`, `candidate_match`, `alias`,
`duplicate_declaration`, `negative_evidence`.

Edge statuses: `hypothesis`, `supported`, `conflicted`, `rejected`, `unresolved`.
Change event types: `payload_only`, `axis_only`, `geometry_representation`, `conversion_only`,
`relocation`, `reader_query_change`, `consumer_change`, `code_generation`, `metadata_only`,
`patch_tune`, `unresolved`.
Candidate statuses: `supported`, `weakened`, `rejected`, `unresolved`.
Concept statuses: `proposed`, `supported`, `conflicted`, `unresolved`, `rejected`.
Instance statuses: `observed`, `duplicate`, `conflicting`, `unresolved`.
Evidence independence: `independent`, `near_duplicate`, `inherited_xml`, `copied_a2l`, `unknown`.

Unresolved and conflicting outcomes are explicit states, not omissions. `abstention_reason` is
required when status is `unresolved` or `rejected`.

## 12. Backward compatibility with v1.0.0

- v1.0 fields are unchanged; no field is renamed, removed or re-typed.
- New top-level envelope keys: `calibration_concepts`, `calibration_instances`,
  `calibration_lineage_edges`, `calibration_change_events`, `recognition_candidates`.
- v1.0 consumers silently ignore unknown top-level keys (per v1.0 versioning rules).
- Existing `obj_id`, `call_id`, `ev_id`, `run_id` formats are referenced, not replaced.
- A v1.0 consumer can safely ignore the extension: all v1.0 fields and semantics are preserved.
- TSV/CSV derived views of the extension must carry header `spec:sh705x-cal-intel-model-v1.1.0`.

## 13. Worked examples

### Example 1 — Donor A2L/XML match linked to an EL19A target instance (donor name remains a hypothesis)

```json
{
  "calibration_concepts": [
    {
      "concept_id": "calcon:3a7f1c9e2d4b6a8f0c1e3b5d7f9a2c4e6d8f0a1b2c3d4e5f6a7b8c9d0e1f2a3b4",
      "label": "idle_speed_target_rpm",
      "aliases": ["idle_rpm_target", "ISC_target_speed"],
      "description": "Proposed idle speed control target; donor name is a hypothesis only.",
      "evidence_class": "donor",
      "source_links": {"wo": "WO70108", "donor_xml": "EVIDENCE/CF48D.xml"},
      "instances": [],
      "status": "proposed",
      "abstention_reason": "no target-side consumer evidence yet"
    }
  ],
  "calibration_instances": [
    {
      "instance_id": "calinst:9e2d4b6a8f0c1e3b5d7f9a2c4e6d8f0a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7",
      "obj_id": "obj:rom:VERSA_f501.bin#bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a#588cff998ac404f6c52735522519ee49af83e3b33083b6fc5e415abaed131428",
      "concept_id": "calcon:3a7f1c9e2d4b6a8f0c1e3b5d7f9a2c4e6d8f0a1b2c3d4e5f6a7b8c9d0e1f2a3b4",
      "address_domain": "rom_ea",
      "translation_provenance": "scanner-offset",
      "resolution_status": "resolved",
      "payload_sha256": "588cff998ac404f6c52735522519ee49af83e3b33083b6fc5e415abaed131428",
      "evidence_links": [{"evidence_id": "ev:bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a", "source_independence": "independent", "independence_reason": "target ROM bytes"}],
      "status": "observed"
    }
  ],
  "recognition_candidates": [
    {
      "candidate_id": "calrec:1c9e2d4b6a8f0c1e3b5d7f9a2c4e6d8f0a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8",
      "query_instance": "calinst:9e2d4b6a8f0c1e3b5d7f9a2c4e6d8f0a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7",
      "donor_instance": "obj:rom:CF48D.bin#cf48dsha256example00000000000000000000000001#2f8e7a5c9d1e3b4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0",
      "match_basis": "same_geometry_16x16_uint16",
      "evidence_dimensions": {
        "1_application_rom_identity": {"support": [], "contradiction": [], "unavailable": true, "reason": "different ROM families"},
        "2_firmware_lineage": {"support": [], "contradiction": [], "unavailable": true, "reason": "no shared function fingerprint"},
        "3_structural_table_evidence": {"support": ["ev:geometry-match-16x16-uint16"], "contradiction": [], "unavailable": false},
        "4_payload_evidence": {"support": [], "contradiction": [], "unavailable": true, "reason": "different payload bytes"},
        "5_function_neighbourhood": {"support": [], "contradiction": [], "unavailable": true, "reason": "no caller match"},
        "6_reader_query": {"support": [], "contradiction": [], "unavailable": true, "reason": "no target call PC"},
        "7_ram_consumer": {"support": [], "contradiction": [], "unavailable": true, "reason": "no RAM trace"},
        "8_donor_metadata": {"support": ["ev:cf48d-a2l-idle-rpm"], "contradiction": [], "unavailable": false, "source_independence": "copied_a2l", "independence_reason": "A2L imported from donor XML"},
        "9_target_semantic_evidence": {"support": [], "contradiction": [], "unavailable": true, "reason": "no target consumer proof"},
        "10_variant_evolution": {"support": [], "contradiction": [], "unavailable": true, "reason": "no controlled pair"}
      },
      "overall_rank": null,
      "is_target_proof": false,
      "status": "unresolved",
      "abstention_reason": "structural match only; donor name is a hypothesis, not target proof"
    }
  ]
}
```

### Example 2 — Two related ROM instances with a changed payload (lineage/evolution event)

```json
{
  "calibration_concepts": [
    {
      "concept_id": "calcon:7f1c9e2d4b6a8f0c1e3b5d7f9a2c4e6d8f0a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5",
      "label": "fuel_enrichment_map",
      "aliases": ["fuel_map", "enrichment_table"],
      "description": "Fuel enrichment lookup across load and RPM.",
      "evidence_class": "target",
      "source_links": {"wo": "WO70099", "scanner": "sh7058_cross_rom_scanner.py"},
      "instances": [],
      "status": "supported",
      "abstention_reason": ""
    }
  ],
  "calibration_instances": [
    {
      "instance_id": "calinst:a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2",
      "obj_id": "obj:rom:VERSA_f501.bin#bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a#588cff998ac404f6c52735522519ee49af83e3b33083b6fc5e415abaed131428",
      "concept_id": "calcon:7f1c9e2d4b6a8f0c1e3b5d7f9a2c4e6d8f0a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5",
      "address_domain": "rom_ea",
      "translation_provenance": "helper-relative",
      "resolution_status": "resolved",
      "payload_sha256": "588cff998ac404f6c52735522519ee49af83e3b33083b6fc5e415abaed131428",
      "evidence_links": [{"evidence_id": "ev:scanner-scan-001", "source_independence": "independent", "independence_reason": "target ROM scan"}],
      "status": "observed"
    },
    {
      "instance_id": "calinst:b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3",
      "obj_id": "obj:rom:EL13A_stock.bin#a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2#c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3d4",
      "concept_id": "calcon:7f1c9e2d4b6a8f0c1e3b5d7f9a2c4e6d8f0a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5",
      "address_domain": "rom_ea",
      "translation_provenance": "helper-relative",
      "resolution_status": "resolved",
      "payload_sha256": "c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3d4",
      "evidence_links": [{"evidence_id": "ev:el13a-scan-002", "source_independence": "independent", "independence_reason": "separate decoded ROM image"}],
      "status": "observed"
    }
  ],
  "calibration_lineage_edges": [
    {
      "edge_id": "caledge:c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3d4",
      "source": "calinst:a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2",
      "target": "calinst:b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3",
      "relationship_type": "payload_change",
      "direction": "directional",
      "status": "supported",
      "evidence_links": [{"evidence_id": "ev:payload-diff-001", "source_independence": "independent", "independence_reason": "two distinct ROM images"}],
      "confidence": "high",
      "abstention_reason": ""
    }
  ],
  "calibration_change_events": [
    {
      "event_id": "calevent:d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3d4e5",
      "edge_id": "caledge:c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3d4",
      "event_type": "payload_only",
      "before_instance": "calinst:a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2",
      "after_instance": "calinst:b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3",
      "description": "Same geometry and address domain; payload bytes differ at 12 of 512 positions. No axis, conversion or reader change observed.",
      "evidence_links": [{"evidence_id": "ev:payload-diff-001", "source_independence": "independent", "independence_reason": "two distinct ROM images"}],
      "chronology_asserted": false
    }
  ],
  "recognition_candidates": []
}
```

## 14. Authorized paths and exclusions

Only the following paths are authorized for this specification:

- `CONTROL/SH705X_CALIBRATION_INTELLIGENCE_MODEL.md` — this file
- `CONTROL/WO70108.md` — WO execution report

No Python code, tests, JSON Schema implementation, source tools, evidence/indexes, XML, A2L,
Findings, queue, other WOs or architecture charter edits. No database, network service,
machine-learning dependency or semantic promotion.

## 15. Stop / acceptance conditions

Stop when another worker can implement a validator and graph assembler from this contract
without guessing:

- every new entity has identity, required/optional fields and relationship rules;
- every relationship has a defined type and status;
- unresolved/conflicting/duplicate cases have explicit representation;
- examples parse as JSON and demonstrate target/donor separation;
- no existing v1.0 meaning is changed.

**Findings disposition:** NOT REQUIRED — this is a data-contract specification, not a new
calibration interpretation.