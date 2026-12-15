# ROM Image to Nissan ECU Catalogue Join — 2026-12-02 (WO70120)

**Status:** CLOSED — Worker 1.  
**Workstream:** Cross-ROM Calibration Intelligence — exact ROM-image identity → ECU part number / MasterROM_ID / FID / vehicle metadata.

## Source pins

- Generator: `tools/nissan_rom_family_index.py` (modified), SHA-256 `c763cbefdc4c2749091f972e9bea89416f3fc713663bc43845c4372704ed54a8`.
- Tests: `tools/test_nissan_rom_family_index.py`, SHA-256 `69f67b4da09e40142de69b2163a179507d21fb8338b5e72ec056fcda68a7ae50`.
- Master code index: `EVIDENCE/NISSAN_ROM_ID_CROSSWALK_2026-11-27.tsv` (3,691 data rows, all `ROM_ID_Normalized` length 5).
- Vehicle catalogue: `EVIDENCE/NISSAN_ROM_VEHICLE_CATALOG_2026-11-27.tsv` (2,161 data rows).
- ECU/FID catalogue: `EVIDENCE/NISSAN_ECU_FID_CATALOG_2026-11-27.tsv` (43 data rows).
- Image index: `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_image_index.tsv` (11,294 distinct images).
- Identifier links (after): `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_identifier_links.tsv`, SHA-256 `6b0178967a30d52be1bf409628156e00543e03708c825a13c4ac9b75c09157a7`.

## Join hypothesis verified

Source basenames encode an ECU part number of the form `23710` + a 5-character ROM code, with an optional separator, e.g. `237103SR9C.dat`, `23710-EL13A-08-C11-...bin`, `23710BR69B.dat`. The 5-character suffix is a candidate ROM code only. It is joined only when it is an exact key in the UpRev master ROM code index (`code_by_norm`). A matching suffix is never treated as an image hash, FID, ECUID or free-text token.

Verification against actual rows:
- 8,876 `23710`-prefixed extractions across source paths.
- 779 suffixes exactly matched a crosswalk code by the raw extraction; after deduplication/alias handling this yields 771 `EXACT_CATALOGUE_CODE_VIA_ECU_PART_NUMBER` link rows (part-number-only).
- 13 images already had a direct filename-token or ECUID link and also gained the part-number basis (recorded as combined basis, no duplicate row).
- Suffixes not present in the code index produce no link (not-joinable), e.g. `23710ZZZZZ.dat`.

The direct `23710 + MasterROM_ID` relationship is therefore supported as an exact-key join at the code-namespace level, not as a blind string rule.

## Namespaces kept separate

- `UPREV_ROM_CODE` — crosswalk ROM code / MasterROM_ID (5 chars). Joined via filename token, ECUID bridge, or ECU part-number prefix.
- `NISSAN_FID` / `NISSAN_ECUID` — ECU/FID catalogue identifiers. Joined only by exact FID/ECUID equality.
- Image hashes (`decoded_rom_sha256`) — never used as a catalogue key.
- Part-number suffix — joined only after exact code-index lookup; never by prefix/substring alone.

## Implementation

Smallest additive change in `tools/nissan_rom_family_index.py`:
- For each source path basename, in addition to the existing exact filename-token scan, search `(?<![A-Z0-9])23710[-_]?([A-Z0-9]{5})(?![A-Z0-9])`.
- If the captured 5-character suffix is an exact key in `code_by_norm`, record one `UPREV_ROM_CODE` identifier link with:
  - part-number-only: `link_basis = ecu_part_number_23710_prefix`, `link_status = EXACT_CATALOGUE_CODE_VIA_ECU_PART_NUMBER`.
  - combined with an existing filename token: `link_basis = exact_filename_token+ecu_part_number_23710_prefix`, `link_status = EXACT_CATALOGUE_CODE_MATCH` (no duplicate row).
- Track per-code `{paths, filename_token, ecu_part_number}` so aliases are preserved and no alias is chosen by row order.
- Included the new status in `metadata_by_image`, `by_master_rom` grouping and `exact_codes` so part-number joins feed normalized year/model/engine/transmission and master-ROM grouping.

