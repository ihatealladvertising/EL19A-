# EL19A Release 1 Conservative v6 — EFA4 sequential contribution correction

**Status:** PUBLISHED — XML, scope matrix, and evidence delta read back exactly from remote `main`  
**Target:** Nissan EL19A / MR18DE MT / SH7058 / FID `8CMCKRN5`  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Artifact lineage

| Role | Path | Git blob SHA |
|---|---|---|
| v5 baseline | `CALIBRATIONS/EL19A_release1_conservative_v5.xml` | `d7b7b039d6216112107fb490a3be05b6a220cd62` |
| **v6 current successor** | `CALIBRATIONS/EL19A_release1_conservative_v6.xml` | `066adf4a1762bde72e67121cf4a10dec2ad6d7ae` |
| v6 matrix | `CALIBRATIONS/RELEASE1_SCOPE_MATRIX_R5.csv` | `fffc14d83c8ba21cc85aaa2b3b10349701c29343` |
| Object-level delta | `EVIDENCE/EL19A_DEFINITION_PROVENANCE/efa4_sequential_lookup_delta_2026-12-03.tsv` | `b81a75ae6d6a2ccd8ecceaeb546ff3ced6119a04` |
| Target finding | `FINDINGS/records/FND-000038.md` | current target reader/contribution record |

## 0x0EFA4 correction

The prior title `QDSPT Basic Value Table (Third Mode)` was misleading. FND-000038 proves that:

- `0x0EFA4–0x0EFB3` is a distinct 16-point UBYTE lookup.
- The literal pointer is loaded at `0x040742`; `sub_22E10` is called at `0x040746`.
- Query comes from UWORD `FFFF85AE`, shifted right one by the caller and capped to byte domain.
- The target helper uses the fixed grid `0,16,...,240`.
- E678/E688 selection paths are separate and converge before the EFA4 call. EFA4 is an additional sequential lookup, not a third mutually exclusive mode.
- The EFA4 result is staged as UBYTE `FFFF13EA`.
- The scheduler calls `sub_4110C` next. That routine reads `FFFF13EA`, zero-extends and multiplies by four before bounded arithmetic that writes UWORD `FFFF1014`.

The v6 XML changes the name to **[P] Sequential QDSPT-Family Contribution Curve (0EFA4)**, records the query transform and first meaningful software-consumer path in an XML comment, and labels the axis `UWORD FFFF85AE shifted right one` raw query coordinate. The table's data scaling remains `Raw_UBYTE`.

This is high-confidence software contribution evidence and medium-confidence QDSPT-family association. It does **not** establish physical units, final calibration identity, operating-domain labels such as RPM or throttle angle, or an actuator endpoint. No such units are assigned.

## Definition accounting

- v5/v6 top-level XML objects: **254** (unchanged).
- v6 includes: **2 established + 252 provisional = 254 objects**.
- The v2 A0F2/A8A2 axes, 0D8D6 HOLD, 61 curve-axis corrections, F01C/EE68 scaling corrections and F02C floor array are all retained.
- R5 scope matrix remains 262 rows; dispositions unchanged.
- EFA4 table data values, address, extent, UBYTE type, geometry, and raw data scaling are unchanged; only the user-facing title, query-axis label and target-evidence comment are corrected.

## Validation

- XML tag nesting/balance: PASS.
- Top-level unique object count: 254.
- EFA4 remains a 16-point UBYTE curve at `0x0EFA4`, raw-scaled.
- Y-axis raw values remain `0,16,...,240`.
- The EFA4 name and axis label are changed; XML comment records the exact target query and software consumer.
- Scope matrix row 030 updated with FND-000038 evidence and the no-third-mode correction.
- XML, matrix, and evidence delta remote readbacks: exact.
- RomRaider GUI import of v6: **NOT YET VERIFIED**.

## Next bounded step

Continue from other already-promoted target findings that materially change a current XML interpretation or justify adding a missing target object. Do not retrace the EFA4 call, E678/E688 selector, FFFF13EA staging, ×4 consumer, or FFFF1014 write; the first meaningful software-consumer boundary is already established.
