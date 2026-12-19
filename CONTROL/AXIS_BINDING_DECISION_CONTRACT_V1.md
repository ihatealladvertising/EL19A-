# Axis Binding Decision Contract v1

**Schema version:** `el19a-axis-binding-decision-v1`  
**Machine-readable schema:** `EVIDENCE/AXIS_BINDING_DECISION_SCHEMA_V1.json`  
**Fixtures:** `EVIDENCE/AXIS_BINDING_DECISION_FIXTURES_V1/`  
**Mapping note:** `EVIDENCE/AXIS_BINDING_DECISION_CONTRACT_V1_MAPPING.md`

This contract is a non-lossy, per-table binding decision record. It preserves candidate
axis competition, abstentions, rejections, shared-axis relationships, and conflicts.
It never reduces a contested decision to one winner. Source records come from the
existing binding path in `lib/romtool/axis_isolation.py`; this contract defines no
second binding engine.

## 1. Record identity and target identity

Every record has:

- `schema_version`: fixed string `el19a-axis-binding-decision-v1`.
- `record_id`: stable ID for this table decision record.
- `fixture_origin`: `observed_el19a` or `synthetic`; synthetic records must say
  `Synthetic` in `fixture_source.description`.
- `fixture_source`: description, source run bundle/artifact path, source artifact
  SHA-256 (or `null` for synthetic), and exact source record references.
- `target_rom`: `rom_sha256`, `fid`, `processor`, `endian`, `size_bytes`,
  `address_space`, and optional source-artifact references. For EL19A this is
  `VERSA f501.bin`, SHA-256
  `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`,
  1,048,576 bytes, FID `8CMCKRN5`, SH7058/SH705822N big-endian.
- `table`: `table_candidate_id`, `address_space`, `base`, `base_hex`, `extent`
  (`byte_length`, `end_exclusive`, `extent_status`, optional `payload_sha256`),
  `geometry` (`dim1`, `dim2`, `geometry_status`, optional `helper_kind`),
  `providers`, `provider_provenance`, and `source_artifact_refs`.

Missing table extent is recorded as `extent_status=NOT_PROVEN` with null bounds;
missing geometry is recorded as `geometry_status=UNKNOWN` with null dimensions.
They are never guessed from proximity or donor shape.

## 2. Candidate axes (independent)

`axis_candidates[]` preserves every competing candidate for the table, including
rejected and ambiguous candidates. Each entry has:

- `candidate_axis_id`, `vector_id`, `address_space`, `address`, `address_hex`;
- `extent` (`byte_length`, `end_exclusive`);
- `representation`: `element_type`, `element_width_bytes`, `signedness`,
  `byte_order`, `count`, `payload_sha256`;
- `claimed_dimensions`: one or more of `X`, `Y`, `unknown`, `conflicting`;
- `evidence_dimensions` (see §6);
- `resolver_score` (existing resolver ordering score in `[0,1]`; not a probability);
- `outcome`: candidate disposition, `selection_strength` (`accepted`,
  `provisional`, or `null`), reason codes, contradictions, competing candidate
  IDs, and original `source_disposition`;
- `decision_ids`, `evidence_refs`;
- `shared_axis`: `{shared, linked_table_candidate_ids}`.

## 3. Dimension claims

`dimension_claims[]` groups candidates by table dimension. Each claim has a
`claim_id`, `dimension` (`X`, `Y`, `unknown`, `conflicting`), `role`
(`axis1`, `axis2`, or `null`), `state`, all `candidate_axis_ids`,
`selected_candidate_axis_id` (only for `selected`), reason codes, conflict IDs,
and evidence references. Multiple candidates per dimension are normal and must
remain in `candidate_axis_ids` even when one is selected.

## 4. Dispositions and stable reason codes

Candidate and claim/outcome dispositions use the same vocabulary:

| Disposition | Semantics |
|---|---|
| `selected` | One candidate is selected for the claimed dimension. `selection_strength` is `accepted` or `provisional`. Provisional is usable downstream only when target-local address/extent linkage is present. |
| `ambiguous` | Competing candidates or unresolved role order prevent a unique winner. No winner is selected. |
| `abstained` | Binding evidence is insufficient or proximity-only. No winner is selected. |
| `conflict` | Incompatible dimension claims/associations or contradictory evidence are preserved unresolved. No winner is selected. |
| `rejected` | Candidate/claim is contradicted or unsupported by geometry/type/count/control evidence. |
| `not_evaluated` | No binding evaluation exists for the table/role. Must not be treated as selected. |

`outcome.disposition` is the table-level summary; `outcome.selected_bindings[]`
contains only actual selected binding pairs with their decision ID and strength.
`outcome.selection_strength` is `accepted`, `provisional`, or `null`.

