# WO90026 donor cohort — family-index and recent run coverage join

## Exact SHA join

| Coverage state | Donors |
|---|---:|
| Donor hashes in WO90026 | 36 |
| Present in family-index structural profiles | 20 |
| Present as FULL_GEOMETRY profiles | 20 |
| Present as SUMMARY_ONLY profiles | 0 |
| Absent from family-index structural profiles | 16 |
| Found in family-index run #123's current workbench scan inventory | 0 |
| Found in separate cross-ROM run #30 | 4 |
| Found in both cross-ROM #30 and family-index structural profiles | 0 |

**Interpretation:** 20/36 donor hashes have full-geometry profiles in the family index; 16/36 are absent. None of the 36 occurs in run #123's 177-entry `EVIDENCE/rr roms` scan inventory. Four of the 36 occur in the separate run #30 cross-ROM input manifest.

## Why those categories matter

- `FULL_GEOMETRY` profile presence does not establish that run #123 freshly scanned that ROM. The family's 541 full-geometry profiles combine workbench data with base-table/DAT sources.
- Run #123 successfully scanned 146 unique decoded images from `EVIDENCE/rr roms`; the donor cohort is external to that input set.
- Run #30's explicit command includes seven sibling donors; four hashes overlap the WO90026 set. The other three siblings are EL13A, 8W83B and Tiida, which were additional run inputs.
- The 16 absent donors need their earlier staging manifest/source provenance reconciled; they must not be described as having no profile anywhere, only as absent from this specific family-index structural profile file.
- This coverage join is limited to these two verified runs and does not yet claim global absence from every historical Action or local worker run.

Row-level join is in the companion TSV and JSON. Each row carries decoded ROM SHA-256, donor metadata, WO90026 evidence counts, profile basis/source, current workbench membership and run #30 membership.