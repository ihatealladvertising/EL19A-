# EL19A Release 1 Conservative v2 — Target-backed fixed raw-query axis correction

**Status:** PUBLISHED — XML committed and exact remote readback verified  
**Target:** EL19A / MR18DE MT / SH7058 / FID `8CMCKRN5`  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Artifacts and source identities

| Role | Path | Git blob SHA |
|---|---|---|
| Prior conservative definition | `CALIBRATIONS/EL19A_release1_conservative.xml` | `d4b7f4568bcabe23aea49e3b0f7676ac6612d275` |
| New additive successor | `CALIBRATIONS/EL19A_release1_conservative_v2.xml` | `b8d553f36c14be31656af4bc448f9368865f6640` |
| Target map/axis register | `EVIDENCE/EL19A_AXIS_COMPLETION/map_axis_register_v1.tsv` | `130715f65b523a1d507d0c1c037d1de2b39b637d` |
| Target map reader/query register | `EVIDENCE/EL19A_AXIS_COMPLETION/map_reader_query_register_v1.tsv` | `1830cf391e0757a5686b7fe1185c7827dccfed57` |
| Reader/query report | `CONTROL/WO70079.md` | canonical report on main |
| Fixed-grid findings used for context | `FINDINGS/records/FND-000017.md`, `FINDINGS/reconciliations/REC-000019.md` | canonical findings on main |

## Actual calibration changes

The prior XML displayed sample indices 0 through 7 on both axes of two 8×8 UBYTE surfaces. WO70079 §8.2.3 records target-side `sub_22AB8` mechanics and the implicit raw-query grid for both surfaces as:

`0, 32, 64, 96, 128, 160, 192, 224`

The v2 successor changes the four static axis vectors and their labels accordingly. The axis scaling remains raw; no physical unit or conversion is introduced.

| Table | Address | Axis | Previous XML values | v2 values | Target query evidence |
|---|---:|---|---|---|---|
| Engine Operating Correction Map | `0x0A0F2` | X | 0..7 | 0,32,…,224 | `min(2 × U8[FFFF84A4],255)` |
| Engine Operating Correction Map | `0x0A0F2` | Y | 0..7 | 0,32,…,224 | `U8[FFFF85D1]` |
| Intake-Air Temperature Compensation Map | `0x0A8A2` | X | 0..7 | 0,32,…,224 | `U8[FFFF851A]` |
| Intake-Air Temperature Compensation Map | `0x0A8A2` | Y | 0..7 | 0,32,…,224 | `U8[FFFF84B8]` (NTC-derived/rescaled; exact temperature conversion unresolved) |

For `0x0A8A2`, the existing provisional table title is deliberately preserved. One query operand is NTC-derived/rescaled, but that alone does not establish the entire table's function or the physical meaning of both dimensions.

## Change boundary

- Exactly two top-level calibration objects changed in axis presentation.
- Four static axis vectors changed, each from `0..7` to `0,32,...,224`.
- Top-level object count remains **254**.
- No table data address, payload, storage type, endian, geometry, category, table function label, data scaling, or physical conversion was changed.
- Both axes remain raw query counts; physical units are unresolved.
- The original conservative XML is preserved unchanged.

## Validation

- XML tag nesting/balance: PASS.
- Both target table blocks found by exact storage address: PASS.
- Four new vectors independently re-read from generated XML: PASS.
- Top-level object count: 254 before and after: PASS.
- New XML remote readback: exact content match.
- RomRaider GUI import of this v2 file: **NOT YET VERIFIED**. The earlier conservative build's reported import is not claimed as a fresh import of this modified file.

## Why this is a meaningful increment

The old XML used sample positions even though target-side reader evidence established the actual fixed raw-query breakpoints. The v2 axes now expose the values the lookup helper searches. This improves operating-axis presentation without pretending that raw counts are RPM, load, temperature, throttle angle, or another physical quantity.

## Next bounded integration step

Continue with a separate address-level semantic pass over the existing 254-object definition, starting only from target-backed Findings and WO70079 query/consumer records. Do not repeat the ROM census, axis extraction, or broad donor scans. Each subsequent XML change must list the exact object addresses and the new target evidence that supports it.
