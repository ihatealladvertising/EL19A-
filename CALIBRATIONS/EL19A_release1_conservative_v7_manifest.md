# EL19A Release 1 Conservative v7 — target-selected A342/A382 map bank

**Status:** PUBLISHED — XML, matrix, and object delta read back exactly from remote `main`  
**Target:** Nissan EL19A / MR18DE MT / SH7058 / FID `8CMCKRN5`  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Artifact lineage

| Role | Path | Git blob SHA |
|---|---|---|
| v6 baseline | `CALIBRATIONS/EL19A_release1_conservative_v6.xml` | `066adf4a1762bde72e67121cf4a10dec2ad6d7ae` |
| **v7 current successor** | `CALIBRATIONS/EL19A_release1_conservative_v7.xml` | `c98ef4a0f1d2c58981843b67ae7b9739ca9c6696` |
| v7 scope matrix | `CALIBRATIONS/RELEASE1_SCOPE_MATRIX_R6.csv` | `b438a42336b8d8a1b334537055e0b58a96fa6a5d` |
| Object delta | `EVIDENCE/EL19A_DEFINITION_PROVENANCE/a342_a382_selected_bank_delta_2026-12-03.tsv` | `2be8b7c2f7eae09507777034ede91c5a9248db9d` |
| Target finding | `FINDINGS/records/FND-000036.md` | current target reader/consumer record |
| Reconciliation | `FINDINGS/reconciliations/REC-000038.md` | exact correction to prior selector/consumer claims |

## What changed

### 1. Expose the runtime-selected companion bank at 0x0A382

The shared `sub_22C38` callsite loads `0x0A382` as the default map pointer. It replaces that pointer with `0x0A342` only when bit 7 of `U8[FFFF85FB]` is clear. Both are distinct contiguous 8×8 UBYTE maps:

- `0x0A342–0x0A381`
- `0x0A382–0x0A3C1`

The two objects use the same ROM axes X=`0x0DFF2`, Y=`0x0DFFA`, with X query `U8[FFFF857A]` and Y query `U16[FFFF85DA]`. The physical identity and units of these queries remain unresolved. No aliasing or payload equivalence is asserted.

The v7 XML adds `0x0A382` as a distinct raw/provisional 8×8 map titled **[P] Temperature Compensation Table (Selected Default Bank 0A382)** and labels its axis pointers with the actual query inputs. The existing `0x0A342` object retains its provisional title and storage/scaling but now also records the exact query inputs and the selection/output path in an XML comment.

### 2. Consumer/result evidence for 0x0A342

FND-000036 records:
- Unconditional staged byte `FFFF1852`.
- Edge-latched byte `FFFF185A` under `FFFF1E40.bit5`.
- Gain-scaled UWORDs `FFFF189C` and `FFFF18C4`.

This is a software handoff/contribution boundary, not a physical actuator identification. The table remains raw/provisional.

## Validation

- v6 source top-level XML objects: 254.
- v7 top-level objects: **255** (one target-selected bank added).
- New `0x0A382` extent `[0x0A382,0x0A3C2)`; exactly adjacent to existing `0x0A342` extent and the next address. No overlaps across all current XML top-level payload extents.
- `0x0A342` and `0x0A382` both use 8×8 UBYTE, raw scaling, and X/Y ROM axis pointers `0x0DFF2`/`0x0DFFA`.
- XML nesting/balance: PASS.
- R6 matrix: 263 rows; adds a distinct provisional row for `0x0A382` and updates `0x0A342` with the selector/query evidence.
- XML, R6 matrix and delta TSV remote readbacks: exact.
- RomRaider GUI import of v7: **NOT YET VERIFIED**.

## Interpretation boundary

The selector and reader contract establish that two map banks are selected at runtime. They do not establish what bit 7 physically represents, what the query operands measure, or what the published RAM cells mean. Preserve raw UBYTE data and do not call the maps fuel, airflow, throttle angle or another physical quantity without further target evidence.

## Next bounded step

Continue with target-proven XML candidates and source-only objects only when the target code gives exact address, extent, reader geometry, and axis/query contracts. Keep donor matches as supporting leads, never a substitute for target structure or semantics.
