# WO90023 Status — Targeted Reconciliation of 460 Unindexed 23710 Files

**WO:** WO90023  
**Status:** CLOSED  
**Worker:** 1  
**Lane:** aistudio  
**Branch:** main  
**Date:** 2026-12-02

## Summary

Investigated all 460 `23710*` files in `E:\Nissan Consult\ReproProgramming` that were not present in `nissan_rom_image_index.tsv`.

All 460 files decoded successfully using the existing `tools/sh705x_rom_loader.py`. No new decoded ROM candidates were found — all 372 identifiable SH705x ROM payloads match existing index entries by decoded SHA-256. The 88 `.pdx` files decoded as raw binary but contain no SH705x FID/CPU metadata and are classified as ambiguous (not confirmed ROM images).

The five newly discovered part numbers (`1V98A`, `1ZR7A`, `1ZR8A`, `BR49DS`, `BR49ES`) all decode to ROM payloads already present in the image index under different source paths.

## Key Results

| Metric | Count |
|---|---:|
| Total `23710*` files found in E:\ corpus | 8,774 |
| Already in image index | 8,314 |
| **Unindexed candidates (this WO)** | **460** |
| Unindexed + in unmatched manifest | 455 |
| Unindexed + NOT in unmatched manifest (new PNs) | 5 |
| Files decoded successfully | 460 |
| Exact decoded-ROM match to index | 372 |
| New decoded ROM candidates | 0 |
| Ambiguous (.pdx raw binary, no FID) | 88 |
| SHA-256 duplicate groups (exact byte dupes) | 3 pairs (6 files) |
| CPU distribution | SH705519N: 241; SH705828N: 118 |

## Five New Part Numbers

All five are already indexed by decoded ROM SHA-256 under different source file paths:

| Part number | File | Decoded matches index |
|---|---|---|
| 237101V98A | `237101V98A.dat` | Yes |
| 237101ZR7A | `237101ZR7A.dat` | Yes |
| 237101ZR8A | `237101ZR8A.dat` | Yes |
| 23710BR49DS | `23710BR49DS.dat` | Yes (byte-dupe of 23710BR49D.dat) |
| 23710BR49ES | `23710BR49ES.dat` | Yes (byte-dupe of 23710BR49E.dat) |

## Deliverables

1. `EVIDENCE/WO90023/WO90023_input_manifest.tsv` — 8,774 rows (all 23710* files), 460 unindexed flagged
2. `EVIDENCE/WO90023/WO90023_hash_dedup_results.tsv` — SHA-256/MD5 dedup, 3 duplicate groups
3. `EVIDENCE/WO90023/WO90023_decode_results.tsv` — decoded ROM SHA-256, index match status, FID/CPU metadata
4. `EVIDENCE/WO90023/WO90023_index_reconciliation.tsv` — per-file reconciliation categories
5. `EVIDENCE/WO90023/WO90023_summary.json` — full summary
6. `CONTROL/WO90023_STATUS.md` — this file

## Reconciliation Categories

| Category | Count | Description |
|---|---:|---|
| Same decoded ROM as indexed | 372 | Decoded payload SHA-256 matches existing image index entry |
| Ambiguous | 88 | .pdx raw binary, decodes but no SH705x FID/CPU metadata, not confirmed ROM |

No files fell into: exact byte duplicate of indexed file (separate from decoded match), new decoded ROM candidate, non-ROM asset, unsupported/corrupt.

## Recommendations

- The 88 `.pdx` files should be investigated separately to determine if they contain partial calibration data or non-ROM content. They are not SH705x ROM images based on absent FID/CPU metadata and non-standard decoded sizes (~716K–760K bytes).
- No changes to `nissan_rom_image_index.tsv` are required — all decoded ROM payloads from this 460-file set are already represented.
- The 5 new part numbers should be cross-referenced to existing index entries by decoded hash for catalog completeness.

## Protocol Notes

- Did not scan the full E:\ corpus (16,641 files) — only the 460 unindexed 23710* candidates.
- Did not modify the authoritative image index, unmatched manifest, or master ROM index.
- Did not infer ROM equivalence from filename or part number — all matches based on decoded SHA-256.
- Used existing `tools/sh705x_rom_loader.py` only — no new decoder created.
