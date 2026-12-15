# Folder Discovery Report — Renault/Nissan ROM Corpus

## Scope

- Scan root: `E:\renault nissan`
- Live repository baseline: `https://github.com/ihatealladvertising/EL19A-.git`, `origin/main` @ `4353628f986dfdf709edac30953f7b1c314c4987`
- This pass is separate from the earlier file-level discovery under `EVIDENCE/LOCAL_CORPUS_DISCOVERY/`.
- Mounted file-system drives detected: [{"DeviceID": "C:", "DriveType": 3, "VolumeName": "", "Size": 1022976987136, "FreeSpace": 105314148352, "ProviderName": null}, {"DeviceID": "E:", "DriveType": 3, "VolumeName": "New Volume", "Size": 2000396742656, "FreeSpace": 35355312128, "ProviderName": null}]. No removable or network drive was mounted; only fixed local drives were available.
- No source file was copied, modified, decoded in place, or imported into the repository. All outputs are metadata only.

## Coverage

| Metric | Count |
|---|---:|
| Local files scanned | 149 |
| Local directories containing ROM/technical material | 57 |
| Live repository tracked files | 5734 |
| Repository archives inspected | 227 |
| Local archives inspected | 37 |
| Repository archive-member rows | 995 |
| Local archive-member rows | 215 |
| Relationship candidates | 124 |
| Priority shortlist rows | 340 |

## Folder-level distinctions

Definitions used here:

- **FOLDER_NEVER_SEEN** — no family token matched a live repository path, committed archive member, or repository text index, and no local file matched an existing repository file/member.
- **FOLDER_CONTAINS_REPOSITORY_FILES** — at least one file in the folder matched a live repository file or a file inside a committed archive.
- **FOLDER_CONTAINS_NEW_ROM_OR_EVIDENCE** — at least one technically relevant file in the folder had no hash/name match in the live repository or its archive members.

Counts:

| Folder class | Count |
|---|---:|
| Never seen | 50 |
| Contains repository files | 4 |
| Contains new ROM or useful companion evidence | 55 |

Full per-folder flags are in `folder_inventory.tsv`; `missed_folder_report.tsv` uses the same rows and highlights folders/families absent from the live repository corpus.

## Local file comparison summary

| Classification | Count |
|---|---:|
| EXACT_REPOSITORY_DUPLICATE | 12 |
| ARCHIVE_MEMBER_ALREADY_PRESENT | 0 |
| RELATED_EXISTING_FILE | 0 |
| NEW_VERSION_OR_VARIANT | 0 |
| NEW_FILE | 137 |
| UNCERTAIN | 0 |

Important: M4R712/M4R746, V4Y713, and several Juke/1TV1B items are already represented in the repository as exact files or archive members. They are not treated as new discoveries even where the local folder layout differs.

## Relationship candidates

- calibration_definition_companion: 95
- exact_duplicate: 2
- firmware_format_companion: 12
- related_ecu_family: 15

Firmware-format companions, A2L/firmware pairs, and revision variants are marked as candidates only. No filename-derived identifier is promoted to an ECU/FID conclusion.

## Priority shortlist

Top candidates are in `priority_shortlist.tsv`. Counts by shortlisted type:

- Firmware/binary candidates: 155
- Definition/calibration candidates: 110

Highest-ranked rows:

- **1. DKP_Nissan_Juke_Nissmo_RS_1.6_DIG-T__R4_1TV1B__Original.ols** — score 39, LIKELY_RENAMED_DUPLICATE, 5851042 bytes, `…`
  - Path: `E:\renault nissan\New folder\Nissan\Hitachi\DKP_Nissan_Juke_Nissmo_RS_1.6_DIG-T__R4_1TV1B__Original.rar!DKP_Nissan_Juke_Nissmo_RS_1.6_DIG-T__R4_1TV1B__Original.ols`
  - Why: juke ; 1tv1b ; nissan ; renault ; definition/calibration companion
- **2. DKP_Nissan_Juke_Nissmo_RS_1.6_DIG-T__R4_1TV1B__Original.rar** — score 37, NEW_FILE, 753858 bytes, `fc185d698f5700ed…`
  - Path: `E:\renault nissan\New folder\Nissan\Hitachi\DKP_Nissan_Juke_Nissmo_RS_1.6_DIG-T__R4_1TV1B__Original.rar`
  - Why: juke ; 1tv1b ; nissan ; renault ; archive ; small
- **3. 64601000_m3.a2l** — score 33, NEW_FILE, 5496872 bytes, `47adaa711dc1404b…`
  - Path: `E:\renault nissan\V4Y713\64601000_m3.a2l`
  - Why: v4y ; nissan ; renault ; definition/calibration companion
- **4. 64810223F121200000.s19** — score 32, NEW_FILE, 2621474 bytes, `00c0565aa5af72e3…`
  - Path: `E:\renault nissan\V4Y713\64810223F121200000.s19`
  - Why: v4y ; nissan ; renault ; firmware
