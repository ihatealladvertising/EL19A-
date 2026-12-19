# WO90360 Hybrid-CFG Post-Audit Trace V1

## Source Audit Reference

- Document: `EVIDENCE/WO90360_HYBRID_CFG_ACCEPTED_BINDING_AUDIT_V1.md`
- Source commit: `0a46b94c` (main)
- File size: 10878 bytes
- SHA-256: `A115C85FC7F1F51621E88D006FD806D7F976AC76F06D70EDD032887A7427CFEE`
- Audit verdict: `STRUCTURAL_ONLY`
- Branch: `doc/wo90360-post-audit-trace` (documentation branch, not main)

## ROM Identity

- Path: `VERSA f501.bin`
- SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
- Size: 1,048,576 bytes
- FID: 8CMCKRN5 (SH7058/SH705822N, big-endian)

## Scope

Post-audit investigation of the three hybrid-CFG accepted vector-to-table binding decisions. Reconciles accepted pairings against actual target-side reader/consumer evidence from `scan_export.json`, `curve_axis_vectors_v1.jsonl`, and `curve_reader_query_register_v1.tsv`. Investigates the adjudication discrepancy in `lib/romtool/axis_isolation.py`. Selects the strongest genuine target path. No scanner modifications, no threshold changes, no XML/calibration promotions.

---

## 1. Accepted Decisions vs. Reader Evidence — Pairing Reconciliation

### Hybrid-CFG Accepted Pairings

| Decision | Vector | Table (accepted) | Score | Shared PC |
|----------|--------|------------------|-------|-----------|
| 1 | 0x10F2A | 0x1100A | 0.6 | 0x69674 |
| 2 | 0x12BDE | 0x12C7E | 0.6 | 0x69772 |
| 3 | 0x12B9E | 0x12CBE | 0.6 | 0x69772 |

### Reader Evidence at Shared Call PCs (from scan_export.json)

**PC 0x69674** — `indirect_jsr` 0x4E0B, helper `sub_22FAC` (kind `2D_AXIS`), caller start 0x69600:

| Call entry | R4 | R5 | Element type | Dim1 | Dim2 |
|------------|----|----|--------------|------|------|
| 1 | 0x10F0A | 0x10EEA | uint16 | 32 | 1 |
| 2 | 0x1104A | 0x10F2A | uint16 | 32 | 1 |
| 3 | 0x1104A | 0x10F2A | uint16 | 32 | 1 |

R5 = axis argument, R4 = curve data argument. Entry 2/3 passes **r5=0x10F2A (axis), r4=0x1104A (curve data)** to sub_22FAC.

**PC 0x69772** — `indirect_jsr` 0x4E0B, helper `sub_2319C` (kind `2D_AXIS`), caller start 0x696F6:

| Call entry | R4 | R5 | Element type | Dim1 | Dim2 |
|------------|----|----|--------------|------|------|
| 1 | 0x12C7E | 0x12B9E | uint16 | 32 | 1 |
| 2 | 0x12C7E | 0x12B9E | uint16 | 32 | 1 |
| 3 | 0x12CBE | 0x12BDE | uint16 | 32 | 1 |

Entry 1/2 passes **r5=0x12B9E (axis), r4=0x12C7E (curve data)** to sub_2319C.
Entry 3 passes **r5=0x12BDE (axis), r4=0x12CBE (curve data)** to sub_2319C.

### Reconciled Pairings (reader-supported)

| Axis | Curve data | Curve ref | Reader PC | Helper | Supported? |
|------|-----------|-----------|-----------|--------|------------|
| 0x10F2A | 0x1104A | C164 | 0x69674 | sub_22FAC | Yes — r5=0x10F2A, r4=0x1104A |
| 0x12B9E | 0x12C7E | C176 | 0x69772 | sub_2319C | Yes — r5=0x12B9E, r4=0x12C7E |
| 0x12BDE | 0x12CBE | C177 | 0x69772 | sub_2319C | Yes — r5=0x12BDE, r4=0x12CBE |

### Rejected Pairings (hybrid-CFG accepted but contradicted by reader)

