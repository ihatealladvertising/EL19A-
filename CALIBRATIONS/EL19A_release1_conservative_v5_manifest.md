# EL19A Release 1 Conservative v5 — coolant-query correction and four-bin floor array

**Status:** PUBLISHED — XML, evidence delta, and scope matrix read back exactly from remote `main`  
**Target:** Nissan EL19A / MR18DE MT / SH7058 / FID `8CMCKRN5`  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Release lineage

| Role | Path | Git blob SHA |
|---|---|---|
| v4 axis-integrated definition | `CALIBRATIONS/EL19A_release1_conservative_v4.xml` | `241ea2b06f76bcbdd87123f067be777fe228b578` |
| **v5 current successor** | `CALIBRATIONS/EL19A_release1_conservative_v5.xml` | `d7b7b039d6216112107fb490a3be05b6a220cd62` |
| v5 object-level delta | `EVIDENCE/EL19A_DEFINITION_PROVENANCE/coolant_curve_floor_table_delta_2026-12-03.tsv` | `8f6c3081927e2a277d3322cfa6a2e596fa802c99` |
| v5 scope matrix | `CALIBRATIONS/RELEASE1_SCOPE_MATRIX_R4.csv` | `eaa59093fbd28cb8e8b9159715279c3cd80c2d28` |
| Supporting target finding | `FINDINGS/records/FND-000019.md` | current target reader/callsite finding |
| Supporting reconciliation | `FINDINGS/reconciliations/REC-000023.md` | current correction record |
| Bin selector finding | `FINDINGS/records/FND-000016.md`, `FINDINGS/reconciliations/REC-000020.md` | target threshold/bin selector evidence |

## Material corrections

### 1. Correct the unsupported RPM conversion on the two coolant-indexed curves

The v4 XML inherited `Rpm_x25` scaling on both `0x0EE68` and `0x0F01C`, and carried donor-style labels "Fuel Restore JECS/Bosch". FND-000019 and REC-000023 prove that this is not an RPM lookup.

Both target readers in `sub_48D2E` load the query from `U8[FFFF84B8]`, the rescaled AN27 NTC coolant-temperature image, with no RPM operand or query transformation. The shared fixed raw query grid is `0,16,...,240`; the query clamps at `q >= 0xF0`. Exact Celsius conversion remains unresolved.

The v5 XML therefore:
- Renames `0x0F01C` to **[P] Coolant-Temperature-Indexed Curve (0F01C)**.
- Renames `0x0EE68` to **[P] Companion Coolant-Temperature-Indexed Curve (0EE68)**.
- Changes their data scaling from `Rpm_x25` to `Raw_UBYTE`.
- Labels the Y axis as the raw coolant-temperature query coordinate, not RPM.
- Keeps the original target bytes, addresses, UBYTE storage and 16-point query-grid values unchanged.

The routine's downstream published byte meanings remain unresolved. The comments record that the result from `0x0F01C` is published to `FFFF1441` and the companion `0x0EE68` result to `FFFF1384`.

### 2. Add the missing 0x0F02C indexed floor array

FND-000019 identifies a distinct four-byte UBYTE object at `0x0F02C–0x0F02F`, with target ROM values:

`38, 48, 54, 62`

The array is indexed 0–3 by a computed bin:
- Read `U8[FFFF84E4]`.
- Count how many of thresholds `[6, 8, 12]` at `0x0E21A–0x0E21C` are less than or equal to that input.
- Cap the resulting index at 3.

At `0x048F04`, the selected floor value is applied to both curve results (`max(curve_result, floor)`). FND-000019 identifies this as a separate four-entry lookup, not a continuation of the 16-point curve and not a physical-axis curve.

The v5 RomRaider presentation is therefore a four-element raw indexed array with a visible computed-bin index axis 0–3. The physical meaning of `FFFF84E4` is unresolved; the bins are not labelled as gear, mode or range.

## Object changes

| Address | Prior presentation | v5 presentation | Evidence |
|---|---|---|---|
| `0x0EE68` | Fuel Restore JECS; `Rpm_x25` | Companion coolant-temperature-indexed curve; `Raw_UBYTE` | FND-000019 / REC-000023 |
| `0x0F01C` | Fuel Restore Bosch; `Rpm_x25` | Coolant-temperature-indexed curve; `Raw_UBYTE` | FND-000019 / REC-000023 |
| `0x0F02C` | Absent | Four-bin output floor array; 4 UBYTE entries, index 0–3 | FND-000019 / REC-000023; FND-000016 / REC-000020 |

The object at `0x0F030` is a terminator and `0x0F031–0x0F03F` is a separate ascending ramp that this reader does not load. Neither is included.

## Definition and scope accounting

- v4 top-level objects: 253.
- v5 top-level objects: **254**.
- v5 includes: **2 established + 252 provisional = 254 objects**.
- Separately held: `0x0D8D6` (32-byte nested extent overlap with `0x0DAB6`).
- Previously excluded: 7 objects, unchanged.
- R4 scope matrix: **262 rows** = 254 included + 1 held + 7 excluded.
- All v4 map and 61 curve-axis improvements are preserved.
- No table data payload, data address, extent, element count, signedness, or storage width of the three existing objects was altered. One new distinct UBYTE object was added at the target-proven extent.
- Both original coolant curves retain raw values and the same 16-point raw query grid. Only the incorrect RPM scaling and unsupported donor-derived names were removed.

## Validation

- XML well-formed tag nesting/balance: PASS.
- Unique top-level calibration object count: 254.
- Both coolant curves have `Raw_UBYTE` data scaling and raw coolant-query axis labels.
- New `0x0F02C` object has storage address `0x0F02C`, UBYTE BE, 4 entries and static bin-index axis 0–3.
- XML includes the target ROM bytes by address; the target data values 38/48/54/62 are documented from FND-000019 rather than duplicated as static XML data.
- Target table extent `0x0F02C–0x0F02F` fits exactly between `0x0F01C–0x0F02B` and the `0x0F030` terminator; no overlap with other current XML objects.
- R4 matrix records the two scaling/name corrections and the new object. Remote readback exact.
- v5 XML, delta TSV and R4 matrix remote readbacks: exact.
- RomRaider GUI import of v5: **NOT YET VERIFIED**. No GUI load of this exact file is claimed.

## Interpretation boundary

This is a target-proven reader-role correction, not a complete ECU strategy reconstruction. The coolant query source is established, but exact Celsius conversion is not. The bin selection algorithm and floor use are established, but the physical domain of `FFFF84E4` and the meaning of the final published values are unresolved. All table values remain raw.

## Next bounded step

Continue with other high-confidence target Findings that identify a real query or table function and can correct misleading scaling/names or add a missing target object. Do not revisit the FND-000019 address range, the three-way extent split, the shared coolant query, its floor operation, or the two publication stores; those are now integrated into v5.
