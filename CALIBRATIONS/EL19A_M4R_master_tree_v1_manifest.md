# EL19A + Nissan / M4R A2L Master Symbol Tree v1 — Manifest

- **Target ROM:** `VERSA f501.bin` (`8CMCKRN5`, SH7058, 1024 KiB)
- **Output XML:** `CALIBRATIONS/EL19A_M4R_master_tree_v1.xml` (SHA-256: `e9c311ce897db2e4a10024640ac599aefdb671c180d6d4ccea208b0e48685d5d`)
- **Coverage Crosswalk:** `CALIBRATIONS/EL19A_M4R_master_tree_coverage.tsv` (441 EL19A calibration objects)
- **M4R Master Symbol Tree Index:** `CALIBRATIONS/EL19A_M4R_master_symbol_tree_index.tsv` (7121 M4R-746 calibration symbols across 788 M4R functions)

## Emitted EL19A Calibration Inventory Breakdown
- **Total tables emitted in XML:** 441 (v10 baseline: 260 + newly added target objects: 181)
- **By XML type:** 3D=62, 2D=310, 1D=69
- **By evidence tier:** DONOR_HYPOTHESIS=115, ESTABLISHED=2, RAW_STRUCTURAL=52, TARGET_PROVISIONAL=272
- **Findings errata integrated cleanly:** FND-000021 (`0x0FEE0` -> 64 UWORD), FND-000005 (`0x0E904` -> explicit axis `0x0FA62`), FND-000038 (`0x0EFA4`), FND-000039/REC-000040 (`0x09392` + `0x0FD9C`, excluding `0x09A66` 30x4 descriptor block), plus all 12 `array_extent_register_v1.tsv` bounded arrays and 47 `CALIBRATION_CANDIDATE` scalars.

## Epistemic & Safety Guardrails
- All existing baselines (`EL19A_release1_conservative_v10.xml`, `EL19A_best_guess_provisional_full_definition.xml`, `EVIDENCE/`, `FINDINGS/`) remain unmodified.
- Unverified targets strictly retain `[P]` / `[RAW]` tags and `Raw_*` identity scalings.
- Unmapped M4R/Nissan master-tree tables are never fabricated as dummy `storageaddress="0x0"` XML tables; they are indexed in structured XML category headers and in `CALIBRATIONS/EL19A_M4R_master_symbol_tree_index.tsv`.