| Hybrid-CFG binding | Vector | Table | Reader at same PC | Discrepancy |
|-------------------|--------|-------|-------------------|-------------|
| 1 | 0x10F2A | 0x1100A | r4=0x1104A (not 0x1100A) | Reader passes 0x1104A alongside 0x10F2A; 0x1100A not in any r4/r5 at PC 0x69674 |
| 2 | 0x12BDE | 0x12C7E | r4=0x12CBE (not 0x12C7E) at entry 3 | Reader passes 0x12CBE alongside 0x12BDE; 0x12C7E is paired with 0x12B9E |
| 3 | 0x12B9E | 0x12CBE | r4=0x12C7E (not 0x12CBE) at entries 1-2 | Reader passes 0x12C7E alongside 0x12B9E; 0x12CBE is paired with 0x12BDE |

**0x1100A vs 0x1104A data comparison:**
- 0x1100A: `0,3072,6144,...,64512` (step 3072 linear ramp)
- 0x1104A: `64512,64544,64576,...,65535` (step 32 near-top ramp)
- These are different data. 0x1100A is NOT the curve data passed at PC 0x69674.

### Curve Register Conflicts (curve_axis_vectors_v1.jsonl)

| Curve | Data addr | Y Axis addr | Declared pairing | Reader at PC | Match? |
|-------|-----------|-------------|-----------------|--------------|--------|
| C160 | 0x10F2A | 0x1104A | data=0x10F2A, axis=0x1104A | r5=0x10F2A(axis), r4=0x1104A(data) | No — reader swaps data/axis vs C160 |
| C164 | 0x1104A | 0x10F2A | data=0x1104A, axis=0x10F2A | r5=0x10F2A(axis), r4=0x1104A(data) | Yes |
| C174 | 0x12B9E | 0x12C7E | data=0x12B9E, axis=0x12C7E | r5=0x12B9E(axis), r4=0x12C7E(data) | No — reader swaps data/axis vs C174 |
| C176 | 0x12C7E | 0x12B9E | data=0x12C7E, axis=0x12B9E | r5=0x12B9E(axis), r4=0x12C7E(data) | Yes |
| C175 | 0x12BDE | 0x12CBE | data=0x12BDE, axis=0x12CBE | r5=0x12BDE(axis), r4=0x12CBE(data) | No — reader swaps data/axis vs C175 |
| C177 | 0x12CBE | 0x12BDE | data=0x12CBE, axis=0x12BDE | r5=0x12BDE(axis), r4=0x12CBE(data) | Yes |

C160/C174/C175 declare the opposite data/axis assignment from what the reader actually passes. C164/C176/C177 match the reader.

---

## 2. Instruction-Level Trace

### PC 0x69674 (sub_22FAC, 2D_AXIS)

Instruction context (SH-2 big-endian, 16-bit words):

| PC | Word | Decoded |
|----|------|---------|
| 0x69668 | 0x3276 | MOV.L @(disp,PC), R? (literal load) |
| 0x6966A | 0x8900 | — |
| 0x6966C | 0x6723 | — |
| 0x6966E | 0xD419 | — |
| 0x69670 | 0x667D | — |
| 0x69672 | 0xD519 | — |
| 0x69674 | 0x4E0B | **JSR @R? (indirect call to sub_22FAC)** |
| 0x69676 | 0x0009 | Delay slot |

CFG argument state at call: `r4=0x1104A, r5=0x10F2A, r6=None`

The call passes:
- **R5 = 0x10F2A** — axis vector address (32 uint16 big-endian breakpoints)
- **R4 = 0x1104A** — curve data address (32 uint16 big-endian table cells)
- Helper: `sub_22FAC`, kind `2D_AXIS`, Dim1=32, Dim2=1

### PC 0x69772 (sub_2319C, 2D_AXIS)

Instruction context:

| PC | Word | Decoded |
|----|------|---------|
| 0x69766 | 0x3276 | — |
| 0x69768 | 0x8900 | — |
| 0x6976A | 0x6723 | — |
| 0x6976C | 0xD41B | — |
| 0x6976E | 0x667D | — |
| 0x69770 | 0xD51B | — |
| 0x69772 | 0x4E0B | **JSR @R? (indirect call to sub_2319C)** |
| 0x69774 | 0x0009 | Delay slot |

