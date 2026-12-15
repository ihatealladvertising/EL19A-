# Scanner/workbench CI run #187 — execution and artifact audit

**Run:** [46934893993](https://github.com/ihatealladvertising/EL19A-/actions/runs/46934893993) · **Job:** `scanner-tests` · **Commit:** `f90f4f3a24d50e94855ea000f5c621ab5effd400` · **Python:** 3.11.18

## Tests

| Test group | Total | Passed | Skipped |
|---|---:|---:|---:|
| MasterROM application-context regressions | 28 | 28 | 0 |
| Calibration-lineage focus | 14 | 14 | 0 |
| Synthetic regression suite | 382 | 380 | 2 |
| **Total** | **424** | **422** | **2** |

The synthetic group is explicitly labelled **no real ROMs**. The two skips are (1) PKIOR historic false-positive control data not recovered and (2) real-ROM regression requires `WO65115_REGRESSION_TSV`. Thus a green CI result is not proof of broad ROM-input coverage.

## Four uploaded artifacts

| Artifact | ZIP bytes | ZIP SHA-256 | Verified outputs |
|---|---:|---|---:|
| reader-trace-pinned-stage16-windows | 8,397 | `15285b11...ccdff63` | 1/1 |
| mr18-table-cohort | 353,986 | `77067660...f73bc3` | 3/3 |
| g35-vq35de-clean-year-table-candidates | 357,465 | `b8b8a10c...f2353d` | 2/2 |
| masterrom-application-context | 33,071,106 | `5dc896e6...4239fd2` | 4/4 |

Every listed artifact ZIP SHA-256 matches the digest returned by GitHub. Every internal output explicitly hashed in the artifact's own manifest was independently checked against its bytes.

## Bounded cohort jobs

**MR18 cohort:** 3 exact image identities (EL13A, 8W83B and VERSA) from the existing 541-image full-geometry file. It produced 3,100 candidate rows: 1,792 exact payload+geometry matches, 1,263 exact-payload representation conflicts and 45 same-address/same-geometry changed-payload rows. `semantic_equivalence_asserted=false`.

**G35 VQ35DE cohort:** 4 explicit decoded images (full SHA identities in JSON) from the same existing full-geometry file. It produced 3,320 candidate rows across 6 ROM pairs: 2,104 exact payload+geometry matches, 1,200 representation conflicts and 16 same-address changed-payload rows. `semantic_equivalence_asserted=false`.

These are comparison jobs over previously indexed geometry, not fresh raw-ROM scans.

## MasterROM application-context build

The artifact summary covers 11,294 indexed images, 2,161 applications, 8,791 distinct part numbers, 8,879 part-number links and 8,011 part numbers without exact ROM-code matches. The external catalogue subset has 695 claims across 694 parts; 533 parts matched exactly, and 534 image-part links were retained. `masterrom_membership_changed=false`.

The evidence graph artifact records 127,729 nodes, 337,766 edges, 181,679 resolved references and 100,850 source records. This build joins repository catalogue/family-index inputs; it does not scan each ROM image.

## Stage-16 pinned listing windows

The extracted windows pin source archive SHA-256 `8f88f711...1916cc42` and LST member SHA-256 `148385bb...5f4549` (27,045,080 bytes). Three call-site context windows are retained for PCs 0x5B3C0, 0x648D8 and 0x85B2E; helper entry labels `loc_23508` and `loc_2350C`; and seven helper bodies. This is evidence extraction, not CFG execution tracing.

## Conclusion

Run #187 is a successful code-compilation, unit-test and bounded evidence-generation job. It provides no proof that every current tool ran over all 541 full-geometry images or the 11,294-image index. The MR18/G35 outputs and MasterROM context build are explicit cohort/data-join operations; the only real-ROM regression hook was skipped. Future execution coverage must be represented by exact decoded ROM SHA-256 and command/output manifests, not by test success alone.