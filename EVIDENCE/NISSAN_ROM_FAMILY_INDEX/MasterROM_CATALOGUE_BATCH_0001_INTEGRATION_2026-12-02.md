# MasterROM Catalogue Batch 0001 — Integration Checkpoint (2026-12-02)

**Status:** CLOSED — provider input reconciliation, focused regressions and current-main provider build are verified.  
**Work order:** WO90011  
**Purpose:** compile the two bounded provider acquisition results and validate the existing application-context boundary without inventing fitment claims.

## 1. Frozen acquisition batch reconciled

The PartSouq and NissanPartsDeal batch outputs both match the first 20 target part numbers in the frozen priority TSV / JSON batch 0001. Each provider recorded exactly one attempt per unique target.

| Provider | Attempt rows | Outcomes | Accepted claims |
|---|---:|---|---:|
| PartSouq EPC | 20 | 20 `PAGE_UNAVAILABLE` | 0 |
| NissanPartsDeal | 20 | 20 `PAGE_UNAVAILABLE` | 0 |

Neither provider supplied an accessible exact target-specific ECM application page in this run. These outcomes are retrieval limitations, not “no fitment” findings. The distinct NPD examples `23710-EL51A` and `23710-ZW51A` remain separate P/Ns and were not treated as aliases for any batch target.

### Provider output pins

| Output | Data rows | UTF-8 bytes | Git blob SHA | SHA-256 |
|---|---:|---:|---|---|
| PartSouq claims TSV | 0 | 356 | `8a77077876153273752c5609e76de07ff32ecb42` | `fd1cf41e1e436915e06f27f5c9bfa2edf19d849c00d9d66a47f999339320dd69` |
| PartSouq attempts TSV | 20 | 13,396 | `cbfa9c340ee5fc0ed5b4c05ae9ab425b755edab2` | `16a9365b14e3d6ab039ea804fd4c240de6e96bd2c0e58817054cb9860104be7c` |
| NPD claims TSV | 0 | 356 | `8a77077876153273752c5609e76de07ff32ecb42` | `fd1cf41e1e436915e06f27f5c9bfa2edf19d849c00d9d66a47f999339320dd69` |
| NPD attempts TSV | 20 | 15,037 | `b1f91c76d69c4cac450d4ff78814a6868ad37870` | `8967ff2dccc2d931fff575da7a1207b2fba7c271b09017aafaa4c590f0fdd483` |

Each claims TSV is exactly the 28-column canonical ledger header with no data rows. All four outputs were fetched from remote `main`; PartSouq and NPD target lists each match the first 20 manifest rows exactly.

## 2. Existing canonical external catalogue ledger

Current canonical input:

- Path: `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_external_catalogue_claims.tsv`
- Git blob SHA: `3f99b561a2a91c2715d8e59b819c4158df683672`
- 695 data rows / 696 lines
- 28 columns
- UTF-8 byte length of the fetched content: 716,125
- SHA-256: `801deeec5e88859f180cb31390faf9fd16025810b27b76f8011a026c80c46f47`

All 695 `source_record_id` values are non-empty and unique. There are 0 duplicate IDs. Part namespaces remain the three declared types: `NISSAN_ECM_PART_NUMBER`, `NISSAN_ROM_DATA_ID` and `NISSAN_BLANK_ECM_PART_NUMBER`. The source types remain PartSouq EPC, NissanPartsDeal, Nissan North America bulletins and Infiniti North America bulletins.

One legacy source row omits the final empty `notes` field (27 tab-separated fields rather than 28); the omission is at the final optional field and does not shift any populated value. Standard dictionary TSV readers treat the missing trailing field as empty. This legacy row was not modified.

**No accepted claims were returned by either current batch. Therefore the ledger remains byte-for-byte unchanged.** No append, normalization, row replacement or deletion is warranted.

## 3. Provider implementation and intended command

Current implementation readbacks:

