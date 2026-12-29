# EL19A V23 Definition Builder Workstream

Bounded work orders derived from Gemini's December 14 scantool-to-definition-builder plan.


## Current curated V23 handoff — 2026-12-27

The checked-in canonical working definition is now `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml` plus matching `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xdf`, not the earlier `out/v23_staging/` preview or an `EL19A_SH7058_tunable_vN.xml` build.

- V23 XML: 657,222 bytes; SHA-256 `b4651b7787f11d70450c632a15416846feb16ac56e4659befa4a55c847dce3cf`; 472 roots (330 2D, 66 3D, 76 1D) / 462 nested axes.
- V23 XDF: 737,290 bytes; SHA-256 `77e9729db09d977450d87169a27d6d6449897e870c12e9a96d4804b952256f6a`; 472 items / 462 axes. See `EVIDENCE/EL19A_8CMCKRN5_curated_v23_xdf_export_manifest.json`.
- V22 remains immutable as a comparison baseline; it is not the current definition pointer.
- WO90358 remains `IN_PROGRESS`. The checked-in V23 pair is a working definition, not a final release. WO90381 records the stale builder/workflow/test pins and prohibits edits/regeneration under that evidence-only scope. A separate V24 release-integration work order is required to reconcile pins, apply any approved definition changes, regenerate XDF and run release gates.

The historical V23 staging outputs and the work-order chain below remain useful provenance; they must not be mistaken for the current canonical pair.

### V24 partial preview checkpoint — 2026-12-27

WO90384 is now IN_PROGRESS and authorizes the first narrow V24 label integration. Noncanonical preview copies are available at `CALIBRATIONS/EL19A_8CMCKRN5_curated_v24.preview.xml` and `.xdf`. Four Nissan A2L family labels were added at `0x0EA0C` (`mTKADVA`), `0x0EA14` (`mTKADVR`), `0x0EAB8` (`mTKMRTRQH`) and `0x0EAC8` (`mTKMRTRQR`). The target raw UBYTE cells, storage extents and query axes were preserved; only titles, descriptions and category assignments changed. The preview pair passed bounded structural/tag-balance and unchanged-axis/data checks, but the deterministic V24 export path, RomRaider/TunerPro validation, full regression and release approval remain open. **V23 remains canonical; V22 remains immutable.** See [WO90384](WO90384.md) and [the promotion evidence](../EVIDENCE/EL19A_NISSAN_IGNITION_SYMBOL_LABEL_PROMOTION_V24_2026-12-27.md).



## Operating rules
- V22 is immutable as the predecessor baseline. The checked-in curated V23 XML/XDF pair identified above is the current canonical working definition; it is not yet a final release.
- Follow governing definition policy and the repository evidence hierarchy.
- Keep the active WO90278 selector/DMA investigation independent and untouched.
- Direct-read observations are not table definitions.
- Donor correlations are not EL19A target proof.
- Do not infer physical semantics or units without target-side evidence.
- No owner-field or worker-lane machinery is required.
- Execute one dependency-eligible OPEN order at a time; after closeout, continue to the next eligible order.
- If a prerequisite finds no valid candidates, record that result; do not manufacture additions.

## Work orders
| ID | Scope |
|---|---|
| [WO90295](WO90295.md) | Pin V22 baseline and establish V23 change boundary |
| [WO90296](WO90296.md) | Correct direct-ROM candidate field reconciliation |
| [WO90297](WO90297.md) | Triage one bounded slice of direct-ROM candidates |
| [WO90298](WO90298.md) | Reconcile CFG helper-backed addresses against V22 |
| [WO90299](WO90299.md) | Quarantine CFG candidates that are constant or non-tunable |
| [WO90300](WO90300.md) | Audit V22 CFG query and sink resolution fields |
| [WO90301](WO90301.md) | Audit named V22 axis and context leads |
| [WO90302](WO90302.md) | Verify target PID associations for 0x0E800 and 0x0F062 |
| [WO90303](WO90303.md) | Trace the shared U16 FFFF9878 eleven-table group |
| [WO90304](WO90304.md) | Audit exact-payload cross-ROM matches as corroboration |
| [WO90305](WO90305.md) | Quarantine M4R master-tree objects absent from V22 |
| [WO90306](WO90306.md) | Specify evidence-gated V23 builder contract |
| [WO90307](WO90307.md) | Implement minimal V23 candidate normalizer and ledger writer |
| [WO90308](WO90308.md) | Add focused V23 builder safety and determinism tests |
| [WO90309](WO90309.md) | Generate V23 staging preview from audited evidence |
| [WO90310](WO90310.md) | Independently audit V23 preview and release invariants |
| [WO90311](WO90311.md) | Correct V22 baseline pin and re-run affected reconciliations (P0 gate) |

