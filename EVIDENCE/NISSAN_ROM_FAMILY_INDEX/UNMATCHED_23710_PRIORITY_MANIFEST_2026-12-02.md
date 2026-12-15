# Unmatched Nissan 23710 ECM Part-Number Priority Manifest — 2026-12-02

**Status:** BUILT — deterministic population reconciliation complete; online lookup has not started.  
**Input base:** `main` at `f773a52be1a2a25b36aa1c9fea6120ccf9094b2d`  
**Work order:** WO90008

## Pinned inputs

| Input | Data rows / type | Bytes | Git blob SHA |
|---|---|---:|---|
| `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_image_index.tsv` | 11294 | 2098283 | `81a631684947670c43c3fe76b72969c82c8b2abb` |
| `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_master_rom_code_index.tsv` | 3691 | 802808 | `98e697db830b9b4e3529a84b792a7d80f36a441d` |
| `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_identifier_links.tsv` | 939 | 192062 | `6dbe0ec7c94ef5e7d59aae72d0632778febaa7af` |
| `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_family_index_manifest.json` | JSON | 203822 | `ed21d9c5f964d30f2facb7a7e97df859c5cf2f63` |
| `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_external_catalogue_claims.tsv` | 695 | 716125 | `3f99b561a2a91c2715d8e59b819c4158df683672` |

## Population reconciliation

| Metric | Count |
|---|---:|
| Decoded image records | 11294 |
| UpRev master ROM-code rows | 3691 |
| Unique normalized UpRev code keys | 3691 |
| Exact 23710 basename-token occurrences | 8879 |
| Distinct normalized 23710 part numbers | 8791 |
| Exact UpRev code matches | 780 |
| — master-code matches | 624 |
| — variant-code matches | 156 |
| **Unmatched targets** | **8011** |
| Distinct source paths containing a 23710 token | 8879 |
| Distinct image IDs containing a 23710 token | 8878 |
| Distinct decoded hashes containing a 23710 token | 8878 |

Each image row's `source_count` agrees with its semicolon-separated `source_paths` cardinality; mismatches: 0. Token extraction is basename-only and uses the exact five-character suffix rule.

The current figures reproduce the MasterROM application-context model's 8,791 / 780 / 8,011 result. Compared with the earlier user baseline (8,684 / 774 / 7,910), current inputs contain 107 additional unique part numbers, six additional exact code matches, and 101 additional unmatched targets. The older baseline has no historical image-index blob pinned in this task's source set, so the row-level cause of the 107-item difference remains unresolved.

WO70120 reported 8,876 prefixed path extractions; the currently pinned image index yields 8,879 exact basename-token occurrences (three more at the path/token grain), while the unique 8,791 / 780 / 8,011 counts agree with the later application-context model. WO70120's 771 part-number-only identifier-link rows are link rows, not a unique-part-number denominator.

## Existing evidence coverage among unmatched targets

- 367 part numbers associate with FULL_GEOMETRY images: 367 image associations and 111288 table observations.
- 10 part numbers have another exact identifier link on an associated image; 10 have exact FID/ECUID inventory context. This is image-associated context, not a fallback join for the part number.
- 533 unmatched P/Ns already have claims in the external ledger (534 rows); 7478 do not.
- Existing claim rows by source: `PARTSOUQ_EPC` 2; `NISSAN_NA_SERVICE_BULLETIN` 293; `INFINITI_NA_SERVICE_BULLETIN` 239.
- Unmatched-target image-count distribution: 7923 P/Ns → 1 image(s); 88 P/Ns → 2 image(s).

## Ranking and batches

Lexicographic priority: distinct image IDs descending; FULL_GEOMETRY image count descending; associated table observations descending; distinct decoded hashes descending; external claim count ascending; number of external source types ascending; part number ascending as a stable tie-break. There is no weighted score.

All 8011 targets are split into 401 deterministic batches of at most 20 unique P/Ns. Full batch membership is in the JSON manifest; per-target metrics and image IDs/full SHA-256 values are in the TSV.

| Rank | Part number | Images / hashes | FULL_GEOMETRY / observations | Existing claims |
|---:|---|---:|---:|---:|
| 1 | `23710LC51A` | 2 / 2 | 0 / 0 | 0 |
| 2 | `23710LC51B` | 2 / 2 | 0 / 0 | 0 |
| 3 | `23710LC51C` | 2 / 2 | 0 / 0 | 0 |
| 4 | `23710LC51D` | 2 / 2 | 0 / 0 | 0 |
| 5 | `23710LC52B` | 2 / 2 | 0 / 0 | 0 |
| 6 | `23710LC52C` | 2 / 2 | 0 / 0 | 0 |
| 7 | `23710LC52D` | 2 / 2 | 0 / 0 | 0 |
| 8 | `23710LC52E` | 2 / 2 | 0 / 0 | 0 |
| 9 | `23710LC57E` | 2 / 2 | 0 / 0 | 0 |
| 10 | `23710LC58D` | 2 / 2 | 0 / 0 | 0 |
| 11 | `23710LC58E` | 2 / 2 | 0 / 0 | 0 |
| 12 | `23710LC59D` | 2 / 2 | 0 / 0 | 0 |
| 13 | `23710LD43A` | 2 / 2 | 0 / 0 | 0 |
| 14 | `23710LD43B` | 2 / 2 | 0 / 0 | 0 |
| 15 | `23710LD43C` | 2 / 2 | 0 / 0 | 0 |
| 16 | `23710LD43D` | 2 / 2 | 0 / 0 | 0 |
| 17 | `23710LD43E` | 2 / 2 | 0 / 0 | 0 |
| 18 | `23710LD44A` | 2 / 2 | 0 / 0 | 0 |
| 19 | `23710LD44B` | 2 / 2 | 0 / 0 | 0 |
| 20 | `23710LD44C` | 2 / 2 | 0 / 0 | 0 |

## Batch 0001 — frozen handoff

`23710LC51A`, `23710LC51B`, `23710LC51C`, `23710LC51D`, `23710LC52B`, `23710LC52C`, `23710LC52D`, `23710LC52E`, `23710LC57E`, `23710LC58D`, `23710LC58E`, `23710LC59D`, `23710LD43A`, `23710LD43B`, `23710LD43C`, `23710LD43D`, `23710LD43E`, `23710LD44A`, `23710LD44B`, `23710LD44C`

WO90009 and WO90010 must use this exact same target set. Failed or ambiguous searches remain visible outcomes; targets must not be replaced or re-ranked.

## Determinism and boundaries

Two independent builds against the same hash-pinned source blobs produced byte-identical TSV output, and the output matches the TSV already read back from `main` (blob `b7bc84b77d0dc383f1fdc84dab9eec2e6a6dd074`, 1367973 bytes, 8011 data rows). The 8,011 targets are unique and every target is absent from the exact UpRev code key set. No source claim, ROM identity, MasterROM membership, family edge, scan output or calibration semantic record was altered.

**Findings disposition:** RECORD_ONLY — application identity/population accounting only.