Reason codes are a closed enum in the schema. Core codes include
`sufficient_noncontradictory_evidence`, `provisional_structural_evidence`,
`dimension_role_order_unconfirmed`, `geometry_provisional`,
`missing_geometry_context`, `competing_association_tied`,
`proximity_not_sufficient`, `insufficient_binding_evidence`,
`contradictory_or_unsupported_geometry`, `type_width_conflict`,
`point_count_dimension_conflict`, `element_type_width_conflict`,
`control_or_non_monotonic_vector`, `conflicting_dimension_claim`,
`competing_table_association`, `cross_evidence_conflict`,
`binding_not_evaluated`, and `target_local_linkage_missing`.
Unknown codes fail schema validation.

## 5. Shared axes and conflicts

- **Shared-axis non-1:1:** a vector/axis may legitimately bind to multiple tables.
  `shared_axis.shared=true` and `linked_table_candidate_ids` list every observed
  table candidate for that vector. Consumers must not impose a global one-to-one
  assignment or remove other table links because one table selected the vector.
- **Conflicts:** `conflicts[]` preserves each conflict with a stable kind
  (`incompatible_dimension_role`, `competing_table_association`,
  `type_or_count_conflict`, `cross_evidence_conflict`, `other`), description,
  involved candidate/claim IDs, evidence refs, and `resolved: false` (enforced by
  the schema). Conflicts are never silently resolved. A conflicting record has
  `outcome.disposition=conflict` and no selected bindings.

## 6. Decomposed confidence dimensions

Each candidate carries independent evidence dimensions rather than one opaque
confidence number:

1. `target_local_address_extent_relation`: `exact_link`, `extent_overlap`,
   `duplicate_payload_relocation`, `none`, `unknown`, `unavailable`.
2. `reader_index_expression`: `independent_shared_callsite`,
   `context_linked_without_independent_callsite`,
   `same_declaration_callsite_only`, `reader_confirmed`, `none`, `unknown`,
   `unavailable`.
3. `geometry_count_compatibility`: `exact_match`, `compatible`, `partial`,
   `conflict`, `unknown`, `unavailable`.
4. `context`: `linked`, `absent`, `unknown`, `unavailable`.
5. `cross_rom_correspondence`: `present`, `none`, `conflict`, `unknown`,
   `unavailable`.
6. `corpus_match`: `present`, `none`, `conflict`, `unknown`, `unavailable`.

Each dimension has a `state`, a human-readable `basis`, and `evidence_refs`.
Meaning is structural/ordinal, not a probability. Existing resolver scores are
kept only as `resolver_score` for audit of the legacy ordering; they are not
calibrated probabilities and must not be summed or promoted to physical proof.
Cross-ROM, corpus, shape and context evidence remain hints, never target proof.

## 7. Provenance, proof flags, separate attributes, missing evidence

- `provenance`: `evidence_ids`, `decision_ids`, `source_record_refs`, and
  `source_artifact_refs[]` with evidence ID, artifact, path, SHA-256 and record
  reference. Every candidate/claim/conflict references stable evidence IDs.
- `flags.is_target_proof` defaults `false`; `flags.semantic_equivalence_asserted`
  defaults `false`. Setting `is_target_proof=true` requires a non-null
  `target_proof_basis` with a `target_local_*` rule ID and at least one
  target-local evidence reference (conditional schema rule). Cross-ROM identity,
  NCFC, shape similarity, portable context and donor payload matching can never
  satisfy that rule by themselves.
- `attributes`: `physical_domain`, `units_scaling`, and `tunability` are separate
  objects with `status` (`unresolved`, `target_supported`, `conflict`), optional
  `value`, and evidence refs. Binding a vector/axis never promotes physical
  units, conversion/scaling, or tunability. They stay `unresolved` unless
  independently supported.
- `missing_evidence[]`: explicit records for missing or unavailable enrichment
  (`evidence_id`, `reason_code`, optional detail). Missing evidence is recorded
  as unavailable/unknown and does not change a decision to selected.

## 8. Fixtures and validation

Real observed fixtures (`fixture_origin=observed_el19a`):

| File | Case | Source |
|---|---|---|
| `selected_observed_pattern_first_0x50A00.json` | Selected provisional exact-link X axis | `el19a_pattern_first` table `0x50A00` |
| `ambiguous_observed_pattern_first_0x20202.json` | Ambiguous competing candidates | `el19a_pattern_first` table `0x20202` |
| `abstained_observed_hybrid_cfg_0x0F406.json` | Abstained | `el19a_hybrid_cfg` table `0x0F406` |
| `shared_axis_observed_pattern_first_0x09610.json` | Shared axis across tables | `el19a_pattern_first` table `0x09610` |
| `rejected_observed_hybrid_cfg_0x0AFF2.json` | Rejected candidates with conflicts | `el19a_hybrid_cfg` table `0x0AFF2` |

Synthetic fixture (`fixture_origin=synthetic`, explicitly labelled):

- `conflicting_synthetic_xy_claim_v1.json`: incompatible X/Y claims kept
  unresolved with no selected winner and `resolved:false` conflict.

Validator tests live in `tests/test_table_binding_pipeline.py`. They validate every
fixture against `EVIDENCE/AXIS_BINDING_DECISION_SCHEMA_V1.json` and assert that
target-proof claims without target-local basis, invalid dispositions, unknown
reason codes and resolved conflicts fail validation.