- **5. BM64810223F12120_PT4.s19** — score 32, NEW_FILE, 2621514 bytes, `f14624a342b1ae0f…`
  - Path: `E:\renault nissan\V4Y713\BM64810223F12120_PT4.s19`
  - Why: v4y ; nissan ; renault ; firmware
- **6. BM64810223F12120_PT53.s19** — score 32, NEW_FILE, 2621514 bytes, `a10e2a63ea939e4a…`
  - Path: `E:\renault nissan\V4Y713\BM64810223F12120_PT53.s19`
  - Why: v4y ; nissan ; renault ; firmware
- **7. m4r712** — score 26, UNCERTAIN, 0 bytes, `…`
  - Path: `E:\renault nissan\New folder\Renault\Various ECU_s\RENAULT NISSAN DACIA.rar!m4r712`
  - Why: m4r ; nissan ; renault ; small ; uncertain
- **8. m4r746** — score 26, UNCERTAIN, 0 bytes, `…`
  - Path: `E:\renault nissan\New folder\Renault\Various ECU_s\RENAULT NISSAN DACIA.rar!m4r746`
  - Why: m4r ; nissan ; renault ; small ; uncertain
- **9. V4Y713** — score 26, UNCERTAIN, 0 bytes, `…`
  - Path: `E:\renault nissan\New folder\Renault\Various ECU_s\RENAULT NISSAN DACIA.rar!V4Y713`
  - Why: v4y ; nissan ; renault ; small ; uncertain
- **10. A7560000R1.a2l** — score 17, NEW_FILE, 1131933 bytes, `9a84b83d14874f6b…`
  - Path: `E:\renault nissan\K4M2701\A7560000R1.a2l`
  - Why: nissan ; renault ; k4m ; definition/calibration companion ; small
- **11. AB8200.A2L** — score 17, NEW_FILE, 846834 bytes, `9e2f3f49fa112db6…`
  - Path: `E:\renault nissan\k4m604e3b223949\AB8200.A2L`
  - Why: nissan ; renault ; k4m ; definition/calibration companion ; small
- **12. AB8400.A2L** — score 17, NEW_FILE, 855200 bytes, `111c10e858e1f79f…`
  - Path: `E:\renault nissan\k4m604e3b223949\AB8400.A2L`
  - Why: nissan ; renault ; k4m ; definition/calibration companion ; small
- **13. AB8600.A2L** — score 17, NEW_FILE, 855200 bytes, `4c92c6fab9216faf…`
  - Path: `E:\renault nissan\k4m604e3b223949\AB8600.A2L`
  - Why: nissan ; renault ; k4m ; definition/calibration companion ; small
- **14. Ori Renault Kangoo 1.6i 105cv    (CMD_obd_Ems3110).bin** — score 17, LIKELY_RENAMED_DUPLICATE, 2097152 bytes, `…`
  - Path: `E:\renault nissan\New folder\Renault\EMS3110\Renault Kangoo 1.6i 105cv.rar!Ori Renault Kangoo 1.6i 105cv    (CMD_obd_Ems3110).bin`
  - Why: nissan ; renault ; ems31 ; firmware ; small
- **15. RH4A101661.s19** — score 17, NEW_FILE, 346988 bytes, `988d733a0448fe4d…`
  - Path: `E:\renault nissan\New folder\Renault\EMS3180\Renault Zoe 108.8hp MY18 - Siemens EMS3180.zip!Renault Zoe EMS3180/RH4A101661.s19`
  - Why: nissan ; renault ; ems31 ; firmware ; small

## Limitations

- Some RAR members produced Windows `tar.exe` filter warnings and incomplete extraction; those rows are marked `partial_or_unsupported_extraction` and are not used as exact hashes.
- `.bz2`/`.xz` containers were recorded but not decompressed in this pass.
- Intel HEX and S-record parsing is structural (records, addresses, checksums, embedded ASCII); no firmware semantics are inferred.
- A2L metadata was parsed from headers only where present. Identifier fields are kept separate: filename tokens, explicit FID/ECUID labels, ROM-code shape candidates, and calibration/version candidates are not interchanged.
- Family-token repository matching is conservative: a text-only hit is reported separately from a path/archive-member hit.
- Archive member hashing was capped at 100 MB; nested archive inspection was capped at 40 MB and depth 2.
- No bulk import was performed. Large binaries, IDA databases, and large archives remain at their original paths.

## Recommendations

1. Add only the lightweight folder-discovery evidence files under `EVIDENCE/FOLDER_DISCOVERY/`.
2. Retrieve shortlisted files individually from their original paths only after review; do not add large raw archives or databases.
3. Treat exact repository duplicates and archive-member duplicates as already represented.
4. For RAR members with incomplete extraction, re-run with a dedicated RAR/7-Zip tool before considering addition.
5. Preserve identity-field separation and do not convert filename tokens into FID/ECUID claims without explicit evidence.
