# EL19A WO90311 — Fresh target and direct-reader regeneration V1

**Date:** 2026-12-15  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH705822N, 1 MiB  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

This report records a fresh regeneration from the pinned target ROM and the direct-reader provider. It supersedes the operational assumption that the project must recover an old 2,066-row intermediate before continuing. The historical count itself remains unreproduced; the new reproducible direct-reader baseline is 2,072 candidates.

## 1. Fresh target scan populations

Workflow run: [49482457234 — EL19A reproducible target and direct-reader regeneration](https://github.com/ihatealladvertising/EL19A-/actions/runs/49482457234). The retained artifact is `el19a-target-direct-reader-regeneration` (artifact ID `16853581880`).

The generated helper/scalar catalogue contains:

| Population | Count |
|---|---:|
| Helper-scan candidates | 293 |
| Axes | 147 |
| Helpers | 34 |
| Helper-call observations | 377 |
| Implicit grids | 11 |
| Scalar candidates | 2,739 |

The direct-reader provider is a separate population; it must not be conflated with the 2,739 scalar candidates.

## 2. Direct-reader discovery

The raw `EL19A_DIRECT_ROM_READ_DISCOVERY_V1.json` contains 2,072 grouped candidates and 93,322 observation records. Coverage distinguishes 16,626 resolved direct-ROM-read observations from 76,696 events whose base or provenance remains unresolved.

| Metric | Result |
|---|---:|
| Direct-reader candidates | 2,072 |
| Unique object-base addresses | 2,070 |
| Resolved direct-ROM-read observations | 16,626 |
| Unresolved base/provenance events | 76,696 |
| Routines scanned | 1,653 |
| Routine failures | 0 |
| Candidates omitted by routine budget | 0 |
| CFG blocks | 115,296 |
| Budget-exhausted routines retried | 528 |
| Routine block-budget exhaustion events | 124 |

Candidate discovery classes:

| Class | Count |
|---|---:|
| `DIRECT_POINTER_READ` | 1,745 |
| `DIRECT_INDEXED_READ` | 161 |
| `DIRECT_DISPLACED_READ` | 155 |
| `DIRECT_ROM_READ_CANDIDATE` | 11 |

Candidate element-width interpretations: 1-byte = 1,487; 2-byte = 507; 4-byte = 78. Two object bases (`0x12E38` and `0x12E44`) each retain multiple width interpretations; these are not silently deduplicated.

The bounded numeric search window was `0x04000..0x1FFFF` (end-exclusive `0x20000`). This is a candidate-search bound only, not proof of ROM-EA to file-offset translation.

**Semantic boundary:** all 2,072 grouped candidates remain `extent_status=NOT_PROVEN` and `physical_semantics=UNRESOLVED`. Discovery is not proof of a calibration table, object extent, axis, engineering unit, or runtime use.

## 3. Numeric reconciliation against V22

The V22 comparison is a numeric address join only. It does not establish coordinate translation or semantic identity.

| Direct-reader classification | Count |
|---|---:|
| Root numeric match | 55 |
| Axis numeric match | 2 |
| Alias overlap numeric | 17 |
| Not represented numerically | 1,998 |
| **Total** | **2,072** |

The direct-reader reconciliation records `coordinate_join_status=NUMERIC_ONLY_UNVERIFIED`. Non-membership in the V22 inventory does not establish that a candidate is non-calibration code or a constant.

The separate 2,739 scalar-candidate reconciliation is:

| Scalar classification | Count |
|---|---:|
| Root match | 77 |
| Axis match | 1 |
| Alias overlap | 14 |
| Not represented | 2,647 |
| **Total** | **2,739** |

Its recorded coordinate-label mismatch count is zero. This does not make the scalar population interchangeable with direct-reader candidates.

## 4. Historical 2,066 count audit

The historical provider comparison is included in the same regeneration artifact. Five historical source snapshots were replayed:

- Four snapshots (`25c0db71`, `c256967b`, `461dfa79`, `67e5094d`) each produce 1,734 candidates / 1,732 unique bases.
- The later `6c253b69` snapshot produces 2,072 / 2,070 and has an exact candidate-ID match with the current implementation.

Eleven CFG budget profiles were tested. They produce 1,415, 2,064, or 2,072 candidates; none produces 2,066. The nearest tested result is 2,064 (eight rows below the current set). Profiles with the later retry budget and 64-instruction block limit reproduce all 2,072 current candidate IDs.

The repository therefore does **not** reproduce the historical 2,066 count or establish its exact originating settings. The old raw 2,066-row artifact was not recovered. The new 2,072-row direct-reader dataset is the reproducible working baseline; the 2,066 figure remains a historical count discrepancy, not a reason to block current work.

WO90296's executed `Work performed` section reconciled 2,739 `scalar_candidates`; that was a different population and did not satisfy the direct-reader objective in its wording. This scope distinction is recorded in the WO90296 follow-up note.

## 5. MR20 crosswalk integration

Workflow run: [49484685756 — MR20 five-DAT / EL19A comparison](https://github.com/ihatealladvertising/EL19A-/actions/runs/49484685756). The successful artifact is `mr20-firmware-comparison-13f93cb2d493d720a185d199b738d1b79910d337` (artifact ID `16852159041`).

The crosswalk now performs the EL19A live direct-reader scan using the same bounded numeric window and passes it to `to_per_address_catalogue`, separately from the closed WO70090 audited evidence. The EL19A unified catalogue contains:

- 2,072 direct-reader candidates;
- 93,322 direct-reader observation records;
- 12 audited WO70090 objects and 11 audited reader paths;
- 2,360 unified numeric-address entries;
- 305 extent records and three overlap relations.

The unified address index preserves numeric overlap as a relation, not object identity. Direct-reader candidate rows remain separate from helper candidates. No semantic promotion or target-proof claim was made.

The focused scanner/workbench regression workflow [49484685587](https://github.com/ihatealladvertising/EL19A-/actions/runs/49484685587) completed successfully, including the direct-reader catalogue tests, corpus sweep regression, and MR20 crosswalk build.

## 6. Artifact hashes

From target regeneration run 49482457234:

| File | Bytes | SHA-256 |
|---|---:|---|
| `EL19A_DIRECT_ROM_READ_DISCOVERY_V1.json` | 249,877,468 | `e043952627c411553b9324397671fed887af4d3746956c91485c0571c459ba7d` |
| `direct_reader_v22_reconciliation.json` | 2,641 | `acd0347a79e81d5702f1a9a33ac73d5364d83e0adcf5012709fd9cba0f39d08c` |
| `direct_reader_v22_reconciliation.tsv` | 1,399,661 | `ce43daefc0b279e542e340c969de4e67d0349b045b40523336379f50ff278ef3` |
| `scalar_v22_reconciliation.json` | 1,809 | `8e3bf995e0c9452035caaf9aee655b02a3ba6b2c75c5b48e96eb4ffb3d89daff` |
| `scalar_v22_reconciliation.tsv` | 1,507,906 | `f4f8f2592571de7577bb5fab865308a2fd93fd4ef5eead1d5bba53426dba8170` |
| `catalogue.json` | 6,237,974 | `c393301707634cf363267e41e2ebb0cbb4de4c86292ce2c6b45f34dde12e4611` |
| `run_manifest.json` | 1,251 | `60f28c9c02fc2ff96ea728f1a4cb4b5ae0529ca7a2d7a8ebf77750777e1b2d71` |
| `regeneration_manifest.json` | 7,827 | `c322c719703d39ffd28dd5ee287673e4ad1f48719a9e1d7230eab7022b8fbfbc` |
| `historical_provider_count_comparison.json` | 4,711,666 | `d0a30880a64ddfcdd4ab480b6fcc89bf94688568e75925ce551ed2a11ec62324` |

From the MR20 crosswalk artifact:

| File | Bytes | SHA-256 |
|---|---:|---|
| `EL19A_direct_reader_discovery.json` | 250,891,864 | `ff49a6ba750b6403f00f980f7aef84bc3a1f76fb3e65530900c83834ef31f3b2` |
| `EL19A_direct_reader_candidates.tsv` | 972,190 | `f384b680858036789fc74adad0a8ee37cc69244e145c11d03e119843437a5481` |
| `EL19A_direct_reader_observations.tsv` | 19,245,034 | `1df72d33235b60adb387813a817707d197053bcbe0af7907acbe4e521e106e67` |
| `EL19A_unified_address_catalogue.json` | 262,440,704 | `b7a259c6d7b8ca70b1d96d67f0143455bb077b8f7d9aa93b7aff05fa0092eb33` |
| `rom_inventory.json` | 4,839,190 | `4ae7076e11889d5807a53a875095625679ed7622a21cbfdf065d17f554348399` |

## 7. Related corpus and DAT reruns

The refreshed Nissan family index is pinned in `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/`. Its delta audit records 542 current verified full-geometry profiles: the previous 559-profile index had 17 DAT-derived identity-mismatch profiles and one 512 KiB EE310 image excluded from the verified family set; one new Q1_JA93A image added 329 table rows. The raw DAT scan outputs remain separately preserved.

See:
- `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/NISSAN_ROM_FAMILY_INDEX_FULL_GEOMETRY_DELTA_AUDIT_V1.md`
- `EVIDENCE/EL19A_WO90276_DAT_BUNDLE_RERUN_AUDIT_V1.md`

## 8. Disposition

- Fresh target helper/scalar and direct-reader regeneration: **completed**.
- Current direct-reader working baseline: **2,072 candidates**.
- Historical 2,066 count: **not reproduced; retained as a documented discrepancy**.
- V22 joins: numeric only; no semantic or coordinate-translation promotion.
- MR20 crosswalk EL19A direct-reader integration: **completed and regression-tested**.
- No ROM, calibration XML, V22 baseline, or WO90278 evidence was modified.
- WO90311 remains **IN_PROGRESS** for the remaining portable-generator CLI replacement or documented waiver and other outstanding acceptance items. The unavailable historical 2,066 output is no longer an operational blocker because a fresh, hash-pinned replacement population is available.
