# EL19A CD56 / 11FC4 Dimension-Specific Axis and Query Reconciliation V1

**Work order:** WO90091  
**Target ROM:** VERSA f501.bin, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned listing:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Disposition:** EVIDENCE-ONLY; no XML, ROM, LST, A2L, scanner or exporter changed.

## 1. Decision

The persisted helper profile and the dimension assignment in REC-000021 were inverted for the 16×16 0x0CD56 surface.

The actual sub_22D68 wrapper does this:
- R5 is passed to sub_23494: UBYTE breakpoints, multiplied by 16 for comparison.
- R6 is passed to sub_2340C: UWORD breakpoints, compared raw.
- The first search result is converted into the row offset; the second search result becomes the column offset.
- The row offset is multiplied by the 16-UWORD row stride (32 bytes) before the column offset is added.

| Dimension | Role | Axis | Register | Helper | Stored breakpoint comparison |
|---|---|---:|---|---|---:|
| Y | rows | 0x0E2C9 | R5 | sub_23494 | ×16 |
| X | columns | 0x0FEC0 | R6 | sub_2340C | ×1 |

WO65131 independently labels R5/E2C9 as Y and R6/FEC0 as X. The reciprocal curve role of FEC0 remains separate: FEC0 is also a 16-point UWORD curve value vector whose query axis is row 0 of CD56. That dual role does not change its map dimension.

The correct persisted profile is X_shift=1, Y_shift=16, X_axis_register=R6, Y_axis_register=R5.

## 2. Trust twin

The 0x11FC4 payload is byte-identical to 0x0CD56, with corresponding axes 0x128AE and 0x129EE. WO65131 pins its caller at 0x6978E: R5=0x128AE is Y; R6=0x129EE is X. The sub_230E8 path uses matching UBYTE×16 / UWORD×1 helper searches. Preserve the trust map as a distinct placement with its own callers and query chain.

Correct trust profile: Y=0x128AE, R5, ×16; X=0x129EE, R6, ×1.

## 3. Query findings

The TSV contains 26 rows: 8 sub_22D68 callsites × 2 dimensions and 5 sub_230E8 callsites × 2 dimensions.

### Resolved caller operands

| Map / call | Y query (R7 → R5) | X query (stack → R6) |
|---|---|---|
| CD56 @ 0x6968E | U16 FFFF13D8 | sub_22FAC result, staged at FFFF1610 |
| CD56 @ 0x6B1B0 | U16 FFFF143A | U16 FFFF13D8 |
| CD56 @ 0x6B6E0 | U16 FFFF85AC | stack source unresolved |
| CD56 @ 0x6CCA8 | U16 FFFF13D8 | stack source unresolved |
| 11FC4 @ 0x6978E | U16 FFFF196C | sub_2319C result, staged at FFFF177A |

Other caller operands remain explicitly unresolved in the TSV. No stack query has been inferred from a shared address or sibling callsite.

### FFFF85AC — important domain boundary

At CD56 call 0x6B6E0, R7 receives U16 FFFF859C+0x10 = FFFF85AC, which is the Y query because R7 is passed to the R5 row search.

Its bounded producer chain is:
1. FFFF8596 is updated by the timer/counter-derived sub_21BE4 path (WO65092).
2. Callback sub_3470C stores FFFF8596 >> 4 to FFFF85D4.
3. sub_20DCE copies the relevant 40-byte block from FFFF85C4 to FFFF859C; offset +0x10 maps FFFF85D4 to FFFF85AC (WO65099 / WO65103).

This proves timer/counter-derived lineage, not RPM. WO65092 expressly leaves engineering units unresolved. The helper's ×16 applies only to the stored Y breakpoints. The defensible display is raw query-coordinate comparison; do not compose axis × 16 × 3.125 RPM or any RPM conversion.

Snapshot freshness/order and callback execution conditions remain open. This report does not claim every runtime read observes a fresh copy.

## 4. Corrected profile and crosswalk consequence

- Correct sub_22D68: X=R6/sub_2340C/×1; Y=R5/sub_23494/×16.
- Correct sub_230E8: X=R6/sub_2360C/×1; Y=R5/sub_2364C/×16.
- The old profile and V1 axis crosswalk are not silently treated as correct. This report and TSV are the dimension-aware correction source for the successor crosswalk.
- REC-000021's X/Y assignment for CD56 is superseded where it conflicts with target row/column indexing and WO65131's explicit caller orientation.

## 5. Source pins and limitations

- WO70131 helper-chain sub_22D68 JSON: blob 19cbe14c367414996446e87fd16e279e15b54ea4.
- WO70131 helper-chain sub_23494 JSON: blob 8fd0534b1dc18e355d182b53e247b071d9292cf1.
- WO70131 helper-chain sub_2340C JSON: blob 2299e84879372d14ed561a7079e599ce377c1ba9.
- WO65131.md: blob 65555d5cd65037aedf8564730f38029ccd762151.
- WO64972.md: blob 6cf309c09d50549301ec27fe8091b7bbae59fbe1.
- WO64915.md: blob 9d8cadb510ddad2b187351b7465aa9478a1c4c7c.
- WO70009.md: blob a37a354020aa2420bfdc48047d1a6cb7e50f21b1.
- WO65092.md: blob 5427dede8ee9b81d131a4c4bc95d0cf75244e41d.

Remaining work: resolve R7/stack producers for the other callsites, validate each branch/gate and update the complete WO90090 crosswalk without transferring physical units by analogy. No XML changes are authorized by this WO.

## Additional corrected register products

The complete V2 axis/query inputs are now published:
- EVIDENCE/EL19A_AXIS_COMPLETION/map_axis_register_v2.tsv — 128 axis rows, with CD56 and 11FC4 dimension assignments corrected.
- EVIDENCE/EL19A_AXIS_COMPLETION/map_reader_query_register_v2.tsv — full reader/query register with the CD56 and 11FC4 rows reassigned by exact reader dimension; known query operands added where traced.
- EVIDENCE/EL19A_AXIS_COMPLETION/map_axis_vectors_v2.jsonl — vector-to-map dimension links corrected for both placements.
- EVIDENCE/EL19A_HELPER_AXIS_QUERY_MULTIPLIER_CROSSWALK_V2.tsv — 180 rows; all 26 CD56/11FC4 map × dimension × reader rows corrected. FFFF85AC remains timer-derived with no physical-unit conversion.

All V1 source registers remain preserved. V2 files are additive successors; do not combine their dimension labels with V1 rows.
