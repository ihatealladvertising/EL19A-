# EL19A Release 1 Conservative v9 — direct-index axes and branch matrices

**Status:** PUBLISHED — XML, matrix and delta read back exactly from remote `main`  
**Target:** Nissan EL19A / MR18DE MT / SH7058 / FID `8CMCKRN5`  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Artifact lineage

| Role | Path | Git blob SHA |
|---|---|---|
| v8 baseline | `CALIBRATIONS/EL19A_release1_conservative_v8.xml` | `f3d7f4e26b0ae114b2c8c643c06b31e2f40d6844` |
| **v9 current successor** | `CALIBRATIONS/EL19A_release1_conservative_v9.xml` | `e3d79bedf8f57e65932f78b9169570d8754fc336` |
| v9 matrix | `CALIBRATIONS/RELEASE1_SCOPE_MATRIX_R8.csv` | `2f0c75342c9a879ce5a77d63c8a2275622f9088c` |
| Delta | `EVIDENCE/EL19A_DEFINITION_PROVENANCE/fnd39_direct_index_and_branch_matrix_delta_2026-12-03.tsv` | `b8c673ef239e2911f331882e09dd2866eb840a27` |
| Target finding | `FINDINGS/records/FND-000039.md` | current |

## Changes

### 1. Correct the X axes of four signed 8×8 direct-indexed surfaces

For `0x0B422`, `0x0B4A2`, `0x0B522` and `0x0B5A2`, the prior XML displayed both dimensions as generic sample indices. FND-000039 proves that:
- X/column selection uses query R12 against the ROM UWORD axis at `0x0FD9C`, whose values are `80,112,144,176,208,240,272,800`.
- Y/row selection uses query R14 against an axis pointer supplied by the caller in R3. That vector is not identified in the finding.
- Cell addressing is direct row-major `R13*16 + R4*2`, with signed-word use downstream.

v9 replaces each X sample-index axis with the shared ROM UWORD vector at `0x0FD9C` and keeps Y as a clearly labelled sample index 0..7 because the second vector is dynamic/unresolved. Data remains `Raw_SWORD`; physical units are not assigned. All four map labels are made generic direct-indexed surface names rather than an unsupported temperature-compensation assertion.

### 2. Add four target-proven 5×9 branch-selected matrices

| Address | Storage | Extent | Branch pairing |
|---|---|---|---|
| `0x0B6A2` | UWORD BE | 90 B | `FFFF861D.bit0 = 1`, paired with `0x099F0` |
| `0x0B6FC` | UWORD BE | 90 B | `FFFF861D.bit0 = 0`, paired with `0x09A1D` |
| `0x099F0` | UBYTE | 45 B | bit0 set gate matrix |
| `0x09A1D` | UBYTE | 45 B | bit0 clear gate matrix |

The common column selector is `U8[FFFF1054+0x1E7]-1`, checked to 0..8; the five rows are exposed as sample indices 0..4. In the pinned target, each row repeats across all nine columns, so no physical column or row meaning is claimed. The reader also has explicit early-return guards recorded in XML comments. These are raw/provisional parameter/gate matrices, not named as gear, mode or drive-state tables.

The descriptor bank at `0x09A66` is intentionally not included. FND-000039/REC-000040 classify it as 30×4 configuration/descriptor records, not a calibration matrix.

## Validation

- v8 top-level XML objects: 256.
- v9 top-level XML objects: **260** (four target-proven 5×9 objects added; four existing signed surfaces refined in place).
- All four added-object extents are exact to FND-000039 and do not overlap current objects.
- All top-level XML extents globally sorted and checked for overlap: PASS.
- XML tag nesting/balance: PASS.
- Four signed 8×8 objects remain SWORD BE surfaces; X axis now points to `0x0FD9C`; Y remains sample index 0..7.
- Added matrices have geometry 9×5 and correct raw UWORD/UBYTE storage/scaling.
- R8 matrix: 268 rows (four existing row refinements plus four added rows).
- XML, matrix and delta remote readbacks: exact.
- RomRaider GUI import of v9: **NOT YET VERIFIED**.

## Interpretation boundaries

No physical unit is inferred for the signed 8×8 surfaces or the five-by-nine matrix/gate rows. The four signed surfaces have one proven stored X vector and one caller-supplied Y pointer whose vector is unresolved. The 5×9 matrices use sample indices because the target selector is an index, not a proven RPM/load/temperature domain. Same-payload branch objects remain separate ROM objects and are not merged.

## Next bounded step

Continue using existing promoted target findings; do not repeat the FND-000039 direct-index reader, 0x0FD9C axis read, 5×9 selector/branch, descriptor-size or payload work without a new contradiction.
