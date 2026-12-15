# EL19A M4R-Quarantined UWORD Vector — Same-Architecture Exact-Payload Screen V1

**Date:** 2026-12-06  
**Parent:** WO90043  
**Disposition:** BOUNDED RECORD-ONLY. No M4R semantic transfer, no V8 XML edits.

## 1. Scope and pinned inputs

This screen tests the 17 UWORD roots in the V7 36-root M4R-quarantine census that have 8- or 16-point geometry. It compares the exact big-endian target payload at each address against the same-architecture V6 SH7058 donor's declared 8- and 16-point UWORD `AXIS_PTS` and one-dimensional `CURVE` data, then searches the mapped V6 raw image for exact occurrences.

| Input | Pin |
|---|---|
| Target | Repository-root `VERSA f501.bin`; 1,048,576 bytes; recomputed SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`; Git blob `3c0b1a261a13801ecd703ba05f8f4e88d8bb4267` |
| V6 SH7058 donor A2L | `EVIDENCE/64811000p2_m.a2l`; 5,513,192 bytes; recomputed SHA-256 `6c1248fb0acf5e80a77ff470cf8e14cda97260b291a556f330967748a7b30a88`; Git blob `017f82c337667ead4780eb24316eae5420d88d54` |
| V6 SH7058 donor image | `EVIDENCE/64810223F121200000.hex`; Git blob `db81a94ee93efe2331c0ac5be02d5f8f89ee4b0d` |
| Target M4R census | `EVIDENCE/EL19A_M4R_QUARANTINE_VALIDATION_V1.tsv`; Git blob `13188623a08bed7dde0c29740c9c2aaa79b07239` |
| Main tip at screen time | `f7b1eabde43eec2f09cced055a074f7d8b49650f` |

The V6 HEX parsed as 32,736 data records; all record checksums passed. It maps 1,047,552 bytes, with only `0x00000–0x003FF` absent. Every tested target candidate is above `0x1003E`, so each candidate payload and the discovered raw hit are inside the mapped range.

## 2. Result

- **17 target roots screened:** 10 sixteen-point UWORD vectors and 7 eight-point UWORD vectors.
- **Declared A2L comparisons:** each 16-point root was checked against 83 V6 UWORD `CURVE`/`AXIS_PTS` declarations of matching width/count; each 8-point root against 98. No target payload exactly matched any corresponding declared A2L vector.
- **Raw-image search:** 16/17 payloads have no exact occurrence in the mapped V6 image. The exception is `0x1501C`, whose eight UWORD values occur at V6 raw offset `0x238BC`. That offset is not an exact matching V6 one-dimensional `CURVE`/`AXIS_PTS` declaration. This is a byte-sequence coincidence/reuse lead only; it does not establish a shared calibration function.
- **No M4R candidate symbol, units, conversion, function, or control role is corroborated by this screen.** All unresolved roots retain their existing raw-only quarantine.

The TSV contains exact target values, target reader PCs, first result/sink cells, downstream functions, donor declaration comparison counts, and raw-image hit dispositions for every screened address.

## 3. Repeated target payloads

Five exact within-target payload groups are present. These are equal byte vectors, not proof that the separate reader placements have identical function or should be merged:

| Target roots | Exact shared UWORD payload |
|---|---|
| `0x100BE`, `0x12A0E` | 16-point vector `[973,906,836,721,602,531,503,503,503,503,503,503,503,503,503,503]` |
| `0x104EC`, `0x12B0E` | 8-point vector `[0,40,80,120,160,200,240,320]` |
| `0x10AF4`, `0x10B14` | 16-point vector `[768,349,240,213,213,202,202,202,192,192,192,192,192,192,192,192]` |
| `0x10B34`, `0x10B44` | 8-point vector `[9600,14640,19680,24720,29760,34800,39840,44400]` |
| `0x1109A`, `0x12D98` | 16-point vector `[2048,1998,1949,1894,1832,1761,1680,1605,1538,1462,1382,1303,1223,1139,1065,1024]` |

These duplicate placements are useful target-side grouping signals. Preserve separate addresses and reader paths until their own query provenance and consumers agree.

## 4. Important exclusions and existing dispositions

- `0x10286` is included in the 17-row screen for reproducibility, but is **not** an unresolved injector/fuel candidate. Existing target evidence identifies it as the UWORD blend-weight lookup on axis `0x1072C`, query `U16[FFFF16C2]`, feeding the weighted `0x0D456/0x0D656` blend. WO65278, FND-000059, and WO90221 retain that role as raw/provisional; do not repeat or relabel it as injector latency.
- `0x1109A` and `0x12D98` have identical target payloads but separate helper/caller paths and separate result destinations (`FFFF1624` and `FFFF1782`). Their M4R candidate name `ip_tia_mes` is not target proof.
- `0x10AF4` and `0x10B14` are identical target vectors queried at four call PCs in `sub_8D510`; the downstream status/output area is `FFFF961C`. The M4R candidate name `Ctp_tco_dec_sta_fim` remains donor-only.
- The V6 Juke SH7058 A2L source is present, but its paired `9APCTDEM06.s19` image was not available at the checked repository-root or `EVIDENCE/` paths. Therefore this report does not claim a second same-architecture raw-image comparison.

## 5. Next evidence boundary

The most information-dense target-side follow-ups are the shared-payload groups `0x1109A/0x12D98` (downstream readers of `FFFF1624/FFFF1782`) and `0x10AF4/0x10B14` (common `FFFF961C) chain. A future trace must continue from the exact target consumers and establish the query producer/branch context; it must not infer physical semantics from the M4R label or from the exact V6 raw hit at `0x238BC`.

No V8 XML, raw ROM, annotated LST, protected baseline, or existing work-order owner/status was changed by this screen.
