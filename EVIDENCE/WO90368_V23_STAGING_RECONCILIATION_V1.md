# WO90368 Fast-Path Anchors Reconciled Against V23 Staging

**Date:** 2026-12-21  
**Status:** Read-only staging reconciliation; no XML, ROM, scanner-source or test changes.  
**Target ROM:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB.  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

## 1. Purpose and evidence inputs

This report connects the closed WO90368 fast-path benchmark's 26 normal-control anchors to the already-generated WO90358 V23 staging preview. It is a membership and disposition crosswalk, not a new discovery run.

Inputs read from current `main`:

| Input | Repository identity |
|---|---|
| WO90368 technique attribution | `EVIDENCE/WO90368_TECHNIQUE_ATTRIBUTION.tsv`, Git blob `fbcd3755a77833e55079465224ece2bb35ad9d9b` |
| V23 preview XML | `out/v23_staging/wo90358_4415384fbc5c6cc4/EL19A_SH7058_tunable_v23.preview.xml`, Git blob `8f658ad900ae3a583ab126fa5af28e9dc78fcf82`, SHA-256 `1594a6c9a43180f8c96acdce9eee7a41e6ef1b98ed9079bd6e3a910476145e8a` |
| V23 promotion delta | `out/v23_staging/wo90358_4415384fbc5c6cc4/promotion_delta.tsv`, Git blob `e9a4602baeee923b9331a8b7c48596e5ee556691` |
| V23 consumer crosswalk | `out/v23_staging/wo90358_4415384fbc5c6cc4/consumer_object_crosswalk.tsv`, Git blob `31edee2728c475f47d71ab5d967b367756ba259d` |
| V23 build manifest | `out/v23_staging/wo90358_4415384fbc5c6cc4/build_manifest.json`, Git blob `f85bac06e18b0af40e54beacf45bb2d1100e72cf` |
| V23 baseline | `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml`, SHA-256 `82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553` |

The companion machine-readable file is `EVIDENCE/WO90368_V23_STAGING_RECONCILIATION_V1.tsv` (Git blob `dfbc7593a9bc57a081cb73887715ade79785ec8b`). It preserves all 32 source attribution rows and appends `v23_staging_membership` and `v23_reconciliation_action`. Membership is determined by exact `storageaddress` presence in the V23 preview, not by a name-only match.

## 2. Reconciliation result

The source attribution contains 26 normal-control anchors, two diagnostic DTC controls and four negative/audit controls. The V23 preview has 378 tables and 385 axes.

| WO90368 cohort | Count | V23 disposition |
|---|---:|---|
| Normal-control anchors | 26 | 23 have an exact storage-address entry in the staging preview |
| Already-present V22/previously inventoried normal anchors | 19 | Present; retain established object and evidence boundaries |
| WO90366 additions already carried into V23 | 4 | Present in preview: `0x10AA4`, `0x087C6`, `0x08811`, `0x088CE`; still `PROMOTION_PENDING_GATE` in the normalizer workflow |
| Provisional injector battery-formula operands | 2 | `0x08578` and `0x08E64` remain ledger-only; not emitted as XML objects |
| Ignition pointer/base operand | 1 | `0x08F09` remains unresolved as a separate object; the observed value `0x78` is a pointer/base operand, not a proven axis vector |
| Diagnostic controls | 2 | `0x13270` and `0x1154A` explicitly excluded from normal-control tuning objects |
| Negative/audit controls | 4 | Kept as controls; do not inflate calibration coverage |

**The 23/26 result is only a staging-membership crosswalk of the selected WO90368 anchors. It is not a recall, precision, specificity or completeness measurement for the scanner, NCFC or V23.** Most of these objects were already present in V22; the four WO90366 additions were staged through the existing target-consumer path. This table does not claim that WO90368 newly discovered 23 objects.

## 3. Object-level handling

### MAF / airflow anchors

- `0x0FEE0` is present as raw UWORD with a 64-point static presentation index. Keep the internal level/target-shaping annotation; do not call it a physical MAF transfer function or assign volts.
- `0x10A84` is present as a raw 16×1 UWORD branch-selected curve. Retain its `query >= 0x3C00` branch relation to `0x10AA4`.
- `0x10AA4` is already present as a target-verified raw 16×1 UWORD BE placement added from WO90366. Physical domain and tunability remain unresolved.
- `0x087C6`, `0x08811` are present as WO90366 raw scalars. Their software roles are known, but physical domain/tunability are unresolved; `0x08811` remains a control/weighted-update selector rather than a tuning recommendation.
- `0x08438` is present as a PID 0x10 serialization multiplier. Preserve its diagnostic conversion scope and do not conflate it with the internal airflow-signal scale.

### Fuel / injector anchors

