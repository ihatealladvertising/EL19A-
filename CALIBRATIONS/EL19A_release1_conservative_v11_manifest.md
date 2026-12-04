# EL19A Release 1 Conservative v11 — target map-axis expansion

**Status:** PUBLISHED — XML and supporting files read back from remote `main`.
**Target:** Nissan EL19A / MR18DE MT / SH7058 / FID `8CMCKRN5`.
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

## Build inputs

| Input | Git blob SHA |
|---|---|
| v10 XML | `07316cc44ba0a7b78f60223562663017a37d6ff7` |
| map axis register v1 (WO70078) | `130715f65b523a1d507d0c1c037d1de2b39b637d` |
| map reader/query register v1 (WO70079) | `1830cf391e0757a5686b7fe1185c7827dccfed57` |
| v10 manifest | `6b8304876aef65c96388dec31cca2323997e6f64` |
| WO70078 report | `97963ae1e8b7a51227f6a070a178cdfab11a7287` |
| WO70079 report | `949864f06f6d517444e41e20a19545b1c9ff19be` |
| FND-000028 (0x0B002 inline indexing) | `6f7f0cc28a79c6b4f4ec45291bd88f535ddf423b` |

v10 raw-byte SHA-256: `fdbe673894c5b44fa06e0ffb4e54f3d3417c05fe6e839b2b5b25b31fe6bd4f8d`.
v11 raw-byte SHA-256: `83dfc63154a3a866d731522d44e8ae01c89678677d219337b2ed69cbd8c09de6`.
v11 byte count: 187762.

## Published output identities

| Output | Git blob SHA-1 | Raw-byte SHA-256 | Bytes |
|---|---|---|---:|
| `CALIBRATIONS/EL19A_release1_conservative_v11.xml` | `b713db3fafb3136a1ba00962b76848320736a66a` | `83dfc63154a3a866d731522d44e8ae01c89678677d219337b2ed69cbd8c09de6` | 187762 |
| `EVIDENCE/EL19A_DEFINITION_PROVENANCE/v11_map_additions.csv` | `3030f53839c2bd445ebb143d45dc8940571e4fe7` | 548666303de45b9f866ee64c0c66f1aeb942893e6f11afe79e5a5fee54cee66e | 6675 |

## Result

- v10 objects preserved: 260.
- New target maps: 12 `TARGET_CANDIDATE / READY_RAW_PROVISIONAL`.
- New supplemental map: 0x0B002, `TARGET_SUPPLEMENTAL_FND / SUPPLEMENTAL_READER_VERIFIED_RAW_PROVISIONAL`, governed by FND-000028.
- Total additions: 13.
- v11 total: **273** top-level objects — 61 3D maps, 190 2D curves, 22 1D scalars.
- All 143 unique target-candidate curves in the deferred-185 register already have an address match in v10; no curve was duplicated or regenerated.
- The 47 additional scalar entries in the M4R master tree were not added: the current unified inventory marks them `NOT_IN_CANONICAL_REGISTER` / `UNASSESSED_NOT_IN_REGISTER`; their target structural inclusion basis is not yet established.
- 0x0D8D6 remains excluded as a structural HOLD. No donor-only M4R object or donor name is imported.

## New map presentations

All map data use raw target storage scaling. Physical units and conversions are not asserted. ROM-backed axes use exact address, width and point count from WO70078. Other axes use the raw fixed query grid or explicitly labelled sample/inline indices supported by WO70078/WO70079. Full row-level details are in `EVIDENCE/EL19A_DEFINITION_PROVENANCE/v11_map_additions.csv`.

| Address | Geometry | Data | X axis | Y axis |
|---|---:|---|---|---|
| 0x09F7E | 4x4 | UBYTE BE raw | sample index 0..3 | sample index 0..3 |
| 0x0A092 | 8x8 | UBYTE BE raw | sample index 0..7 | sample index 0..7 |
| 0x0A3C2 | 4x4 | UBYTE BE raw | sample index 0..3 | sample index 0..3 |
| 0x0A412 | 8x8 | UBYTE BE raw | raw query 0,32,...,224 | raw query 0,32,...,224 |
| 0x0ADF2 | 8x8 | UBYTE BE raw | sample index 0..7 | sample index 0..7 |
| 0x0AFC2 | 4x4 | UBYTE BE raw | sample index 0..3 | sample index 0..3 |
| 0x0AFF2 | 4x4 | UBYTE BE raw | ROM 0x0E5C8 | ROM 0x0E5CC |
| 0x0BB56 | 16x16 | UWORD BE raw | sample index 0..15 | sample index 0..15 |
| 0x0C2D6 | 8x8 | UWORD BE raw | ROM 0x0FE00 | ROM 0x0FDF0 |
| 0x0D856 | 8x8 | UWORD BE raw | ROM 0x104AC | ROM 0x104BC |
| 0x11744 | 16x16 | UWORD BE raw | sample index 0..15 | sample index 0..15 |
| 0x11944 | 8x8 | UWORD BE raw | sample index 0..7 | sample index 0..7 |
| 0x0B002 | 4x4 | UBYTE BE raw | inline column index 0..3 | inline row selector 1..4 |

### Query notes

- 0x0A412: helper query grid is 0, 32, …, 224 on both dimensions; represented as raw query coordinates, not physical units.
- 0x0AFF2: one UBYTE RAM query is searched against X and Y; both ROM vectors are retained.
- 0x0BB56: UWORD query operands are retained as raw; physical units are not asserted.
- 0x0C2D6 and 0x0D856: target ROM UWORD axes are linked at exact stored addresses and retain their raw values/order.
- 0x0B002: inline address expression is `0x0B002 + 4*(row-1) + column`; X is column 0..3, Y is row selector 1..4. The frozen address-register checksum-length discrepancy remains documented; the target payload is 16 bytes.

## Structural checks

- 13 additions are unique and absent from v10.
- Each new map extent length equals `Nx × Ny × element width` and matches the WO70078 map register.
- Each axis count equals its dimension; ROM axis addresses/widths match the axis register.
- All scaling references resolve to declared scaling names.
- XML table tags are balanced; v10 top-level objects retain their order and addresses.
- 0x0D8D6 is absent.
- Existing v10 XML remains unchanged.

**RomRaider GUI import:** not performed in this build environment; the XML is not yet GUI-verified against the pinned f501 ROM.