- `lib/romtool/application_context.py` — blob `db71bc2a9f44834a3baec48dcf675c87485599c5`. The build CLI accepts `--external-catalogue-tsv`, defaults it to `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_external_catalogue_claims.tsv`, loads the optional rows and records its path/SHA/size in `input_sources.external_catalogue` when present.
- `lib/romtool/external_nissan_catalogue.py` — blob `7dca0fd295b0a08c7fd5394e4b4771af28dbdee2`. It preserves post-2000 source claims, exact full part-number path links and directed `SUPERSEDES` relationships. It does not grant MasterROM or firmware equivalence.
- `tools/masterrom_application_context.py` — blob `1a2be2376261cb996b21c4e79a470bd24724aaa8`.
- `tests/test_external_nissan_catalogue.py` — after the WO90011 regression addition, blob `b4455d4184e843f08dd80a70e7667a15293bf00d`.
- `tests/test_masterrom_provider.py` — blob `9c0d44d7f7311827639751f729aebbd92160a535`.

The prescribed current commands remain:

```bash
python tools/masterrom_application_context.py build
python -m unittest tests.test_external_nissan_catalogue tests.test_masterrom_provider
```

## 4. Additional regression guard

Added one focused regression to `tests/test_external_nissan_catalogue.py` in commit `8b9528a1fc7ba1f651882ce596324886a40dbc9f`:

`test_superseded_rom_filename_does_not_inherit_new_part_fitment`

The synthetic case states that new ECM P/N `23710-ZL93A` fits Pathfinder and replaces `23710-ZL97A` / `23710-ZL93C`, while the ROM image source path contains only `23710-ZL97A`. Expected result: the new P/N claim and two directed `SUPERSEDES` edges are retained, but no vehicle-application link is attached to the image with the superseded P/N. This is a durable guard against the exact false-propagation error that this programme forbids.

The existing workflow path filters include `tests/test_external_nissan_catalogue.py`, and the separate MasterROM application-context test step runs that file. However, a passing run for the new commit has **not** been verified through the current execution interface.

## 5. Prior full-corpus CI artifact — useful baseline, not accepted as current rebuild

An earlier published artifact is available:

- Workflow run: `46813396244`
- Head commit: `e8754367bb6b7169a730f1ba2b10f8219db186ad`
- Artifact ID: `15570994537`
- Compressed size: 32,229,873 bytes
- Archive SHA-256: `4651835004c4466f3d5e4286c4fadd7509d08126028798863fdd208eb720094e`
- Context JSON: 129,841,439 bytes; SHA-256 `fba827e912662f22eeb8eb24dee747cc75f2d24d8c5846f2b2f036d0c4162b92`
- Graph: 125,394 nodes; 329,438 edges; 0 unmatched references; 0 unavailable sources.

The artifact's manifest does **not** include `nissan_external_catalogue_claims.tsv` in `input_sources`, and its context JSON has no `external_catalogue` object. A compare of its head commit to current `main` confirms that the current family-index JSON has since changed and the external claim ledger, `external_nissan_catalogue.py`, external-aware application-context code and external tests were added after that head. Consequently, the old artifact is only a structural/application-graph baseline; it is **not accepted** as the current 695-claim provider build and does not satisfy this WO's build/readback acceptance.

## 6. Execution blocker — explicit

A fresh shallow clone was attempted for local execution but failed because the container could not resolve `github.com` (`Could not resolve host: github.com`). The available GitHub connector in this session can fetch and write repository files and retrieve existing workflow artifacts, but it exposes no workflow-dispatch action or general local shell execution. The commit-workflow-runs endpoint available here is limited to pull-request runs and returned no run for the direct-main test commit; combined commit-status results also supplied no status records.

Therefore this session cannot honestly claim:
- the current `python tools/masterrom_application_context.py build` completed;
- current `nissan_masterrom_application_context.json`, manifest or graph were generated;
- the focused two-module unittest command passed;
- any post-build graph invariant/readback against current external-claim inputs.

The expected current outputs are also absent from remote `main` (the prescribed context JSON, context manifest and graph manifest paths return 404), so no current provider artifact can be read back.

**Disposition:** `BLOCKED` — the source batches and append-only ledger boundary are reconciled, the provider/test inputs are pinned, and the stale baseline artifact is explicitly excluded; actual current build and focused tests require a repository Python runtime or a verifiable current GitHub Actions run/artifact.

