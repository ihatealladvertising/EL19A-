# EL19A CD56 / 11FC4 Exact Caller Query and Branch Reconciliation V2

**WO:** WO90091 — OPEN (flat work-pool; no owner reservation)  
**Target:** VERSA f501.bin, SHA-256 bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Listing:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Purpose:** Supersedes V1 query operands for all 8 CD56 and 5 trust-reader callsites. No XML or code changed.

## 1. Axis/dimension contract

The exact sub_22D68 row-major helper contract is Y=R5/E2C9/UBYTE×16 and X=R6/FEC0/UWORD×1. The first search result supplies the row offset and the second the column offset. Trust 11FC4 uses the matching-shape sub_230E8 contract: Y=R5/128AE/UBYTE×16; X=R6/129EE/UWORD×1. The persisted snapshot JSON and V2 axis/query registers have been corrected; V1 remains preserved as historical input.

## 2. CD56 exact callsite operands

| Call PC | Y query (R7 / R5 row) | X query (stack / R6 column) | Call-path condition |
|---|---|---|---|
| 0x66150 | U16 FFFF13D8 | literal 0xFFFF | Both branches at 0x66110 converge at loc_6613E; lookup follows |
| 0x6968E | U16 FFFF13D8 | sub_22FAC result; staged at FFFF1610 | Caller branches converge at loc_6966E; curve lookup at 0x69674 precedes map lookup |
| 0x6B1B0 | U16 FFFF13D8 | sub_22FAC result; stack arg_0 | sub_6B160 bypasses lookup when FFFF8B52.bit5 is clear; executes when set |
| 0x6B25C | U16 FFFF13D8 | literal 0xFFFF | Lookup follows sub_6AF84 |
| 0x6B6E0 | U16 FFFF85AC | literal 0x0000 (IVECT1) | Skipped when U16[r10+0x5FE] >= U16[FFFF1D12+0x60]; r10 base unresolved |
| 0x6CCA8 | U16 FFFF13D8 | literal 0x0000 (IVECT1) | sub_6CC22 returns early if FFFF864A.bit6 or FFFF1DE9.bit7 is set |
| 0x6FBDA | U16 FFFF13D8 | sub_22FAC result; staged at FFFF2B78 | sub_6FADC selects the lookup path via FFFF8405.bit0; path reaches loc_6FBB8 |
| 0x6FC40 | U16 FFFF13D8 | literal 0xFFFF | Separate routine calls map only on FFFF8405.bit0-set path; bit-clear path uses sub_22F80 |

All stack operands are UWORD values at caller SP+2, which is the reader's stack arg_0. Literal 0xFFFF and 0 are sentinels, not physical query values. The sub_22FAC results are curve-interpolation outputs, not directly named engineering values.

## 3. FFFF13D8 producer boundary

All seven callsites using FFFF13D8 read a UWORD from FFFF1054+0x384. The apparent store at PC 0x60F12 is not a writer to this cell: its enclosing function sub_5FA70 sets GBR=FFFF8E54 at 0x5FA86, so mov.l r0,@(0x384,gbr) targets FFFF91D8. The pinned listing therefore does not establish a producer for FFFF13D8. Treat its producer, update context and physical domain as unresolved; do not transfer the FFFF91D8 writer's source semantics by offset analogy. The query width and caller operand remain proven UWORD reads; global alternate-writer completeness is not claimed.

## 4. FFFF85AC producer/domain

At 0x6B6E0 the Y query is U16[FFFF859C+0x10] = FFFF85AC. Its bounded lineage is `U16[FFFF8596] >> 5 -> FFFF85D4`, then the 0x20F08 `sub_20DCE` call to `sub_21FFC` with source FFFF85C4, destination FFFF859C and length 0x28; offset +0x10 maps FFFF85D4 to FFFF85AC. WO65092 identifies timer/counter lineage but leaves engineering units unresolved. The reader's ×16 is only the Y breakpoint comparison factor. No RPM conversion is supported. Snapshot freshness/order and callback execution remain open.

## 5. Derived X query operands

