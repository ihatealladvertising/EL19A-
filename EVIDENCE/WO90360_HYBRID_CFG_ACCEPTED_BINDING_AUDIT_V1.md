# WO90360 Hybrid-CFG Accepted Binding Audit V1

## Scope

Audit the three hybrid-CFG accepted vector-to-table binding decisions from the WO90344 V2 hybrid-CFG benchmark (fresh current-main run) and determine whether at least one represents a defensible target-side binding supported by actual helper/reader/consumer evidence.

Run bundle: `C:\Users\Vivian\AppData\Local\Temp\kilo\el19a_hybrid_cfg_currentmain`
ROM: `VERSA f501.bin`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`, 1,048,576 bytes, FID 8CMCKRN5 (SH7058/SH705822N, big-endian)
Binding file: `table_binding_decisions.json` (241,641,957 bytes, 65,765 decisions)

## Accepted Decisions Summary

| # | Vector | Count | Type | Table | Shared PC | Score | is_target_proof | address_or_extent_link | record_adjudication_status |
|---|--------|-------|------|-------|-----------|-------|-----------------|------------------------|---------------------------|
| 1 | 0x10F2A | 32 | uint16 | 0x1100A | 0x69674 | 0.6 | False | none | ambiguous |
| 2 | 0x12BDE | 32 | uint16 | 0x12C7E | 0x69772 | 0.6 | False | none | ambiguous |
| 3 | 0x12B9E | 32 | uint16 | 0x12CBE | 0x69772 | 0.6 | False | none | ambiguous |

All three decisions share identical evidence profile:
- Evidence: `type_compatible`, `count_compatible`, `independent_shared_callsite`
- Reason codes: `sufficient_noncontradictory_evidence`
- Role order confirmed: True
- Geometry provisional: False
- Proposed dimension role: axis1 (label X)
- Table provider: `helper_candidate` (single provider)
- `is_target_proof`: False
- `semantic_equivalence_asserted`: False

## Vector Data (direct ROM readback, verified)

| Vector | Address | Values (first 8 / last 2) | SHA-256 | Monotonic |
|--------|---------|---------------------------|---------|-----------|
| 0x10F2A | 0x10F2A | 2824,2873,...,48525,53333 | f13ca487... | Yes |
| 0x12B9E | 0x12B9E | 2824,2873,...,48525,53333 | f13ca487... | Yes |
| 0x12BDE | 0x12BDE | 0,503,...,30460,45187 | 1d234d4a... | Yes |

Vectors 0x10F2A and 0x12B9E are byte-identical (same SHA-256 `f13ca487...`) yet are accepted for different tables (0x1100A and 0x12CBE respectively).

## Table Data (direct ROM readback, verified)

| Table | Address | Values (first 8 / last 2) | SHA-256 | Monotonic |
|-------|---------|---------------------------|---------|-----------|
| 0x1100A | 0x1100A | 0,3072,...,63488,64512 | — | Yes |
| 0x12CBE | 0x12CBE | 0,3072,...,63488,64512 | — | Yes |
| 0x12C7E | 0x12C7E | 64512,64544,...,65472,65535 | — | Yes |

Tables 0x1100A and 0x12CBE are byte-identical (same values 0-64512 step 3072) yet are accepted for different vectors (0x10F2A and 0x12B9E respectively).

## Shared Call PC Code Context

**PC 0x69674** (vector 0x10F2A → table 0x1100A):
```
0x69674: 4E0B <-- PC (BRA d8 / BSR-like)
0x69676: 0009
0x69678: 6203
```

**PC 0x69772** (vectors 0x12BDE/0x12B9E → tables 0x12C7E/0x12CBE):
```
0x69772: 4E0B <-- PC
0x69774: 0009
0x69776: 6203
0x69778: 901B
```

## Cross-Evidence: curve_axis_vectors_v1.jsonl Conflicts

The curve register (post-scan navigation evidence) records different pairings than the hybrid-CFG accepted decisions:

| Curve | Data Address | Y Axis Address | Paired Axis Address | Target Validation |
|-------|-------------|----------------|---------------------|-------------------|
| C160 | 0x10F2A | Y Axis | 0x1104A | verified;hash_match=TRUE |
| C164 | 0x1104A | Y Axis | 0x10F2A | verified;hash_match=TRUE |
| C174 | 0x12B9E | Y Axis | 0x12C7E | NOT_PRESENT_IN_PINNED_291_CANDIDATE_EXPORT (source-only) |
| C175 | 0x12BDE | Y Axis | 0x12CBE | NOT_PRESENT_IN_PINNED_291_CANDIDATE_EXPORT (source-only) |
| C176 | 0x12C7E | Y Axis | 0x12B9E | verified;hash_match=TRUE |
| C177 | 0x12CBE | Y Axis | 0x12BDE | verified;hash_match=TRUE |

Conflicts with hybrid-CFG accepted decisions:
1. **0x10F2A**: Curve records pair 0x10F2A with axis 0x1104A (C160/C164), but hybrid-CFG bound it to table 0x1100A — a different address with different data (0x1104A = 64512-65535, 0x1100A = 0-64512 step 3072).
2. **0x12B9E**: Curve record C174 pairs 0x12B9E with axis 0x12C7E, but hybrid-CFG bound 0x12B9E to table 0x12CBE. Meanwhile C176 pairs 0x12C7E (data) with 0x12B9E (axis), and C175 pairs 0x12CBE (data) with 0x12BDE (axis). The hybrid-CFG accepted 0x12B9E→0x12CBE and 0x12BDE→0x12C7E, which reverses the curve-record pairings.
3. **0x12BDE**: Curve record C175 pairs 0x12BDE with axis 0x12CBE, but hybrid-CFG bound 0x12BDE to table 0x12C7E.

## Cross-Evidence: curve_reader_query_register_v1.tsv Reader Evidence

Reader register evidence at the shared call PCs confirms actual reader calls but contradicts the hybrid-CFG pairings:

| PC | Curve | Vector Address | Register | Role | Table Address | Register | Role |
|----|-------|---------------|----------|------|---------------|----------|------|
| 0x069674 | C160 | 0x10F2A | R5 | AXIS_ARGUMENT | 0x1104A | R4 | DATA_ARGUMENT |
| 0x069674 | C164 | 0x1104A | R4 | DATA_ARGUMENT | 0x10F2A | R5 | AXIS_ARGUMENT |
| 0x069772 | C174 | 0x12B9E | R5 | AXIS_ARGUMENT | 0x12C7E | R4 | DATA_ARGUMENT |
| 0x069772 | C176 | 0x12C7E | R4 | DATA_ARGUMENT | 0x12B9E | R5 | AXIS_ARGUMENT |
| 0x069772 | C177 | 0x12BDE | R4 | DATA_ARGUMENT | 0x12CBE | R5 | AXIS_ARGUMENT |

At PC 0x69674, reader evidence shows 0x10F2A and 0x1104A together — but hybrid-CFG bound 0x10F2A to 0x1100A (not 0x1104A).
At PC 0x69772, reader evidence shows 0x12B9E and 0x12C7E together — but hybrid-CFG bound 0x12B9E to 0x12CBE and 0x12BDE to 0x12C7E.

All reader rows are tagged `RAW_ROM_AXIS_ESTABLISHED` with `NONE PROMOTED — raw/index/query coordinate only`, `first consumer not traced; outside this bounded query work`, `No selector proven for this call row`.

## Competing Associations

**Table 0x1100A** (accepted: 0x10F2A at score 0.6):
- 0x10EEA: ambiguous, score 0.75 (HIGHER than accepted)
- 0x106EC: ambiguous, score 0.3
- 0x10F8A (int16): abstained, score 0.25
- 0x10F8A (uint16): abstained, score 0.25
- 0x1100A: abstained, score 0.25

**Table 0x12C7E** (accepted: 0x12BDE at score 0.6):
- 0x12B9E (uint16): provisional, score 0.75 (HIGHER than accepted)
- 0x10F2A: ambiguous, score 0.3
- 0x12B7E (int16/uint16): ambiguous, score 0.25 each
- 0x12B8E (int16): ambiguous, score 0.25

**Table 0x12CBE** (accepted: 0x12B9E at score 0.6):
- All competitors ambiguous at score 0.3 or lower

## Adjudication Gaps

For all three accepted decisions:
1. `address_or_extent_link: "none"` — no direct link between vector address/extent and table address/extent
2. `is_target_proof: False` — explicitly not target-side proof
3. `record_adjudication_status: ambiguous` — adjudication record itself is ambiguous
4. Evidence independence: `address_or_extent_channel: false`, `same_declaration_callsite_channel: false` — only `independent_shared_callsite_channel: true`
5. No `table_generation_methods` recorded for any table candidate
6. No `alternative_interpretations` recorded (empty arrays)
7. `contradictions: []` for all — no contradictions detected, but also no positive confirmations beyond structural compatibility

## Verdict

**STRUCTURAL_ONLY**

None of the three accepted hybrid-CFG decisions represents a defensible target-side binding supported by actual helper/reader/consumer evidence.

### Basis

1. **`is_target_proof: False` for all three** — The binding system itself explicitly states none of these is target-side proof.

2. **`address_or_extent_link: "none"` for all three** — There is no direct evidence linking the vector's address range to the table's address range. The binding rests on type compatibility, count compatibility, and an indirect shared-callsite relationship only.

3. **Evidence is structural, not trace-based** — `type_compatible` and `count_compatible` are dimensional/shape checks. `independent_shared_callsite` shows the vector consumer and table provider share a call PC, but does not prove the vector is used as an index into the specific table cells. No cell-access trace, no selector proof, no index-bounds verification.

4. **Reader evidence contradicts the accepted pairings** — At shared call PC 0x69674, reader evidence pairs 0x10F2A with 0x1104A (curve records C160/C164), but the hybrid-CFG bound 0x10F2A to 0x1100A. At PC 0x69772, reader evidence pairs 0x12B9E with 0x12C7E, but the hybrid-CFG bound 0x12B9E to 0x12CBE and 0x12BDE to 0x12C7E. The reader register evidence (R4/R5 axis/data arguments at the same call site) supports different vector-table pairings than the accepted decisions.

5. **Curve-record conflicts** — Curve records C160/C164 pair 0x10F2A with axis 0x1104A, not table 0x1100A. Curve records C176/C177 pair 0x12C7E with 0x12B9E and 0x12CBE with 0x12BDE, reversing the hybrid-CFG accepted bindings for 0x12BDE→0x12C7E and 0x12B9E→0x12CBE.

6. **Identical data, different bindings** — Vectors 0x10F2A and 0x12B9E are byte-identical yet accepted for different tables. Tables 0x1100A and 0x12CBE are byte-identical yet accepted for different vectors. This symmetry-breaking is not justified by any evidence in the decisions.

7. **Higher-scoring competitors exist** — For table 0x1100A, vector 0x10EEA has score 0.75 (ambiguous) vs. accepted 0x10F2A at 0.6. For table 0x12C7E, vector 0x12B9E has score 0.75 (provisional) vs. accepted 0x12BDE at 0.6. The accepted decisions are not the strongest candidates.

8. **No promotion beyond raw axis establishment** — All reader register rows are tagged `RAW_ROM_AXIS_ESTABLISHED` with `NONE PROMOTED — raw/index/query coordinate only`, `No selector proven`, and `first consumer not traced`.

### Recommendation

WO90360 remains OPEN. The three hybrid-CFG accepted decisions are structural associations only — they satisfy type, count, and indirect callsite compatibility but lack target-side proof, address/extent linkage, cell-access trace, and selector verification. No accepted decision meets the acceptance criterion of "at least one real EL19A vector-to-table association is demonstrated if supported by target data" with "X/Y role has evidence beyond shape alone."

Further work would require: (a) direct reader trace showing vector index used to access specific table cells, (b) address/extent linkage between vector and table, or (c) selector/index bounds proof. None of these are present in the current evidence.

## Deliverable References

- Binding decisions: `C:\Users\Vivian\AppData\Local\Temp\kilo\el19a_hybrid_cfg_currentmain\table_binding_decisions.json`
- Run manifest: `C:\Users\Vivian\AppData\Local\Temp\kilo\el19a_hybrid_cfg_currentmain\run_manifest.json`
- Curve register: `EVIDENCE\EL19A_AXIS_COMPLETION\curve_axis_vectors_v1.jsonl`
- Reader query register: `EVIDENCE\EL19A_AXIS_COMPLETION\curve_reader_query_register_v1.tsv`
- WO90360 control: `CONTROL\WO90360.md`
- WO90360 binding trace (pattern-first): `EVIDENCE\WO90360_BINDING_TRACE.md`
