# EL19A Release 1 Conservative v14 — PID-derived ignition operating axes

**Status:** PUBLISHED — additive successor to v13; XML readback verified and structural comparison passed.
**Target:** Nissan EL19A / MR18DE MT / SH7058 / FID 8CMCKRN5.
**Target ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.

## Published XML identity

| Artifact | Git blob SHA-1 | Bytes |
|---|---|---:|
| CALIBRATIONS/EL19A_release1_conservative_v14.xml | aece19e659a919c80ae9535f5be93faa373c4711 | 192665 |

Findings index revision: REC-000041 (FND-000032 query-source and axis-scale reconciliation).

Baseline v13 blob: c73a1bc645611965d3b2f1c7d37d30aeb0ea1973. v13 and all earlier releases remain preserved.

## Ignition operating axes

The three 16×16 UBYTE placements 0x09B2E, 0x09C2E and 0x09DAE now display the same target-supported operating axes:

| Axis | ROM vector | Reader query | Display conversion | Displayed breakpoints |
|---|---|---|---|---|
| X / Absolute Load (%) | 0x0E4AC, 16 UBYTE: 8,16,24,32,40,48,56,64,72,80,88,96,104,112,120,128 | U8[FFFF849A], raw byte snapshot of FFFF84A4 | x × 200/255 % | 6.27,12.55,18.82,25.10,31.37,37.65,43.92,50.20,56.47,62.75,69.02,75.29,81.57,87.84,94.12,100.39 % |
| Y / Engine Speed (RPM) | 0x0E4BC, 16 UBYTE: 8,12,16,24,32,40,52,56,64,72,80,96,104,112,120,128 | UWORD[FFFF85B2], raw snapshot of FFFF85DA; reader compares query with 4 × stored breakpoint | x × 50 RPM | 400,600,800,1200,1600,2000,2600,2800,3200,3600,4000,4800,5200,5600,6000,6400 RPM |

### Exact target-side derivation

- REC-000041; WO65248: CAN PID 0x43 reads UBYTE FFFF84A4, doubles it and emits two response bytes. PID 0x43 formula (256*A+B)*100/255 yields 200*x/255 percent for the shared source byte x.
- WO65220: 10-byte snapshot copy FFFF84A4 → FFFF849A. WO70085/FND-000032: ignition map reader consumes FFFF849A raw; it does not apply PID serializer doubling. Scaling above is for the stored ROM axis display, not a modification of reader query arithmetic.
- WO65092: FFFF85DA is computed from a timer/capture-derived interval. WO65103: 40-byte copy at PC 0x20F08 transfers FFFF85DA to FFFF85B2 unchanged.
- WO65245: K-line and CAN PID 0x0C handlers both serialize min(0xFFFF, FFFF85DA*50) as bytes A,B. Under PID 0x0C interpretation RPM=(256*A+B)/4, the source count represents 12.5 RPM/count. FND-000032/WO70085 prove the ignition reader compares FFFF85B2 against 4× stored 0x0E4BC values; therefore stored axis breakpoint x represents 4*x*12.5 = 50*x RPM.
- Timer/capture physical clock calibration and the upstream physical semantics of FFFF84A4 are not independently traced here. The axes use the ECU's own OBD PID encoding as the target-backed engineering representation. No RPM or load conversion is applied to live reader query operands.

## Other v13 content retained

- 273 objects and 273 unique storage addresses; 61 3D, 190 2D, 22 1D.
- All data storage addresses, element widths/types, endian, dimensions, object ordering, map payload bytes, data scaling and object inclusion are intended unchanged from v13.
- v13 coolant-query corrections, fuel-map raw/provisional presentations, exclusions and the 0x0D8D6 structural HOLD remain unchanged.
- No map data-value conversion to spark degrees is introduced. That remains the subject of WO90063.
- No MBT/flame-speed or fresh-air-rate labels are added. WO90064 investigates EL19A counterparts separately.

## Validation

- XML tag-stack parse passed before publication; remote readback matched exactly.
- XML parsed with a tag-stack check; remote readback exactly matches the submitted content.
- 273 top-level calibration objects and 273 unique storage addresses in both v13 and v14; no missing or additional objects.
- All 273 top-level table opening tags are byte-identical; all 585 table opening tags remain in the same order. Exactly six nested axis tags changed (three X and three Y); every other table tag is unchanged.
- All scaling references resolve. New scales are Axis_AbsoluteLoad_PID43 and Axis_EngineSpeed_PID0C.
- All six axes retain the same storage addresses, widths and point counts; only display names and scaling references changed.
- No map storage address, data geometry, data scaling, inclusion or payload extent changed. No table payload bytes are embedded in the XML; target ROM hash remains pinned.
- RomRaider GUI import is not claimed; user confirmation remains pending.
