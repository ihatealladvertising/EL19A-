# Local Corpus Discovery Report

## Scope and provenance

- **Requested scan root:** `X:\`
- **Actual scan root used:** `C:\Users\Vivian\Desktop\New folder` (user-provided substitute; `X:\` was not mounted on this host)
- **Repository baseline:** `https://github.com/ihatealladvertising/EL19A-.git`, branch `main`, commit `5802b6da7f7a9672454e1a7402534399d7ba0d44`
- **Repository tracked files:** 5730
- **Local files scanned:** 1724
- **Parent directories observed:** 66
- **Local SHA-256 hashes computed:** 1689; **skipped:** 35
- **Scan errors:** 0

No source file was copied, modified, overwritten, or decoded. This evidence directory contains only discovery metadata.

## Coverage summary

| Category | Count |
|---|---:|
| Local files scanned | 1724 |
| Local technical/relevant (`HIGH`+`MEDIUM`+`LOW`) | 1241 |
| `HIGH` relevance | 53 |
| `MEDIUM` relevance | 164 |
| `LOW` relevance | 1024 |
| `IGNORE` relevance | 483 |
| Archives inspected (local) | 160 |
| Archive member rows (all) | 1440 |
| Archive member rows from repo archives | 926 |
| Archive member rows from local archives | 514 |

## Repository comparison results

| Classification | Count |
|---|---:|
| EXACT_REPOSITORY_DUPLICATE | 303 |
| ARCHIVE_MEMBER_ALREADY_PRESENT | 330 |
| LIKELY_RENAMED_DUPLICATE | 0 |
| RELATED_EXISTING_FILE | 0 |
| NEW_VERSION_OR_VARIANT | 14 |
| NEW_FILE | 1042 |
| UNCERTAIN | 35 |

Important: 330 local files matched a file already present **inside a committed repository archive** by SHA-256. These are not new additions. The layered comparison checked repository files first and repository archive members before assigning `NEW_FILE`.

## High-value candidates

- High-value firmware/binary candidates: **1**
- High-value A2L/DAMOS/XML/XDF/OLS definition candidates: **38**
- High-value disassembly/database/trace/tool candidates: **102**
- Uncertain comparisons preserved for review: **35**

Note: many of the largest firmware binaries in the local corpus are exact duplicates or archive-member duplicates and are therefore excluded from the “new” priority lists. The most valuable genuinely new material is concentrated in IDA databases, complete disassemblies, and EL19A definition experiments/test fragments.

## 25 most valuable new discoveries

These are the highest-priority genuinely new candidates (`NEW_FILE`, `NEW_VERSION_OR_VARIANT`, or preserved `UNCERTAIN`) identified by this scan. Reasons are provenance/technical category only; no firmware-equivalence claim is made.

1. **23710-8W83B-08-C11-MR18DE-AT.bin.lst** — NEW_FILE, RE, 25695620 bytes, SHA-256 `2af9b2f13014e86f…`  
   Path: `C:\Users\Vivian\Desktop\New folder\23710-8W83B-08-C11-MR18DE-AT.bin.lst`  
   Reason: RE/disasm/tooling candidate (.lst); 8w83;mr18;re-ext
2. **23710-8W83B-08-C11-MR18DE-AT.bin.til** — NEW_FILE, RE, 68 bytes, SHA-256 `ec280bde500cfd5f…`  
   Path: `C:\Users\Vivian\Desktop\New folder\23710-8W83B-08-C11-MR18DE-AT.bin.til`  
   Reason: RE/disasm/tooling candidate (.til); 8w83;mr18;def/db-ext
3. **23710-EL13A-08-C11-MR18DE-CVT.bin.i64** — NEW_FILE, RE, 14565732 bytes, SHA-256 `fe4291f3886936dc…`  
   Path: `C:\Users\Vivian\Desktop\New folder\23710-EL13A-08-C11-MR18DE-CVT.bin.i64`  
   Reason: RE/disasm/tooling candidate (.i64); el13;mr18;def/db-ext
4. **23710-EL13A-08-C11-MR18DE-CVT.bin.lst** — NEW_FILE, RE, 25786982 bytes, SHA-256 `d09847924b1f2389…`  
   Path: `C:\Users\Vivian\Desktop\New folder\23710-EL13A-08-C11-MR18DE-CVT.bin.lst`  
   Reason: RE/disasm/tooling candidate (.lst); el13;mr18;re-ext
5. **64810223F121200000.hex.i64** — NEW_FILE, RE, 4620648 bytes, SHA-256 `7fc16569b49845fa…`  
   Path: `C:\Users\Vivian\Desktop\New folder\Renault V4Y713 SH7058 3.5 V6\Renault V4Y713 SH7058 3.5 V6\64810223F121200000.hex.i64`  
   Reason: RE/disasm/tooling candidate (.i64); sh7058;v6;def/db-ext
