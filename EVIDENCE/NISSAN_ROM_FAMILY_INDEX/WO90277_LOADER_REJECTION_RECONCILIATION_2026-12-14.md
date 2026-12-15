# WO90277 — 23701 / Nissan DAT loader-rejection reconciliation

## Population

- Source index rows inspected: 15292.
- LOAD_REJECTED source rows / loader attempts: 2490.
- Unique input keys: 2482.
- Unique container SHA-256 values: 2482.
- Unique source SHA-256 values: 0.
- Unique source paths: 2490.
- Duplicate input-key groups: 7; duplicate extra source rows: 8.

## Error classes

- UNRECOGNIZED_CONSULT_DAT: 1492
- NISSAN_HITACHI_TCM: 940
- OTHER: 38
- PARTIAL_KWP2000_CALIBRATION: 20

## File extensions

- .dat: 2490

## Duplicate payload groups

- dat:c45cf526531f2381171f4a22e34e0c7a013591908c91ac33fee5c715c4c2631c — 2 source rows; paths: 237013LS.1BL.dat; 237013LS1BL.dat
- dat:b5fbbd5227857633a42c46c7ed56ccc3bf6ec21f07f8ff3f6fe2ed5dda111cb7 — 2 source rows; paths: 237013LS.3BL.dat; 237013LS3BL.dat
- dat:d957c991e55f65798f5f5f3ad6c7a80f19aa414a963125625d3f579fa370320f — 2 source rows; paths: 23701HY1.6AS.dat; 23701HY16A.dat
- dat:8332354d9d6198710850e3d8a3681e25a27db1d80d65725d1e34f3e15f8459e6 — 2 source rows; paths: 23701HY14A.dat; 23701HY14AL.dat
- dat:65f2417f655f9b9c5aa6741e7f22855169cc5a9d7d59a59c986255a73c04ba8c — 3 source rows; paths: 3102047303.dat; 3102056341.dat; 3102056345.dat
- dat:50f3bcbf6c63ec4ab9017ba7f7877f5e3f6098d28751cba70c2535dc476e6949 — 2 source rows; paths: 3102063373.dat; 3102063378.dat
- dat:52a968ff675246222d0c460dcc0baf0dda7d08766808f4eaed62c449387bf12f — 2 source rows; paths: 8200775046.dat; 8200775046C.dat

## Interpretation

- The row ledger preserves each source reference and exact loader error; it does not collapse source-file references into unique images.
- A LOAD_REJECTED row has no decoded ROM SHA-256 or image ID. Container identity is retained separately.
- The 463 count is not a loader-failure count. It belongs to the separate C12W/Juke identical table-payload comparison.
- The two 23701BR32A/BR33A entries are explicitly classified as unencrypted KWP2000 partial-calibration streams, not full SH705x ROMs.
- The 23701JD60B.bin record is a summary-only raw binary identity; its bytes are not present in the current repository tree, so no further format claim is made.

## Outputs

- Row ledger: EVIDENCE/NISSAN_ROM_FAMILY_INDEX/WO90277_LOADER_REJECTION_ROW_LEDGER_2026-12-14.tsv
- Machine summary: EVIDENCE/NISSAN_ROM_FAMILY_INDEX/WO90277_LOADER_REJECTION_RECONCILIATION_2026-12-14.json
