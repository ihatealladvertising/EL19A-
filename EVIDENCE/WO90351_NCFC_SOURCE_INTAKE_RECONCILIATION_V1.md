# WO90351 — NCFC Source Intake Reconciliation V1

**Review date:** 2026-12-21  
**Repository base:** `main` at `260747aa4877e90ff301755e0547fb658733d2d2`  
**Review branch:** `work/wo90351-source-intake-20261221`  
**Disposition:** SOURCE METADATA RECONCILED WITH EXPLICIT DRIFT; INDEX BUILD NOT YET AUTHORIZED  
**Execution class:** read-only repository-content and manifest review

## 1. Executive result

The source material needed to start a bounded NCFC integration is largely present, but the current source map is stale against the latest family-index build. In particular, its live full-geometry and XML-crosswalk counts/hashes do not match the current `nissan_rom_family_index_manifest.json` and `run_summary.json`.

The current manifest records:

- Live full-geometry export: **156,169 rows / 543 unique images**, 2,289,928 bytes, SHA-256 `654476338779af6dc76fd8cedd543d5d23a09344e161b1c154d651469d0e8bf0`.
- Live XML/table crosswalk: **455,481 rows / 319 XML documents**, 26,700,402 bytes, SHA-256 `f1f64c58b5fb41672c507b2cb1b054d807be56586754831e5c6a67615a0cef9a`.

The current source map S10/S11 still records the earlier **155,559 / 541** and **431,940** populations and older hashes. These stale values must not be used as the current live denominator.

The frozen 2026-12-02 calibration-recognition snapshot is a separate source and remains pinned at **155,276 rows / 541 images**, SHA-256 `3ae7d3c7414b17ac43953ca7d44e0edfea32bfc8b9bc2c8f60274518c14c6623`. It is not to be overwritten or merged into the live denominator.

No NCFC index was generated in this checkpoint. No ROM, XML, calibration, source corpus, scanner, or production file was changed.

## 2. Source inventory and disposition

| Source partition | Current metadata / coverage | Disposition for NCFC |
|---|---|---|
| Strict Nissan template library v0.1 | 782 table-name families; 1,231 name/geometry variants; 1,410 strict payload exemplars; 101 exact static-axis templates / 2,720 occurrences; 2,222 co-occurrence pairs; 43 strictly labelled decoded ROMs (21 SH7058 1 MiB, 21 SH7055 512 KiB, 1 outside those cohorts). Loader pins manifest SHA-256 `200af608f75681269ffc53b034c9cf279ea6da17f7218feb3e38d670d19650dd`. | Available as a distinct donor-metadata/evidence partition. Keep all labels and axes non-target-proof; exact payload matching is not semantic equivalence. |
| Frozen calibration full-geometry snapshot | 155,276 rows / 541 images; gzip TSV; SHA-256 `3ae7d3c7414b17ac43953ca7d44e0edfea32bfc8b9bc2c8f60274518c14c6623`; 2026-12-02 artifact provenance and sidecar manifest are present. | Retain as the fixed historical recognition denominator. Do not replace with the live export. |
| Current live full-geometry export | 156,169 rows / 543 images; SHA-256 `654476338779af6dc76fd8cedd543d5d23a09344e161b1c154d651469d0e8bf0`; current family-index manifest and run summary agree. | Available by current manifest, but unique-image count needs reconciliation against the separate delta-audit report (542) before prevalence claims. |
| Current live XML/table payload crosswalk | 455,481 rows / 319 documents; 234 exact-FID-linked docs, 85 unlinked XML identity docs. Classification: 255,109 exact payload+geometry; 168,555 payload/geometry-or-representation conflicts; 23,574 same-address-only weak; 4,477 no exact scan-payload match; 2,976 unlinked XML identity; 790 unsupported/incomplete XML rows. Extraction dispositions also include 768 unsupported storage rows and 22 missing geometry/address rows. | Available by current family-index manifest. Preserve every classification and source identity. Row count is not unique placement count. |
| Independent-layout base-table set (2026-11-27) | 129,481 table objects / 434 independent layouts; 75,110 axis links; 48 shapes; 39 FID families. The current family-index manifest lists an input path and SHA-256 `d7e6dfa03adbe656517648237a42080f3c87f3af083f91b4f47e8eecf3f044a0` (2,373,909 bytes), but the source object and standalone manifest were not retrievable from current `main` at the listed paths. Source map S13 contains a different earlier SHA-256 `7645959c3a86a0fc34a4bb57f7b4fae3e9dbff9cd70f7fdde0ef7e1c49434716`. | Exclude from executable NCFC matching until the exact bytes and a current manifest are restored/read back. Do not silently select one of the competing pins. Keep its denominator separate even after recovery. |
| WO90368 bounded fast-path evidence | 32 attribution rows: 26 normal-control anchors, 2 DTC controls and 4 negative/audit controls. Target SHA is pinned to the EL19A ROM. Its scan manifest records 27 input artifacts. | Use as a small, high-value target/control validation fixture—not as a replacement for the full corpus or a full expected-set denominator. |

