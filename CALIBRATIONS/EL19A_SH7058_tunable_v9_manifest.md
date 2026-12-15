# EL19A SH7058 Tunable V9 — Raw/Provisional Definition Increment

**Build status:** VALIDATED — V9 target XML audit, exporter tests, and work-order registry passed  
**Work order:** WO90225 (IN_PROGRESS)  
**Date:** 2026-12-06  
**Target:** Nissan Versa EL19A / MR18DE / SH7058 / FID `8CMCKRN5` / 1 MiB / big-endian  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Source and output identity

- V8 baseline XML: `CALIBRATIONS/EL19A_SH7058_tunable_v8.xml`
- V8 source blob: `1e9b9d5ba8b9d66c22bfcbbffd505921aa405047`
- V8 JSON manifest source blob: `e8590ccec0bf7397816729baee4197f1510a1192`
- V9 output: `CALIBRATIONS/EL19A_SH7058_tunable_v9.xml`
- V9 output blob: `07dfb9d3eeea731c66dc6a1344b658c8bd2b349b`
- Reconciliation: `EVIDENCE/EL19A_UNCATALOGUED_50_ROW_RECONCILIATION_V1.md/.tsv`

## Structural inventory

| Measure | V8 | V9 |
|---|---:|---:|
| Top-level calibration roots | 330 | 346 |
| Child axes | 352 | 364 |
| Inline scaling declarations | 682 | 710 |
| Raw-scaled roots | 310 | 326 |
| Non-raw roots | 20 | 20 |
| Provisional / consensus roots | 79 | 95 |

The release adds 16 raw/provisional roots, 12 explicit sample/query axes and 28 inline scaling declarations. Existing V8 objects, axes, and cell scalings are preserved unchanged. The XML ID and release-count comment identify V9.

## Added objects

| Inventory | Address / inclusive extent | Storage | Count | Target values | Display axis | Evidence |
|---|---|---|---:|---|---|---|
| UNM_073 | `0x091EE–0x091F1` | UWORD_BE | 2 | 0x015E, 0x02FC | sample index 0–1 | FND-000072 / REC-000074 |
| UNM_077 | `0x09392–0x0939F` | UWORD_BE | 7 | 0x64AB × 5, 0x014A, 0x0062 | sample index 0–6 | FND-000076 |
| UNM_080 | `0x095A6–0x095A7` | UWORD_BE | 1 | 0x0FA7 | scalar | FND-000062 + reconciliation |
| UNM_081 | `0x095B4–0x095B5` | UWORD_BE | 1 | 0x0315 | scalar | FND-000062 + reconciliation |
| UNM_082 | `0x09660–0x09663` | UWORD_BE | 2 | 0x0038, 0x0038 | sample index 0–1 | FND-000079 / REC-000081 |
| UNM_086 | `0x0971A–0x0971B` | UWORD_BE | 1 | 0x2D42 | scalar | FND-000063 + reconciliation |
| UNM_137 | `0x0F1CA–0x0F1D1` | UBYTE | 8 | 00 85 85 85 85 85 85 85 | raw helper grid 0,32,…,224 | FND-000057 |
| UNM_138 | `0x0F1D2–0x0F1D9` | UBYTE | 8 | 00 85 85 85 85 85 85 85 | raw helper grid 0,32,…,224 | FND-000057 |
| UNM_139 | `0x0F1DA–0x0F1E1` | UBYTE | 8 | 00 85 85 85 85 85 85 85 | raw helper grid 0,32,…,224 | FND-000057 |
| UNM_140 | `0x0F1E2–0x0F1E9` | UBYTE | 8 | 00 85 85 85 85 85 85 85 | raw helper grid 0,32,…,224 | FND-000057 |
| UNM_141 | `0x0F1EA–0x0F1F1` | UBYTE | 8 | 00 85 85 85 85 85 85 85 | raw helper grid 0,32,…,224 | FND-000057 |
| UNM_142 | `0x0F1F2–0x0F1F9` | UBYTE | 8 | 00 85 85 85 85 85 85 85 | raw helper grid 0,32,…,224 | FND-000057 |
| UNM_144 | `0x0F316–0x0F31D` | UBYTE | 8 | 04 07 0A 0F 07 07 0A 0F | sample index 0–7 | FND-000047 |
| UNM_145 | `0x0F322–0x0F325` | UBYTE | 4 | 04 07 0A 0F | sample index 0–3 | FND-000047 |
| UNM_159 | `0x11714–0x11717` | UWORD_BE | 2 | 0x0FA7, 0x0315 | sample index 0–1 | FND-000062 |
| UNM_160 | `0x11722–0x11723` | UWORD_BE | 1 | 0x2D42 | scalar | FND-000063 |

## Representation rules

All added data uses raw scaling. One-word UWORD items are displayed as one-cell scalars. Two-word UWORD pairs and the seven-word vector use explicit sample indices. The six 8-point step vectors use only their proven raw helper grid, `0,32,…,224`. The two direct-index vectors use explicit sample-index axes; the full 8-byte extent at `0x0F316` is retained even though the traced `sub_45AB6` path reaches indices 0–3 only.

Equal payloads at different addresses remain separate objects. No physical units, RPM/load axes, subsystem names, or donor scaling are invented. The three source-local reader gaps at `0x095A6`, `0x095B4`, and `0x0971A` remain in WO90224, but do not block structural raw inclusion.

## Build-time checks

- Pinned V8 source blob matched: passed.
- Top-level roots: 346; child axes: 364; inline scalings: 710.
- Sixteen new unique storage addresses: passed.
- New extents within the 1 MiB target: passed.
- New extents intersect existing V8 table/axis storage: zero.
- XML table open/close balance: passed.

## Automated validation boundary

The repository workflow `.github/workflows/el19a-tunable-validation.yml` is push-triggered by V9 XML/manifest and WO90225 changes. Its current audit command still targets V8 explicitly; it then runs the exporter regression tests and work-order registry validation. A successful workflow therefore does **not** itself prove a V9-specific target reader-source audit. The V9 XML was additionally checked for root/axis counts, unique addresses, extents and overlap in the build operation. Exact workflow results and any V9-specific audit result will be appended after they are available.


## Final automated validation — 2026-12-06

GitHub Actions **run #176** (`47719400796`) completed successfully on commit `f18eeef8b8053b4e8375ee9a9cb808df57afb8fb`.

| Check | Result |
|---|---|
| V8 target XML audit | PASS — 330 tables, 352 axes, errors 0, swapped 0, valid true |
| V9 target XML audit | PASS — 346 tables, 364 axes, errors 0, swapped 0, valid true |
| V9 audit warnings | 150; no errors or unavailable objects |
| V9 orientation classification | 137 consistent, 2 unresolved, 207 unverified, 0 swapped |
| RomRaider exporter regression suite | PASS — 22 tests |
| Work-order registry | PASS |

V9 audit artifact: ID `16017330271`, SHA-256 `fd476aeb8ed639d5de70a17c6849507b1376df09f2836dedfbb238a70d28d412`. The 16 new entries are raw/provisional objects with static query/sample axes and no hash-validated reader observation in the inherited V8 reader-source map; they are therefore unverified for physical orientation, not swapped. This is consistent with their intentionally raw representation. Existing V8 and V9 audit artifacts are retained by workflow run #176.

The registry initially caught WO90094's invalid metadata status `COMPLETE`; it was corrected to `IN_PROGRESS` to match its active body status, retaining the existing owner note. Registry validation then passed in run #176.
