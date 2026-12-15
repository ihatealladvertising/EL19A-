# MR18 Lineage Cohort Normalization Report

**Date:** 2026-12-04
**WO:** WO90050
**Schema:** nissan-mr18-lineage-cohort-normalized-v1

## Source Files

- **Cohort report:** `EVIDENCE\NISSAN_ROM_FAMILY_INDEX\MR18_TABLE_COHORT_2026-12-02.json`
  - Schema: `nissan-mr18-table-cohort-report-v1`
  - SHA-256: `1de557014a871cd5f9d0d65a6a9c474d5b6cb218f0f0d7cf1e050ce8371b4bd5`
  - Images: 4

- **Function lineage inputs:** `EVIDENCE\NISSAN_ROM_FAMILY_INDEX\mr18_function_lineage_inputs.json`
  - Schema: `nissan-mr18-function-lineage-inputs-v1`
  - SHA-256: `bb3f2325eb26f9a41c1d482bad3b6a5ac416088b1caf72e586859b91ecacb7bb`
  - Images: 7

## Statistics

- Unique decoded ROM SHA-256s: **7**
- Unified entries: **7**
- Included images: **4**
- Excluded images: **3**
- Image ID conflicts: **0**
- Duplicate image IDs: **0**

## Inclusion Criteria

Include if `cohort disposition == 'included'` OR `lineage role in ('reference_target', 'lineage_candidate')`

## Included Image IDs (for calibration-lineage CLI)

- `ROMIMG:50acb08f0e913a04` — cohort disposition=included; lineage role=lineage_candidate
- `ROMIMG:680be19d3483c0d6` — lineage only; role=lineage_candidate
- `ROMIMG:b515a81f80bb3299` — cohort disposition=included; lineage role=lineage_candidate
- `ROMIMG:bfe037e8e6c389e2` — cohort disposition=included; lineage role=reference_target

## All Unified Entries (Provenance)

| image_id | decoded_sha256 | sources | include | rationale |
|---|---|---|---|---|
| ROMIMG:28119daaca1a0641 | 28119daaca1a0641... | cohort, lineage | NO | cohort disposition=excluded_secondary_architecture; lineage role=lineage_candidate |
| ROMIMG:50acb08f0e913a04 | 50acb08f0e913a04... | cohort, lineage | YES | cohort disposition=included; lineage role=lineage_candidate |
| ROMIMG:67af622b358cbac2 | 67af622b358cbac2... | lineage | NO | lineage only; role=negative_control |
| ROMIMG:680be19d3483c0d6 | 680be19d3483c0d6... | lineage | YES | lineage only; role=lineage_candidate |
| ROMIMG:b515a81f80bb3299 | b515a81f80bb3299... | cohort, lineage | YES | cohort disposition=included; lineage role=lineage_candidate |
| ROMIMG:bfe037e8e6c389e2 | bfe037e8e6c389e2... | cohort, lineage | YES | cohort disposition=included; lineage role=reference_target |
| ROMIMG:fceae3e61f6517b1 | fceae3e61f6517b1... | lineage | NO | lineage only; role=negative_control |

## Output Files

- Normalized JSON: `EVIDENCE\NISSAN_ROM_FAMILY_INDEX\MR18_LINEAGE_COHORT_NORMALIZED_2026-12-04.json` (SHA-256: `90ec29993d7c23256aa148d4cde442e643a96df80b2e7d4f684214d7b3baa2a9`)
- Manifest: `EVIDENCE\NISSAN_ROM_FAMILY_INDEX\MR18_LINEAGE_COHORT_NORMALIZATION_MANIFEST_2026-12-04.json` (SHA-256: `24585228f924705fb47ab3a57cc717802d8e464c342d63d3a5c675ac5620aebf`)

## Next Step

Run calibration-lineage CLI with the normalized cohort:

```bash
python tools/nissan_calibration_lineage.py --objects EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_full_geometry_table_objects.tsv.gz --out-dir EVIDENCE/MR18_LINEAGE_NORMALIZED --cohort-json EVIDENCE\NISSAN_ROM_FAMILY_INDEX\MR18_LINEAGE_COHORT_NORMALIZED_2026-12-04.json
```