## 3. Live-manifest drift requiring correction

### 3.1 Full-geometry population

The checked-in source map S10 currently describes the live export as 155,559 rows / 541 images with SHA-256 `d1fa12f0fe05bcd25e5b8c316ad2fee464fd3b948282b8cd7633e4011ea3ceb1`.

The current family-index manifest and its paired `run_summary.json` instead report 156,169 rows / 543 images with SHA-256 `654476338779af6dc76fd8cedd543d5d23a09344e161b1c154d651469d0e8bf0`. The separate full-geometry delta-audit report says 542 verified profiles. That 542 result predates or does not reconcile to the 543-image current manifest. The latest manifest is the current declared output pin, but the data file still needs a content-level row/hash check and image-population reconciliation before cohort prevalence is calculated.

### 3.2 XML crosswalk population

The checked-in source map S11 and the 2026-12-04 nonuniform-candidate summary retain an earlier 431,940-row crosswalk and SHA-256 `071161397ee70478dbfa8f0e89b0153f54c2a9371abadab7fc88f897c346cdbf`.

The current family-index manifest and paired run summary instead report 455,481 rows, 319 documents, and SHA-256 `f1f64c58b5fb41672c507b2cb1b054d807be56586754831e5c6a67615a0cef9a`. The difference is not merely a change in unique placement count: it is a changed row population and classification distribution. Any NCFC consumer must pin the current file and preserve its row-classification field rather than importing the stale S11 denominator.

### 3.3 Independent-layout base set

The current family-index manifest records the base-table object file as a build input with SHA-256 `d7e6dfa03adbe656517648237a42080f3c87f3af083f91b4f47e8eecf3f044a0`. The source-map S13 entry records an older SHA-256 `7645959c3a86a0fc34a4bb57f7b4fae3e9dbff9cd70f7fdde0ef7e1c49434716`, and describes its standalone manifest as untracked. Direct readback of the object/manifest paths on current `main` returned NOT_FOUND. This partition is therefore metadata-known but not presently available as a verified runtime input.

## 4. Fast-path result changes the efficient implementation boundary

WO90368 is now closed with disposition **B — FAST PATH PLUS TARGETED ESCALATION**. Its measured warm path combines the existing SH7058 helper scan, verified MR18/MR20 reference triangulation, bounded consumer backslice and the already available constant-reference census. The broad context-aware scan exceeded its stated run budget and produced mostly ambiguous/abstained decisions.

Accordingly, WO90351 should not create a second whole-ROM scanner or duplicate the existing corpus stores. The next implementation slice should be:

1. Reconcile the current source manifest and source-map rows, retaining separate source partitions and denominators.
2. Build a thin, deterministic NCFC evidence index over the existing records. Give every record a stable source-row identity and retain decoded-ROM SHA, source partition, source document/occurrence, placement, extent, geometry, payload/axis signatures, and join-class provenance. Deduplicate image prevalence by decoded-ROM SHA without deleting duplicate declarations/placements.
3. Run target matching against the fast-path anchor/control set first. Report exact-payload, geometry+axis, compatible value-pattern/near-match, scalar/curve motif, geometry-only and unmatched classes separately. Keep alternative matches and negative controls.
4. Only then extend target candidate coverage beyond scanner-discovered placements. A corpus-derived placement is eligible to become a raw target candidate only where the source proves a bounded target placement/extent; all bytes and axes must be read from the EL19A target ROM.
5. Feed candidate records through the existing V23 normalizer and exploratory XML path. Do not change conservative promotion or production XML policy.

EM43A remains a scanner calibration fixture only and must not enter the Nissan expected-set prevalence denominator. The missing EL91A expected-positive package remains a separate WO90358 calibration blocker.

## 5. Evidence limits and review status

This was a metadata/readback audit using current GitHub file contents, current manifests, source-map entries and existing work-order reports. The large gzip payloads were not decompressed or rehashed in this execution. Therefore:

- The SHA-256 values above are the values declared by the current manifests/source records, not fresh hashes independently computed in this checkpoint.
- The current live full-geometry file's 543-image declaration still needs reconciliation against the 542-image delta-audit report.
- The base-table object file is not available at its declared current-main path and remains excluded.
- No full corpus parser/builder execution, EL19A matcher run, test suite, CI run or XML generation was performed here.

**WO90351 remains OPEN.** This checkpoint does not satisfy the NCFC index, target matcher, expected-vs-found accounting, XML integration, or end-to-end acceptance requirements. It records the exact source drift and constrains the first implementation to reuse the measured fast path.
