# Canonical 377 vs 84-PC Reconciliation Summary

## Source verification
- Source: `EVIDENCE/V6_FIRST_CLASS_DONOR_2026-11-27/el19a_current_377_per_call_export.json.gz` (branch `main`)
- Git blob SHA: `038a9ecfba852c688e2fb19c39ec892d9409c4ff`
- Compressed SHA-256: `6f5b36e93e847e0e70ee78195c0f6aaf4c3de6571b35459a153386cf5f1bec12`
- Expected SHA-256: `6f5b36e93e847e0e70ee78195c0f6aaf4c3de6571b35459a153386cf5f1bec12`
- Match: **True**
- Compressed size: 222982 bytes; decoded size: 3345031 bytes

## Structure / counts
- Root type: `dict`; keys: ['cross_rom_comparisons', 'scans', 'schema']
- Schema: `sh7058-cross-rom-batch-v1`; scans: 1
- Scan[0] call records: **377**; unique call PCs: **377**
- Scan[0] tables: 291; helpers: 34
- Malformed/incomplete call records: **0**; duplicate call PCs: **0**
- Inventory rows: **86**; unique inventory PCs: **84**
- Inventory duplicate-PC rows: **2** (PCs: ['0x3C55E', '0x3F3C8'])

## Reconciliation totals (association rows)
- Total association rows: **408**
- Exact PC matches (no table disagreement): **55**
- Exact PC matches with table/base disagreement: **2**
- Inventory PCs absent from export: **29**
- Export PCs absent from inventory: **322**
- Rows flagged multiple inventory objects for PC: **4**
- Rows flagged multiple export records for PC: **0**
- Rows flagged ambiguous/cardinality: **4**

## PC-level accounting
- Inventory PCs present in export: **55**
- Inventory PCs absent from export: **29** ['0x3C83C', '0x3C846', '0x3CCDC', '0x3E7A4', '0x3E7AE', '0x3E7B8', '0x44CE2', '0x44D14', '0x48948', '0x4DC68', '0x4DC76', '0x4DD6C', '0x4F8D2', '0x4F8DC', '0x4F8E8', '0x4F90C', '0x4FA02', '0x4FC0C', '0x4FC36', '0x4FC60', '0x59A82', '0x77F78', '0x77F80', '0x77F8A', '0x78082', '0x780A2', '0x78378', '0x78380', '0x783E8']
- Export PCs absent from inventory: **322**
- All 377 export PCs accounted for: **True**
- All 84 inventory PCs accounted for: **True**

## Known cases
- `0x3C55E`: 2 association row(s)
  - class=EXACT_PC_MATCH inv_base=0x0EDC8 exp_table=None notes=MULTIPLE_INVENTORY_OBJECTS_FOR_PC; AMBIGUOUS_MISSING_TABLE_FIELDS; ASSOCIATION_CARDINALITY_MISMATCH:inventory=2,export=1; KNOWN_SHARED_PC:inventory_bases_0x0EDC8_0x0EDD8
  - class=EXACT_PC_MATCH inv_base=0x0EDD8 exp_table= notes=MULTIPLE_INVENTORY_OBJECTS_FOR_PC; ASSOCIATION_CARDINALITY_MISMATCH:inventory=2,export=1; KNOWN_SHARED_PC:inventory_bases_0x0EDC8_0x0EDD8
- `0x3F3C8`: 2 association row(s)
  - class=EXACT_PC_MATCH_WITH_TABLE_BASE_DISAGREEMENT inv_base=0x0EE08 exp_table=0x0EE28 notes=MULTIPLE_INVENTORY_OBJECTS_FOR_PC; TABLE_BASE_POINTER_DISAGREEMENT:inventory_base=0x0EE08,export_table=0x0EE28; ASSOCIATION_CARDINALITY_MISMATCH:inventory=2,export=1; KNOWN_SHARED_PC:inventory_bases_0x0EE08_0x0EE28
  - class=EXACT_PC_MATCH inv_base=0x0EE28 exp_table= notes=MULTIPLE_INVENTORY_OBJECTS_FOR_PC; ASSOCIATION_CARDINALITY_MISMATCH:inventory=2,export=1; KNOWN_SHARED_PC:inventory_bases_0x0EE08_0x0EE28
- `0x44A0E`: 1 association row(s)
  - class=EXACT_PC_MATCH_WITH_TABLE_BASE_DISAGREEMENT inv_base=0x0E434 exp_table=0x0E43C notes=TABLE_BASE_POINTER_DISAGREEMENT:inventory_base=0x0E434,export_table=0x0E43C; KNOWN_BASE_PLUS_8:inventory_0x0E434_export_table_0x0E43C

## Unresolved discrepancies / hypotheses
- Any table/base/pointer disagreement is retained as a discrepancy; no forced 1:1 association.
- Export PCs absent from inventory are retained as export-only; they are not discarded.
- This reconciliation uses exact call-PC identity only; no CFG/typed-RAM tracing performed.

## Verified facts vs hypotheses
- **Verified facts:** file hash/blob match, JSON parse, record counts, per-PC presence/absence, field values as present in source files.
- **Hypotheses/interpretations:** none introduced; disagreements are reported as observed.