Raw identifiers, all aliases, all source rows, relationship scores, edge types and structural observations are preserved. Ambiguous aliases remain multi-valued.

## Before / after (distinct images = 11,294)

| Metric | Before | After |
|---|---:|---:|
| Identifier link rows | 168 | 939 |
| `EXACT_CATALOGUE_CODE_MATCH` | 49 | 49 |
| `EXACT_CATALOGUE_CODE_VIA_ECUID` | 17 | 17 |
| `EXACT_IN_ECU_FID_INVENTORY` | 54 | 54 |
| `EXACT_CATALOGUE_CODE_VIA_ECU_PART_NUMBER` (new) | 0 | 771 |
| `PREFIX_CANDIDATE` (low) | 48 | 48 |
| Images with any exact UPRev code link | 53 | 824 |
| Images with catalogue vehicle year | 53 | 824 |
| Images with observed ROM code | 53 | 824 |
| Normalized model year | 52 | 823 |
| Conflicting year sources | 1 | 1 |

Relationship edges: 62,801 (62,653 baseline + 148 new `CATALOGUE_MASTER_ROM_GROUP` pairs from part-number exact links); relationship scores and structural observations are unchanged.

## Coverage boundaries

- 10,470 images still have no catalogue vehicle year (missing join).
- 1 image has conflicting year sources.
- 48 `PREFIX_CANDIDATE` low-confidence links remain candidate-only.
- Model/engine/transmission labels now follow the exact code row for 824 images.

## Tests

Added synthetic regression tests in `tools/test_nissan_rom_family_index.py` (`NissanRomEcuPartNumberJoinTests`):
- exact part-number join is distinct from filename token and carries catalogue year;
- unknown suffix is not joinable;
- multi-match preserves all aliases without row-order selection;
- combined filename-token + part-number case keeps direct status and records both bases.

Full suite: `PYTHONPATH=tools python -m unittest test_nissan_rom_family_index` → 27 tests pass.

## Command

```
PYTHONPATH=tools python -c "import nissan_rom_family_index as idx; from argparse import Namespace; idx.build_index(Namespace(rom_id_crosswalk='EVIDENCE/NISSAN_ROM_ID_CROSSWALK_2026-11-27.tsv', vehicle_catalog='EVIDENCE/NISSAN_ROM_VEHICLE_CATALOG_2026-11-27.tsv', ecu_fid_catalog='EVIDENCE/NISSAN_ECU_FID_CATALOG_2026-11-27.tsv', scan_inventory='EVIDENCE/NISSAN_ROM_FAMILY_INDEX/workbench/scan_inventory.tsv', catalogue_dir='EVIDENCE/NISSAN_ROM_FAMILY_INDEX/workbench/scans', dat_scan_index='EVIDENCE/NISSAN_DAT_DETAILED_SCAN_INDEX_2026-11-27.tsv', base_table_objects='EVIDENCE/NISSAN_BASE_TABLE_SET_2026-11-27/NISSAN_BASE_TABLE_OBJECTS_2026-11-27.tsv.gz', mass_scan_results='EVIDENCE/mass dat scan/scan_results.tsv', mass_file_inventory='EVIDENCE/mass dat scan/file_inventory.tsv', reference_index='EVIDENCE/NISSAN_ROM_FAMILY_INDEX/workbench/rr_roms_reference_index.json', target_register='EVIDENCE/EL19A_CALIBRATION_ADDRESS_REGISTER/EL19A_CALIBRATION_ADDRESS_REGISTER_v1.json', target_decoded_sha256='bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a', out_dir='EVIDENCE/NISSAN_ROM_FAMILY_INDEX'))"
```

## Limitations

- The part-number join is exact-key only; suffixes absent from the code index are not guessed.
- Model year is never derived from filename, ROM ID version suffix, production date or software chronology.
- 10,470 images remain unjoined; follow-up needs additional catalogue cross-reference rows with explicit source provenance.
- Relationship edges are preserved but not semantically promoted; calibration interpretation unchanged.