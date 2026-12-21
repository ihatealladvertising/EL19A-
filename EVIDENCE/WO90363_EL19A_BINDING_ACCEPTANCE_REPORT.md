# WO90363 EL19A Binding Acceptance Report

Status: COMPLETE (bounded). Pinned EL19A run executed end-to-end for scan/binding; XML export completed on produced catalogue; auto_define_rom blocked by pre-existing template-library manifest pin mismatch (reported, no fixes outside scope).

## Pinned ROM
- Path: `VERSA f501.bin`
- SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
- Size: 1048576 bytes
- FID: 8CMCKRN5 (from pinned V22 XML internalidstring)

## Inputs (read)
- work_order: `CONTROL/WO90363.md`
- context_recovery: `CONTROL/CHATGPT_CONTEXT_RECOVERY.md`
- workpath_control: `CONTROL/CHATGPT_WORKPATH_CONTROL.md`
- wo90360_audit: `EVIDENCE/WO90360_HYBRID_CFG_ACCEPTED_BINDING_AUDIT_V1.md`
- wo90360_trace: `EVIDENCE/WO90360_BINDING_TRACE.md`
- curve_vectors: `EVIDENCE/EL19A_AXIS_COMPLETION/curve_axis_vectors_v1.jsonl`
- curve_query_register: `EVIDENCE/EL19A_AXIS_COMPLETION/curve_reader_query_register_v1.tsv`
- wo90344_reconciliation_v1: `EVIDENCE/WO90344_RECONCILIATION_V1.json`
- wo90344_provenance_addendum: `EVIDENCE/WO90344_PROVENANCE_ADDENDUM_V1.md`
- pattern_run: `out/wo90363_el19a_binding/`

## Labelled acceptance set
- Manifest: `EVIDENCE/WO90363_EL19A_BINDING_ACCEPTANCE_MANIFEST.json` (total 191)
  - abstained_binding_control: 1
  - ambiguous_binding_competing: 1
  - extent_address_space_mismatch_control: 1
  - negative_binding_contradiction: 1
  - negative_target_payload_absent: 46
  - positive_vector_existence: 139
  - shape_only_control: 1
  - shared_axis_ambiguous_control: 1
- No fabricated labels. Positive labels are target-ROM-verified vector existence/payload records; not automatic binding proof.
- Missing denominator (full negative/false-positive set for all pattern vectors): UNAVAILABLE / not independently adjudicated in-repo.

## Metrics (separate)
### Vector discovery (labelled positives)
- positives_total: 139
- positives_found_exact_tuple: 91
- positives_found_address_only_count_or_type_mismatch: 24
- positives_missed_no_address_hit: 24
- negatives_total (source-only controls): 46
- negatives_incorrectly_promoted_as_target_confirmed_payload: 0
- full_pattern_vector_population: 16647
- full_negative_denominator_for_all_pattern_vectors: UNAVAILABLE_NO_INDEPENDENTLY_ADJUDICATED_FULL_NEGATIVE_SET

### Table binding (actual pipeline decisions)
- total_decisions: 45289
- vector_candidates_with_decisions: 3642
- table_candidates_with_decisions: 512
- accepted: 0
- provisional: 275
- ambiguous: 41076
- rejected: 2169
- abstained: 1769
- correct_binding_rate_against_adjudicated_positive_binding_set: UNAVAILABLE_NO_ADJUDICATED_POSITIVE_BINDING_SET
- incorrect_binding_rate_against_adjudicated_negative_binding_set: UNAVAILABLE_NO_ADJUDICATED_NEGATIVE_BINDING_SET

### Dimension role (X/Y)
- dimension_resolution_count: 625
- selected: 530
- ambiguous: 95
- abstained: 0
- role_order_confirmed_available: NO (per WO90360/decision provenance)

### Abstention / ambiguity
- abstained_decisions: 1769
- ambiguous_decisions: 41076
- abstention_or_ambiguity_rate: 0.9460354611495065

