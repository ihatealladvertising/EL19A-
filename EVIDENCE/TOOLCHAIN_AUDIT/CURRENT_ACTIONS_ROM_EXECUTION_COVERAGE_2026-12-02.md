# Current GitHub Actions ROM execution coverage — 2026-12-02

## Unique decoded ROM coverage from verified scanner runs

| Metric | Count |
|---|---:|
| Family-index run #123 scan inventory SCAN_OK entries | 146 |
| Unique decoded images scanned by family-index run #123 | 146 |
| Decoded images scanned by cross-ROM run #30 | 8 |
| Images appearing in both scanner run sets | 2 |
| **Unique decoded ROM SHA-256 identities scanned across these runs** | **152** |
| WO90026 donor images among these scanned identities | 4 / 36 |

Thus the latest verified Actions scanner runs cover 152 unique decoded ROM identities, not 541, 11,294 or the entire donor corpus.

## Additional comparisons / trace coverage

- MR18 cohort run #187: 3 exact image hashes; all 3 are present in this audited scan union (the cohort's input identities are EL13A, 8W83B and VERSA).
- G35 cohort run #187: 4 exact image hashes; all 4 are present in this audited scan union. It compares table candidates but does not add scan identities.
- Reader-trace run #40 targets VERSA only (0x0F10E and 0x10F8A). VERSA is already in the cross-ROM scanner input set, so the trace run adds no additional decoded ROM identity.

## What is not covered

- 20 of the 36 WO90026 donors have FULL_GEOMETRY profiles in the current family structural-profile table, but those 20 are not among the latest run #123 scan inputs and none is in cross-ROM #30's input list.
- Four of the 36 WO90026 donor hashes appear in cross-ROM run #30; they do not appear in the family-index run #123 workbench input manifest. The remaining 32 are not in the cross-ROM run #30 input list. None of the 36 appear in the current run #123 workbench input set.
- Sixteen of the 36 donor hashes are absent from the current family-index structural-profile table. Four of those sixteen are included in the cross-ROM run #30; the remaining twelve are absent from both audited scanner input sets. This is scoped to the current artifacts, not a claim of global absence from all local/historical tool runs.
- 541 FULL_GEOMETRY images is a joined index aggregate: 107 from the latest workbench catalogue, 431 mixed base-table/DAT/historical provenance and 3 base-table-only. It is not a count of freshly scanned images.
- The 11,294 image application-context build is a catalogue/index join, not a scan of 11,294 ROM binaries.

## Row-level detail

The companion TSV contains every unique decoded SHA-256 from the two scanner runs (152 rows) and flags run #123, run #30, reader trace, MR18/G35 comparisons and WO90026 donor membership separately.