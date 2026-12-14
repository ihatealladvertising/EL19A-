# WO90276 — DAT bundle structural reprocessing (2026-12-14)

- Archive: dat - Copy.zip; bytes 15876909; SHA-256 11499e5e823f77bca2c5b92dc71c627197fe753868f7ebdb112bc6d5d6d075f0; Git blob 2fbeb2935a7b0fc82fa4ce887fb8ddd623dd4b75.
- Members: 19; raw ZIP integrity: testzip() passed; all raw-member CRC32/SHA-256 checks passed. Current decoded outputs were compared against the existing index; mismatches: 17.
- Scanner revision: base commit b138458bd23ab0e6382e6a5bef8996bc56aaab54; source pins {"tools/nissan_sh705x_workbench.py": "c1369f6f1a3ad3ac87fd17f6d3764270f11fa055167fafb2f732e283e2cd9d84", "tools/sh7058_cross_rom_scanner.py": "40d4c8ecae964a794eda958a63d7a85dddda4a0e24096c1c1f95bafb299f5b39", "tools/sh705x_rom_loader.py": "70497b9607e476e3b3d7978bc0a56468311e6336cee2607393d2ea9b34a64d4c"}.
- New scans: 17/18; exact BB69B reuse: 1; unsupported format members 1; scanner/decode failures 0.

## Member results