CFG argument state at call: `r4=0x12C7E, r5=0x12B9E, r6=None` (entry 1/2)
CFG argument state at call: `r4=0x12CBE, r5=0x12BDE, r6=None` (entry 3)

The call passes:
- **R5 = axis vector address**, **R4 = curve data address**
- Helper: `sub_2319C`, kind `2D_AXIS`, Dim1=32, Dim2=1

### Reader Query Register Confirmation (curve_reader_query_register_v1.tsv)

| PC | Curve | Axis addr | R5 role | Data addr | R4 role | Tag |
|----|-------|-----------|---------|-----------|---------|-----|
| 0x069674 | C160 | 0x10F2A | AXIS_ARGUMENT_R5 | 0x1104A | DATA_ARGUMENT_R4 | RAW_ROM_AXIS_ESTABLISHED |
| 0x069674 | C164 | 0x1104A | DATA_ARGUMENT_R4 | 0x10F2A | AXIS_ARGUMENT_R5 | RAW_ROM_AXIS_ESTABLISHED |
| 0x069772 | C174 | 0x12B9E | AXIS_ARGUMENT_R5 | 0x12C7E | DATA_ARGUMENT_R4 | RAW_ROM_AXIS_ESTABLISHED |
| 0x069772 | C176 | 0x12C7E | DATA_ARGUMENT_R4 | 0x12B9E | AXIS_ARGUMENT_R5 | RAW_ROM_AXIS_ESTABLISHED |
| 0x069772 | C177 | 0x12BDE | DATA_ARGUMENT_R4 | 0x12CBE | AXIS_ARGUMENT_R5 | RAW_ROM_AXIS_ESTABLISHED |

All rows tagged `RAW_ROM_AXIS_ESTABLISHED` with:
- `NONE PROMOTED — raw/index/query coordinate only`
- `first consumer not traced; outside this bounded query work`
- `No selector proven for this call row`
- Unresolved: `physical_axis_domain; query_source; physical_units; conversion; interpolation_clamp; downstream_consumer; physical_calibration_identity; reader_query_domain; physical_unit; semantic_name`

---

## 3. Adjudication Discrepancy Investigation

### Source: `lib/romtool/axis_isolation.py`

#### How individual edges receive `accepted` (`_classify_binding_edge`, lines 179-216)

An edge is classified `accepted` when ALL of the following hold:
1. No contradictions, no type width conflict, no count conflict
2. `proximity_weak_only` is False
3. `score >= min_select_score` (default 0.55)
4. NOT missing geometry context (`type_compatibility` not `no_table_axis_type_declared`, `count_dimension_compatibility` not `no_table_dimension_declared`)
5. `role_order_confirmed` is True (default True if absent)
6. `geometry_provisional` is False
7. `shared_call_pcs_evidence_class` is not `same_declaration_callsite_only`

For the three accepted decisions:
- Score 0.60 = type_compatible (0.15) + count_compatible (0.15) + independent_shared_callsite (0.30)
- `role_order_confirmed: True` → passes check 5
- `geometry_provisional: False` → passes check 6
- `address_or_extent_link: "none"` → NO address/extent evidence (0 points)
- But `independent_shared_callsite: True` → +0.30 via `genuine_shared and not has_address_extent_evidence` (line 142)

**Key insight**: An edge with zero address/extent evidence can still reach 0.60 and be classified `accepted` solely on `type_compatible + count_compatible + independent_shared_callsite`. The `independent_shared_callsite` bonus of 0.30 is awarded when `genuine_shared` is True AND there is no address/extent evidence (line 142-144).

#### How parent vector records remain `ambiguous` (`build_axis_isolation_records`, lines 307-323)

After scoring all edges for a vector:
```python
viable_edges = [e for e in scored_edges if e.get("disposition") != "rejected"]
top_score = viable_edges[0]["score"] if viable_edges else 0.0
competing = [e for e in viable_edges[1:] if (top_score - e["score"]) <= ambiguity_margin]
```
- `ambiguity_margin` default = 0.10
- If `competing` is non-empty → `adj_status = "ambiguous"`, `adj_disposition = "ambiguous"`
- If no competing → `adj_status = "selected"`, `adj_disposition = edge's own disposition`

