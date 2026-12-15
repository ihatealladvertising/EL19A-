# Multi-Year Calibration Evolution Cohort — 2026-12-02

Work order: WO70124 (Phase D evolution engine). Findings disposition: RECORD_ONLY.

## Summary

- Full-geometry images available: 541.
- Exact-link full-geometry images: 73 (41 catalogue-code, 17 ECUID, 50 FID-inventory; 0 part-number exact links — all 771 part-number links are SUMMARY_ONLY).
- **Primary cohort: G35 / VQ35DE** — 9 full-geometry images, 9 distinct decoded ROM hashes, 3 clean normalized years (2003, 2004, 2006), 2 transmissions (AT/MT).
- **Fallback cohort: 350Z / VQ35DE** — 19 full-geometry images, 19 distinct decoded ROM hashes, 2 clean normalized years (2003, 2006), raw years spanning 2003–2008.

## Selection rationale

G35/VQ35DE is the only full-geometry cohort meeting the preferred three distinct exact normalized model years. It carries exact `UPREV_ROM_CODE` plus `NISSAN_FID` links and 5 independent XML/A2L documents (CE806, CE810, CE811, CF000, CF42C). 350Z/VQ35DE is retained as fallback: it has the broadest full-geometry image count (19) and independent XML/A2L sources (15 docs, including CF48D with 197 tables), but only two clean normalized years because most of its images carry format-conflicting raw year strings (e.g. `03` and `2003`).

## Cohort membership rule

- `profile_basis == FULL_GEOMETRY` (image-specific, not aggregate).
- At least one exact link (`EXACT_CATALOGUE_CODE_MATCH`, `EXACT_CATALOGUE_CODE_VIA_ECUID`, `EXACT_CATALOGUE_CODE_VIA_ECU_PART_NUMBER`, or `EXACT_IN_ECU_FID_INVENTORY`).
- Cohort key is `(model, engine_code)`; images with multiple model links (e.g. linked to both 350Z and G35) appear in both cohorts. Model aliases are not merged.
- Normalized year is set only when a single raw year string exists (`YYYY` or two-digit `20XX`); multi-source conflicts are preserved as `UNRESOLVED_CONFLICTING_SOURCES` and excluded from year counts. Raw values are retained.

## Primary cohort — G35 / VQ35DE (9 images)

| image_id | decoded SHA-256 (prefix) | raw years | normalized year | transmissions | table_count |
|---|---|---|---|---|---|
| ROMIMG:6c1fd6d397e2fc5e | 6c1fd6d397e2 | 2003 | 2003 | AT | 221 |
| ROMIMG:7d73a8d939ee5c7d | 7d73a8d939ee | 2003 | 2003 | AT | 186 |
| ROMIMG:26865ee224e10202 | 26865ee224e1 | 04, 2004 | (conflict) | AT, MT | 234 |
| ROMIMG:6fb9352aedd317be | 6fb9352aedd3 | 2004 | 2004 | MT | 234 |
| ROMIMG:da8d1f39e2b1c929 | da8d1f39e2b1 | 04, 2004 | (conflict) | AT, MT | 234 |
| ROMIMG:d52a9d7d0c5e1451 | d52a9d7d0c5e | 2004 | 2004 | AT | 190 |
| ROMIMG:5d2f108d126ea73c | 5d2f108d126e | 06, 2006 | (conflict) | MT | 286 |
| ROMIMG:62b6c3f26b06686b | 62b6c3f26b06 | 06, 2006 | (conflict) | MT | 286 |
| ROMIMG:5de214416c9fabd9 | 5de214416c9f | 2006 | 2006 | MT | 275 |

Clean normalized years: 2003 (2 hashes), 2004 (1 hash), 2006 (1 hash). Four images carry format-conflicting raw years and are excluded from normalized-year counts but retained in the cohort with raw values and conflict flags.

## Fallback cohort — 350Z / VQ35DE (19 images)

19 full-geometry images, 19 distinct decoded ROM hashes, two clean normalized years (2003: 6 hashes; 2006: 1 hash). Raw years span 2003–2008. Transmissions: AT and MT. 15 independent XML/A2L documents including CF48D (197 tables) and CF43D (163 tables). See JSON for per-image SHA-256, raw years, conflict flags and source rows.

## Excluded cohorts

| cohort | reason |
|---|---|
| Sentra / QR25DE | 4 full-geometry images, 3 clean years, but 0 independent XML/A2L documents. |
| Maxima / VQ35DE | 5 images, 2 clean years (2004, 2006), only 1 independent XML document. |
| Armada / VK56DE | 2 images, 2 clean years; too few. |
| G37 / VQ37VHR | Different engine family. |
| 350Z+G35 merged | Rejected: distinct models (coupe vs sedan); merging would violate the no-model-alias-merge rule. |

## Source independence (XML/A2L)

Independent documents are those whose `linked_rom_ids` reference a container basename of a selected image. Near-duplicate, copied-A2L and inherited documents are excluded. Primary cohort: 5 independent docs. Fallback cohort: 15 independent docs.

## Limitations and later evidence needed

- Normalized years are attributed source metadata, not proven production chronology. No causation or evolution ordering is claimed.
- No table matcher was run over the 541 full-geometry images; only the selected cohort image IDs are provided.
- To support chronology later: reconcile format-conflicting raw years (e.g. `03` vs `2003`) against catalogue/master-ROM records; obtain independent dated source evidence; verify decoded-image identity and table geometry per image.
- Duplicate ROM hashes, copied A2Ls and inherited definitions are not counted toward independence.

## Machine-readable specification

`EVIDENCE/NISSAN_ROM_FAMILY_INDEX/MULTIYEAR_EVOLUTION_COHORT_2026-12-02.json` — per-image decoded SHA-256, raw/normalized year, engine/model/transmission, metadata basis/source rows, table observation counts, source-independence notes and exclusions.
PYEOF
echo done