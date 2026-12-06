# EL19A + Nissan / M4R A2L Master Symbol Tree v1 — Manifest

- **Target ROM:** `VERSA f501.bin` (`8CMCKRN5`, SH7058, 1024 KiB)
- **Output XML:** `CALIBRATIONS/EL19A_M4R_master_tree_v1.xml` (current Git blob `46fefc0b4c6d6eaf5b1556cff55b0eb46b67d769`; 441 objects, 416 active candidates + 25 quarantined)
- **Coverage Crosswalk:** `CALIBRATIONS/EL19A_M4R_master_tree_coverage.tsv` (441 EL19A calibration objects)
- **M4R Master Symbol Tree Index:** `CALIBRATIONS/EL19A_M4R_master_symbol_tree_index.tsv` (7121 M4R-746 calibration symbols across 788 M4R functions)

## Emitted EL19A Calibration Inventory Breakdown
- **Total tables emitted in XML:** 441 (v10 baseline: 260 + newly added target objects: 181)
- **By XML type:** 3D=62, 2D=310, 1D=69
- **By evidence tier (post-quarantine):** DONOR_HYPOTHESIS=90, ESTABLISHED=2, RAW_STRUCTURAL=52, TARGET_PROVISIONAL=272, CROSS_ARCH_QUARANTINED=25
- **Findings errata integrated cleanly:** FND-000021 (`0x0FEE0` -> 64 UWORD), FND-000005 (`0x0E904` -> explicit axis `0x0FA62`), FND-000038 (`0x0EFA4`), FND-000039/REC-000040 (`0x09392` + `0x0FD9C`, excluding `0x09A66` 30x4 descriptor block), plus all 12 `array_extent_register_v1.tsv` bounded arrays and 47 `CALIBRATION_CANDIDATE` scalars.

## Epistemic & Safety Guardrails
- All existing baselines (`EL19A_release1_conservative_v10.xml`, `EL19A_best_guess_provisional_full_definition.xml`, `EVIDENCE/`, `FINDINGS/`) remain unmodified.
- Unverified targets strictly retain `[P]` / `[RAW]` tags and `Raw_*` identity scalings.
- Unmapped M4R/Nissan master-tree tables are never fabricated as dummy `storageaddress="0x0"` XML tables; they are indexed in structured XML category headers and in `CALIBRATIONS/EL19A_M4R_master_symbol_tree_index.tsv`.

## Metadata reconciliation — 2026-12-04 (WO90058)

- The Output XML pin above previously recorded `e9c311ce897db2e4a10024640ac599aefdb671c180d6d4ccea208b0e48685d5d` (339860 bytes), which is the first revision of the file added in commit `907b881e`. Commit `7110bc73` rewrote 373 lines, leaving the committed XML at `06cb4347ba03fdb7c73f1e2aae95608a475049f884a5805a616fcb221a828de2` (330676 bytes).
- The current pin was re-verified from the committed file bytes and agrees with `CALIBRATIONS/EL19A_M4R_master_tree_v1_build_manifest.json` (441 objects, 434 axis declarations, 28 applied overlay patches, base `50422084c0e107ab8cd3daa18caa00199cf59ac0b95c1f2776b8a733052826c6`) and with `EVIDENCE/EL19A_M4R_MASTER_TREE_REPRODUCIBILITY_2026-12-04.md` (WO90049).
- That 2026-12-04 entry records the pre-quarantine metadata reconciliation only. The 2026-12-06 post-build quarantine is a separate additive transformation, pinned in `CALIBRATIONS/EL19A_M4R_master_tree_v1_quarantine_overlay_v1.json`; the original build manifest remains unchanged and continues to describe the deterministic pre-quarantine generator output.


## Cross-architecture quarantine — 2026-12-06

The 25 id_knks_thd_add M4R shape/name collisions have been removed from active EL19A tuning categories and visibly segregated in the XML as [QUARANTINED M4R SHAPE-ONLY] under System & Non-Tunable // Cross-Arch Quarantine (M4R Shape-Only). Their storage types and Raw_* scalings are retained; no data was deleted and no M4R semantics were transferred.

- Quarantined addresses: 0x09F7E, 0x0A3C2, 0x0AFC2, 0x0AFF2, 0x0E44C, 0x0E45C, 0x0E46C, 0x0E47C, 0x0E548, 0x0E624, 0x0E730, 0x0E810, 0x0EAB8, 0x0EAC8, 0x0EC38, 0x0ED8C, 0x0EE48, 0x0EE9E, 0x0EF74, 0x0EF84, 0x0F296, 0x0F3A6, 0x0F3EE, 0x0F44E, 0x0F45E.
- Coverage crosswalk marks exactly 25 rows CROSS_ARCH_QUARANTINED; all other rows retain their prior evidence tier.
- XML retains all 441 objects for auditability, but only 416 remain in active candidate categories.
- This is a quarantine disposition, not target proof that these objects are knock-control tables.
- Strict archive EL19A_release1_conservative_v10.xml was not modified.


**Post-build overlay pin:** `CALIBRATIONS/EL19A_M4R_master_tree_v1_quarantine_overlay_v1.json` (blob `25620110a0e996e72041d0c15eb550ff534ec7ad`). It records the pre/post XML and coverage blob pins, the unchanged strict v10 archive pin, all 25 quarantined addresses and the 416-active/25-quarantined disposition.
