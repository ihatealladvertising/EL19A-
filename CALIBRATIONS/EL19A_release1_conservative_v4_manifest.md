# EL19A Release 1 Conservative v4 — target-verified map and curve query axes

**Status:** PUBLISHED — XML, reconciliation ledger, and scope matrix read back exactly from remote `main`  
**Target:** Nissan EL19A / MR18DE MT / SH7058 / FID `8CMCKRN5`  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Release lineage and artifacts

| Role | Path | Git blob SHA |
|---|---|---|
| Prior conservative XML | `CALIBRATIONS/EL19A_release1_conservative.xml` | `d4b7f4568bcabe23aea49e3b0f7676ac6612d275` |
| v2 — A0F2/A8A2 raw fixed grids | `CALIBRATIONS/EL19A_release1_conservative_v2.xml` | `b8d553f36c14be31656af4bc448f9368865f6640` |
| v3 — 0D8D6 structural HOLD | `CALIBRATIONS/EL19A_release1_conservative_v3.xml` | `aac26ebea90cec26961d27286c73ebc552f414a4` |
| **v4 — current successor** | `CALIBRATIONS/EL19A_release1_conservative_v4.xml` | `241ea2b06f76bcbdd87123f067be777fe228b578` |
| Query-grid reconciliation | `EVIDENCE/EL19A_AXIS_COMPLETION/curve_axis_grid_reconciliation_2026-12-03.tsv` | `77961483df86744b7c7ff916c58da18da0c608ea` |
| Scope matrix | `CALIBRATIONS/RELEASE1_SCOPE_MATRIX_R3.csv` | `fc5c514e22f8a1769afcf3ed7d85d68ca2a036d2` |
| Map axis register v1 | `EVIDENCE/EL19A_AXIS_COMPLETION/map_axis_register_v1.tsv` | `130715f65b523a1d507d0c1c037d1de2b39b637d` |
| Map query register v1 | `EVIDENCE/EL19A_AXIS_COMPLETION/map_reader_query_register_v1.tsv` | `1830cf391e0757a5686b7fe1185c7827dccfed57` |
| Curve structure/axis register v1 | `EVIDENCE/EL19A_AXIS_COMPLETION/deferred_185_curve_register_v1.tsv` | `57d09fa0d7f0f007a94162de6283eadf5e81f5af` |
| Curve reader/query register v1 | `EVIDENCE/EL19A_AXIS_COMPLETION/curve_reader_query_register_v1.tsv` | `f5f57f00f3d60c15162c97e853fabc3603ba8efb` |

## What changed in v4

v4 preserves the v3 object set and applies **61 additional target-backed Y-axis corrections** to 2D curve objects.

The earlier curve register's `axis_static_values` and the query register's `axis_raw_values_or_grid` fields retain sample-index presentation values in these cases. The runtime query register separately records the actual target helper's ordered query knots in `ordered_query_transform` and `lookup_search_interpolation_clamp`. The correction reconciles those reader-derived knots to the static Y-axis displayed in RomRaider; it does not treat the stored index placeholder as the runtime operating axis.

For each of the 61 rows:
- The curve address has a target candidate record with `verified;hash_match=TRUE`.
- All joined curve query rows are target-class `DEFERRED_TARGET_CANDIDATE`, with source class `IMPLICIT_FIXED_GRID`.
- All reader variants for that address agree on one explicit fixed query-grid transform.
- Query rows are pinned to the exact target ROM SHA-256 above.
- The generated grid length agrees with the target curve point count and XML Y-axis count.
- The prior XML axis values are preserved in the reconciliation TSV alongside the replacement values, query row IDs, reader PCs, payload hash and unresolved boundary.

### Grid family accounting

| Raw target query grid | Curves corrected |
|---|---:|
| UBYTE: `0,8,...,248` | 1 |
| UBYTE: `0,64,128,192` | 2 |
| UBYTE: `0,32,...,224` | 34 |
| UBYTE: `0,16,...,240` | 11 |
| UWORD BE: `0,0x4000,0x8000,0xC000` | 1 |
| UWORD BE: `0,0x2000,...,0xE000` | 4 |
| UWORD BE: `0,0x1000,...,0xF000` | 8 |
| **Total** | **61** |