## Corrective gate — WO90311 (closed)

WO90311 is CLOSED. The actual V22 release is pinned and its corrected reconciliations are published; WO90306–WO90310 are also CLOSED. The earlier gate restriction is historical and no longer blocks the completed builder chain. Preserve its original V1 evidence as historical, not authoritative V22 comparison data.

## Dependency outline
- Baseline: WO90295.
- Direct-read reconciliation and one bounded triage slice: WO90296 → WO90297.
- CFG address reconciliation and quarantine: WO90298 → WO90299.
- Query/sink audit and named axis/group investigations: WO90300 → WO90301 / WO90303; PID follow-up WO90302.
- Existing donor evidence audits: WO90304 and WO90305.
- Builder: WO90306 → WO90307 → WO90308.
- Staging preview: WO90309; independent audit: WO90310.

**Status:** The V23 builder chain (WO90306–WO90311) is CLOSED. Its audited preview preserves 374 roots and 384 child axes, makes nine description/HOLD updates, and adds zero tables; it is not a complete table-definition result. WO90317 is CLOSED after a completed canonical-snapshot benchmark; its identical-vector control failed (2/15 overconfident promotions), and M4R cross-architecture behavior was not measured. WO90318 is CLOSED: the structural-family confidence failure is isolated from the definition bridge, while the pinned EL19A preview produced 10 provisional labels but no target-verified scalings; `mETCSL`/`mTRQREQ` remain with WO90275. WO90319 is IN_PROGRESS for regression/reproducibility reconciliation. WO90321 is the standing project directive. EL19A axis, fuel, and ETC/torque work remains tracked in WO90232, WO90273, and WO90275 (IN_PROGRESS). Individual work-order metadata is authoritative; this index is not a replacement registry.

## Default discovery strategy — adopted from WO90368 (2026-12-21)

For EL19A/V23 first-pass discovery, use **WO90368 Disposition B: fast path plus targeted escalation**. This is the project workflow default; it does not alter a scanner CLI default or authorize a new general scan framework.

1. **Primary structural pass (Technique E):** use the existing `tools/sh7058_cross_rom_scanner.py` and its current pinned SH7058 helper/table extraction. WO90368 measured 1.5444 s on the pinned F501 image, recovering 34/34 helpers and 293 tables (289/374 V22 roots). Treat its misses—especially 1D scalars and indirect/conditional pointers—as expected boundaries, not a reason to expand it into a whole-ROM CFG sweep.
2. **Prepared cross-ROM lookup (Technique A):** reuse `EVIDENCE/MR18_MR20_V22_LINKED_CFG_CONTEXT_V1.tsv` and the existing same-architecture family indexes. WO90368 measured a 0.0918 s warm lookup and 245/374 root relationships across nine SH7058 siblings, including 166 MR20 relocations. Keep code/table evidence lineage shared with Technique E explicit; do not count the two as independent corroboration.
3. **Cached consumer evidence (Technique B):** reuse the closed WO90355–WO90357 and WO90366 traces. Extend only the named function/consumer slices needed for indirect placements, conditional pointers, or unresolved role/axis edges. Do not repeat completed traces.
4. **Bounded constant follow-up (Technique C):** inspect literal/immediate values only inside proven consumer functions or narrow address windows. Keep scalar roles distinct from firmware constants and runtime values. The 202-row WO90364 audit had 157 non-calibration/noise rows (77.7%); do not make that unfiltered candidate list a default promotion source.
5. **NCFC/fingerprint use:** apply the existing Nissan template library, full-geometry and XML crosswalk partitions to fast-path candidates and bounded target-local residuals. This policy does not cancel WO90351's near-match/expected-set integration; it prevents that work from depending on an unconditional 900-second pattern-first scan. Preserve each corpus partition and source dependency separately.
6. **Targeted escalation only:** use `context_aware_scantool.py` pattern-first/hybrid-CFG or deeper manual tracing only for a named unresolved target—such as indirect `0x10AA4` / `0x09DAE`, disputed axis binding, or specific 2D/3D objects. Apply the `no_address_or_extent_linkage` guard. The WO90368 live attempt exceeded 900 s and pattern-first binding decisions were 94.6% ambiguous/abstained; neither is the default gate.

