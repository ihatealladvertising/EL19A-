# EL19A Release 1 Conservative v16 — XML identity and object-count metadata correction

**Status:** PUBLISHED — additive successor to v15; validator and remote readback passed.
**Target:** Nissan EL19A / MR18DE MT / SH7058 / FID 8CMCKRN5.
**Target ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.
**Stage-16 listing SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## Published XML identity

| Artifact | Git blob SHA-1 | Bytes |
|---|---|---:|
| CALIBRATIONS/EL19A_release1_conservative_v16.xml | 4af3438b98de20148c5d3df326a815ab98d593ab | 193166 |

Baseline v15 XML blob: 2d76c998c04ae138e49a05f3d81ca68bee637429.
Findings index revision: FND-000040 / REC-000042.

## Corrections relative to v15

1. The internal romid/xmlid now reads EL19A_Release1_Conservative_v16, matching the filename and release.
2. The inherited top-level XML comment now declares 273 included objects, matching the actual XML inventory and v16 manifest. It also states that structural, semantic and tuning status are tracked independently, consistent with the repository definition-progress policy.

v15 remains byte-for-byte unchanged. No calibration table, curve, scalar, scaling definition, axis, category, storage address, data geometry or payload extent changes in v16.

## Preserved inventory

- 273 top-level calibration objects and 273 unique storage addresses.
- 61 3D maps, 190 2D curves and 22 1D scalars.
- 585 table elements including nested axes.
- All 20 scaling definitions and every scaling reference resolve.
- The v15 generic RAW/PROVISIONAL labels for 0x0AB72 and 0x0AB62, including the corrected distinct query-1 source for 0x0AB62, are unchanged.
- FND-000040/REC-000042 remain the current target-evidence record for the lookup pair.

## Validation

- Python standard-library XML parser confirms well-formed XML.
- tools/validate_el19a_release.py verifies the pinned v15 Git blob, v16 XMLID, 273/585 table counts, 273 unique storage addresses, 3D/2D/1D counts, scaling-reference resolution and the two generic lookup labels.
- All top-level table structures and nested axis structures compare byte-identically between v15 and v16 after XML parsing; no table data/geometry changes.
- Focused tests reject a wrong XMLID and a changed 0x0AB72 table geometry.
- No RomRaider GUI import is claimed; user confirmation remains pending.
