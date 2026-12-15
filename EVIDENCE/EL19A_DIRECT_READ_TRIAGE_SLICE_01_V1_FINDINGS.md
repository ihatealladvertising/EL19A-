# EL19A Direct-Read Triage Slice 01 — Findings Note

**Work Order:** WO90297  
**Date:** 2026-12-15  
**Slice:** First 100 scalar candidates by address order (0x04000–0x06013)  
**Evidence:** `EVIDENCE/EL19A_DIRECT_READ_TRIAGE_SLICE_01_V1.tsv` (100 rows)

## Slice Selection
- Deterministic: first 100 entries from `catalogue_v22_enhanced.json` scalar_candidates[] (already sorted by address)
- Address range: 0x04000–0x06013 (16384–24595 decimal)
- All candidates use `mov.w` (16-bit pool loads); 3 also have array-like deref hints

## V22 Representation
- **100/100 not represented** in V22 XML (EL19A_release1_conservative.xml)
- No matches to V22 table bases (254 tables) or child axes (104 axes)
- No alias/overlap within V22 table extents
- This low-address region (0x04000–0x06013) appears absent from V22 scope

## Classification Summary
| Classification | Count | Notes |
|---|---|---|
| `scalar_like_read` | 97 | Single or multiple `mov.w` pool loads, no array deref hints |
| `indexed_array_like_read` | 3 | Deref hints include `uint8_array` or `uint32_array` |
| `possible_calibration_payload` | 0 | Would require V22 representation |
| `code_constant_reference` | 0 | All addresses ≥ 0x04000 (above vector table) |
| `alias_overlap` | 0 | No V22 extent overlap |

## Indexed/Array-like Candidates (Strongest for Follow-up)
1. **0x04F22** (addr 20258): ref_count=10, deref_hints=`uint8,uint8_array`, 10 callers across 0x33196–0xB2634
2. **0x04F26** (addr 20262): ref_count=7, deref_hints=`uint8_array`, 7 callers across 0x43C9A–0x97BF4
3. **0x052F7** (addr 21239): ref_count=1, deref_hints=`uint32_array`, 1 caller at 0x8DF66

These three show array-like access patterns (indexed reads) and have the highest ref_counts in the slice. They are the strongest candidates for a follow-up bounded slice.

## High-Ref-Count Scalar-like Candidates
Top 5 by ref_count (all `scalar_like_read`):
- 0x0600C (addr 24588): ref_count=27, callers at 0x3319A, 0x5E814, 0x60262, 0x63624, 0x6373A...
- 0x0420B (addr 16907): ref_count=14, callers at 0x294AE, 0x46F52, 0x573BE, 0x573CA, 0x68FF6...
- 0x04F22 (addr 20258): ref_count=10 (also array-like)
- 0x04F26 (addr 20262): ref_count=7 (also array-like)
- 0x04008 (addr 16392): ref_count=17, callers at 0x3E76C, 0x4F772, 0x5242A, 0x61A08, 0x643A2...

## Access Patterns
- **All 100**: `mov.w @(disp, pc), rn` — PC-relative 16-bit literal pool loads
- **Read width**: 16-bit exclusively (no `mov.l` in this slice)
- **Deref hints**: 97 none, 2 `uint8_array`, 1 `uint32_array`, 1 `uint8,uint8_array`
- **Caller distribution**: Spread across ROM (0x27D68–0xC2306), no single dominant routine

## Next Slice Boundary
**Recommended next slice:** Candidates 100–199 (address range ~0x06013–0x08xxx)  
**Rationale:** Continue deterministic address-order traversal. The next 100 candidates will cover the next address range and may include candidates with `mov.l` (32-bit) loads and different V22 representation status.

## Unresolved Items
- No physical meanings, units, or dimensions inferred
- No extent/dimensions established (pool loads only give element width, not array bounds)
- Caller routine identification pending (requires CFG/function boundary analysis)
- V22 absence does not imply non-existence; may be V22 scope gap

## Acceptance Checklist
- [x] 100 candidates selected deterministically (first 100 by address)
- [x] Routine/caller PCs recorded (ref_pcs)
- [x] Read width recorded (16-bit for all)
- [x] Access pattern recorded (pool load; 3 array-like)
- [x] Address recorded
- [x] V22 representation status recorded (all not_represented)
- [x] Source references recorded (ref_pcs, load_forms, deref_hints)
- [x] Classification assigned with evidence pointer
- [x] Unresolved candidates remain unresolved
- [x] No XML changes
- [x] TSV evidence file created

## Next Eligible Work Order
**WO90298** — Reconcile CFG helper-backed addresses against V22 (depends on WO90295, which is closed)