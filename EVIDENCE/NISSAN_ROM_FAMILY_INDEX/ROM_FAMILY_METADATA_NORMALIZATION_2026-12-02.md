# ROM Family Metadata Normalization — 2026-12-02 (WO70119)

**Status:** CLOSED — Worker 1.  
**Workstream:** Cross-ROM Calibration Intelligence — application metadata coverage.

## Source pins
- Generator: `tools/nissan_rom_family_index.py` (modified).
- Master code index: `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_master_rom_code_index.tsv` (3,691 data rows).
- Family relationships: `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_family_relationships.tsv` (62,653 rows, unchanged count).
- Crosswalk/vehicle/FID catalogs and scan inventory per `run_nissan_rom_family_index.py` defaults.
- Reference index: `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/workbench/rr_roms_reference_index.json`.

## Join path
For each image, identifiers linked via `EXACT_CATALOGUE_CODE_MATCH`, `EXACT_CATALOGUE_CODE_VIA_ECUID`, or `EXACT_IN_ECU_FID_INVENTORY` provide `vehicle_year`, `engine_code`, `model`, `transmission`. Multiple aliases are retained; if more than one distinct raw year exists, status is `UNRESOLVED_CONFLICTING_SOURCES` and no normalized value is asserted.

## Year normalization rule
- Four-digit (`YYYY`): retained as-is, status `NORMALIZED_FOUR_DIGIT`.
- Two-digit (`YY`): interpreted as `20YY` (model-year field only), status `NORMALIZED_TWO_DIGIT`.
- Missing/blank: `UNRESOLVED_MISSING`.
- Range (`-`/`/`): `UNRESOLVED_RANGE`.
- Other malformed/non-year: `UNRESOLVED_MALFORMED` / `UNRESOLVED_NON_YEAR`.
- Conflicting sources: `UNRESOLVED_CONFLICTING_SOURCES`.
Model year is never derived from filenames, definition labels, ROM ID version suffixes, production/software/file dates.

## Coverage (distinct images = 11,294)
- Normalized year: 48 (two-digit: 9).
- Missing year: 11,209.
- Conflicting sources: 17.
- Unresolved malformed/range: 20.
- Engine code: 85.
- Model: 85.
- Join basis counts: EXACT_CATALOGUE_CODE_MATCH 49, EXACT_CATALOGUE_CODE_VIA_ECUID 14, EXACT_IN_ECU_FID_INVENTORY 46.

## Pair endpoint coverage
- Edges with normalized model_year_a: 633; model_year_b: 816.
- Edges with engine_code_a: 2,864; engine_code_b: 2,028.

## Pair population
Unchanged: 62,653 edges; relationship metrics, types, candidate components preserved.

## Output hashes
- `nissan_rom_family_relationships.tsv`: `9b9dbb8da1e72a0adc8f05eb46a465ad5085057d237fc86ee4973dd0d9f27e5b`
- `nissan_rom_family_index.json`: `084a695027d5851ab0a0ec34f46df4232516fb9e5e711dd4e4e52fa3a6a0708f`
- `nissan_rom_family_index_manifest.json`: `e7bc8e28026ec3d4e8b734230aad3622941063b918094736b33b8adc7f7efc2c`
- `run_summary.json`: `54bf03103027a2ddda8a35f9bf4110f6eb250e70317f4d0698f68a835d3606`

## Commands
`PYTHONPATH=tools python -c "import nissan_rom_family_index as idx; ... idx.build_index(args)"` (args as in run_nissan_rom_family_index defaults).

## Tests
`PYTHONPATH=tools python -m unittest test_nissan_rom_family_index` → 23 pass.

## Limitations
- Coverage is sparse (48/11,294 images) because metadata chain is sparse; no guessing.
- Model-year normalization does not establish software chronology. ROM ID version suffixes remain a separate future signal.
- No calibration semantic claims promoted.