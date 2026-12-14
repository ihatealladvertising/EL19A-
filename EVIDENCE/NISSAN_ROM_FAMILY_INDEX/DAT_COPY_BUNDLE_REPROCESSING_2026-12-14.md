# WO90276 — DAT bundle structural reprocessing (2026-12-14)

- Archive: dat - Copy.zip; bytes 15876909; SHA-256 11499e5e823f77bca2c5b92dc71c627197fe753868f7ebdb112bc6d5d6d075f0; Git blob 2fbeb2935a7b0fc82fa4ce887fb8ddd623dd4b75.
- Members: 19; raw ZIP integrity: testzip() passed; all raw-member CRC32/SHA-256 checks passed. Current decoded outputs were compared against the existing index; mismatches: 17.
- Scanner revision: base commit f05fdc1d05ba8efca1aedb0e9e0a47f7f46a9e79; source pins {"tools/nissan_sh705x_workbench.py": "c1369f6f1a3ad3ac87fd17f6d3764270f11fa055167fafb2f732e283e2cd9d84", "tools/sh7058_cross_rom_scanner.py": "40d4c8ecae964a794eda958a63d7a85dddda4a0e24096c1c1f95bafb299f5b39", "tools/sh705x_rom_loader.py": "70497b9607e476e3b3d7978bc0a56468311e6336cee2607393d2ea9b34a64d4c"}.
- New scans: 17/19; exact BB69B reuse: 0; scanner/decode failures 2.

## Member results

| Member | Decoded bytes | Index identity | Decode comparison | Image ID | Status | CPU | FID | Helpers | Calls | Resolved | Tables |
|---|---:|---|---|---|---|---|---|---:|---:|---:|---:|
| 237101FK7C.dat | 1048576 | 1048576 / 4bc9906cbd02 | MISMATCH | ROMIMG:4bc9906cbd02d4b0 | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["11FK7C00", "00011FK7", "01222UD9", "1TRKHLTN"] | 37 | 610 | 604 | 485 |
| 237109AH0E.dat | 1048576 | 1048576 / 9b23e08c4dbb | MISMATCH | ROMIMG:9b23e08c4dbb4ef3 | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["19AH0E00", "00019AH0", "2TRKHB4N"] | 37 | 611 | 605 | 484 |
| 237109AH1E.dat | 1048576 | 1048576 / 46d50b2e1a05 | MISMATCH | ROMIMG:46d50b2e1a05c4be | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["19AH1E00", "00019AH1", "9L9L9L9L", "22222FFF", "2TRKHB4N"] | 37 | 611 | 605 | 484 |
| 237109AH2E.dat | 1048576 | 1048576 / b468bec9936f | MISMATCH | ROMIMG:b468bec9936f0256 | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["19AH2E00", "00019AH2", "9L9L9L9L", "22222FFF", "2TRKHB4N"] | 37 | 611 | 605 | 484 |
| 237109AH3E.dat | 1048576 | 1048576 / 63f3ba084ee6 | MISMATCH | ROMIMG:63f3ba084ee6a67c | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["19AH3E00", "00019AH3", "9L9L9L9L", "22222FFF", "2TRKHB4N"] | 37 | 611 | 605 | 484 |
| 23710BB69B.dat |  | 524288 / 360244b087c0 | DECODE_ERROR | ROMIMG:360244b087c0b980 | DECODE_ERROR | null | null |  |  |  |  |
| 23710BB93D.dat | 1048576 | 1048576 / f9dde55688b9 | MISMATCH | ROMIMG:f9dde55688b90263 | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["1BB93D00", "0001BB93", "5P5P5P5P", "2XHK19BD"] | 38 | 638 | 632 | 503 |
| 23710BB01E.dat | 1048576 | 1048576 / 1638db6c6043 | MISMATCH | ROMIMG:1638db6c60435380 | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["1BB01E00", "0001BB01", "4BDFGGGG", "6BFFHHGH", "5P5P5P5P", "2XHK1M3D"] | 38 | 643 | 637 | 506 |
| 23710BB14E.dat | 1048576 | 1048576 / ad9fbe79c433 | MISMATCH | ROMIMG:ad9fbe79c433c801 | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["1BB14E00", "0001BB14", "2TRKHB4N"] | 37 | 611 | 605 | 484 |
| 23710BB88A.dat | 1048576 | 1048576 / 467d4d7a4b35 | MISMATCH | ROMIMG:467d4d7a4b355a91 | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["1BB88A00", "0001BB88", "5P5P5P5P", "2XHK19BD"] | 38 | 638 | 632 | 503 |
| 23710BB27E.dat | 1048576 | 1048576 / c6f32f132692 | MISMATCH | ROMIMG:c6f32f132692daca | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["1BB27E00", "0001BB27", "2TRKHB4N"] | 37 | 610 | 604 | 483 |
| 23710BB45D.dat |  | 4718592 / a67b0d1bdf4e | DECODE_ERROR | ROMIMG:a67b0d1bdf4e5a0d | DECODE_ERROR | null | null |  |  |  |  |
| 23710BB97D.dat | 1048576 | 1048576 / f1c747d81732 | MISMATCH | ROMIMG:f1c747d8173271b7 | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["1BB97D00", "0001BB97", "5P5P5P5P", "2XHK19BD"] | 38 | 638 | 632 | 503 |
| 237109SA0A.dat | 1048576 | 1048576 / ea3f7cbf2a7e | MISMATCH | ROMIMG:ea3f7cbf2a7e54c0 | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["19SA0A00", "00019SA0", "5X11MUNN"] | 38 | 651 | 645 | 521 |
| 237109SA0B.dat | 1048576 | 1048576 / 5776a1cc17c7 | MISMATCH | ROMIMG:5776a1cc17c7f30a | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["19SA0B00", "00019SA0", "5X11MUNN"] | 38 | 669 | 662 | 533 |
| 237109SA1A.dat | 1048576 | 1048576 / 68d03f054d73 | MISMATCH | ROMIMG:68d03f054d73e8e5 | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["19SA1A00", "00019SA1", "5X11MUNN"] | 38 | 651 | 645 | 521 |
| 237109SA1B.dat | 1048576 | 1048576 / a5c9e25d16bb | MISMATCH | ROMIMG:a5c9e25d16bb877b | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["19SA1B00", "00019SA1", "5X11MUNN"] | 38 | 669 | 662 | 533 |
| 237104ME7C.dat | 1048576 | 1048576 / 9a17a323da90 | MISMATCH | ROMIMG:9a17a323da9066bb | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["14ME7C00", "00014ME7", "1A444444", "4I756666", "6666666F", "6666666P", "5P5P5P5P", "2XHK1Q4D"] | 38 | 649 | 642 | 511 |
| 237104ME3E.dat | 1048576 | 1048576 / 95110b8bbdac | MISMATCH | ROMIMG:95110b8bbdac63d5 | SCANNED_DECODED_HASH_MISMATCH | ["SH705828N"] | ["14ME3E00", "00014ME3", "5P5P5P5P", "2XHK1Q4D"] | 38 | 649 | 642 | 511 |