6. **CF48D.bin.i64** — NEW_FILE, RE, 13680996 bytes, SHA-256 `d91eb1073a14257c…`  
   Path: `C:\Users\Vivian\Desktop\New folder\CF48D.bin.i64`  
   Reason: RE/disasm/tooling candidate (.i64); cf48;def/db-ext
7. **EM43A.bin.i64** — NEW_FILE, RE, 14254436 bytes, SHA-256 `d4af6e395846fa7a…`  
   Path: `C:\Users\Vivian\Desktop\New folder\EM43A.bin.i64`  
   Reason: RE/disasm/tooling candidate (.i64); em43;def/db-ext
8. **EM43A.OsirisROM.romdata.bin.i64** — NEW_FILE, RE, 14221668 bytes, SHA-256 `7e0a7db7914c44ed…`  
   Path: `C:\Users\Vivian\Desktop\New folder\EM43A.OsirisROM.romdata.bin.i64`  
   Reason: RE/disasm/tooling candidate (.i64); em43;def/db-ext
9. **UPREV_EM43A_patch_0BE424_0BE710.bin.i64** — NEW_FILE, RE, 90468 bytes, SHA-256 `5f972903f635b0c3…`  
   Path: `C:\Users\Vivian\Desktop\New folder\UPREV_EM43A_patch_0BE424_0BE710.bin.i64`  
   Reason: RE/disasm/tooling candidate (.i64); em43;def/db-ext
10. **23710-8W83B-08-C11-MR18DE-AT.bin.id0** — NEW_FILE, RE, 9805824 bytes, SHA-256 `af2aadc1c4206c51…`  
   Path: `C:\Users\Vivian\Desktop\New folder\23710-8W83B-08-C11-MR18DE-AT.bin.id0`  
   Reason: RE/disasm/tooling candidate (.id0); 8w83;mr18
11. **23710-8W83B-08-C11-MR18DE-AT.bin.id1** — NEW_FILE, RE, 4464640 bytes, SHA-256 `471ea36d4cdbf3c2…`  
   Path: `C:\Users\Vivian\Desktop\New folder\23710-8W83B-08-C11-MR18DE-AT.bin.id1`  
   Reason: RE/disasm/tooling candidate (.id1); 8w83;mr18
12. **23710-8W83B-08-C11-MR18DE-AT.bin.nam** — NEW_FILE, RE, 8192 bytes, SHA-256 `4529c5b1e2d51947…`  
   Path: `C:\Users\Vivian\Desktop\New folder\23710-8W83B-08-C11-MR18DE-AT.bin.nam`  
   Reason: RE/disasm/tooling candidate (.nam); 8w83;mr18
13. **EL19A - Copy.xml** — NEW_FILE, DEF, 4768 bytes, SHA-256 `5f87ed2142b2d1d2…`  
   Path: `C:\Users\Vivian\Desktop\New folder\test defs\EL19A - Copy.xml`  
   Reason: Definition/calibration candidate (.xml); el19;structured
14. **el19a dashpot limiters fragment.xml** — NEW_FILE, DEF, 3745 bytes, SHA-256 `6ba76e22dde1327c…`  
   Path: `C:\Users\Vivian\Desktop\New folder\test defs\el19a dashpot limiters fragment.xml`  
   Reason: Definition/calibration candidate (.xml); el19;structured
15. **EL19A.xml** — NEW_FILE, DEF, 4085 bytes, SHA-256 `7c4751245adec568…`  
   Path: `C:\Users\Vivian\Desktop\New folder\test defs\EL19A.xml`  
   Reason: Definition/calibration candidate (.xml); el19;structured
16. **EL19A.xml** — NEW_FILE, DEF, 762 bytes, SHA-256 `cb3a40f5b214301c…`  
   Path: `C:\Users\Vivian\Desktop\New folder\test defs\New folder\EL19A.xml`  
   Reason: Definition/calibration candidate (.xml); el19;structured
17. **EL19A_8CMCKRN5.xml** — NEW_FILE, DEF, 9451 bytes, SHA-256 `f1fc4b2c8acce9d1…`  
   Path: `C:\Users\Vivian\Desktop\New folder\test defs\EL19A_8CMCKRN5.xml`  
   Reason: Definition/calibration candidate (.xml); el19;structured
18. **EL19A_Experimental_Definition_Framework_V01.xml** — NEW_FILE, DEF, 4649 bytes, SHA-256 `92ef9684158d2124…`  
   Path: `C:\Users\Vivian\Desktop\New folder\test defs\EL19A_Experimental_Definition_Framework_V01.xml`  
   Reason: Definition/calibration candidate (.xml); el19;structured
19. **EL19A_Experimental_Definition_Framework_V02.xml** — NEW_FILE, DEF, 5615 bytes, SHA-256 `cb160b4e2604c803…`  
   Path: `C:\Users\Vivian\Desktop\New folder\test defs\EL19A_Experimental_Definition_Framework_V02.xml`  
   Reason: Definition/calibration candidate (.xml); el19;structured