| Member | Decoded bytes | Legacy hash | Current hash | Identity vs legacy | Legacy image ID | Current image ID | Scan status | CPU | FID tags | Helpers | Calls | Resolved | Tables |
|---|---:|---|---|---|---|---|---|---|---|---:|---:|---:|---:|
| 237101FK7C.dat | 1048576 | 4bc9906cbd02 | 0fe6450df899 | MISMATCH | ROMIMG:4bc9906cbd02d4b0 | ROMIMG:0fe6450df899e27b | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["11FK7C00", "00011FK7", "01222UD9", "1TRKHLTN"] | 37 | 610 | 604 | 485 |
| 237109AH0E.dat | 1048576 | 9b23e08c4dbb | 3379326c7845 | MISMATCH | ROMIMG:9b23e08c4dbb4ef3 | ROMIMG:3379326c7845f7b7 | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["19AH0E00", "00019AH0", "2TRKHB4N"] | 37 | 611 | 605 | 484 |
| 237109AH1E.dat | 1048576 | 46d50b2e1a05 | 9ccbd0671562 | MISMATCH | ROMIMG:46d50b2e1a05c4be | ROMIMG:9ccbd0671562e709 | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["19AH1E00", "00019AH1", "9L9L9L9L", "22222FFF", "2TRKHB4N"] | 37 | 611 | 605 | 484 |
| 237109AH2E.dat | 1048576 | b468bec9936f | c91215dfa7aa | MISMATCH | ROMIMG:b468bec9936f0256 | ROMIMG:c91215dfa7aa1657 | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["19AH2E00", "00019AH2", "9L9L9L9L", "22222FFF", "2TRKHB4N"] | 37 | 611 | 605 | 484 |
| 237109AH3E.dat | 1048576 | 63f3ba084ee6 | c10df3d208a1 | MISMATCH | ROMIMG:63f3ba084ee6a67c | ROMIMG:c10df3d208a163d0 | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["19AH3E00", "00019AH3", "9L9L9L9L", "22222FFF", "2TRKHB4N"] | 37 | 611 | 605 | 484 |
| 23710BB69B.dat | 524288 | 360244b087c0 | 360244b087c0 | REUSED_EXISTING_DETAILED_IDENTITY | ROMIMG:360244b087c0b980 | ROMIMG:360244b087c0b980 | REUSED_HASH_MATCHED_DETAILED_RESULT | "SH705519N" | "1CMC7QPD44" | 34 | 341 | 337 | 277 |
| 23710BB93D.dat | 1048576 | f9dde55688b9 | 84daedc5c24c | MISMATCH | ROMIMG:f9dde55688b90263 | ROMIMG:84daedc5c24cbd3f | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["1BB93D00", "0001BB93", "5P5P5P5P", "2XHK19BD"] | 38 | 638 | 632 | 503 |
| 23710BB01E.dat | 1048576 | 1638db6c6043 | d06c032c15d2 | MISMATCH | ROMIMG:1638db6c60435380 | ROMIMG:d06c032c15d26496 | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["1BB01E00", "0001BB01", "4BDFGGGG", "6BFFHHGH", "5P5P5P5P", "2XHK1M3D"] | 38 | 643 | 637 | 506 |
| 23710BB14E.dat | 1048576 | ad9fbe79c433 | 1526e17fdf4a | MISMATCH | ROMIMG:ad9fbe79c433c801 | ROMIMG:1526e17fdf4a3424 | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["1BB14E00", "0001BB14", "2TRKHB4N"] | 37 | 611 | 605 | 484 |
| 23710BB88A.dat | 1048576 | 467d4d7a4b35 | 47b575a99ae9 | MISMATCH | ROMIMG:467d4d7a4b355a91 | ROMIMG:47b575a99ae921b6 | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["1BB88A00", "0001BB88", "5P5P5P5P", "2XHK19BD"] | 38 | 638 | 632 | 503 |
| 23710BB27E.dat | 1048576 | c6f32f132692 | 9b18cb727298 | MISMATCH | ROMIMG:c6f32f132692daca | ROMIMG:9b18cb7272983ccd | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["1BB27E00", "0001BB27", "2TRKHB4N"] | 37 | 610 | 604 | 483 |
| 23710BB45D.dat |  | a67b0d1bdf4e |  | UNSUPPORTED_FRAME_FORMAT | ROMIMG:a67b0d1bdf4e5a0d |  | UNSUPPORTED_FRAME_FORMAT | null | null |  |  |  |  |
| 23710BB97D.dat | 1048576 | f1c747d81732 | e95f06f1def9 | MISMATCH | ROMIMG:f1c747d8173271b7 | ROMIMG:e95f06f1def9cf72 | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["1BB97D00", "0001BB97", "5P5P5P5P", "2XHK19BD"] | 38 | 638 | 632 | 503 |
| 237109SA0A.dat | 1048576 | ea3f7cbf2a7e | 66078f0f38ae | MISMATCH | ROMIMG:ea3f7cbf2a7e54c0 | ROMIMG:66078f0f38ae8795 | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["19SA0A00", "00019SA0", "5X11MUNN"] | 38 | 651 | 645 | 521 |
| 237109SA0B.dat | 1048576 | 5776a1cc17c7 | bb5037d2720a | MISMATCH | ROMIMG:5776a1cc17c7f30a | ROMIMG:bb5037d2720a4b40 | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["19SA0B00", "00019SA0", "5X11MUNN"] | 38 | 669 | 662 | 533 |
| 237109SA1A.dat | 1048576 | 68d03f054d73 | e17fe4648635 | MISMATCH | ROMIMG:68d03f054d73e8e5 | ROMIMG:e17fe4648635a38a | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["19SA1A00", "00019SA1", "5X11MUNN"] | 38 | 651 | 645 | 521 |
| 237109SA1B.dat | 1048576 | a5c9e25d16bb | 699e541ac5ee | MISMATCH | ROMIMG:a5c9e25d16bb877b | ROMIMG:699e541ac5ee219e | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["19SA1B00", "00019SA1", "5X11MUNN"] | 38 | 669 | 662 | 533 |
| 237104ME7C.dat | 1048576 | 9a17a323da90 | 5b255ef74963 | MISMATCH | ROMIMG:9a17a323da9066bb | ROMIMG:5b255ef749638b4c | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["14ME7C00", "00014ME7", "1A444444", "4I756666", "6666666F", "6666666P", "5P5P5P5P", "2XHK1Q4D"] | 38 | 649 | 642 | 511 |
| 237104ME3E.dat | 1048576 | 95110b8bbdac | 83307bfa95e4 | MISMATCH | ROMIMG:95110b8bbdac63d5 | ROMIMG:83307bfa95e467dd | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["14ME3E00", "00014ME3", "5P5P5P5P", "2XHK1Q4D"] | 38 | 649 | 642 | 511 |

## Application provenance — 237101FK7C

The application association is not inferred from binary bytes or the 23710 filename suffix. The original identifier link maps legacy image ROMIMG:4bc9906cbd02d4b0 to UPREV code 1FK7C by ecu_part_number_23710_prefix, with status EXACT_CATALOGUE_CODE_VIA_ECU_PART_NUMBER and confidence HIGH_FOR_ECU_PART_NUMBER. The master-code index maps 1FK7C to Cube / Nissan / 2009 / MR18DE / AT at source line 570 of EVIDENCE/master rom table/uprev ecus.txt. After the current decoder produced a distinct hash, an additive link was added for current image ROMIMG:0fe6450df899e27b with the same link basis and confidence. The original image and link remain intact; the new association is explicitly tied to the same raw member identity.

