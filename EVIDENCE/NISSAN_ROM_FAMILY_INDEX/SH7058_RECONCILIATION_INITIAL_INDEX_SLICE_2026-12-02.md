# SH7058 application reconciliation — initial index slice

**Date:** 2026-12-02  
**Purpose:** Record the first read-only census slice while the three repository-wide inventory work orders execute. This is not the final SH7058 ROM/DAT denominator.

## Pinned source

- Path: `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_image_index.tsv`
- Git blob SHA: `81a631684947670c43c3fe76b72969c82c8b2abb`
- Rows: 11,294 data rows
- Header includes decoded image SHA-256, CPU tags, FID values, source paths, ROM-code links, MasterROM groups and scan/table coverage.

Supporting inputs read:
- `nissan_rom_identifier_links.tsv`, blob `6dbe0ec7c94ef5e7d59aae72d0632778febaa7af`, 939 data rows.
- `nissan_master_rom_code_index.tsv`, blob `98e697db830b9b4e3529a84b792a7d80f36a441d`, 3,691 data rows.

## Initial filter result

A case-insensitive SH7058 CPU-tag filter over the existing image index produced:

| Measure | Count |
|---|---:|
| Image-index rows | 11,294 |
| Rows carrying an SH7058 CPU tag | 171 |
| Those rows with a non-empty FID field | 171 |
| Distinct exact 23710 part-number tokens in those rows' source-path strings | 122 |
| Distinct image IDs carrying those tokens | 122 |

The 171 rows include specific SH7058-family tags such as SH705828N and SH705821N; this is a CPU-tag population, not yet a verified raw-file census. The 122 part-number count is an exact source-path token extraction from this image-index slice only. It is not the full repository-wide set and must not be compared directly with the separate 8,791-part-number all-image unmatched manifest.

## Interpretation and limitations

1. The existing index already provides a useful SH7058 starting cohort, but it is not the complete repository file population: DATs, archive members, historical files, unindexed images and other formats require the assigned inventory work.
2. FID presence is not application proof. Exact image SHA remains the image identity; FID and ROM code are separate evidence dimensions.
3. A source-path 23710 token is a candidate OEM ECM part number only. It requires exact catalogue verification and must not be equated automatically with the five-character UpRev ROM code.
4. No vehicle/engine/year/transmission claim is promoted by this initial filter.

## Next work

- WO90016: raw BIN/ROM/S19/HEX repository census.
- WO90017: DAT and archive-member census.
- WO90018: source-schema audit and comprehensive ECU identifier candidate extraction.

**Disposition:** RECORD_ONLY — initial population measurement; no existing catalogue or image-index data changed.