20. **EL19A_RR-001_E678_E688_UINT8_RAW_COMPARISON_TEST.xml** — NEW_FILE, DEF, 1793 bytes, SHA-256 `b8a88fef7a5bcce3…`  
   Path: `C:\Users\Vivian\Desktop\New folder\test defs\EL19A_RR-001_E678_E688_UINT8_RAW_COMPARISON_TEST.xml`  
   Reason: Definition/calibration candidate (.xml); el19;structured
21. **EL19A_RR-001_E678_E688_UINT8_RAW_COMPARISON_TEST_V02.xml** — NEW_FILE, DEF, 174 bytes, SHA-256 `378fb6ea0b04a7f5…`  
   Path: `C:\Users\Vivian\Desktop\New folder\test defs\EL19A_RR-001_E678_E688_UINT8_RAW_COMPARISON_TEST_V02.xml`  
   Reason: Definition/calibration candidate (.xml); el19;structured
22. **EL19A_RR-001_E678_E688_UINT8_RAW_COMPARISON_TEST_V03.xml** — NEW_FILE, DEF, 251 bytes, SHA-256 `56808e597b3aa326…`  
   Path: `C:\Users\Vivian\Desktop\New folder\test defs\EL19A_RR-001_E678_E688_UINT8_RAW_COMPARISON_TEST_V03.xml`  
   Reason: Definition/calibration candidate (.xml); el19;structured
23. **EL19A_RR-001_E678_E688_UINT8_RAW_COMPARISON_TEST_V04.xml** — NEW_FILE, DEF, 880 bytes, SHA-256 `9d4fd3c81b01d5de…`  
   Path: `C:\Users\Vivian\Desktop\New folder\test defs\EL19A_RR-001_E678_E688_UINT8_RAW_COMPARISON_TEST_V04.xml`  
   Reason: Definition/calibration candidate (.xml); el19;structured
24. **EL19A_RR-002_E678_UINT16_BIG_ENDIAN_TEST.xml** — NEW_FILE, DEF, 967 bytes, SHA-256 `67a65015a745c6cd…`  
   Path: `C:\Users\Vivian\Desktop\New folder\test defs\EL19A_RR-002_E678_UINT16_BIG_ENDIAN_TEST.xml`  
   Reason: Definition/calibration candidate (.xml); el19;structured
25. **EL19A_RR-003_E3A0_INT8_UINT8_COMPARISON.xml** — NEW_FILE, DEF, 1274 bytes, SHA-256 `ae60c89efff21719…`  
   Path: `C:\Users\Vivian\Desktop\New folder\test defs\EL19A_RR-003_E3A0_INT8_UINT8_COMPARISON.xml`  
   Reason: Definition/calibration candidate (.xml); el19;structured

## Limitations and exclusions

- Requested root `X:\` was unavailable; all results are relative to `C:\Users\Vivian\Desktop\New folder`.
- SHA-256 hashing was skipped for `.vmdk` VM images (large, low direct ECU relevance) and any file >512 MB. No such file was treated as a new firmware candidate without a hash.
- Archive inspection used Python `zipfile`; supported ZIP containers were inventoried. Non-ZIP containers such as `.rar`, `.7z`, `.pdx`, `.iso`, `.cab`, and `.gz` that were not ZIP-compatible were recorded in `archive_member_inventory.tsv` as `NOT_INSPECTED` / `unsupported_archive_format` and remain unresolved, not discarded.
- Archive members larger than 100 MB were listed but not hashed; they are marked `skipped_hash_large_member`.
- Metadata such as ECUID/FID/Calibration ID was not parsed from binary payloads in this pass. No filename-only identification was promoted to a technical conclusion.
- Similar content under different names was only auto-detected by exact SHA-256; semantic similarity requires human/technical review.

## Recommendations

1. Add the discovery outputs under `EVIDENCE/LOCAL_CORPUS_DISCOVERY/` as committed evidence (this directory).
2. Prioritize bounded evidence bundles of the genuinely new IDA/LST/P1 artifacts (especially CF48D, EL13A, 8W83B, EM43A, SH7058/V6, and Sentra/ Versa RE material) after reviewing repository licensing/provenance rules.
3. Add selected EL19A definition experiment XMLs as a bounded bundle only if they document unresolved research decisions; do **not** merge any semantic change into existing calibration definitions.
4. Do not add exact duplicate firmware or archive-member duplicates already represented in the repository.
5. For `.rar`/`.7z`/`.pdx`/`.iso` containers, inspect with appropriate tools on a follow-up pass; preserve original hashes and nested member paths before deciding inclusion.
6. Keep the original corpus untouched. Large raw archives should not be uploaded merely because they are new; prefer bounded extracts with hashes and provenance.