For UWORD query grids, the static axis storage was corrected from an 8-bit index placeholder to `uint16`, big-endian, with `Raw_UWORD` scaling. UBYTE grids retain `uint8` raw scaling. No physical conversion is asserted.

### Addresses corrected

0x0F406, 0x0E4D4, 0x0F4BE, 0x10D12, 0x10974, 0x10E6A, 0x10FEA, 0x1501C, 0x0E4CC, 0x0E634, 0x0E6F8, 0x0E700, 0x0E708, 0x0E748, 0x0E788, 0x0E7D0, 0x0E7D8, 0x0E7E0, 0x0E828, 0x0E840, 0x0E898, 0x0E924, 0x0E954, 0x0E984, 0x0E9BC, 0x0E9DC, 0x0E9EC, 0x0E9FC, 0x0EA14, 0x0EA4C, 0x0EA54, 0x0EA90, 0x0EB30, 0x0EBC8, 0x0EDE8, 0x0EDF0, 0x0EE96, 0x0EF94, 0x0EF9C, 0x0EFDC, 0x0F072, 0x0F082, 0x0F0B2, 0x0F0DE, 0x0F0E6, 0x0F0FE, 0x0F12E, 0x0F256, 0x0F2DA, 0x0F38E, 0x0F48E, 0x100BE, 0x100DE, 0x1033C, 0x108B4, 0x10A84, 0x10D42, 0x12A0E, 0x12A2E, 0x154D0, 0x154D8

## Earlier v4-lineage changes retained

- **v2:** `0x0A0F2` and `0x0A8A2` now display the target `sub_22AB8` raw query grid `0,32,...,224` on both dimensions. Their RAM query operands and unresolved physical units remain documented.
- **v3:** `0x0D8D6` is removed from the independently editable XML because its `[0x0D8D6,0x0DAD6)` extent overlaps the held `0x0DAB6` candidate for 32 bytes. The hold is explicit; the overlapping `0x0DAB6` view is not added.

## Definition and scope accounting

- v3 top-level objects: 253.
- v4 top-level objects: **253** (unchanged).
- v4 Y-axis changes in this increment: **61**.
- Table data addresses, table payloads, data element types, table geometry, categories and physical table names: unchanged.
- Original conservative, v2 and v3 XMLs remain preserved.
- The one-axis curve inclusion scope is unchanged; this increment only corrects axes for curve objects already present in the 254-object conservative definition.

## Validation

- 61 addresses joined by exact ROM effective address.
- 61 target curve payload hashes matched between the target curve register and query register.
- All query rows use the pinned target ROM SHA-256.
- All reader variants per corrected address agree on the query transform.
- Corrected axis lengths agree with curve point counts.
- UWORD axes use `uint16` / `Raw_UWORD`; UBYTE axes use `uint8` / `Axis_Raw`.
- XML tag nesting/balance: PASS.
- Top-level XML object count: 253 before and after.
- All 61 corrected child axes independently re-read from generated XML and checked against the derived grid.
- v4 XML and reconciliation TSV remote readbacks: exact.
- R3 matrix contains the same 61 address-specific axis descriptions and evidence links; remote readback exact.
- RomRaider GUI import of v4: **NOT YET VERIFIED**. No GUI load of this exact build is claimed.

## Interpretation boundary

These are **raw lookup/query coordinates**, not engineering units. The query register does not prove that a UWORD grid means RPM, load, airflow, temperature or any other physical quantity. The scale remains raw. Donor conversions and A2L names were not imported. The corrected axis presentation makes the values searched by the target reader visible to the tuner without falsely unitizing them.

## Next bounded step

Continue with object-level functional naming and table data scaling only where target-side Findings/reader/consumer arithmetic or directly linked A2L semantics substantiate the claim. Do not begin another broad ROM scan. The next pass should report actual changed objects and exact evidence joins, and should not turn source-only relationships into target semantics.
