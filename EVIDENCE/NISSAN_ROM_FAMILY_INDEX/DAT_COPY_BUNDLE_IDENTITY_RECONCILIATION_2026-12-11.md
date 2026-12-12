# DAT Copy bundle — identity and source-index reconciliation

**Date:** 2026-12-11  
**Work order:** WO90276  
**Repository:** ihatealladvertising/EL19A-  
**Archive:** dat - Copy.zip  
**Archive byte length:** 15,876,909  
**Git blob SHA-1:** 2fbeb2935a7b0fc82fa4ce887fb8ddd623dd4b75  
**Computed archive SHA-256:** 11499e5e823f77bca2c5b92dc71c627197fe753868f7ebdb112bc6d5d6d075f0  
**Source-index blob:** EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_scan_sources.tsv — f1f8ccd8f94295695adec40957f1bdebf9bc898b  
**Image-index blob:** EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_image_index.tsv — dd1f4c42bc891e10383c590a867a4bd6bc26fad8

## Executive result

The archive contains exactly **19** files. All 19 members were decompressed in memory, their ZIP CRC-32 values verified, and their member SHA-256 values recomputed. **Every one of the 19 member SHA-256 values exactly matches the corresponding existing container hash in nissan_rom_scan_sources.tsv.** The archive therefore adds no new byte identities and requires no new ROM image IDs.

There are **19 members, 19 distinct decoded image IDs and 20 matching source-index rows**. The extra source row is the existing detailed-positive alias for BB69B; it is not a new image identity.

The identity pass is complete. The full structural scanner has **not** been rerun against the 18 summary-only members in this pass. Those 18 remain the bounded reprocessing queue under WO90276. BB69B's exact, hash-matched detailed scan is reusable.

## Exact archive membership

1. 237101FK7C.dat
2. 237109AH0E.dat
3. 237109AH1E.dat
4. 237109AH2E.dat
5. 237109AH3E.dat
6. 23710BB69B.dat
7. 23710BB93D.dat
8. 23710BB01E.dat
9. 23710BB14E.dat
10. 23710BB88A.dat
11. 23710BB27E.dat
12. 23710BB45D.dat
13. 23710BB97D.dat
14. 237109SA0A.dat
15. 237109SA0B.dat
16. 237109SA1A.dat
17. 237109SA1B.dat
18. 237104ME7C.dat
19. 237104ME3E.dat

The ZIP uses DEFLATE for all 19 members. Every uncompressed member CRC-32 matches the value in the ZIP central directory. The companion TSV records the CRC, container byte length, container SHA-256, decoded size/hash, image ID and current scan/detail status for each member.

## Cohort disposition

| Group | Members | Existing identity | Detail disposition |
|---|---:|---|---|
| MR18DE reference | 1 | 237101FK7C — 1 MiB decoded | Summary-only; structural reprocessing required |
| AH family | 4 | AH0E–AH3E — 1 MiB each | Summary-only; structural reprocessing required |
| BB family | 8 | BB69B, BB93D, BB01E, BB14E, BB88A, BB27E, BB45D, BB97D | BB69B detailed-positive and reusable; other seven summary-only |
| SA family | 4 | SA0A, SA0B, SA1A, SA1B — 1 MiB each | Summary-only; structural reprocessing required |
| ME family | 2 | ME7C, ME3E — 1 MiB each | Summary-only; structural reprocessing required |

### Important corrections

- **BB13D is not a member of this ZIP.** It is covered by the existing WO90270 five-image MR20 comparison; WO90277 is explicitly prohibited from duplicating that comparison.
- The archive's eight BB members are BB69B, BB93D, BB01E, BB14E, BB88A, BB27E, BB45D and BB97D.
- Most DAT container members are 1,118,483 bytes and decode to 1,048,576-byte images. Those are separate layers and must not be conflated.
- BB69B is a 540,947-byte DAT container decoding to a 524,288-byte image.
- BB45D is a 1,819,547-byte DAT container decoding to a 4,718,592-byte candidate image. Its unusual geometry remains a separate format/structure task; the 4.5 MiB decoded size is not its compressed/container size.

## Reusable existing structural result — BB69B

The archive container SHA-256 matches the existing scan source exactly. The existing detailed positive record identifies:

- decoded image SHA-256: 360244b087c0b980def2a90493db269ecb42650b92232e52c27869a2d3f7837b;
- image ID: ROMIMG:360244b087c0b980;
- decoded size: 524,288 bytes;
- processor observation: SH705519N;
- FID/identifier evidence: 1CMC7QPD44;
- 34 helpers;
- 341 call-site associations, 337 resolved; and
- 277 tables.

This evidence may be reused because the archive's exact member bytes match the indexed container hash. Do not rescan this member unless subsequent evidence changes its exact byte identity or scanner version makes a defined additional output necessary.

## Structural reprocessing queue

The other 18 archive members have existing SCANNED source rows with decoded image hashes and image IDs, but no detailed helper/call/table result in the current summary row. An empty/zero detail field is not a proof that a ROM has no helpers or tables; it means that the summary inventory does not carry a detailed-positive result for that payload.

Reprocess those 18 against the pinned current workbench, prioritizing 237101FK7C, then AH/SA/ME members and the remaining BB members. Capture processor evidence, vectors, geometry, helper/call/table output, checksums and exact tool/run hashes. Preserve existing image IDs because all bytes already map to registered identities.

## No new image identities

All 19 member container hashes map to current source-index rows. No index additions or ID re-keying are warranted by this identity pass. Any later structural result should be an additive update to the existing image/source record, with the prior source claims preserved.

## Limits and next action

This pass establishes archive integrity and byte-level identity reconciliation. It does not establish the physical vehicle application for every suffix, a common MR18/MR20 calibration strategy, or cross-image calibration equivalence. It also does not constitute the missing 18 detailed scanner runs.

Continue with WO90276 for the 18 summary-only members and BB45D's isolated 4.5 MiB classification. Continue with WO90277 for other BB45 revisions, BB13D neighbours outside this archive, the ME/AH/SA family gaps, 23701 format work and the loader-failure cohort.
