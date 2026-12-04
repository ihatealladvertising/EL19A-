# EL19A Release 1 Conservative v13 — ignition/fueling axis and coolant-query correction

**Status:** PUBLISHED — XML and supporting report read back from remote main.
**Target:** Nissan EL19A / MR18DE MT / SH7058 / FID `8CMCKRN5`.
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

## Published XML identity

| Artifact | Git blob SHA-1 | Bytes |
|---|---|---:|
| `CALIBRATIONS/EL19A_release1_conservative_v13.xml` | `c73a1bc645611965d3b2f1c7d37d30aeb0ea1973` | 191380 |

Baseline v12 blob: `ce6bd139036b2a8f2a8e1c55919e873a64512166`.

## Target-supported axis updates

| Map/curve | Query axis | RomRaider presentation | Evidence |
|---|---|---|---|
| 0x09B2E / 0x09C2E / 0x09DAE | X: 0x0E4AC; Y: 0x0E4BC | raw Absolute-Load source byte; Y stored UBYTE ×4 | WO70085, WO65248, WO65220, FND-000032 |
| 0x0A552 | X: 0x0E339; Y: 0x0E291 | raw X; Y stored UBYTE ×4 | WO64905, WO65305 |
| 0x0AB62 / 0x0AB72 | X: 0x0F552; Y: 0x0F54E | raw UBYTE; X=R6, Y=R5 | WO64967 |
| 0x0ED64 / 0x0EDA0 | shared U8[FFFF84B8] | AN27 NTC ECT query; 0,16,…,240; strict/soft thresholds; output raw UBYTE | FND-000018 |
| 0x0EE68 / 0x0F01C | shared U8[FFFF84B8] | AN27 NTC ECT query; 0,16,…,240 | FND-000019 |
| 0x0F10E | U8[FFFF84B8] | AN27 NTC ECT query; 0,16,…,240; cranking-fuel identity remains provisional | WO70013, FND-000026 |
| 0x0F426 | U8[FFFF84B8] | AN27 NTC ECT query; 0,16,…,240; fuel-cut prohibition lookup | WO64908, WO65291 |

## Corrections and interpretation

- sub_22E10 interpolates 15 segments at q=0..239: [0,16], [16,32], …, [224,240]. At q>=240 it returns table[15]. Therefore the 16 stored breakpoints are 0,16,…,240. 240 is the final breakpoint and clamp boundary, not a seventeenth point.
- The 0x0ED64/0x0EDA0 values are strict/soft threshold outputs compared directly against UBYTE[FFFF85A9]. No target x25 RPM conversion is executed. Their former Rpm_x25 display was removed; values are raw UBYTE.
- 0x0F10E uses the AN27-derived coolant query, but the target-side reader trace does not support promoting its donor cranking-fuel identity. Its title remains explicitly provisional.
- 0x0F426 is presented as a fuel-cut prohibition lookup rather than an engine-speed threshold; the target query is coolant-temperature-derived, not an RPM axis.
- The AN27-derived coordinate is not converted to Celsius; no thermistor/reference-voltage conversion is asserted.

## Validation

- XML tag-stack parse passed; 273 top-level objects and 273 unique storage addresses remain.
- All six static axes contain exactly 16 values: 0,16,32,48,64,80,96,112,128,144,160,176,192,208,224,240.
- All scaling references resolve.
- No map/curve storage address, byte order, dimensions or payload extents changed.
- ED64/EDA0 output scaling changed from unsupported Rpm_x25 to Raw_UBYTE; no target table payload bytes changed.
- v12 and earlier baselines remain preserved.
- RomRaider GUI import of v13 remains pending user confirmation.