## Application provenance — 237101FK7C

The application association is not inferred from binary bytes or the 23710 filename suffix. The identifier-link row maps image ROMIMG:4bc9906cbd02d4b0 to UPREV code 1FK7C by ecu_part_number_23710_prefix, with status EXACT_CATALOGUE_CODE_VIA_ECU_PART_NUMBER and confidence HIGH_FOR_ECU_PART_NUMBER. The master-code index maps 1FK7C to Cube / Nissan / 2009 / MR18DE / AT at source line 570 of EVIDENCE/master rom table/uprev ecus.txt. This is a catalogue application claim for the ECU code, not proof that the binary itself was installed in a particular vehicle.

## Decoded identity mismatches

A mismatch means the raw archive member still matches its container SHA-256, but the current loader output differs from the decoded SHA/size inherited from the existing image index. Both values are preserved; no image-index row is overwritten and no new image ID is promoted by this run.

## BB69B disposition

The existing BB69B detailed-positive result was not reused because the current loader output did not match its indexed decoded identity; a fresh scan was attempted and its two identities are preserved separately.

## BB45D geometry

- Decoded size: None bytes. Scanner status: DECODE_ERROR.
- Format disposition: not produced.
- Non-FF segments separated by FF runs of at least 0x1000 bytes: [].
- Long FF runs: 0; long zero runs: 0.
- No single-image, multi-image, partial-programming or conventional SH705x geometry claim is made from the 4.5 MiB size alone; the exact scan fingerprint and segment hashes are preserved in the JSON manifest.

## Outputs and residuals

- TSV: EVIDENCE/NISSAN_ROM_FAMILY_INDEX/DAT_COPY_BUNDLE_REPROCESSING_2026-12-14.tsv SHA-256 719e215f24e14212e2011a8d432ffd87c3dbd639d69a9899ea265d71682da749.
- JSON: EVIDENCE/NISSAN_ROM_FAMILY_INDEX/DAT_COPY_BUNDLE_REPROCESSING_2026-12-14.json SHA-256 25eed85441c35efe5530cb4c9f7a8f245620650414b56e9c718cb8367ef35bdd.
- Per-image JSON, TSV, catalogue, manifest and stdout files are retained under WO90276_RAW_SCANS_2026-12-14/.
- The work order remains IN_PROGRESS if any scan failed or BB45D lacks a supported geometry classification; do not close it solely because the archive hashes reconcile.
