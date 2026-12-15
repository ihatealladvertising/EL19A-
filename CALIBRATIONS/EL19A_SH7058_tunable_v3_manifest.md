# EL19A SH7058 Tunable Definition V3 — non-ignition axis completion

**Status:** PUBLISHED — additive successor to v2 under the active dec5-shift profile.
**Target:** Nissan EL19A / MR18DE MT / FID 8CMCKRN5 / SH7058 SH705822N.
**Target ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.

## Published artifact identity

| Artifact | Git blob SHA-1 | Characters |
|---|---|---:|
| EL19A_SH7058_tunable_v2.xml (preserved input) | 1fc095f2708f53d87a5bcf8aa70e6e15d6b16a7e | 275,382 |
| EL19A_SH7058_tunable_v3.xml (active successor) | 7635ecec554aea5f586b37b2a3a112ce328eef7f | 275,584 |

v2 remains byte-for-byte preserved. v3 was created from v2, not v1 or the conservative release line.

## Changes made

### 1. Temperature-derived breakpoints: 0x0A8A2 and constant companion 0x0A412

The Y query on the 8×8 helper grid is U8[FFFF84B8]. The target-side RAM producer crosswalk traces this cell through the snapshot copy to an ADC2/AN27 NTC curve and records a temperature-derived mapping of approximately:

```text
temperature_C = query * 0.625 - 40
query         = temperature_C * 1.6 + 64
```

The eight stored query knots 0,32,64,96,128,160,192,224 therefore display as -40,-20,0,20,40,60,80,100 °C. The XML labels the axis Temperature-derived query, not intake-air or coolant temperature: the upstream sensor/vehicle role is not assigned, and clamp/quantization caveats remain. The same Y-axis conversion is applied to 0x0A412 because it uses the same FFFF84B8 query; that companion surface remains marked constant/non-tunable.

The X query U8[FFFF851A] remains raw because its producer/domain are not resolved.

### 2. Provisional Absolute-Load breakpoints: 0x0A0F2

The X-axis helper compares its fixed grid 0,32,...,224 to min(2 × U8[FFFF84A4], 255). Under the active Dec 5 Shift policy's provisional 0.78125 %/count absolute-load alias, the grid's displayed step is therefore 0.390625 %:

```text
load_percent = stored_grid * 0.390625
stored_grid  = load_percent / 0.390625
```

This axis is visibly tagged [P]. It is a policy-authorized snapshot-alias/helper-transform propagation, not independent target proof: the producer crosswalk still records the physical quotient meaning of upstream FFFF84A4 as unresolved. The opposite axis, U8[FFFF85D1], remains an explicitly named raw query grid. No output/data scaling was inferred.

### 3. Reader-proven X/Y role corrections

- **0x0A342:** FND-000036 resolves X to ROM axis 0x0DFF2 (query U8[FFFF857A]) and Y to 0x0DFFA (query U16[FFFF85DA]). v2 had those axis table roles reversed. v3 corrects the X/Y tags and sizes; both remain raw. FFFF85DA is timer-derived in the current producer crosswalk and is not promoted to RPM.
- **0x0C3D6:** the reader at 0x6F6DC confirms X=0x0FE20 and Y=0x0FE10. v2 had those axis tags reversed. v3 corrects them; both remain raw and the parent map remains in the constant/non-tunable category.

## Structural preservation

- 313 top-level calibration objects.
- 336 axis objects.
- 649 inline scaling elements, one for every scaling reference.
- Zero root-level scaling elements.
- The v2/v3 ignition-family axis nodes are identical at the attribute and inline-scaling levels; no ignition axes were changed.
- No table address, table payload, map geometry, endian setting, data/output conversion, or existing RPM scaling was changed in this v3 batch.

## Deliberately unresolved

v3 does not claim that every non-ignition calibration now has a physical axis. Raw/provisional query axes remain pending where producer lineage, caller orientation or unit conversion is contradictory or incomplete. In particular, the RPM-like timer/snapshot fields FFFF85DA, FFFF85B2, and FFFF85AC are not converted to RPM by this batch. The 0x0B756, 0x0B956, and 0x0BB56 axis-direction/scaling conflicts, the 0x0D456/0x0C756/0x0CD56 ETC surfaces, and additional curve/map readers remain in the open CONTROL/WO90042.md investigation. The early 0x0AB22 X-axis lead is branch-selected and remains raw; it is not promoted as absolute load.

## Validation boundary

The build-time structural check confirmed 313 objects, 336 axes, 649 inline scales and no root-level scale elements; the exact v3 text was fetched back from remote main. A dedicated regression test has been added to tools/test_romraider_xml_export.py to exercise strict inline-scaling validation, temperature/load axes, the X/Y corrections and preservation of the working ignition axes. Its GitHub Actions result is tracked separately.

**RomRaider desktop GUI validation has not yet been performed.** The new breakpoint units and numeric displays therefore remain pending a visual open in the user's RomRaider installation.