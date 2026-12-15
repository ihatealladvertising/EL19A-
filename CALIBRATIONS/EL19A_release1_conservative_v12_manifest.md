# EL19A Release 1 Conservative v12 — ignition and fueling axis usability

**Status:** PUBLISHED — XML and supporting report published; remote readback verified.
**Target:** Nissan EL19A / MR18DE MT / SH7058 / FID `8CMCKRN5`.
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

## Published XML identity

| Artifact | Git blob SHA-1 | Raw-byte SHA-256 | Bytes |
|---|---|---|---:|
| `CALIBRATIONS/EL19A_release1_conservative_v12.xml` | `ce6bd139036b2a8f2a8e1c55919e873a64512166` | `6bf8acd64951004756eae5dc22b2c9167ccdfdf1064c6e271a4292b8c4039706` | 189862 |

Baseline v11 blob: `b713db3fafb3136a1ba00962b76848320736a66a`.

## Axis updates

| Map address | Axis | ROM vector | RomRaider display | Target evidence |
|---|---|---|---|---|
| 0x09B2E / 0x09C2E / 0x09DAE | X | 0x0E4AC | Raw Absolute-Load source byte | WO70085, WO65248, WO65220; FFFF849A snapshot from FFFF84A4, also PID 0x43 source |
| same | Y | 0x0E4BC | Stored UBYTE x4 = quarter-breakpoint counts | FND-000032 / WO70085 |
| 0x0A552 | X | 0x0E339 | Raw UBYTE breakpoints | WO64905 / WO65305 |
| same | Y | 0x0E291 | Stored UBYTE x4 | WO64905 / WO65305; target sub_22C78 |
| 0x0AB62 / 0x0AB72 | X | 0x0F552 | Raw UBYTE breakpoints | WO64967; R6=X |
| same | Y | 0x0F54E | Raw UBYTE breakpoints | WO64967; R5=Y |

## Validation

- XML tag-stack parse passed; one roms root and no mismatched or unclosed elements.
- 273 top-level objects and 273 unique storage addresses preserved.
- All scaling references resolve.
- All existing top-level table attributes, order, storage addresses, geometry, map data scaling, and payload-associated child data remain unchanged.
- Only XMLID, one x4 scaling declaration, six map axis labels/scaling references, and explanatory comments changed.
- Three ignition maps use the same X/Y presentation.
- A552 Y uses target-proven x4 query comparison.
- AB62/AB72 retain distinct placements, shared raw axes, and corrected R5=Y / R6=X orientation.
- No donor labels, RPM axes, spark degrees, AFR units, or fuel-pulse semantics were transferred.
- RomRaider GUI import of v12 remains pending. User previously confirmed v11 tables/tree load.

## Interpretation boundaries

Ignition X is the raw source byte shared with OBD PID 0x43 Absolute Load; the table consumes it unscaled. No percent conversion is asserted. Ignition Y is displayed in the exact x4 comparison domain used by the reader; its sensor/timebase identity remains unresolved. A552 Y is displayed in its target x4 comparison domain; its two callers' physical query domains and fuel-compensation-versus-VVT identity remain unresolved. AB62/AB72 axes are raw and their query sources are not assigned physical units.

## Inherited release scope

v12 inherits the v11 273-object set: 61 3D maps, 190 2D curves, and 22 1D scalars. The 0x0D8D6 structural HOLD remains excluded. v10/v11 and all historical baselines remain preserved.