- At 0x6968E, X receives the sub_22FAC result from data 0x1104A / axis 0x10F2A; the result is stored at FFFF1054+0x5BC = FFFF1610 and passed on the stack. Its R6 input is the zero-extended caller R7 computed before 0x69674; the physical domain remains unresolved.
- At 0x6B1B0, X receives sub_22FAC output from data 0x1100A / axis 0x10EEA. Its R6 query input is the sub_21BE4 result computed using U16 FFFF13D8 and timer/counter inputs. No physical unit is inferred.
- At 0x6FBDA, X receives the same data/axis sub_22FAC output, stored at FFFF2150+0xA28 = FFFF2B78; its R6 query input is likewise sub_21BE4-derived from FFFF13D8.
- At trust call 0x6978E, X receives sub_2319C output, staged at FFFF1054+0x726 = FFFF177A. Y/R7 is U16 FFFF196C. Both query domains remain unresolved.

## 6. Trust twin caller operands

All five sub_230E8 callers now have exact R7 and stack arg_0 sources. Y/R7 is U16 FFFF196C at 0x6978E, 0x6A3CA, 0x6A6F2, 0x6A7D4 and 0x6FED4. X/stack is respectively: sub_2319C result staged at FFFF177A; sub_2319C result; literal 0xFFFF; literal 0; and sub_2319C result. The producer of FFFF196C remains unresolved; no physical unit is assigned.

## 7. Outputs and supersession

- EVIDENCE/EL19A_CD56_AXIS_QUERY_RECONCILIATION_V2.tsv — 26 rows; exact query operands and branch notes.
- EVIDENCE/EL19A_HELPER_AXIS_QUERY_MULTIPLIER_CROSSWALK_V2.tsv — corrected map × dimension × reader rows and exact query operands.
- EVIDENCE/EL19A_AXIS_COMPLETION/map_axis_register_v2.tsv.
- EVIDENCE/EL19A_AXIS_COMPLETION/map_reader_query_register_v2.tsv.
- EVIDENCE/EL19A_AXIS_COMPLETION/map_axis_vectors_v2.jsonl.

V2 supersedes V1 for the CD56/11FC4 dimension and query fields. Remaining WO90091 work is to complete the four unresolved trust caller query paths, verify global alternate writers/snapshot freshness where material, and hand off the final corrected inputs to WO90043. The active v6 XML remains untouched.

## Addendum — direct trust-reader helper and caller operand closure (2026-12-05)

The trust reader is now direct instruction-level proof, not merely a matching-shape inference. sub_230E8 at 0x230F2 calls sub_2364C on R5; at 0x23102 calls sub_2360C on R6; it shifts the first result at 0x2310C and jumps to loc_235B0. loc_235B0 at 0x235B6 multiplies the first index by the row stride and uses the second index as column offset. Therefore 11FC4 Y=0x128AE/R5/UBYTE×16 and X=0x129EE/R6/UWORD×1.

All five trust-reader callsites now have exact R7 and stack arg_0 operands:

| Call PC | Y query (R7) | X query (stack arg_0) | Path note |
|---|---|---|---|
| 0x6978E | U16 FFFF196C | sub_2319C result staged at FFFF177A | caller path through sub_2319C |
| 0x6A3CA | U16 FFFF196C | sub_2319C result | call only when FFFF8B52.bit5 clear |
| 0x6A6F2 | U16 FFFF196C | literal 0xFFFF | status branches converge at loc_6A6DA |
| 0x6A7D4 | U16 FFFF196C | literal 0 | unconditional within sub_6A7B8 |
| 0x6FED4 | U16 FFFF196C | sub_2319C result | sub_21BE4 branch alternatives converge before lookup |

The producer of FFFF196C (U16[FFFF1860+0x10C]) remains unresolved in the pinned listing cross-reference. This is an explicit boundary, not a reason to borrow the producer of FFFF13D8 or another nearby RAM cell. No physical unit is assigned to FFFF196C or to the derived sub_2319C outputs.

This addendum supersedes the earlier V2 sentence that four trust caller query pairs remained unresolved. All 5 trust caller operand pairs are now traced; the RAM producer/domain of FFFF196C remains open.


## 2026-12-31 erratum — sub_6B160 FFFF8B52.bit5 gate polarity

The earlier V2 row for call PC `0x6B1B0` reversed the shared `sub_6B160` gate polarity. Target instructions at `0x6B172–0x6B174` are `TST #0x20,r0` followed by `BT loc_6B21C`. SH-2 TST sets T when the masked bit is zero, so the branch bypasses the lookup block when `FFFF8B52.bit5` is **clear**; the `0x0CD56` and `0x0D856` lookups execute when bit 5 is **set**. This supersedes the earlier V2 table wording and the opposite Gemini operating-note shorthand. The corrected gate does not assign a higher-level mode meaning to the bit.
