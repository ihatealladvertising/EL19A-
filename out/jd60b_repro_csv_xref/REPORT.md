# ReproProgramming CSV to repo master ROM list cross-reference

Status: read-only survey complete. Inputs were not changed.
Script: `repro_csv_xref.py`. Raw stats: `raw/run_stats.json`.

## Scope and method

- Source directory: `E:\Nissan Consult\ReproProgramming` (read-only).
- Repo master ROM list: `EVIDENCE/master rom table/uprev ecus.txt`, indexed in
  `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_master_rom_code_index.tsv` and
  `nissan_master_rom_groups.tsv`.
- Repo DAT inventory: `nissan_rom_scan_sources.tsv`,
  `nissan_rom_structural_profiles.tsv`, `nissan_original_file_inventory.tsv`.
- Every `.csv` in the repro directory was parsed. Rows were split into the
  `23710 <suffix>` part numbers, target part (`To:23710-...`), `.dat` file,
  `.ini` file and application text. Matching is by exact 5-character part
  suffix and by exact `.dat` filename. No fuzzy matching was used.

## CONFIRMED results

1. Repro directory has 362 `.csv` files and 16,582 files total.
   71,408 data rows were read. 57,418 rows name a `.dat` file.
2. The CSVs name 8,958 distinct `.dat` files. All 8,958 exist on disk.
   All 8,958 also exist in the repo file inventory and in the repo scan
   sources. 6,981 of them have a `SCANNED` status and a structural profile.
3. The CSVs name 7,816 distinct target part codes. 733 of those codes occur
   in the repo master ROM code index. 5,808 rows have a master-list hit
   (as source or target code), spread over 17 CSV files. The largest is
   `BLNK_1_ALL_Ver83.4.csv` (1,412 master codes).
4. The repo master list has 37 MR20DE code rows (37 codes, 20 master IDs).
   9 of those codes occur in the repro CSVs: `3HN8A`, `9SA1A`, `JD66A`,
   `BB13D`, `9AH2C`, `9AH3C`, `9AH3D`, `9AH3E`, `4ME6B`.
   See `master_mr20_xref.tsv`.

## JD60B / J10 MR20DE focus

The two attached files are `REPR_1_ECM_J10_MR20_Final.csv` (152 rows) and
`REPR_1_ECM_J10+2_MR20_Final.csv` (64 rows). Both exist in the repro
directory. Related focus file: `REPR_1_ECM_J10_MR20_IPDM_Final.csv` (64 rows).
Total: 280 rows, 52 target codes, 52 `.dat` files. 272 rows carry an
`MR20DE` application label; the other 8 rows in the first file are labelled
`HR16DE`. All 48 MR20DE-labelled `.dat` files are `SH705520N`, 524,288 bytes
decoded, and all are present in the repro directory and repo inventory:

- 16 `E1JD*.dat` files (JD60D..JD67D, JD80D..JD87D)
- 16 `E1BZ*.dat` files (BZ14C..BZ29C, Russian J10/J10+2)
- 8 `E1BR*.dat` and 8 `E1BT*.dat` files (J10 HR16/MR20 folder entries)

Direct answer for JD60B (`SUPPORTED` by two CSV rows):

- `23710 JD60B` -> target `23710-JD60D` -> `E1JD60D.dat` ->
  `J10_MR20DE_MT_2WD_VDC_ASCD`.
- Rows: `REPR_1_ECM_J10_MR20_Final.csv` line 137 and
  `REPR_1_ECM_J10+2_MR20_Final.csv` line 42; the IPDM file line 42 is the
  same pair.
- `E1JD60D.dat` in the repo: container size 645,965 bytes, container
  SHA-256 `bbb9408c33a1fea4f1f2378372d6d48b75f67428cf61935ee78a9a6112b26330`,
  image `ROMIMG:7af167c5d0aac16e`, decoded size 524,288 bytes, CPU tag
  `SH705520N`, FID `4CMCB1PDM1`, 37 helpers, 253 tables.
- `23710 JD60D` is not in the repo master ROM list.

Master-list cross-reference in the J10 MR20 CSV set: only one target has a
master hit. Row `23710 JD66A` -> `23710-JD66D` -> `E1JD66D.dat` matches
master code `JD66A` (Qashqai, Nissan, 2007, MR20DE, CVT). This is a code-name
match only. It does not prove that `E1JD66D.dat` equals the Qashqai image.

## Files

- `csv_inventory.tsv`: one row per CSV with row, dat, code and hit counts.
- `row_master_hits.tsv`: all rows with a master-ROM-code hit.
- `target_code_master_xref.tsv`: all 7,816 target codes and master status.
- `dat_xref.tsv`: all 8,958 referenced DAT files with disk, repo inventory,
  scan status and profile fields.
- `j10_mr20_related_rows.tsv`: 280 focus rows plus 520 rows from other CSVs
  that reuse the same part codes (M9R, HR16, K9K). Code reuse is not evidence
  of the same firmware.
- `mr20_dat_summary.tsv`: the 48 MR20DE-labelled DAT targets with repo image
  details.
- `master_mr20_xref.tsv`: MR20DE rows in the repo master list and repro hits.

## Boundaries (OPEN)

- CSV rows are vendor reprogramming pairs (old part -> target part -> data
  file). They do not prove binary equivalence or firmware identity.
- No CSV mentions `EL19A` (search of file names and contents).
- JD60D..JD65D, JD67D and JD80D..JD87D are not in the repo master ROM list.
