# WO90351 source-pin reconciliation — V1

**Date:** 2026-12-21  
**Repository base:** `bc5fc32f00c9f54d6bcf0c61ea0a9eee426189e6`  
**Branch:** `work/wo90351-ncfc-index-v1-current2-20261221`  
**Purpose:** Verify that the 15 pinned source partitions and 10 metadata sources in the NCFC v1 registry are present on current main with the exact registered bytes.

## Method and boundary

Each source file was independently read from GitHub current `main`. For all 15 source partitions, the retrieved Git blob was recorded, decoded to its exact byte sequence, and checked against both the registry byte size and SHA-256. The SHA-256 implementation was checked against the standard `abc` known vector before processing. All 15 byte-size and SHA-256 checks passed.

The 10 metadata files were also read back. Their Git blob IDs all match the registry; every declared byte-size and SHA-256 field matches. Metadata row-count controls are recorded below. This validates input identity, not decompressed source-row counts.

## Source partitions

| Partition | Expected rows | Bytes | SHA-256 |
|---|---:|---:|---|
| live_full_geometry | 156,169 | 2,289,928 | `654476338779af6dc76fd8cedd543d5d23a09344e161b1c154d651469d0e8bf0` |
| frozen_calibration_snapshot | 155,276 | 2,252,640 | `3ae7d3c7414b17ac43953ca7d44e0edfea32bfc8b9bc2c8f60274518c14c6623` |
| xml_payload_crosswalk | 455,481 | 26,700,402 | `f1f64c58b5fb41672c507b2cb1b054d807be56586754831e5c6a67615a0cef9a` |
| independent_base_table_objects | 129,481 | 2,373,909 | `d7e6dfa03adbe656517648237a42080f3c87f3af083f91b4f47e8eecf3f044a0` |
| independent_base_axis_links | 75,110 | 423,476 | `78b98eeefd26c7038d3cc3081507b39cca70c3ebc1908231e48b9b5fe913b5a5` |
| independent_base_shape_profile | 48 | 676 | `2432290a2c08ff70484d33e3b346d74c3cbc56f97f953645f14253a00b4fae6c` |
| independent_base_fid_family_profile | 39 | 696 | `cfe357a8df0c00c72a72a40923bd130b6303b258cd9ada55d5ed20061fd0ad2e` |
| additional_donor_coverage | 24 | 1,667 | `acae20962765969365511fc07e77472f62145f31c69b7ce41dfa4f8d10e75e27` |
| c12w_juke_twin_payloads | 581 | 31,713 | `4463ea21fe66813b67c9ce0b78eaaf2fa723f1a88ccdee2129a86dd5fc34f685` |
| template_library_table_families | 782 | 144,391 | `51781217cc27ca7bdf63148b0d8cd5b4320abf01e60098e84c610c7a017a426d` |
| template_library_geometry_variants | 1,231 | 495,254 | `884022b41f01f29a673619c32061e8f113eae41ff3c9df0db1c4e7cf6c77385a` |
| template_library_payload_exemplars | 1,410 | 680,370 | `84e7b71c89caafdae4d9326b53cfd8db3f26b9be8414a6fe6386b1fb8e4dde58` |
| template_library_axis_templates | 101 | 46,785 | `d53262dc6252d9854380e099a3d8f4a5fdd8ecfa5262c7eb0e3dd00cbeece54d` |
| template_library_axis_occurrences | 2,720 | 1,461,873 | `559c0e78bb767f7e47ca99096f5343d4dab32cb6a56f7de3f9b10176cd77ff8f` |
| template_library_cooccurrence | 2,222 | 1,057,452 | `4454b43d3c6f2860e76d6c39d1a4730c460689ce1b8a4d9b0f2cd4e3e36b2ce7` |

**Result:** 15/15 Git blob references were present; 15/15 byte sizes matched; 15/15 SHA-256 values matched. Expected row counts above are registry expectations, not a claim that these files were decompressed and recounted in this check.

## Metadata sources

| Metadata source | Git blob | Bytes | Additional control |
|---|---|---:|---|
| live family-index manifest | `0ace54d7ee30a5073cdd8983b07d21d62763f2f1` | 217,348 | SHA-256 pin matched |
| live family-index run summary | `adb2167b38f857709fade7206f865a90db6eda36` | 212,639 | SHA-256 pin matched |
| base-table-set manifest | `0ad70e84e63b0ac619b13d687a035de5cdc97a23` | 5,008 | Git blob identity matched |
| frozen snapshot manifest | `a4b5f33b8ea13a38f33384f4afee24c2dc1b2a60` | 2,670 | Git blob and size matched |
| strict template-library manifest | `016b6b75c9f4579db7418cc1af7b4f3b4d0db6c3` | 4,009 | SHA-256 pin matched |
| F501 positive axis reference | `d6aa1ee8a0c94fc021a6d8dc677e8c637f37bb51` | 48,791 | 59 JSONL records; validation-only |
| F501 benchmark reconstruction | `0ae9e35aee202daddd267801bfca831223255e3b` | 8,342 | Git blob and size matched |
| WO90360 target-local ignition proof | `293a811cf957c2b03f87669707b5344ed94e5331` | 8,061 | Git blob and size matched |
| WO90368 V23 reconciliation TSV | `dfbc7593a9bc57a081cb73887715ade79785ec8b` | 30,693 | 32 TSV data rows; validation-only |
| WO90368 V23 reconciliation report | `2f239acce070f8d8fc2ca47e50d2e2f3ed28d53a` | 10,108 | Git blob and size matched |

**Result:** 10/10 metadata Git blob identities matched. All declared metadata size/SHA-256 pins matched. The F501 JSONL has 59 records (JSONL has no header); the WO90368 TSV has 32 data rows.

## Denominator and evidence boundaries retained

- Live full geometry remains 543 ROM images / 156,169 table-object rows.
- Frozen calibration snapshot remains 541 images / 155,276 rows.
- Independent base-table set remains 434 layouts / 129,481 table observations; its 75,110 axis links and other companion summaries are independent source partitions.
- XML crosswalk remains 455,481 rows. Its 319 total XML-document inventory is distinct from 155 table-bearing documents, 234 exact-FID-linked documents, 85 unlinked documents and the 101 table-bearing exact-FID-linked subset.
- The 59-vector F501 positive reference, WO90360 ignition consumer proof and WO90368 reconciliation are validation controls only. They do not contribute to the 980,675 source-row expected total, and they are not discovery seeds.
- The 24 additional-donor rows are aggregate coverage only; Juke S19 remains an inherited code-twin overlay, not an independent layout vote.
- Donor labels and static axis metadata remain donor metadata. All index records must remain `target_proof=false`; target table/axis values must come from the F501 ROM.

## Not completed by this report

This report does not decompress the 15 data partitions, independently recount all 980,675 rows, run the focused Python tests, build the deterministic JSONL index, or verify the output manifest. Those remain the required local-worker build gate. No registry pin was changed to accommodate an observed mismatch; all source pins passed as registered.
