# EL19A R11–R12 Address-Ordered Object Census V2

**Date:** 2027-01-01  
**Disposition:** RECORD_ONLY / census consolidation  
**Target:** `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**Physical span:** `0x008200–0x01135A` inclusive (exclusive end `0x01135B`)  
**Scope:** R11 configuration/scalar preface plus R12 main calibration/operational lookup district

## 1. Result

The address-ordered census contains **467 object rows** and **304 explicit gap rows** across the 37,211-byte span. The union of object rows covers **11,818 bytes**; **25,393 bytes remain unassigned residual**. Every gap is an explicit row, so the register is complete as an address-ordered coverage table, not as a semantic claim for every byte.

R11 object rows: **46**. R12 object rows: **421**.

Object-class counts:

| Class | Objects |
|---|---:|
| `CALIBRATION_CANDIDATE` | 281 |
| `UNRESOLVED` | 146 |
| `CROSSWALK_ONLY` | 16 |
| `DIRECT_INDEX_SURFACE` | 4 |
| `IGNITION_MAP` | 4 |
| `AXIS_CANDIDATE_QUARANTINED` | 3 |
| `EXPLICIT_AXIS` | 3 |
| `CONTROL_SCALAR` | 2 |
| `DERIVED_CURVE` | 2 |
| `LITERAL_LOAD_ONLY_UNRESOLVED` | 2 |
| `MONITOR_OR_READINESS` | 2 |
| `CODE_POINTER_OR_HEADER` | 1 |
| `OPERATIONAL_CONSTANT` | 1 |

Status counts: **CONFIRMED=273, EXCLUDED=1, PROVISIONAL=19, UNRESOLVED=174**.

## 2. Basis and method

The V2 register merges:

- `EL19A_DOMAIN_DISPOSITION/domain_disposition_register_v1.tsv` (446 in-range rows: 269 helper tables, 16 scalars, 158 definition-only rows, 3 guards/pointer/header).
- `EL19A_R12_ADDRESS_ORDERED_OBJECT_CENSUS_V1_2026-12-29` anchors, including `0x09DAE`, `0x09B1E`, `0x09272`, `0x0950A`, `0x092F2`, and the direct-index quartet.
- `EL19A_R12_AXIS_AND_SUPPORT_DISTRICT_REGISTER_2026-12-29` and `EL19A_R12_DIRECT_INDEX_Y_AXIS_CLOSURE_2026-12-29` for axis geometry, the direct-index quartet, and the runtime Y axis at `FFFF1D12`.
- High-value `semantic_evidence_join_v1.tsv` rows, especially `0x00B6A2` and `0x00B6FC` literal-load-only indexed arrays.
- High-value `scalar_candidate_reconciliation_v1.tsv` crosswalk rows in R11, especially `0x0829A/0x0829E/0x0829F`, `0x08446`, `0x08542`, `0x08704`, `0x090CC`, `0x09126`, `0x0913A`, `0x091C2/0x091C4/0x091C6`, `0x09220`, `0x09268`, `0x0934C`, and `0x097B2`.

Domain rows at `0x9DAE`, `0xB422/0xB4A2/0xB522/0xB5A2`, `0xE4AC/0xE4BC`, `0xE4E4/0xE4EC`, `0xF6F2`, `0xFCBC`, and `0xFCDC` were 1×1 definition-only placeholders. They were replaced by geometry-bearing V1/axis/closure rows where reader or atlas evidence supports a wider object. `0x9F7E` was retained and flagged as overlapping the `0x9DAE` ignition map rather than merged.

Exact duplicate 1×1 definition-only rows at `0x83A4`/`0x8620` and `0x0EDD8` were dropped in favor of the guard/scalar evidence. `0x0DAB6` remains a nested 16×1 child of the `0x0D8D6` 16×16 map and is retained as a child rather than merged.

Gap rows are generated only from intervals not covered by any object row. They are not treated as calibration payloads.

## 3. Address-order neighborhoods

| Span | Neighborhood | Census meaning |
|---|---|---|
| `0x008200–0x008204` | R11-N01 checksum/header | header words and pointer/header boundary; `0x08200` is a literal pointer/header marker. |
| `0x008204–0x008300` | R11-N02 identity/configuration | identity/configuration infrastructure plus definition-only scalar placeholders; mostly residual until object-level readers are closed. |
| `0x008300–0x009000` | R11-N03 scalar/control pool | high-value scalar crosswalks, guards, definition-only placeholders, and residual control pool. |
| `0x009000–0x009B00` | R11-N04 lookup preface | small curves, control scalars, definition-only placeholders, and the `0x09B1E` weighting map boundary. |
| `0x009B00–0x009FAE` | R12-N01 ignition | `0x09B1E`, `0x09B2E`, `0x09C2E`, `0x09DAE`, ignition axes, and the `0x09F7E` overlap. |
| `0x009FAE–0x00B622` | R12-N03/N04 transition | direct-index quartet, `0x0FD9C`, `0x00B6A2/0x00B6FC` unresolved arrays, and early correction/control objects. |
| `0x00B622–0x00E000` | R12-N02 explicit-axis/lookup | dense helper-table/map district, ECT/torque/fuel/correction support, and residual placeholders. |
| `0x00E000–0x00F000` | R12-N02 axis/lookup | axis/support and operational lookup district, including `0x0E4AC/0x0E4BC` and the rescaled ECT curves. |
| `0x00F000–0x01135A` | R12-N02/N08 residual | `0x0FD9C`, remaining helper tables, `0x0F6F2`/`0x0FCBC`/`0x0FCDC` quarantined axis candidates, and final residual through `0x01135A`. |

## 4. Key anchors and contracts

### Ignition family

`0x09B2E`, `0x09C2E`, and `0x09DAE` are 16×16 UBYTE surfaces using `0x0E4AC`/`0x0E4BC`. The common reader uses low-seven-bit numeric interpolation and carries bit 7 separately. `0x9DAE` remains provisional because the domain register has only a 1×1 definition-only placeholder at that address; V1 and the ignition contract support the 16×16 surface.

### Direct-index quartet

`0x0B422`, `0x0B4A2`, `0x00B522`, and `0x00B5A2` are four 8×8 signed-word surfaces. The common reader is `sub_969C2` at `0x096BEE`; `R3 = FFFF1D12` is the runtime Y source, `0x0FD9C` is the ROM X axis, `R13`/`R4` are bounded 0..7, and the offset is `R13*16 + R4*2`. Outputs stage at `FFFF2150+0x74E/+0x748/+0x74C/+0x74A`. The physical domain of `FFFF1D12` remains open; the surfaces are runtime-indexed, not conventional two-ROM-axis maps.

### R11 scalar crosswalks

The `0x0829A/0x0829E/0x0829F` cluster is a directly traced signed-byte limiter/clamp pair cluster. `0x08446`, `0x08542`, and `0x08704` are WO65066 prior direct-reference scalars. `0x090CC`, `0x09126`, `0x0913A`, `0x091C2/0x091C4/0x091C6`, `0x09220`, `0x09268`, `0x0934C`, and `0x097B2` are prior crosswalk or unresolved boundary candidates. A2L donor alignment is not promoted as a target semantic.

### Residual indexed arrays

`0x00B6A2` and `0x00B6FC` are 90-byte UWORD literal-load-only candidates with unresolved storage width/extent/runtime role. Their extents overlap; both remain explicit unresolved rows.

## 5. Largest gap rows

| Start | End | Bytes |
|---|---:|---:|
| `0x00CF56` | `0x00D456` | 1,280 |
| `0x00C957` | `0x00CD56` | 1,023 |
| `0x00DAD7` | `0x00DE5E` | 903 |
| `0x00BD56` | `0x00C0D6` | 896 |
| `0x0097B4` | `0x009B1E` | 874 |
| `0x00C456` | `0x00C756` | 768 |
| `0x00950C` | `0x0097B2` | 678 |
| `0x00A662` | `0x00A8A2` | 576 |
| `0x00A8E2` | `0x00AB22` | 576 |
| `0x008EA1` | `0x0090CC` | 555 |
| `0x00D657` | `0x00D856` | 511 |
| `0x008B23` | `0x008CD3` | 432 |

Largest gaps total **9,072 bytes** across the top 12. The remaining 292 gap rows cover the rest of the 25,393 unassigned bytes.

## 6. Open items and next discriminators

- Close the physical domain/units of `FFFF1D12` and its writer/production path before treating the direct-index quartet as conventional calibration maps.
- Resolve `0x009DAE` target-payload confirmation and the `0x009F7E` overlap; decide whether the 4×4 `0x009F7E` object is independent, a sub-object, or an alias.
- Resolve `0x009B1E` 4×4 versus indexed-array extent conflict.
- Resolve `0x00B6A2`/`0x00B6FC` extents and whether they are one family, aliases, or separate indexed arrays.
- Resolve `0x0F6F2`, `0x0FCBC`, and `0x0FCDC` axis candidates only with target reader evidence; keep them quarantined.
- Continue R11 object-level readers for `0x08204–0x008300` and `0x009000–0x009B00`; the census shows residual, not absence, in these spans.

## 7. Non-changes

No ROM bytes, calibration XML/XDF, axis payload, zone boundary, or work-order lifecycle was changed. This is a RECORD_ONLY census consolidation.