**Boundaries:** vector discovery, structural associations, target consumer binding, units/scalings and tunability are separate results. Shape-only, donor-only or proximity-only candidates remain provisional. The fast path does not itself prove physical semantics or precision; no independent negative set means precision remains unmeasured. Keep diagnostic DTC evidence separate from normal-control calibration coverage.

**WO90368 source:** `EVIDENCE/WO90368_FAST_PATH_SUFFICIENCY_REPORT.md`, `EVIDENCE/WO90368_TECHNIQUE_ATTRIBUTION.tsv`, and `EVIDENCE/WO90368_SCAN_MANIFEST.json`. The reported ~1.65 s warm cost excludes one-time corpus preparation and any manual trace authoring; report those separately.

## WO90368 → V23 anchor reconciliation (2026-12-21)

The fast-path benchmark's 26 normal-control anchors have been compared against the current WO90358 V23 staging preview. The machine-readable 32-row reconciliation is `EVIDENCE/WO90368_V23_STAGING_RECONCILIATION_V1.tsv`; interpretation and limitations are in the companion Markdown report.

- 23/26 selected normal-control anchors have exact object storage-address entries in the existing preview.
- The two unresolved injector battery-formula operands `0x08578` / `0x08E64` remain provisional and excluded from XML; `0x08F09` remains a non-object pointer/base operand pending extent proof.
- The two DTC examples remain outside normal-control calibration; negative/audit controls remain unpromoted.
- This is a bounded membership reconciliation, not overall discovery recall/precision or proof of 26 independent fast-path discoveries.
- No V23 rebuild or XML edit was required; the existing preview hash is unchanged.

See also `CONTROL/WO90358.md` and `EVIDENCE/WO90368_V23_STAGING_RECONCILIATION_V1.md`.


## Nissan servo PI-family label promotion — 2026-12-29

Seven provisional Nissan donor-family scalar labels were added to the canonical V23 XML under the R208.6.SERVO_1_2_2 architecture:

- `0x0906E` `mINTMAXRV`
- `0x09070` `mINTMINLV`
- `0x09074` `mINTMINRV`
- `0x094AC` `mINTEGLV`
- `0x094AE` `mINTEGRV`
- `0x09657` `mPROPGLV`
- `0x09659` `mPROPGRV`

The donor identities are retained as `[P]` labels unless direct target evidence excludes them. The observed alternate/overlapping runtime uses at `0x0906E`, `0x09070`, and `0x09074`, the threshold-comparison path for `0x094AC/`0x094AE`, and the bounded-reader/alignment caveats for `0x09657/`0x09659` are recorded in each description and in `EVIDENCE/EL19A_NISSAN_SERVO_PI_FAMILY_LABEL_PROMOTION_V1_2026-12-29.md`. All seven retain raw display scaling; donor COMPU_METHOD conversions are not applied. Target ROM payloads are unchanged.

The current V23 XML is now 689,226 bytes with 499 root tables / 462 child axes (330 2D, 66 3D, 103 1D); blob SHA-1 `356b314756b8c8f862dd3440910bf0d11ad41a73`. The checked-in XDF/export remains stale relative to V23 XML, as already recorded above; no XDF regeneration or release validation is claimed.
