# WO70131 native A2L relation audit — 2026-12-03

**Disposition:** evidence-only audit checkpoint. It does not close WO70131 and does not promote donor semantics into EL19A.

## Reproduction sources and identities

| Role | Repository path | SHA-256 / identity | Result |
|---|---|---|---|
| V6 A2L | `EVIDENCE/64811000p2_m.a2l` | `6c1248fb0acf5e80a77ff470cf8e14cda97260b291a556f330967748a7b30a88` | exact input read; Git blob `017f82c337667ead4780eb24316eae5420d88d54` |
| V6 paired ROM image | `EVIDENCE/side project/64810223F121200000.hex` | `8cf39f78efc67f6ae162386454c121fcc6be4771fd624150ca7c2b4102679c0a` | user-confirmed pair; WO65212 addendum validated all 4,614 A2L declared extents |
| Juke A2L | `EVIDENCE/RFCC_2XHK19BDF1.a2l` | `0ad173da11676ef6504bfde507f4c172c45ca3adda1d466a6b13dd61ee5a5d9d` | exact input read; Git blob `b99e142f781c9e6d7982a439609172a069a9a2d8` |
| Juke 06 S19 | `EVIDENCE/side project/9APCTDEM06.s19` | see WO65213 source inventory | three A2L storage-address checks passed (mECUHWNO, mMKLMRTH, mTADVTRSN axis); not an exhaustive all-symbol extent claim |
| donor metadata | `CONTROL/WO70017_DONOR_METADATA.tsv` | `6cf3552a51a8dd19c74de65e51dab5928a9786461a14badde9b800f71289220b` | 12,555-row historical projection |
| target-linked donor symbol crosswalk | `EVIDENCE/EL19A_DONOR_CROSSWALK/donor_symbol_candidate_crosswalk_v1.tsv` | Git blob `39929bfc941cf38bbe345de645e40fb196c55b85` | 1,643 data rows |

The V6 pair is stronger than a family/name inference: WO65212 records explicit user confirmation and a subsequent full address-map/extent check for all 4,614 parsed A2L declarations. Juke is included only as the exact A2L plus 06 image used by the prior validation; WO65213 independently checks three representative storage addresses, not every declaration. Juke08 is not treated as an independent A2L/image pair.

## Native V6 A2L relationship structure

The A2L was inspected as Shift-JIS-compatible bytes, with relation keywords parsed as ASCII. The counts below are direct block/sub-block counts from the pinned A2L, not inferred from symbol names or address ordering.

| Native record/relation | Count |
|---|---:|
| FUNCTION blocks | 366 (366 unique function names) |
| GROUP blocks | 0 |
| CHARACTERISTIC blocks | 4,456 |
| AXIS_PTS blocks | 158 |
| FUNCTION_LIST references inside CHARACTERISTIC blocks | 5,143 |
| CHARACTERISTIC symbols with one FUNCTION_LIST member | 2,517 |
| CHARACTERISTIC symbols with multiple FUNCTION_LIST members | 923 |
| CHARACTERISTIC symbols with at least one FUNCTION_LIST | 3,440 |
| Distinct function names referenced by FUNCTION_LIST | 318 |
| FUNCTION_LIST names absent from FUNCTION declarations | 0 |

All 5,143 references resolve to declared V6 FUNCTION names. No GROUP block and no FUNCTION-level DEF_CHARACTERISTIC, REF_CHARACTERISTIC or SUB_FUNCTION relation was found. The native link that matters here is CHARACTERISTIC → FUNCTION_LIST → FUNCTION.

### Historical metadata reconciliation

The older `CONTROL/WO70017_DONOR_METADATA.tsv` projection has 4,614 V6 rows, including 158 AXIS_PTS rows and 4,456 CHARACTERISTIC rows. Its scalar `function_group` field is populated for 2,517 records and matches the one native FUNCTION_LIST member for each. It leaves the 923 multi-membership CHARACTERISTIC records with an empty `function_group`; the additional 2,626 membership edges on those 923 records are therefore absent from that single-valued projection.

This explains why the old anchor generator could only group the single-membership subset. v1.2 must preserve the complete membership list, not silently pick a single function, discard additional links, or infer group membership from address/name order.

Examples of multi-membership symbols include `mCANDLMID` (two functions), `mAPPID` (three), `mTGZCLS` and `mTGZCYL` (two each), and `mACONDY` (three). These examples are association records only; they do not assign physical calibration meaning.

## Native Juke A2L relationship structure

| Native record/relation | Count |
|---|---:|
| FUNCTION blocks | 0 |
| GROUP blocks | 0 |
| CHARACTERISTIC blocks | 7,260 |
| AXIS_PTS blocks | 416 |
| FUNCTION_LIST references in CHARACTERISTIC/AXIS_PTS | 0 |

The Juke A2L therefore supplies no native function/group membership from which to build address groups. Its symbols can remain in the target-linked donor crosswalk as typed hypotheses where exact source identity and target matching evidence exist, but v1.2 must not construct Juke function anchors by importing names/groups from V6 or guessing from symbol order.

## Donor-candidate population reconciliation

The 1,643-row candidate crosswalk contains 178 rows with a donor symbol: 148 `DONOR_HYPOTHESIS_ONLY` and 30 `FALSE_FRIEND`. De-duplicating by `(target_address, donor_symbol)` produces exactly 119 unique pairs across the positive and negative-control rows. The positive-only subset is 89 unique pairs; the remaining 30 are explicit false-friend controls. Thus “119 directly supported donor-symbol candidates” is not an accurate description of 119 positive semantic hypotheses. Preserve 119 as the combined deduplicated population only, and report the 89/30 split every time.

The 119 figure is a different population from WO70131’s historical 108-row v1/v1.1 donor-target crosswalk (26 ROM-only, 4 exact-payload symbol, 48 typed V6, 6 constant false-friend, 24 geometry-only constant false-friend). Do not substitute one denominator for the other.

## v1.2 design consequences

1. Extend the relational parser to retain `FUNCTION_LIST` values per CHARACTERISTIC as an explicit multi-valued relation, separate from FUNCTION block DEF/REF links and GROUP membership.
2. Add tests for one, multiple, empty, repeated and unresolved FUNCTION_LIST names; repeated function names must not collapse different characteristic records.
3. Use V6 native FUNCTION_LIST membership for donor-side function anchors. Preserve all 5,143 edges and all 923 multi-membership records.
4. Do not create Juke or CF48D A2L function-group anchors. Juke has no native function/group membership; CF48D is XML/BIN, not an A2L; cross-architecture M4R/Kangoo are excluded from SH705x A2L function anchors.
5. Keep target-linked symbol matches separate from donor-only FUNCTION_LIST anchor records. Code/function alignment is a separate scoring feature and is not established merely because a donor function exists.
6. Rebuild address evidence as local measured islands and evaluate it against held-out/negative-control rows. The v1.1 0.105116 nearest-group value is the baseline; broad min/max spans remain unsupported as a global prior.
7. Keep all donor names, units, axes, conversions and descriptions on the donor side. No XML, Findings, ROM, workbook or calibration catalogue promotion is authorized by this audit.

## Work-order state

WO70131 remains **CLAIMED / OPEN**. This checkpoint is additive and evidence-only. v1/v1.1 remain immutable. The v1.2 parser, tests, generated package and full acceptance/readback are still outstanding.
