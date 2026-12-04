# EL19A / M4R Axis-First Crosswalk v1

## Scope and denominator

- Verified EL19A ROM axes: **59** (ROM SHA-256 bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a).
- M4R donor AXIS_PTS declarations: **574** (M4R-746 317; M4R-712 257).
- Pairwise comparisons retained, including NO_MATCH rows: **33866**.
- Target query-register rows: **286** total; **147** include a ROM-axis address.
- Target axes with reader-register context: **59 / 59**.
- Reader-vector concordance conflicts: **0** target axes.

The 9 static user-presentation axes and one implicit runtime query grid are excluded from the numeric ROM-axis denominator.

## Pair classification counts

| Class | Pair rows |
|---|---:|
| AFFINE_NORMALIZED_SHAPE_EXACT_NONLINEAR | 8 |
| CORRELATION_ONLY_WEAK | 137 |
| DONOR_RAW_VECTOR_UNAVAILABLE | 1003 |
| EXACT_RAW_VECTOR_COMPATIBLE_REPRESENTATION | 2 |
| GENERIC_LINEAR_OR_MONOTONIC_SHAPE_ONLY | 103 |
| NO_MATCH | 2378 |
| POINT_COUNT_MISMATCH | 30235 |

## Highest-ranked target-axis leads

These are structural comparisons only. M4R-746 and M4R-712 are related engine-family observations, not independent confirmations.

| EL19A axis | M4R source | M4R AXIS_PTS | Address | Match class | Evidence | Linked EL19A curves |
|---|---|---|---|---|---|---|
| 0x0E09A | M4R-712 | ldp_tco_ip_nr_mpl | 0xA0027258 | EXACT_RAW_VECTOR_COMPATIBLE_REPRESENTATION | VERY_HIGH_STRUCTURAL (100) | 0x0EBE8 |
| 0x0E09A | M4R-746 | ldp_tco_ip_nr_mpl | 0xA0022F0C | EXACT_RAW_VECTOR_COMPATIBLE_REPRESENTATION | VERY_HIGH_STRUCTURAL (100) | 0x0EBE8 |
| 0x0FBA8 | M4R-712 | Ctb_is_n_d_dif | 0xA0023274 | AFFINE_NORMALIZED_SHAPE_EXACT_NONLINEAR | HIGH_SHAPE_ONLY (74) | 0x1003E |
| 0x0FBA8 | M4R-712 | Ctb_is_n_dif | 0xA00282B4 | AFFINE_NORMALIZED_SHAPE_EXACT_NONLINEAR | HIGH_SHAPE_ONLY (74) | 0x1003E |
| 0x0FBA8 | M4R-712 | Ctb_is_n_i_dif | 0xA002D11C | AFFINE_NORMALIZED_SHAPE_EXACT_NONLINEAR | HIGH_SHAPE_ONLY (74) | 0x1003E |
| 0x0FBA8 | M4R-712 | Ctb_is_n_p_dif | 0xA002B914 | AFFINE_NORMALIZED_SHAPE_EXACT_NONLINEAR | HIGH_SHAPE_ONLY (74) | 0x1003E |
| 0x0FC40 | M4R-712 | Ctb_is_n_d_dif | 0xA0023274 | AFFINE_NORMALIZED_SHAPE_EXACT_NONLINEAR | HIGH_SHAPE_ONLY (74) | 0x110DA |
| 0x0FC40 | M4R-712 | Ctb_is_n_dif | 0xA00282B4 | AFFINE_NORMALIZED_SHAPE_EXACT_NONLINEAR | HIGH_SHAPE_ONLY (74) | 0x110DA |
| 0x0FC40 | M4R-712 | Ctb_is_n_i_dif | 0xA002D11C | AFFINE_NORMALIZED_SHAPE_EXACT_NONLINEAR | HIGH_SHAPE_ONLY (74) | 0x110DA |
| 0x0FC40 | M4R-712 | Ctb_is_n_p_dif | 0xA002B914 | AFFINE_NORMALIZED_SHAPE_EXACT_NONLINEAR | HIGH_SHAPE_ONLY (74) | 0x110DA |

## Reader and semantic boundary

Reader/query metadata is joined by exact target axis address; each curve/callsite row is preserved and its vector ID and values are checked independently.

For 0x110DA, the immediate query remains U8[FFFF84BE], zero-extended into the lookup query register. Its upstream writer and physical domain remain unresolved. A matching M4R axis is not permission to label it coolant temperature or transfer M4R conversion units.

## Donor relationship context

Each pair retains donor conversion declarations, input quantity and MEASUREMENT joins, characteristic AXIS_PTS references, FUNCTION DEF/REF, FUNCTION_LIST and GROUP declarations.

## Interpretation limits

- Exact breakpoint equality or affine-normalized shape is structural evidence only; neither proves shared calibration meaning.
- Similar point counts, monotonicity, linear ramps and Pearson correlation are weak evidence.
- Donor units and conversions are never substituted for the unresolved target physical domain.
- No target XML, axis, query register or semantic finding is modified by this crosswalk.

The compressed TSV contains every target-axis × donor-axis pair; the JSON manifest contains per-target reader context and the top candidate records.


## Query-source clarification for exact axis match 0x0E09A

For curve 0x0EBE8 / axis 0x0E09A, the target reader query is R6 = U8[FFFF849A], loaded at 0x4DAD4–0x4DAD6 in sub_4DAB0 and consumed by sub_22EFC at 0x4DB1A. The FFFF85A9 read at 0x4DB16 is a separate R0 input to subsequent arithmetic. The immediate source chain for FFFF849A is proven: sub_20DCE copies U8[FFFF84A4] to U8[FFFF849A], with the source byte written by sub_3723C@0x3798E. Its engineering domain and physical units remain unresolved. The two exact donor vector matches remain structural-only; no TCO semantic promotion is justified.


## FFFF849A source-chain clarification

The exact target query for 0x0E09A / 0x0EBE8 is sourced from a ten-byte runtime snapshot copied from FFFF84A4 by sub_20DCE@0x20E36. FFFF84A4 is a quotient-derived byte written at sub_3723C@0x3798E and shared by CAN PID $43 Absolute Load serialization. The full source-byte engineering units and the map's physical purpose remain unresolved. The M4R tco/Celsius annotation is not transferred.
