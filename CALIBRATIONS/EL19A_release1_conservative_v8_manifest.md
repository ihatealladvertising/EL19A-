# EL19A Release 1 Conservative v8 — parallel additive B756/B7D6 surfaces

**Status:** PUBLISHED — XML, matrix and object delta read back exactly from remote `main`  
**Target:** Nissan EL19A / MR18DE MT / SH7058 / FID `8CMCKRN5`  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Artifact lineage

| Role | Path | Git blob SHA |
|---|---|---|
| v7 baseline | `CALIBRATIONS/EL19A_release1_conservative_v7.xml` | `c98ef4a0f1d2c58981843b67ae7b9739ca9c6696` |
| **v8 current successor** | `CALIBRATIONS/EL19A_release1_conservative_v8.xml` | `f3d7f4e26b0ae114b2c8c643c06b31e2f40d6844` |
| v8 scope matrix | `CALIBRATIONS/RELEASE1_SCOPE_MATRIX_R7.csv` | `1103514a60231aaccf3609ac09b44f43a69d42d0` |
| Object delta | `EVIDENCE/EL19A_DEFINITION_PROVENANCE/b756_b7d6_additive_surface_delta_2026-12-03.tsv` | `76c24b327bd265a93599807e678b6f6b4b38ca76` |
| Target findings | `FND-000007`, `FND-000036`; reconciliation `REC-000038` | current |

## Changes

### 1. Refine 0x0B756

Renamed to **[P] Variable Additive Accumulator Lookup Surface (0B756)**. The target reader/query contract is:
- X axis ROM vector `0x0FCFC`; query `UWORD[FFFF85B2]`.
- Y axis ROM vector `0x0FD3C`; query `UWORD[FFFF8494]`.
- Both raw UWORD queries; no caller-side scaling.

The result is staged at `FFFF86E2`, then added into its own bounded accumulator and published as UWORD `FFFF3456`. Its physical input/output quantities remain unresolved.

### 2. Add the missing 0x0B7D6 object

FND-000036 proves that the ECU calls `0x0B7D6` sequentially after `0x0B756`, at the same operating point and with the same axis pair and query words. It is not an alternative branch. The object is a distinct 8×8 UWORD BE surface at `0x0B7D6–0x0B855`; all 64 cells in this target ROM are `0x8000`.

Its result is staged at `FFFF86E0`, read by the following arithmetic, integrated into a separate bounded accumulator, and published as UWORD `FFFF3458`. It is therefore a real consumed calibration lookup, not a dead table or an unused bank. The v8 XML exposes it as a constant raw surface so its neutral-looking stock payload and its software role are visible. No donor name or unit is adopted.

## Validation

- v7 top-level XML objects: 255.
- v8 top-level XML objects: **256** (one target-backed table added).
- B756 extent `[0x0B756,0x0B7D6)`; B7D6 extent `[0x0B7D6,0x0B856)`; exactly adjacent, no overlap.
- Both surfaces are 8×8 UWORD BE, raw-scaled, with X axis `0x0FCFC` and Y axis `0x0FD3C`.
- Axis names now include the actual query RAM operands.
- XML nesting/balance: PASS; all top-level table extents checked for overlap.
- R7 matrix: 264 rows; adds B7D6 as INCLUDE — PROVISIONAL and updates B756 with its query/consumer evidence.
- XML, matrix and delta TSV remote readbacks: exact.
- RomRaider GUI import of v8: **NOT YET VERIFIED**.

## Interpretation boundary

The two maps are parallel same-point additive contributions, not mutually exclusive alternatives. The all-`0x8000` B7D6 payload looks constant/neutral in the current raw image, but its result still participates in software arithmetic. Do not assume that `0x8000` is a physical zero or that the donor `raw−32768` conversion applies on EL19A. The query units, accumulator units and downstream hardware response are not established.

## Next bounded step

Keep integrating target-backed reader and result-path evidence into the definition. Do not rerun B756/B7D6 payload, axis, reader, query, or consumer tracing absent a new target contradiction.
