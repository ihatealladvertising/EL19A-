# G35/VQ35DE clean-year table-candidate audit — 2026-12-02

**Work order:** WO90013 — CLOSED, bounded matcher run complete  
**Run:** [SH705x Scanner & Workbench Regression Tests #46903131456](https://github.com/ihatealladvertising/EL19A-/actions/runs/46903131456)  
**Commit:** `558d45cec73df10e37f37d8143d16af5e563c5b9`  
**Disposition:** RECORD_ONLY — structural/payload candidate hypotheses; no semantic equivalence or evolution events asserted.

## Execution and input verification

The existing `tools/nissan_calibration_lineage.py` CLI ran against the pinned full-geometry source:

- Source SHA-256: `3ae7d3c7414b17ac43953ca7d44e0edfea32bfc8b9bc2c8f60274518c14c6623` (155,276 rows / 541 images in the full export).
- Explicit cohort: four exact image IDs, 872 selected observations, zero missing images.
- All six possible ROM pairs emitted candidate rows.
- Build step and upload step both succeeded; the overall scanner/workbench workflow succeeded, including provider, regression and MR18 steps.

Candidate artifact: `g35-vq35de-clean-year-table-candidates`, ID `15615878324`, 353,147 bytes, 90-day retention, archive SHA-256 `c82981934e64365b022ad4d2fdfe54b2ff2d831d7ce5fa07006a78e8e2ba7146`. The ZIP integrity test passed.

| Output | Rows | Bytes | SHA-256 |
|---|---:|---:|---|
| `table_candidate_pairs.tsv` | 3,320 | 2,788,041 | `7f703fac56f70b73face9e12418afc77d00293671c734fbcee8b30bbfd3185aa` |
| `rom_pair_candidate_summary.tsv` | 6 | 584 | `d177dfcebbdd675bbda336d25ca6d2edd1b41b4b6967187c1e49a5abad7664a7` |
| `run_manifest.json` | — | 1,464 | `8a7993a9e16dc86f208a2f3c6118278cdd32f9748850f8d922942bfab0a4ae09` |

Every manifest output size/hash/row count matches the downloaded archive. The six per-ROM-pair summary rows reconcile exactly to the detailed candidate TSV. The detail contains 3,320 unique candidate-pair IDs referring to 714 distinct source table-observation IDs. The output contains no missing cohort image, no extra image and no row with `semantic_equivalence_asserted=true`.

## Candidate matrix

| ROM pair | Exact payload + compatible geometry | Exact payload, representation conflict | Same address/geometry, payload changed | Candidate rows | Both endpoints non-uniform |
|---|---:|---:|---:|---:|---:|
| MY2006 CM37A MT ↔ MY2003 AM607 AT | 318 | 270 | 0 | 588 | 88 |
| MY2006 CM37A MT ↔ MY2003 AM905 AT | 312 | 279 | 0 | 591 | 81 |
| MY2006 CM37A MT ↔ MY2004 AM91A AT | 338 | 303 | 0 | 641 | 81 |
| MY2003 AM607 AT ↔ MY2003 AM905 AT | 370 | 103 | 1 | 474 | 151 |
| MY2003 AM607 AT ↔ MY2004 AM91A AT | 374 | 119 | 11 | 504 | 153 |
| MY2003 AM905 AT ↔ MY2004 AM91A AT | 392 | 126 | 4 | 522 | 161 |
| **Total** | **2,104** | **1,200** | **16** | **3,320** | **715** |

These counts are matcher output observation-pair rows, not unique calibration maps or proven cross-ROM concepts. Exact payload+geometry is the algorithm's strongest structural category; representation conflicts and same-address changes remain weaker hypotheses.

## Constant-byte/fill decontamination

Because the candidate TSV contains payload hashes and extents, each endpoint was tested against all 256 possible repeated single-byte payloads at the exact extent length (SHA-256 comparison). This is an exact hash test for constant-byte fill, not a visual or semantic guess.

| Matcher basis | Total rows | Uniform constant-byte | Non-uniform |
|---|---:|---:|---:|
| Exact payload + compatible geometry | 2,104 | 1,393 | 711 |
| Exact payload + representation conflict | 1,200 | 1,200 | 0 |
| Same address + geometry, payload changed | 16 | 0 both-uniform; 12 have one uniform endpoint | 4 both endpoints non-uniform |

In total, **2,605 of 3,320 rows have at least one uniform constant-byte endpoint**. Only **715 rows have non-uniform payloads on both endpoints**: 711 exact-payload/compatible-geometry rows and four same-address/geometry changed-payload rows. The 1,200 representation-conflict rows are entirely constant-byte fill; they must not count as useful calibration correspondence.

The non-uniform 715 are still hypotheses, not confirmed table identity. The candidate engine can fan one source observation out to multiple partners (714 distinct observations across 3,320 candidate rows), so row count must not be reported as a count of unique tables.

## Interpretation limits

- The six-pair matrix includes one same-year 2003 AT/AT comparison, two 2003↔2004 AT/AT comparisons and three comparisons against the 2006 MT image. Year and transmission are confounded in those latter three.
- The two 2003 images belong to different MasterROM applications AM607 and AM905; the selected set does not contain a same-MasterROM multi-revision history.
- Some axis-storage descriptors are present, others are empty. The current matcher is payload/geometry oriented; it does not compare axis values, conversions, firmware queries, reader call paths or calibration semantics.
- A repeated payload at the same placement/shape is a candidate relation only. It does not prove that two observations are the same named calibration or that a changed payload is a model-year tune change.
- The five G35 images excluded for application/year conflicts remain excluded. The separate MR18 mini-pilot is not mixed into this result.

## Next bounded step

Before generating evolution events, extend the existing matcher output with explicit uniform-constant-byte flags and per-ROM-pair non-uniform counts (including tests). Re-run the bounded G35 and MR18 pilots with these flags, then examine only the non-uniform candidate population for target-level axis/query/reader evidence. Do not promote the 715 rows directly to evolution events.
