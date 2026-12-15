# WO90288 follow-up — Hitachi ECM-CAN full-part-number key discriminator

**Date:** 2026-12-15  
**Disposition:** Regression PASS; one-line loader correction applied; WO90288 remains **OPEN**.  
**Scope note:** This is a user-directed adjacent decoder correction. It does not repeat Phase 1/2 or Phase 3–5 corpus discovery, and it does not change the CF48D negative finding.

## 1. Target exemplar

The single-file validation for 237101FB1D was performed in memory before this repository change:

- Baseline scorer: 32 candidates, two best-scoring keys tied at 142.
- Full-part-number scorer: 32 candidates, one winner, 0x124DCA1B.
- False tied key 0x4580CA1B: 142 → 42; next score 121.
- The complete 11-byte part string 11FB1D00000 occurs only under the true key. The six-byte prefix 11FB1D also occurred in the false candidate's near-miss header (11FB1E0003…11FB1D1…).
- Patched end-to-end decode passed the loader's header/frame/file integrity checks and DATABASE/SH7058 sanity checks.
- Recovered 1 MiB image SHA-256: 017ce6492800fa39c043fb98045e4e0fb24ba437845f0435b9bbc29c33d88dc0 — exact historical match.

## 2. Regression against previously successful DATs

An isolated GitHub Actions harness ran the baseline loader and an in-memory replacement of _recover_hitachi_ecm_can_key; tools/sh705x_rom_loader.py was not modified during this regression run.

Pinned source archives:

| Cohort | Archive SHA-256 | DAT members |
|---|---|---:|
| WO90276 | dat - Copy.zip — 11499e5e823f77bca2c5b92dc71c627197fe753868f7ebdb112bc6d5d6d075f0 | 19 |
| WO90270 | EVIDENCE/side project/dat.zip — b7e9804fe1663486fde61167c6803014c8fbb0116ffe78f05fc65b5115a23c9e | 5 |

Results after deduplication by raw container SHA-256:

- 22 unique modern A1/15 containers encountered.
- 20 decoded successfully with the existing loader.
- All 20 also decoded successfully with the full-part-number scorer.
- **20/20 selected keys unchanged; 20/20 decoded images byte-identical.**
- Every successful baseline and patched load passed the loader's header sum8, part-record sum8, frame CRC-16/X.25, frame sum8, file CRC-16/XMODEM, and DATABASE/SH705x metadata checks.
- All 20 successful controls selected 0xC2C0823F from 72 candidates with header score 142.
- The 17 WO90276 newly decoded members' resulting image SHA-256 values match their corresponding WO90276 scan JSON fingerprints exactly.
- The five WO90270 decoded image SHA-256 values match the published MR20 artifact's decoded images exactly.
- Two raw containers occur in both cohorts (237109AH3E.dat and 237109SA1A.dat); each was tested once.

Two A1/15 members were not part of the baseline-success population and are not counted as regressions:

- 23710BB69B.dat: the current loader rejects the decrypted image at the DATABASE/SH705x metadata sanity gate. WO90276 reused its prior detailed-positive result; it is an SH705519N image, outside this loader's SH7058/SH7059 sanity-marker path.
- 23710BB45D.dat: unsupported fixed-stride frame variant; the parser rejects the frame prefix at offset 0x25, consistent with WO90276's documented disposition.

Regression harness publication:

- Workflow run: https://github.com/ihatealladvertising/EL19A-/actions/runs/49620196366
- Artifact ID: 16916818497
- Artifact ZIP SHA-256: 2b1e3c31fbdc6e4bf14c1d6d5531f449bbb6b372d455ecfac8ae8931000cf2c6
- Artifact files: wo90288_ecm_key_regression.json and .tsv
- Validation-only draft PR #76 was closed unmerged. Its branch retains the isolated harness; no harness workflow remains on main.

## 3. Repository correction and permanent unit coverage

After the regression gate passed:

