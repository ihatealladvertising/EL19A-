# Mapping from `lib/romtool/axis_isolation.py` output to contract v1

**Source schema:** `sh705x-table-binding-decisions-v1`  
**Target schema:** `el19a-axis-binding-decision-v1`  
**Contract:** `CONTROL/AXIS_BINDING_DECISION_CONTRACT_V1.md`  
**Schema:** `EVIDENCE/AXIS_BINDING_DECISION_SCHEMA_V1.json`

The mapping consumes the existing resolver output (`adjudicate_table_dimensions`,
`load_table_binding_decisions`, `index_table_binding_decisions`,
`resolve_binding_for_candidate_dim`). It does not create a second binding engine.

## Field mapping

| Contract field | Existing resolver field | Mapping rule / gap |
|---|---|---|
| `schema_version` | none | Fixed contract version `el19a-axis-binding-decision-v1`. |
| `target_rom` | run manifest / pinned ROM | Copied from pinned EL19A target identity; real fixtures pin SHA-256 `bfe037e8…f64fd6a`, FID `8CMCKRN5`, 1,048,576 bytes, big-endian SH7058. |
| `table.table_candidate_id`, `base`, `base_hex`, `providers`, `provider_provenance` | `decisions[].table_candidate` | Direct copy. `provider_provenance[].generation_methods` defaults to `[]` when absent. |
| `table.extent` | **not emitted** in `table_candidate` | Recorded as `byte_length=null`, `end_exclusive=null`, `extent_status=NOT_PROVEN`; real fixtures add a `missing_evidence` entry. No inferred extent. |
| `table.geometry` | **not emitted** in `table_candidate` | Recorded as `dim1=null`, `dim2=null`, `geometry_status=UNKNOWN`; real fixtures add a `missing_evidence` entry. No inferred geometry. |
| `axis_candidates[].candidate_axis_id` | `decision_id` | Decision ID is the stable candidate-axis ID for contract fixtures. |
| `axis_candidates[].vector_id`, `address*`, `element_type`, `count`, `payload_sha256` | `vector_candidate` | Direct copy. `representation.element_width_bytes`, `signedness`, `byte_order` normalized from `element_type` and the pinned big-endian target; extent computed as width × count for the fixture only. |
| `claimed_dimensions` | `proposed_dimension_role` / `proposed_dimension_label` | `axis1` → `["X"]`, `axis2` → `["Y"]`, otherwise `["unknown"]`. Preserves existing role-order uncertainty through reason codes, not by silently flipping X/Y. |
| `evidence_dimensions.target_local_address_extent_relation` | `evidence_provenance.address_or_extent_link` | `none`/empty → `none`; `exact*` → `exact_link`; overlap/extent → `extent_overlap`; relocation/duplicate payload → `duplicate_payload_relocation`; unknown strings → `unknown`. |
| `evidence_dimensions.reader_index_expression` | `evidence`, `evidence_provenance.shared_call_pcs*`, `evidence_independence` | `independent_shared_callsite` → `independent_shared_callsite`; same-declaration callsite → `same_declaration_callsite_only`; context-linked without independent callsite → `context_linked_without_independent_callsite`; reader-confirmed → `reader_confirmed`; otherwise `none`. Call PCs preserved in `basis`. |
| `evidence_dimensions.geometry_count_compatibility` | `evidence_provenance.type_compatibility`, `count_dimension_compatibility`, `contradictions` | Contradiction/conflict → `conflict`; exact type+count → `exact_match`; compatible/match → `compatible`; partial compatibility → `partial`; else `unknown`. |
| `evidence_dimensions.context` | **not emitted** in decision rows | Recorded as `state=unavailable`; added to `missing_evidence`. Never inferred from nearby addresses. |
| `evidence_dimensions.cross_rom_correspondence` | **not supplied** to WO90360 runs | Recorded as `state=unavailable`; cross-ROM/NCFC evidence remains non-proof. |
| `evidence_dimensions.corpus_match` | **not supplied** to WO90360 runs | Recorded as `state=unavailable`; corpus matches remain hints only. |
| `resolver_score` | `score` | Copied verbatim as ordering score, not a calibrated probability. |
| `outcome.disposition`, `selection_strength` | `disposition` + `dimension_resolutions[...]` | `accepted`/`provisional` candidates map to candidate `selected` with matching strength; `ambiguous`/`abstained`/`rejected` preserved. Table/dimension outcome follows `dimension_resolutions` status and selected meta; `selected_candidate_axis_id` is matched by selected vector/address. |
| `reason_codes` | `reason_codes` | Direct copy; closed enum in schema. Claim reason codes are the selected candidate's codes or the union of candidates for non-selected claims. |
| `conflicts` | `contradictions` / rejected candidates | Each rejected or contradicted candidate emits a conflict with `resolved:false`; synthetic X/Y conflict uses `incompatible_dimension_role`. |
| `shared_axis` | all decisions sharing `vector_candidate.vector_id` | `shared = len(unique linked table candidates) > 1`; `linked_table_candidate_ids` lists all observed tables. No one-to-one assignment. |
| `provenance` | decision IDs, decision-table indices, artifact SHA-256 | Stable IDs `ev:<decision_id>` and artifact evidence ID; real fixtures pin exact SHA-256 of their source `table_binding_decisions.json`. |
| `flags` | `is_target_proof`, `semantic_equivalence_asserted` | Both default `false`; `target_proof_basis=null`. Schema requires explicit `target_local_*` rule/evidence if `is_target_proof=true`. |
| `attributes` | not present / not promoted | `physical_domain`, `units_scaling`, `tunability` all `unresolved`, `value=null`, no evidence refs. Binding decisions never promote physical units/scaling. |
| `missing_evidence` | absent enrichment | Explicit entries for omitted extent, geometry, context, cross-ROM and corpus evidence, plus synthetic ROM pin note for synthetic fixtures. |

## Irreducible gaps / cautions

1. `sh705x-table-binding-decisions-v1` decision rows omit table extent and geometry;
   the contract records those as `NOT_PROVEN`/`UNKNOWN` rather than reconstructing
   them from resolver internals or donor data.
2. Portable context, cross-ROM correspondence and corpus match are not emitted in
   decision rows; they are `unavailable`, not false/negative evidence.
3. Candidate `disposition` alone is not identical to table-level dimension
   resolution. Contract fixtures take table/claim outcomes from
   `dimension_resolutions`, while preserving each candidate's original disposition
   under `source_disposition`.
4. A provisional selection is contract-valid as selected, but downstream
   consumers must treat provisional-without-target-local-address/extent-linkage as
   unresolved.
5. The resolver score is an ordering heuristic only. No probability calibration is
   asserted and no cross-ROM/corpus/context component is promoted to target proof.

## Fixture generation

Fixtures were extracted from the preserved WO90360 run bundles under
`C:/Users/Vivian/AppData/Local/Temp/wo90344_fresh/`:
`el19a_pattern_first/table_binding_decisions.json` (SHA-256
`20722f0ea48926ea688eb20aef6d73447d128cde25361b9a15a3826fcf656ffa`) and
`el19a_hybrid_cfg/table_binding_decisions.json` (exact hash recorded in each
observed fixture's `fixture_source` and `provenance.source_artifact_refs`).
The conflicting X/Y case is explicitly synthetic and labelled in its
`fixture_origin` and `fixture_source`.
