# EL19A Release 1 Conservative v15 — 0xAB62/0xAB72 raw lookup label correction

**Status:** PUBLISHED — additive successor to v14; XML readback and structural comparison passed.
**Target:** Nissan EL19A / MR18DE MT / SH7058 / FID 8CMCKRN5.
**Target ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.
**Stage-16 listing SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## Published XML identity

| Artifact | Git blob SHA-1 | Bytes |
|---|---|---:|
| CALIBRATIONS/EL19A_release1_conservative_v15.xml | 2d76c998c04ae138e49a05f3d81ca68bee637429 | 193177 |

Findings index revision: FND-000040 / REC-000042.
Baseline v14 blob: aece19e659a919c80ae9535f5be93faa373c4711. v14 and all earlier releases remain preserved unchanged.

## Target evidence and disposition

WO90064, crosswalk TSV and FND-000040 establish two separate 4×4 UBYTE storage objects:
- 0x0AB72 is read through sub_22B7C at call PC 0x6E6B8. Query 1 is UBYTE[FFFF859C+8] at 0x6E6AA; query 2 is caller-stack supplied; first result cell is FFFF2BF7.
- 0x0AB62 is read through sub_22B7C at call PC 0x6E6FE. Query 1 is UBYTE[FFFF33E6+8] at 0x6E6F0; query 2 is caller-stack supplied; first result cell is FFFF2B4B.
- Both payloads are byte-identical: 14 14 1E 1E 14 1E 1E 1E 14 1E 28 32 19 28 32 3C; SHA-256 fc748890f384f6580d98ec165be97c1035444ca3cb4f3c6b68f2fc404d98b9c2.
- Shared raw UBYTE axes remain unchanged: X=0x0F552 [0,23,40,45], Y=0x0F54E [0,44,70,80]. No ×4/×16 transform is applied.
- The prior WO64967 comment incorrectly generalized query 1 as FFFF859C+8 for both tables. WO90064 distinguishes the 0xAB62 query as FFFF33E6+8.
- The bounded target counterpart search found no EL19A MBT Flame Speed / Cylinder Fresh Air Rate maps at the CF48D-only 0x9191/0x91A1/0x9471 candidate locations. 0x9471 is code, and the 0x9000–0x94FF window has complete 1280/1280 byte coverage with zero tables.
- The physical function of 0x0AB62/0x0AB72 remains unresolved. The target trace does not establish Fuel Cut semantics or an injector/fuel-schedule/AFR/actuator endpoint. The generic unassigned lookup category is deliberate.

## v15 changes relative to v14

Only the two top-level table titles/categories and their adjacent evidence comments change:
- 0x0AB72: "[P] Fuel Cut Timing Map 1 [S]" / SPEC//Fuel Delivery//Fuel Cut//Main → "[P] 4x4 UBYTE Lookup Surface (0AB72)" / SPEC//Unassigned//Lookup Surfaces.
- 0x0AB62: "[P] Fuel Cut Timing Map 2 [S]" / SPEC//Fuel Delivery//Fuel Cut//Main → "[P] 4x4 UBYTE Lookup Surface (0AB62)" / SPEC//Unassigned//Lookup Surfaces.
- Comments now cite WO90064/FND-000040, record each distinct query-1 source, preserve the shared raw axes and identical payload, and explicitly leave physical function unresolved.
- No table is removed. Both objects remain RAW/PROVISIONAL.

## Preserved v14 content

- 273 top-level objects and 273 unique storage addresses: 61 3D maps, 190 2D curves, 22 1D scalars.
- All storage addresses, element types/widths, endian, dimensions, geometry, data scaling, nested axes, object order and payload extents are unchanged.
- The three ignition-family PID-derived operating axes, v13 fueling-axis and AN27 coolant-query corrections, ED64/EDA0 raw strict/soft fuel-cut threshold treatment, F10E provisional cranking-fuel candidate and F426 prohibition lookup remain unchanged.
- No MBT/Fresh Air or Fuel Cut semantic label is promoted for 0x0AB62/0x0AB72. No unit or conversion is introduced.

## Validation

- XML table-tag stack parse passed; 585 table opening tags and 273 top-level objects.
- 273 unique top-level storage addresses remain.
- Normalized v14/v15 XML comparison confirms all non-comment content is identical after masking only the two approved name/category changes.
- Only the two intended top-level opening tags and their adjacent comments differ; all nested axis tags are unchanged.
- All scaling references resolve; there are 20 scaling definitions and no unresolved references.
- No data storage address, data geometry, scaling reference, table payload extent or object inclusion changed.
- RomRaider GUI import is not claimed; user confirmation remains pending.
