# EL19A Ignition-Family Definition Restoration V1

**Work order:** WO90085
**Target:** Nissan EL19A / MR18DE / SH7058 / FID 8CMCKRN5.
**Target ROM:** VERSA f501.bin, 1 MiB.
**Target ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.
**Baseline:** CALIBRATIONS/EL19A_SH7058_tunable_v5.xml.
**Successor:** CALIBRATIONS/EL19A_SH7058_tunable_v6.xml.

## 1. Summary

The v5 working definition regressed from earlier ignition-family evidence in three ways: it restored unsupported per-address mode names, omitted the independently read 0x09DAE placement, and applied a degrees conversion to the map data bytes. v6 repairs those issues while preserving the rest of v5.

The main ignition family is represented as three independent 16×16 UBYTE objects:
- 0x09B2E — candidate ignition-family placement.
- 0x09C2E — candidate ignition-family placement.
- 0x09DAE — candidate ignition-family placement.

All three use the neutral category Ignition Timing//Candidate Family, map data scaling Raw_UBYTE, and the target-confirmed axis addresses 0x0E4AC / 0x0E4BC. The duplicate payload at 0x09C2E and 0x09DAE is intentionally kept as two XML objects because the firmware contains two distinct reader callsites/placements.

## 2. Exact target payload comparison

The ROM slices were decoded directly from the pinned 1 MiB target image:

| Comparison | Raw byte differences | Low-7-bit differences | Bit-7 differences |
|---|---:|---:|---:|
| 0x09B2E vs 0x09C2E | 47 / 256 | 25 / 256 | 22 / 256 |
| 0x09C2E vs 0x09DAE | 0 / 256 | 0 / 256 | 0 / 256 |

Therefore 0x09C2E and 0x09DAE are byte-identical. 0x09B2E is not identical to either of them. These are separate ROM addresses and must remain separate map placements.

The names Cold Ignition, High Octane and High Detonation are not established as one-to-one target semantics. REC-000033 already corrected those labels to neutral candidate-family names. v6 restores that prior correction.

## 3. Data-value semantics: raw intermediate bytes, not degrees

WO90063 is the discriminating target-side result. The 0x22CB8 lookup family returns UBYTE values (0..127 numeric part plus separately handled bit 7). The helper does not convert those bytes to degrees, apply a signed reinterpretation, multiply/divide by a degree scale, or add a base-advance offset. The values are used downstream as arithmetic offsets/index modifiers into further raw lookup tables.

Consequently map scaling is Raw_UBYTE with identity expression x. No Ign_Degrees or (x % 128) - 64 map-data conversion is used. The physical identity of the map result and semantic meaning of bit 7 remain qualified in FND-000003 / FND-000032 and WO90063.

## 4. Axis display presentation

REC-000041 reconciles the query-copy paths and the ECU's Mode 01 PID encodings. WO90062 applies the resulting display conversions to the three ignition-family maps while keeping reader query arithmetic raw.

**X axis — ROM 0x0E4AC, 16 UBYTE breakpoints**
- Runtime reader operand: UBYTE FFFF849A, copied from UBYTE FFFF84A4.
- PID 0x43 Absolute Load encoding represents source byte x as 200*x/255 percent.
- RomRaider display conversion: x*200/255 percent; inverse x*255/200.

**Y axis — ROM 0x0E4BC, 16 UBYTE breakpoints**
- Runtime reader operand: UWORD FFFF85B2, copied from UWORD FFFF85DA.
- PID 0x0C encodes the same source value at 12.5 RPM/count, and the lookup compares the query against 4× each stored Y breakpoint.
- RomRaider display conversion: x*50 RPM; inverse x/50.

These conversions are applied to the stored breakpoint vectors only. ECU table-reader comparisons still use their original raw query values and ×4 row-axis operation.

## 5. Other ignition/knock tables retained

The v5 objects below remain present and unchanged in v6:

| Address | Existing object |
|---|---|
| 0x0A452 | Idle Ignition Advance candidate map |
| 0x0B012 | Knock Slice Map 1 |
| 0x0B112 | Knock Slice Map 2 |
| 0x0B212 | Knock Slice Map 3 |

The adjacent 0x0A0E2, 0x0A272 and 0x0AFF2 objects also remain unchanged. They are not renamed as ignition timing maps by this work order.

## 6. Preservation and validation

v6 is built directly from v5. It adds 0x09DAE and changes only the three ignition-family root titles/categories/map-data scaling and their six child-axis labels/scalings, plus targeted XML evidence comments and the XMLID/banner.

- 316 top-level objects.
- 343 child axes.
- 659 inline scaling elements.
- Zero root-level scaling elements.

The new regression checks the three separate map roots, neutral candidate-family labels, Raw_UBYTE identity scaling, PID-derived X/Y scaling, exact target payload equality/difference, retention of adjacent ignition/knock maps, exact serialized equality for every unrelated v5 top-level object, and strict RomRaider XML validation.

RomRaider desktop GUI import remains a separate release check and is not claimed here.

## 7. Source records

FND-000003, FND-000030, FND-000032, REC-000033, REC-000041, WO70085, WO90062 and WO90063 govern the target interpretation. REC-000045 records the additive reconciliation.

**Disposition:** The main ignition family is restored to the active tunable line with target-supported axis display scales and raw map data. No per-address cold/high-octane/high-detonation interpretation or ignition-degree map scaling is promoted.