## 7. Invariants held

- No catalogue claim appended or removed.
- No MasterROM-ID membership or UpRev code assignment modified.
- No FID/ECUID identity or decoded image identity modified.
- No family component, relationship score or table observation modified.
- No calibration semantic claim or RomRaider/XML change made.

**Findings disposition:** RECORD_ONLY — source provenance and execution-readiness evidence, not calibration semantic proof.


## 7. Verified current provider build and test closeout — 2026-12-02

The prior execution blocker is resolved by the successful current-input workflow run:

- Workflow: [SH705x Scanner & Workbench Regression Tests, run 46896975703](https://github.com/ihatealladvertising/EL19A-/actions/runs/46896975703).
- Head: `8b9528a1fc7ba1f651882ce596324886a40dbc9f`; completed SUCCESS.
- Passed steps include the independent MasterROM regression tests (`test_masterrom_application_context.py`, `test_masterrom_provider.py`, `test_external_nissan_catalogue.py`), the full synthetic regression suite, bounded MR18 table-cohort build, and current MasterROM application-context build and artifact upload.
- The superseded-part non-propagation regression in `tests/test_external_nissan_catalogue.py` passed.

### Current artifact

- Artifact `masterrom-application-context`, ID `15611009798`, size 33,071,106 bytes, SHA-256 `d01599b5ef5b96f3293d9f733871d386f3b64bd3ac630b081c11869af734c988`.
- Context JSON: 137,856,862 bytes, SHA-256 `26e0d7b1fa3c634b1f37172778f9c806b316560c741e91e4d5d2234965afa150`.
- Context manifest: SHA-256 `5e4fe7937737e7311a6a5994b9456800b87145378499966b0e127a5c28935cbd`.
- Graph manifest: SHA-256 `c9aec9c29909db993412b89534de2de3f7094ce616f86a5db6be6337a17013dc`.
- Graph output: 127,729 nodes / 337,766 edges / 100,850 source records / 181,679 resolved references / zero unmatched references. File bytes, line counts and SHA-256 values match the two manifests.
- External catalogue input: 716,125 bytes / SHA-256 `801deeec5e88859f180cb31390faf9fd16025810b27b76f8011a026c80c46f47`. No provider-code, test, catalogue-ledger or family-index input changed on main after this run head.
- Summary: 695 included claims, 694 distinct catalogue P/Ns, 533 exact matched P/N/image IDs, 534 image-part-number rows, 49 vehicle applications and 26 directed supersession edges. The provider reports no MasterROM membership changes.
- The snapshot and graph are retained as an Actions artifact rather than committed as 137 MB of repository blobs. Retention: 30 days.

The archive was ZIP-tested and all six entries (context JSON, context manifest, graph nodes, graph edges, graph manifest and empty unmatched-reference stream) were checked against manifest hashes, byte lengths and record counts.

### Batch and boundaries

PartSouq and NissanPartsDeal batch 0001 remain 20 `PAGE_UNAVAILABLE` attempts each; neither returned a positive claim. No source-ledger row was appended, replaced or removed. The nine selected G35/VQ35DE images have no exact external-catalogue image-part-number links in this snapshot. No ROM-code assignment, FID/ECUID assignment, decoded-image identity, family membership or calibration semantic was altered by this work.

**Disposition: WO90011 CLOSED — BOUNDED COMPLETE.**


## 8. Latest current-main artifact refresh — 2026-12-02

The subsequent workflow run [46903131456](https://github.com/ihatealladvertising/EL19A-/actions/runs/46903131456) completed SUCCESS at head `558d45cec73df10e37f37d8143d16af5e563c5b9`. Its provider build produced artifact `15617880255` (`masterrom-application-context`, 33,071,106 bytes, archive SHA-256 `1cfffa3351fe2bca5159a7768b6946ff0c4a84e6ae52a65d4c6d0eeb49d086da`). ZIP integrity and the internal context/manifest/graph hashes, byte lengths and record counts were revalidated. The new artifact reproduces the previous current-input context, graph and external-ledger hashes exactly and is the preferred current-main snapshot.