## Decoded identity mismatches

A mismatch means the raw archive member still matches its container SHA-256, but the current loader output differs from the decoded SHA/size inherited from the existing image index. This is explained by decoder chronology: the source index was last built on 2026-12-02 (commit ec94e59ae476), while the modern per-file-key Hitachi ECM-CAN decoder was added and validated on 2026-12-11 (commits 088c94eb0558, 9ceb6e97a9fc and 6c41021f4ad3). The 2026-12-11 decoder changes post-date the source-index hashes, which the 2026-12-12 identity ledger inherited rather than recomputing. Both hashes are preserved. The 17 current-decoder hashes are distinct from the legacy decoded hashes and have been added as 17 new image IDs; 18 current scan-source records, 17 structural profiles and 3 identifier links were added. No legacy image/source row or link was overwritten. Current hashes for 9AH3E and 9SA1A also match the decoded identities already used by the MR18/MR20 linked CFG context (c10df3d2… and e17fe464…).

## Reset/vector probe limitation\n\nThe current workbench fingerprint reads the generic reset PC/SP from file offsets 0 and 4; its IVT-diversity helper also begins at offset 0. All 17 new scans therefore report `0xFFFFFFFF` / `0xFFFFFFFF` for that generic probe. This is **not** an SH7058 IVT2 check: the pinned EL19A SH7058 IVT2 is at `0x20004`. Treat the offset-zero result as a scanner limitation, not evidence that these images are non-bootable. No bootability claim is made.\n\n## BB69B disposition

The archive member decoded SHA-256 exactly matches the existing detailed-positive image ROMIMG:360244b087c0b980 (524,288 bytes; SH705519N; FID 1CMC7QPD44; 34 helpers; 341 call sites; 337 resolved; 277 tables). It was reused without rescanning.

## BB45D geometry

- Raw member size: 1819547 bytes; existing index expected decoded size: 4718592 bytes; current loader status: UNSUPPORTED_FRAME_FORMAT.
- Format disposition: UNSUPPORTED_HITACHI_ECM_CAN_FRAME_VARIANT; FIXED_STRIDE_RECORD_STREAM; DECODED_IMAGE_UNRESOLVED.
- Unsupported frame prefix at 0x25: 80 15 fc 48 34 82 04 00 00 40; 0x8015FC marker count: 23630.
- Frame geometry: preamble 37 bytes; stride 77 bytes; stride counts {"77": 23629}; trailing bytes 0.
- Non-FF segments separated by FF runs of at least 0x1000 bytes: [{"end_exclusive": 1819547, "end_exclusive_hex": "0x1BC39B", "length": 1819547, "sha256": "0573cc3ccfdc1113112d17d6621fe8eba7dc673303bf019893ac6155c6923576", "start": 0, "start_hex": "0x0"}].
- Long FF runs: 0; long zero runs: 0.
- This is a 1,819,547-byte raw framed stream, not a 4.5 MiB raw ROM. The old index’s 4,718,592-byte decoded-size claim is not reproduced by the current decoder and is retained only as historical index metadata. No decoded image identity is assigned; no single-image or multi-image conclusion is made.

## Outputs and residuals

- TSV: EVIDENCE/NISSAN_ROM_FAMILY_INDEX/DAT_COPY_BUNDLE_REPROCESSING_2026-12-14.tsv SHA-256 0bce23961e6c01b169cbf1b8d280365e67c5adb608c4dde433a0bbc507f8f354.
- JSON: EVIDENCE/NISSAN_ROM_FAMILY_INDEX/DAT_COPY_BUNDLE_REPROCESSING_2026-12-14.json SHA-256 615487209e40c61557386cef286a86ebe385a04c3870ede2a961750483dd17b3.
- Per-image JSON, TSV, catalogue, manifest and stdout files are retained under WO90276_RAW_SCANS_2026-12-14/.
- Additive index update: 17 current image IDs, 18 scan-source records, 17 structural profiles and 3 identifier links. Readback report: `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/WO90276_INDEX_UPDATE_2026-12-14.md`; exact row delta: `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/DAT_COPY_BUNDLE_INDEX_DELTA_2026-12-14.json`.
- Existing image/source rows and identifier links remain intact. No wholesale family-index rebuild was performed; the family JSON snapshot and compressed consolidated full-geometry table-object export remain at their prior snapshot, while the per-image JSON/TSV/catalogue outputs retain the detailed geometry for this batch.
- BB45D remains an unsupported fixed-stride frame stream with no decoded image ID.