For the three accepted decisions, the parent record's `record_adjudication_status` is `"ambiguous"` because competing edges exist within 0.10 of the top score for that vector. The individual edge is `accepted` but the vector record is `ambiguous` due to competition.

#### How accepted edges have no address/extent link

`_score_binding_edge` line 95: `has_address_extent_evidence = bool(exact_address or extent_overlap)` → False for all three (address_or_extent_link = "none").

Line 142-144:
```python
elif genuine_shared and not has_address_extent_evidence:
    score += 0.30
    reasons.append("independent_shared_callsite")
```

The full 0.30 reader bonus is awarded WITHOUT any address/extent evidence. This is by design — the independence contract explicitly separates address/extent from callsite evidence. But it means an "accepted" edge can rest entirely on structural compatibility (type + count) plus an indirect callsite relationship.

#### How stronger competing edges exist

From the decision data:

**Table 0x1100A** (accepted 0x10F2A at score 0.6):
- 0x10EEA: ambiguous, score 0.75 (HIGHER than accepted)
- 0x106EC: ambiguous, score 0.3
- 0x10F8A: abstained, score 0.25

**Table 0x12C7E** (accepted 0x12BDE at score 0.6):
- 0x12B9E: provisional, score 0.75 (HIGHER than accepted)
- 0x10F2A: ambiguous, score 0.3

The 0.75-scoring competitors exist but are not `accepted` at edge level because they fail check 5 or 6 (role_order_confirmed=False or geometry_provisional=True), making them `provisional` or `ambiguous`. However, they have HIGHER raw scores than the accepted edges.

#### Why contradictory consumer-address pairings are recorded

The `adjudicate_table_dimensions` function (lines 486-707) builds competing associations by looking at `non_rejected_by_table_role` and `non_rejected_by_vector`. It records ALL non-rejected decisions as competing alternatives, regardless of whether their consumer-address pairings match actual reader evidence. The adjudication is purely score-based and does not cross-validate against reader call argument state.

**Root cause classification**: Option 2 — an adjudication defect that permits an unsupported edge to be labelled `accepted`. The `accepted` disposition means "candidate-level evidence sufficiency" (score >= 0.55 with non-contradictory structural evidence), NOT "selected binding" or "target-side proof." This is confirmed by:
- Line 568: `"is_target_proof": False` hardcoded for ALL decisions
- Line 569: `"semantic_equivalence_asserted": False` hardcoded for ALL decisions
- `address_or_extent_link: "none"` for all three accepted decisions

---

## 4. Strongest Genuine Target Path

### Candidate selection

Three reader-supported pairings exist at the call level:

1. **0x10F2A → 0x1104A** (PC 0x69674, sub_22FAC) — C164 match
2. **0x12B9E → 0x12C7E** (PC 0x69772, sub_2319C) — C176 match  
3. **0x12BDE → 0x12CBE** (PC 0x69772, sub_2319C) — C177 match

All three have identical reader evidence quality: same call form (`indirect_jsr` 0x4E0B), same helper kind (`2D_AXIS`), same dimensions (32 uint16), same CFG coverage (`PARTIAL_UNSUPPORTED`). None has a clear advantage in instruction-level evidence.

### Chain demonstration

**ROM vector → reader → index calculation → table/curve data access → dimension role**

| Chain step | 0x10F2A → 0x1104A | 0x12B9E → 0x12C7E | 0x12BDE → 0x12CBE |
|------------|-------------------|-------------------|-------------------|
| ROM vector verified | ✓ (SHA f13ca487, 32 uint16, monotonic) | ✓ (SHA f13ca487, 32 uint16, monotonic) | ✓ (SHA 1d234d4a, 32 uint16, monotonic) |
| Reader call at PC | ✓ (0x69674, sub_22FAC, r5=vec, r4=data) | ✓ (0x69772, sub_2319C, r5=vec, r4=data) | ✓ (0x69772, sub_2319C, r5=vec, r4=data) |
| Index calculation traced | ✗ (first consumer not traced) | ✗ (first consumer not traced) | ✗ (first consumer not traced) |
| Table/curve cell access traced | ✗ (no cell access trace) | ✗ (no cell access trace) | ✗ (no cell access trace) |
| Dimension role (X/Y) confirmed | ✗ (role_order_confirmed=True but no physical evidence) | ✗ (same) | ✗ (same) |
| Selector proven | ✗ (No selector proven for this call row) | ✗ (same) | ✗ (same) |
| Chain status | PARTIAL | PARTIAL | PARTIAL |

