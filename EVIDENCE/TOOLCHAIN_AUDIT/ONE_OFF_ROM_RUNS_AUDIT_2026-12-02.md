# One-off ROM execution history — 2026-12-02

## Distinct decoded payload coverage

Across the inspected GitHub Actions artifacts and run manifests, 169 unique decoded ROM SHA-256 identities were observed. The inputs are deduplicated by decoded payload SHA-256, not filename, container hash, run count or Git blob ID.

| Source cohort | Unique decoded images | Incremental new identities |
|---|---:|---:|
| RR workbench initial pass | 130 | 130 |
| RR workbench refresh | 146 | 16 |
| Family-index #123 workbench scan | 146 | 0 (exact same SHA set as RR refresh) |
| Cross-ROM #30, VERSA + 7 siblings | 8 | 6 (2 overlap RR/family scan) |
| DAT donor batch #1/#2 | 11 | 9 (2 overlap Cross-ROM: VERSA and unknown EM62B) |
| DAT screen #1/#3 | 4 | 4 |
| Follow-on D9 variant-loader #2–#7 | 3 | 3 |
| V6 first-class donor | 1 | 1 |
| TOTAL | 169 | 169 |

Repeated runs are not additional ROMs. RR initial's 130 are a subset of refresh's 146. Family-index #123 scanned the exact same 146 decoded-image SHA set as RR refresh. DAT batch #1/#2 and DAT screen #1/#3 repeat identical decoded results. The follow-on D9 pass accepted four raw input files, but BR60B and BR61B decode to the same payload, so there are only three unique decoded identities.

## Output class

- 166 identities have a scanner/workbench structural output record, including runs with zero recognition results.
- 3 D9 images were decoded by the experimental 0x8019/0x3482 loader but had no CPU/FID, helper or table recognition.
- 141 identities have non-empty call/helper/table metric records.
- The four 2 MiB 3ZM* images were decoded and scanned, but the current recognizer found no CPU/FID, helper or table evidence. No CPU identity is inferred.
- The V6 run freshly scans V6 and VERSA, but reuses the 150-image RR refresh reference index rather than rescanning those 150 donors.

## RR workbench batches

- Initial batch: 161 file entries, 134 successful scan records, 130 unique decoded ROMs.
- Refresh: 177 file entries, 150 SCAN_OK records, 146 unique decoded ROMs.
- Refresh adds 16 decoded identities to initial set.
- Family-index #123 takes the same 146 SHA set; it is a repeat scan/build, not another 146 unique images.

## DAT donor batch

The successful donor batch records 11 decoded images. Five SH705519N images have helper/table profiles:
- 237108W94B.dat: 315 calls / 309 resolved / 36 helpers / 251 tables.
- 23710EM60B.dat, EM62B.dat, EM64A.dat and EM67A.dat: each 338 / 334 / 34 / 274.

Four 2 MiB 237103ZM* images were decoded, with no CPU/FID/helper/table recognition. E1BR20E.dat and 8201032726.dat were rejected because the current loader found no valid CONSULT 0x8015 transfer frames. Parser rejection is not evidence that a file is not an ECU binary.

## DAT screen

Four 512 KiB images EM61B, EM63B, EM65A and EM66A were successfully scanned as SH705519N, each with 338 calls / 334 resolved / 34 helpers / 274 tables. Two 310364 inputs and two E1BC inputs were rejected by the same 0x8015 transfer-frame requirement.

## D9 experimental variant loader

Four raw files yielded three decoded payload identities:
- BR60B and BR61B: identical decoded SHA-256 db1df9afd25945d2610901be55146ab3426f363d87f935a4c8a1b922d631d086.
- JD08B: ca0eb818058410f7e77827309f170d0016c856330061909d3e67696c0e064147.
- JD09C: b8a45a135cf7ee59f96cd95cc18690a19cc9464ba95bb46a77e9e4200a91601a.

All three have zero helpers, calls and tables. This demonstrates experimental decode success only, not SH705x recognition.

## V6 first-class donor

Decoded ROM SHA-256: 9d5efbd9010db790b858274b0d4f2a0d08bf47f30ee19cb93eed28d529e82039. Raw HEX/container SHA-256: 8cf39f78efc67f6ae162386454c121fcc6be4771fd624150ca7c2b4102679c0a.

V6 was scanned as SH705822N / FID 7V4YHZEB2, 408 calls / 386 resolved / 36 helpers / 302 tables. The same run re-scanned VERSA with 377 / 362 / 34 / 291. Its base index contains 150 prior donor ROM entries plus seven XML documents and is explicitly marked reused without rescanning. A2L pairing remains PROVISIONAL_UNVERIFIED.

The follow-on legacy reconciliation compares a historical 306-address dataset with the current strict scanner output (302 tables). It reports four historical-only candidates and no current-only candidates; five historical call PCs lack a current strict match. The historic source did not provide a machine-readable per-address baseline, so this is a bounded count reconciliation, not a complete historical table-by-table equivalence proof. The report supersedes WO70019's earlier zero-helper/zero-match row, which resulted from misclassifying the V6 Intel HEX ROM as an A2L source. The successful reconciliation was validated in a later workflow and published. Its candidate A2L is EVIDENCE/side project/64811000p2_m.a2l, but pairing remains PROVISIONAL_UNVERIFIED.

## WO90026 donor overlap

- 4 of 36 donor hashes were actual inputs to cross-ROM #30: EE310, unknown EM62B, CF48D and Qashqai.
- 0 occur in the family-index #123 workbench scan_inventory.tsv.
- 20 have a FULL_GEOMETRY profile in the aggregate family-index structural-profile table, but these came from pre-existing base-table/DAT/historical sources and were not freshly scanned by #123.
- 16 are absent from that structural-profile table. Four of those 16 are included in cross-ROM #30; the remaining 12 are not in either audited scanner input set.

This is a selected-artifact coverage result, not a claim of global absence from every historical or local execution.

## Run references

The Actions run history contains 40 records across 16 temporary one-off workflow paths. This report audits selected successful RR, DAT, D9 and V6 artifact chains; it does not claim to have inspected every log or artifact from all 40 runs.

- RR initial: run 46022573374, artifact 15208363827.
- RR refresh: run 46023911353, artifact 15210278286.
- Family-index #123: run 46934893995, artifact 15634993208.
- Cross-ROM #30: run 46814085758, artifact 15573005881.
- DAT donor batch: runs 45906082083 / 45906270551, artifacts 15157713605 / 15158123195.
- DAT screen: runs 45907148141 / 45907252456, artifacts 15158019784 / 15158178351.
- D9 variant loader: successful runs 45913219825 through 45913585933; repeated runs yielded the same three hashes.
- V6 first-class donor: successful run 46028977924, artifact 15212883658.

## Companion data

- UNIQUE_DECODED_ROM_EXECUTION_169_2026-12-02.tsv: canonical 169-row union; SHA-256 2daf5ce6291518ce9f4766863b98199751149413a9d4c7ac71a282c99ad42d5d.
- ONE_OFF_ROM_RUNS_ADDITIONAL_17_2026-12-02.tsv: 17 rows added beyond the previously reported 152-image current-workflow set.

Worker 1's local corpus and execution inventory (WO70125) remains outstanding.