- ba9ce0f42f4566d27f36502c994b055b87a211f3 — changed only the scorer condition in tools/sh705x_rom_loader.py from checking part_bytes[:6] in sample to checking part_bytes in sample.
- 7dfd28d46a993c0cd3007f9c59bc24a313961bf7 — added a synthetic collision regression test to tools/test_nissan_mr20_crosswalk.py. It verifies that the legacy six-byte-prefix rule ties the true and false candidates at 142, the full 11-byte rule selects the true candidate, and a no-full-part tie remains ambiguous at score 42.
- The first test run exposed a fixture-only escaping error (the expected 26-byte sample was 38 bytes); b851c345d05ebbd5393e5dcb17d7c7e57b34a161 corrected the byte literals. The MR20 cross-generation workflow's crosswalk regression-test step then passed on the corrected test commit (run 49620856615). The subsequent five-DAT comparison step was still running at this checkpoint.
- No ROM, LST, A2L, calibration XML, calibration data, or family-index dataset was modified. The Phase 3–5 corpus outputs remain unchanged.

## 4. Work-order boundary

WO90288 remains **OPEN**. This follow-up does not start the previously deferred DAT basename/container-SHA reconciliation, the 19 external EPC/catalogue lookups, external loader/reset acquisition, or any broad corpus rerun. The 129 SH7058 donor candidates and 19 child-code XML definitions remain structural/definition leads only. No CF48D equivalence or semantic promotion is made.


## 5. Final MR20 / EL19A cross-generation comparison result

The previously running comparison completed successfully on 2026-12-15. GitHub Actions run 49620856615 (run #133), head commit b851c345d05ebbd5393e5dcb17d7c7e57b34a161, conclusion **success**. All 13 unit tests passed, including the full-part-number collision regression. The end-to-end comparison then completed with:

- Five of five expected DAT images decoded; complete five-DAT input population asserted true.
- Nine firmware images scanned in total; 36 pairwise comparisons.
- 4,069 BB13D/9AH3E difference runs.
- 4,338 exact table-payload-plus-geometry matches.
- 5,208 structural function-profile candidates.
- Two donor definition XML leads.
- Six-function crosswalk present and validated.

Image census reported by the workflow:

| Image | Size | CPU | FID | Helpers | Calls | Tables |
|---|---:|---|---|---:|---:|---:|
| BB13D | 1 MiB | SH705828N | 2TRKHB4N6 | 37 | 611 | 484 |
| 9AH3E | 1 MiB | SH705828N | 2TRKHB4N6 | 37 | 611 | 484 |
| 4ME6B | 1 MiB | SH705828N | 2XHK1Q4DP | 38 | 649 | 511 |
| 9SA1A | 1 MiB | SH705828N | 5X11MUNN0 | 38 | 651 | 521 |
| 3HN8A | 1 MiB | SH705828N | 4XH5EYFT3 | 37 | 599 | 480 |
| EL19A | 1 MiB | SH705822N | 8CMCKRN5 | 34 | 377 | 293 |
| 1TRKH1HN6 | 2 MiB | SH705828N | 1TRKH1HN6 | 37 | 603 | 483 |
| 14ME6B_20180703 | 1 MiB | SH705828N | 2XHK1Q4DP | 38 | 649 | 511 |
| 14ME6B_20180802 | 1 MiB | SH705828N | 2XHK1Q4DP | 38 | 649 | 511 |

Artifact: ID 16918896511, 32 files, 35,827,702 bytes; uploaded ZIP SHA-256 edb8983b0512b719462deed344b7e822adca049fa75e93ca0b06d85dd7c4641e. The workflow's successful final steps verified the five-DAT population and six-function crosswalk before uploading the comparison evidence.

Interpretation boundary: the 4,338 payload/geometry matches and 5,208 structural profiles are candidate/match counts produced by the comparison tooling, not proof that all candidates are homologous functions or that any cross-generation calibration semantics transfer. The two XML leads remain leads, not approved definition imports.

Workflow: https://github.com/ihatealladvertising/EL19A-/actions/runs/49620856615
Artifact: https://github.com/ihatealladvertising/EL19A-/actions/runs/49620856615/artifacts/16918896511
