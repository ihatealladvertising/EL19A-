# Nissan ROM family-index run #123 — actual execution coverage

**Workflow:** [run #123 / 46934893995](https://github.com/ihatealladvertising/EL19A-/actions/runs/46934893995)  ·  **Artifact:** [nissan-rom-family-index-stage3](https://github.com/ihatealladvertising/EL19A-/actions/runs/46934893995/artifacts/15634993208)
**Artifact ZIP:** 64,630,758 bytes · SHA-256 `24494f7dd3b4bd5d04ac6e5049c5db21cd84bdff188171925cf556a46ffc42d9`
**Pinned source commit:** `f90f4f3a24d50e94855ea000f5c621ab5effd400` · Python 3.11.18

## What the latest run actually scanned

Command: `tools/run_nissan_rom_family_index.py --scan-dir 'EVIDENCE/rr roms' --out-dir EVIDENCE/NISSAN_ROM_FAMILY_INDEX`

| Inventory status | File rows |
|---|---:|
| SCAN_OK | 146 |
| SKIPPED_UNSUPPORTED | 25 |
| DECODED_IMAGE_DUPLICATE | 4 |
| EXACT_CONTAINER_DUPLICATE | 2 |
| **Total** | **177** |

The run has 146 successfully scanned unique decoded ROM images. Four extra paths duplicate a decoded image; two are exact duplicate containers; 25 files were unsupported and skipped.

## The 541 full-geometry images are not 541 fresh scans

The aggregate family index has 11,294 unique decoded images, but only 541 have FULL_GEOMETRY profiles; 10,753 have SUMMARY_ONLY profiles.

| FULL_GEOMETRY provenance | Images |
|---|---:|
| Existing base-table/DAT/historical profile (mixed provenance) | 431 |
| Existing base-table-only profile | 3 |
| Current workbench structural catalogue | 107 |
| **Total full geometry** | **541** |

The remaining 10,753 are summary-only: 10,714 from historical mass scan and 39 from workbench structural catalogue. Therefore, the 541 figure describes the aggregate index after joining multiple source sets. The current Actions job freshly scans 146 unique decoded images in its `rr roms` input directory, not 541.

## Aggregated dataset scale

| Dataset | Count |
|---|---:|
| Unique decoded images in index | 11,294 |
| Source scan records | 15,274 |
| Full-geometry table objects | 155,276 across 541 images |
| XML payload crosswalk rows | 431,940 |
| Historical mass-scan rows scanned | 12,176 |
| Historical mass-scan load-rejected rows | 2,490 |
| Historical mass-scan unique decoded images | 11,145 |
| Original file inventory rows | 16,584 (13,142 with SHA-256) |
| Candidate components | 49 across 485 images |
| Family relationship edges | 62,801 |

## Output integrity

The run manifest declares 46 output files. I extracted the 64.6 MB artifact and checked each manifest output by SHA-256 and byte size: **46/46 passed, zero mismatches**. The artifact ZIP digest also matches GitHub's artifact digest.

Key products:
- `nissan_rom_full_geometry_table_objects.tsv.gz`: 155,276 rows, 541 images, SHA-256 `3ae7d3c7...c14c6623`.
- `nissan_xml_table_payload_crosswalk.tsv.gz`: 431,940 rows, SHA-256 `07116139...c346cdbf`.
- `nissan_rom_structural_profiles.tsv`: 11,294 image rows, 541 FULL_GEOMETRY and 10,753 SUMMARY_ONLY.

Six tool/source files are pinned in the manifest: family-index builder, runner, loader, RomRaider reference indexer, SH7058 scanner and SH705x workbench. Their exact Git blob SHA, raw source SHA-256 and byte lengths are in the companion JSON.

## Audit conclusion

This run is a successful, reproducibly verified family-index build and a fresh 146-image workbench scan, supplemented with existing historical mass-scan, base-table and direct-DAT evidence. It is **not** proof that every tool ran across all 11,294 images, nor that every one of the 541 full-geometry images was freshly processed in this run. Tool-to-ROM execution coverage must remain a separate join keyed by decoded ROM SHA-256.