- `0x10EEA` and `0x10F2A` are present. The target call/reader evidence binds `0x10EEA` to axis `0x1100A` and `0x10F2A` to axis `0x1104A`. Preserve both target axes. The pre-guard `0x10F2A -> 0x1100A` cross-wire is a rejected negative control; the no-address/extent-linkage guard must remain.
- `0x093DA` is present as an existing 4×1 UWORD object. The `sub_543CC` arithmetic with `#0x64` is a confirmed target use, but it does not independently establish physical engineering units.
- `0x088CE` is present as the WO90366 raw per-channel judgement-threshold scalar. Its reader path is established; the producer of `FFFF119C+2*ch` and physical units remain unresolved. Do not link it to `sub_5425C`, which writes `FFFF15C8+2*ch`.
- `0x08578` and `0x08E64` remain provisional operands for the battery-compensation formula. Firmware-constant versus intended user calibration control is unresolved; do not emit them as tunable XML scalars.

### Ignition anchors

- `0x09B2E`, `0x09C2E`, and `0x09DAE` are present as 16×16 Raw UBYTE maps. The separate WO90360 consumer proof now establishes their target reader X/Y association: X/column `0x0E4AC`, Y/row `0x0E4BC`, through `sub_22CB8`. Keep the map data raw; x−64 degree scaling and bit-7 physical meaning remain unproven.
- `0x0841D`, `0x08E5B`, `0x08435`, `0x086F1`, and `0x08A9B` are present as existing target scalar objects with bounded ignition/scheduler uses.
- `0x08F09` is not a separate V23 object. The target trace establishes the literal value is loaded as an RPM-axis/base operand in `sub_472DC`, but the axis extent and standalone calibration-object role are not established. Do not create a scalar or axis definition from the pointer value alone.

### Cross-ROM / structural anchors

- `0x0F406`, `0x0DE6E`, `0x0C0D6`, `0x0A0E2`, and `0x10FEA` are already present in the V23 preview. Preserve their current target storage/geometry. Cross-ROM correspondence is corroborating structure, not by itself target functional identity or permission to promote physical units.
- In particular, retain raw/provisional treatment for `0x0C0D6` physical role, `0x0DE6E` donor name, `0x10FEA` ECT-comp name, and the disputed `0x0A0E2` functional label. Do not let cross-ROM similarity override its existing target-side uncertainty.

### Controls

- `0x13270` (DTC 0x1715 record) and `0x1154A` (P1715 monitor struct) remain outside the normal-control calibration denominator.
- `0x0B012/0x0B112/0x0B212` remain negative controls for the selected MAF/fuel/ignition consumer paths, even though those structures exist.
- The false `0x10F2A -> 0x1100A` edge remains rejected.
- The 157/202 WO90364 noise rows remain a rejected scanner-noise audit; they are not calibration candidates.
- The earlier assertion that MR20 comparison evidence was unavailable remains rejected after the committed BB13D/9AH3E/Qashqai corpus context was identified.

## 4. No V23 rebuild or XML modification required

This reconciliation changes evidence crosswalk only. The published V23 preview remains byte-identical at SHA-256 `1594a6c9a43180f8c96acdce9eee7a41e6ef1b98ed9079bd6e3a910476145e8a`; V22 remains the unchanged baseline. The last recorded audit remains 378 tables / 385 axes / zero XML errors, and all generated definitions remain tagged `EL19A_V23_STAGING_PREVIEW_DO_NOT_RELEASE`.

No new fingerprint/NCFC matches are claimed. `WO90351` remains OPEN for the unified NCFC index, cohort-specific near-match layer and expected-set accounting. EL91A tool calibration remains deferred until its actual ROM and expected-positive manifest are supplied; EM43A is not substituted.

## 5. Operational decision

Continue the adopted WO90368 default: E + A + cached B + bounded C, then join candidates to the existing NCFC partitions. Invoke pattern-first/hybrid-CFG or deeper manual analysis only for a named residual. Keep its false-positive guard and preserve evidence dependencies.

At the time this report was first prepared, WO90359 and WO90360 were still open pending archive recovery and focused regression evidence. Their subsequent 2026-12-21 disposition is recorded in section 6 below. The missing starting_commit field in the WO90360 manifests remains an explicit provenance limitation; no source commit is inferred.

**Boundary:** no ROM, V22, production XML, scanner source, ECU or calibration value was modified.


## 6. Subsequent WO90359 / WO90360 archive disposition — 2026-12-21

The local recovery result is recorded in EVIDENCE/WO90359_WO90360_ARCHIVE_RECOVERY_2026-12-21.md.

- **WO90360: CLOSED.** Both historical run directories were recovered (7 helper-first files and 10 pattern-first files); the recovery report states all 17 file hashes match their manifest records. The archive ZIP SHA-256 is 36634DB94BA06BDF7B41C77FF2E46B485B151A33CDF81171CA8CB2745D30C828. Neither manifest records a starting_commit, so exact source revision attribution remains unknown. Focused CI run 50730063829 passed, including the table-binding pipeline and adjudication test step.
- **WO90359: BLOCKED / NOT_RECOVERABLE_FROM_KNOWN_PATH.** No WO90359 diagnostic files were found in the searched local workspace, neither WO90360 manifest references WO90359, and no substitute reconstruction was made.
- The ZIP and recovery copies remain in the local workspace and were not uploaded into this repository. This status update does not claim WO90359 reproduction or change the V23 staging XML.

The prior fast-path decision remains in force: use the existing E + A + cached B + bounded C flow, with pattern-first/hybrid-CFG only as targeted escalation. No broad rescan is warranted by the archive recovery.
