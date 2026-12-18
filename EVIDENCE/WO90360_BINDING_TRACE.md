# WO90360 — Real EL19A Pattern-First Table-Axis Binding Trace

## Scope
Fresh current-main reproduction only. No historical benchmark overwrite. No synthesis of positives.

## ROM identity
- Path: `VERSA f501.bin`
- SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
- Size: 1048576 bytes (1 MiB)
- FID: 8CMCKRN5 (SH7058/SH705822N, big-endian)

## Reproduction commands
```
py tools/context_aware_scantool.py --rom "VERSA f501.bin" --profile SH7058 --scan-strategy helper-first --helper-call-flow-mode bounded --out-dir <work_dir>/el19a_helper_bounded
py tools/context_aware_scantool.py --rom "VERSA f501.bin" --profile SH7058 --scan-strategy pattern-first --compare-run-dir <work_dir>/el19a_helper_bounded --out-dir <work_dir>/el19a_pattern_first
```
Run bundle: `C:/Users/Vivian/AppData/Local/Temp/wo90360_bench/` (fresh, current main). Exit status 0 for both runs.

## Stage counts (pattern-first)
- Pattern vectors emitted: 16647 (unique raw payloads 10022, unique start addresses 10748)
- Association edges: 45289 (bound vectors 3642, shared vectors 2545, unbound 13005)
- Table candidates: 512 (provider: target_local_literal_descriptor)
- Edges by provider: target_local_literal_descriptor 45289
- Edges with independent shared callsite: 0
- Edges weak proximity only: 7300
- Edges with reverse order: 3699
- Dimension ambiguity count: 619
- Edge conflict count: 2169

## Binding decisions
- Total decisions: 45289 (vector candidates with decisions 3642, tables with decisions 512)
- Dispositions: accepted 0, provisional 275, ambiguous 41076, rejected 2169, abstained 1769
- Dimension resolutions: 625 (selected 530, ambiguous 95, abstained 0)

## Trace: vector -> table descriptor -> association edge -> adjudication
Representative verified axis `0x40000 uint8 count 6` (truth shape strictly increasing):
- Pattern vector: `patvec:bfe037e8e6c3:file_offset:0x40000:6:uint8:...`
- Table candidate: `pattern-table:bfe037e8e6c3:file_offset:0x00500:literal_descriptor` (base 0x00500)
- Edge evidence: exact_address_match, type_compatible, count_compatible
- Evidence independence: address_or_extent_channel True; independent_shared_callsite_channel False; same_declaration_callsite_channel False; provider_count 1
- Shared call PCs: [] (none)
- Role basis: literal_position_heuristic; role_order_confirmed False
- Geometry: provisional True, extent_complete False, dimension_order_confirmed False
- Proposed role: axis1 (label X); score 0.75
- Disposition: ambiguous (reasons: provisional_structural_evidence, dimension_role_order_unconfirmed, geometry_provisional, competing_association_tied)
- Competing associations: 4 other tables for same vector/role, each score 0.75 (tied)

## Dimension-role behavior
- Multiple candidates per dimension: yes (512 table candidates; multiple per vector).
- Shared axes across tables: yes (shared_vector_count 2545).
- Conflicting X/Y claims: yes (edge_conflict_count 2169; competing associations).
- Strong selection: 530 dimension resolutions selected (table-level), but 0 accepted vector-to-table decisions.
- Weak/conflicting abstention: preserved (1769 abstained, 41076 ambiguous, 2169 rejected).

## First failing stage for accepted binding
Dimension adjudication. No accepted decisions. Causes (observed):
1. `role_order_confirmed` is False for every target-local candidate (literal position heuristic is provisional by design).
2. `geometry_provisional` is True and `extent_complete` is False for every candidate.
3. `edges_independent_shared_callsite` is 0 because target-local candidates carry no `call_pcs` (no helper/reader/index-expression evidence).
4. Competing associations are tied at equal score (0.75), so `competing_association_tied` marks them ambiguous.
5. `is_target_proof` and `semantic_equivalence_asserted` are False for all (by design).

## Minimal correction assessment
No code defect demonstrated. The independent provider deliberately excludes helper calls, expected positives, and donor seeds. Role order and geometry are unconfirmed by design, and abstention is preserved. No scoring or schema defect was found. Therefore no minimal code change is authorized by this diagnostic; the honest result is provisional structural associations only.

## Negative controls / false positives
- 2169 rejected edges (contradictions).
- 1769 abstained decisions.
- 41076 ambiguous decisions.
- Controls and donor/corpus hints are not promoted to target proof (is_target_proof False).

## Cases marked NOT EXERCISED
- X/Y role confirmed by evidence beyond shape: NOT EXERCISED (role_order_confirmed False everywhere).
- Strong accepted vector-to-table binding: NOT EXERCISED (accepted 0).
- Independent shared callsite evidence: NOT EXERCISED (0 edges).

## Deliverable references
- Manifest: `EVIDENCE/WO90360_BINDING_RUN_MANIFEST.json`
- Stage counts: `EVIDENCE/WO90360_BINDING_STAGE_COUNTS.json`
- Run bundle: `C:/Users/Vivian/AppData/Local/Temp/wo90360_bench/`