**Strongest surviving target-side relationship**: All three pair equally at the reader-call level. The reader passes the axis vector address in R5 and the curve data address in R4 to a `2D_AXIS` helper at each call PC. However, the chain stops at the reader call — no index calculation, cell access, or dimension-role confirmation is traced.

---

## 5. Verdict

**STRUCTURAL_ONLY**

None of the three hybrid-CFG accepted decisions, nor any of the three reader-supported pairings, demonstrates a complete target-side binding.

### Basis

1. **Chain is partial at best**: ROM vector bytes are verified, and reader calls pass axis+data addresses to `2D_AXIS` helpers, but index calculation, table cell access, and dimension-role confirmation are not traced. All reader rows are tagged `RAW_ROM_AXIS_ESTABLISHED` with `NONE PROMOTED — raw/index/query coordinate only`.

2. **`is_target_proof: False` for all decisions**: Hardcoded at `axis_isolation.py:568`. The binding system itself does not claim target-side proof for any decision.

3. **`address_or_extent_link: "none"` for all accepted decisions**: No direct link between vector address/extent and table address/extent. The hybrid-CFG accepted pairings (0x10F2A→0x1100A, 0x12BDE→0x12C7E, 0x12B9E→0x12CBE) are also contradicted by reader call argument state, which passes 0x1104A/0x12C7E/0x12CBE respectively as the data argument alongside the vector.

4. **No X/Y role evidence beyond shape**: `role_order_confirmed: True` is a structural flag, not physical evidence. The reader register's unresolved fields include `physical_axis_domain`, `physical_units`, `conversion`, `downstream_consumer`, `semantic_name`.

5. **Hybrid-CFG pairings are wrong**: The accepted decisions pair vectors with tables that the reader never passes alongside them:
   - 0x10F2A accepted with 0x1100A, but reader passes 0x1104A
   - 0x12BDE accepted with 0x12C7E, but reader passes 0x12CBE
   - 0x12B9E accepted with 0x12CBE, but reader passes 0x12C7E

6. **No minimal code correction is proposed**: The `accepted` disposition is working as designed (score >= threshold, non-contradictory). The issue is interpretation — `accepted` means candidate-level sufficiency, not target binding. No scoring or threshold change is authorized.

### WO90360 Status

WO90360 remains **OPEN**. The audit confirms no accepted decision demonstrates a target binding. The control document's `COMPLETE` status prose is reconciled: WO90360 produced evidence (this trace + the V1 audit) but did not achieve its acceptance criterion of demonstrating at least one real EL19A vector-to-table association with X/Y role evidence beyond shape alone.

---

## 6. Deliverable References

- Post-audit trace: `EVIDENCE/WO90360_HYBRID_CFG_POST_AUDIT_TRACE_V1.md` (this document)
- V1 audit: `EVIDENCE/WO90360_HYBRID_CFG_ACCEPTED_BINDING_AUDIT_V1.md` (commit `0a46b94c`)
- WO90360 control: `CONTROL/WO90360.md`
- Binding decisions: `C:\Users\Vivian\AppData\Local\Temp\kilo\el19a_hybrid_cfg_currentmain\table_binding_decisions.json`
- Scan export: `C:\Users\Vivian\AppData\Local\Temp\kilo\el19a_hybrid_cfg_currentmain\scan_export.json`
- Curve register: `EVIDENCE\EL19A_AXIS_COMPLETION\curve_axis_vectors_v1.jsonl`
- Reader query register: `EVIDENCE\EL19A_AXIS_COMPLETION\curve_reader_query_register_v1.tsv`
- Adjudication source: `lib/romtool/axis_isolation.py` (lines 179-216, 307-323, 568-569)