### False-positive / control outcomes
- false_positive_accepts_on_controls: 0
- NEG_BINDING_CONTRADICTION_POINT_COUNT: expected=reject_binding observed=rejected
- ABSTAIN_BINDING_PROXIMITY_ONLY: expected=abstain observed=abstained
- AMBIG_BINDING_COMPETING_TIED: expected=ambiguous_no_winner observed=ambiguous
- AMBIG_SHARED_AXIS_MULTI_CANDIDATE: expected=no_forced_single_owner observed=ambiguous/multi-candidate
- CTRL_SHAPE_ONLY_NO_TARGET_BINDING_PROOF: expected=no_target_proof_claim observed=accepted=0

### End-to-end XML/definition integration
- context_aware_scantool_pattern_first: PASS (exit=0)
  - command: `python tools/context_aware_scantool.py --rom "VERSA f501.bin" --profile SH7058 --scan-strategy pattern-first --out-dir out/wo90363_el19a_binding`
- romraider_xml_export: PASS_WITH_EMPTY_CATALOGUE (exit=0)
  - command: `python tools/romraider_xml_export.py --rom "VERSA f501.bin" --catalogue out/wo90363_el19a_binding/catalogue.json --axis-isolation-jsonl out/wo90363_el19a_binding/axis_isolation.jsonl --out-dir out/wo90363_el19a_export --stem EL19A_WO90363 --no-strict`
  - notes: Catalogue from pattern-first scan contained 0 helper-style candidates; export completed and validation passed but emitted 0 tables. Binding decisions remain the authoritative adjudication artifact.
- auto_define_rom: BLOCKED_ENVIRONMENT_PIN_MISMATCH (exit=n/a)
  - command: `python tools/auto_define_rom.py "VERSA f501.bin" --out-dir out/wo90363_el19a_autodef --stem EL19A_WO90363 --axis-isolation-jsonl out/wo90363_el19a_binding/axis_isolation.jsonl --json`
  - notes: Pre-existing template-library manifest pin mismatch prevented auto_define_rom end-to-end run; no ROM/calibration/template files modified.
  - error: ValueError: Template-library manifest pin mismatch: C:\Users\Vivian\AppData\Local\Temp\opencode\EL19A-repo\EVIDENCE\NISSAN_TEMPLATE_LIBRARY_V0_1\output\nissan_template_library_manifest_v0_1.json

### Cross-ROM / NCFC / context signals
- separated: true; used_for_target_proof: false
- This run used EL19A pattern-first local evidence only; no cross-ROM/NCFC/context signal inflated is_target_proof.

### Historical claim
- "59/59": UNVERIFIED (not reproduced from exact pinned inputs in this WO90363 run).

## Mismatches inspected
- Address-only count/type mismatches (24): see metrics JSON `vector_discovery.address_only_mismatches` (discovery found nearby/alternate count/type at same address; not counted as exact tuple hit).
- No-address-hit positives (24): see metrics JSON `vector_discovery.missed_record_ids`.
- Binding mismatches/contradictions are retained as rejected/ambiguous/abstained decisions (counts above); no forced winner.

## Hybrid-CFG rerun (current code, per unblock note)
- Command: `python tools/context_aware_scantool.py --rom "VERSA f501.bin" --profile SH7058 --scan-strategy hybrid --helper-call-flow-mode cfg --out-dir out/wo90363_el19a_hybrid_cfg` (exit 0)
- Decisions: total 65765 (accepted 3, provisional 360, ambiguous 60220, rejected 2566, abstained 2616); dimension resolutions 999 (selected 701, ambiguous 96, abstained 202).
- Accepted (all `is_target_proof=false`): 0x10F2A->0x1100A(axis1,score=0.6), 0x12BDE->0x12C7E(axis1,score=0.6), 0x12B9E->0x12CBE(axis1,score=0.6)
- Note: referenced `EVIDENCE/WO90362_INTEGRATION_V1/` and `EVIDENCE/WO90344_PATTERN_FIRST_AXIS_BENCHMARK_V2_RUNS/` not present in this worktree; `EVIDENCE/WO90360_*` files are present. Current-code rerun shows accepted=3, not accepted=0.
