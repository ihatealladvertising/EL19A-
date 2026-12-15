# EL19A Axis Completion — Dedicated Workstream Plan

**Status:** USER-DIRECTED — ACTIVE PROGRAMME WORKSTREAM  
**Effective:** 2026-11-29  
**Target:** Nissan EL19A / MR18DE MT / SH7058 / FID `8CMCKRN5`  
**Target ROM:** `VERSA f501.bin` · 1,048,576 bytes · MD5 `46991697c502052752a2cabcb84c9e27` · SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Operational authority:** `CONTROL/active_work_orders.md`  
**Work-order ownership:** ChatGPT — coordinator/integrator, outside Worker 1/2/3 lanes

## Release-gate clarification — effective immediately (amended 2026-12-05)

This axis-completion workstream improves physical interpretation and practical tuneability; it is **not an all-or-nothing prerequisite for publishing the EL19A definition**. Structurally established maps and curves may be included in rolling definition releases with raw values, raw query axes or explicitly labelled sample indices while remaining semantic work continues. Furthermore, per `CONTROL/DEFINITION_PROGRESS_POLICY.md` **§9 (2026-12-05)**:
- **1-hop RAM snapshot-alias & shift propagation (`sub_20DCE`)** (`FFFF85C4->859C`, `FFFF8534->84D4`, `FFFF84A4->849A` + `×1`/`×4`/`×16` helper shifts) establishes target RPM, Absolute Load, and Temperature axes across dependent tables without repeating per-table upstream traces.
- Convergent **same-architecture SH7058** axis evidence (`23710-EE310` with `105` exact+axes, `23710-8W83B`, `23710-EL13A`, `CF48D`, V6/Juke A2Ls) should be promoted under `[SH7058-CONSENSUS]` / `[P]` rather than stripped to `Axis_Raw`. Cross-arch M4R Pearson shape-only matches (`0/44` declared axes) must **not** be transferred.

## 1. Decision and independence

Run EL19A Axis Completion as a dedicated calibration-evidence workstream, independent of the generic SH705x tool-development queue. It is a direct support track for the usable EL19A definition. It does not wait for generic toolkit implementation and does not consume, reorder, reassign or add dependencies to Worker 1, Worker 2 or Worker 3 FIFO queues.

The programme is four sequential, bounded coordinator-owned work orders:

| Order | Work order | Deliverable |
|---:|---|---|
| 1 | [WO70078](WO70078.md) | Complete map X/Y axis structural register |
| 2 | [WO70079](WO70079.md) | Map reader/query-domain and supported physical-domain register |
| 3 | [WO70080](WO70080.md) | Exact 185 deferred one-axis curve roster, raw storage and axis register |
| 4 | [WO70081](WO70081.md) | Curve reader/query-domain and supported physical-domain register |

They are deliberately not assigned to the generic worker lanes. Their state and dependencies are recorded in the coordinator-owned section of the live work-order register.

## 2. Required outcome

The workstream must reconcile every target-supported EL19A map and complete the axis/query evidence for the deferred 185 one-axis curves. An object is not considered axis-complete merely because an XML child axis exists, a donor XML has a matching name, or an index placeholder has been supplied.

For each map X and Y, the evidence record must establish, or explicitly leave unresolved:

- Axis role and relationship to the map: X/column, Y/row, inline index, implicit helper grid, dynamic query, shared vector, reciprocal/linked storage or no independent axis.
- ROM effective address where a ROM-backed vector exists; address space and translation provenance must remain explicit. An inline or synthetic axis must not be assigned a fictitious ROM address.
- Storage element width, signedness where applicable, byte order, point count, exact byte extent and raw values from the pinned target ROM. For one-byte vectors, byte order is not applicable rather than assumed.
- Stored ordering and orientation: ascending, descending, repeated/non-monotonic, constant, inline row/column order, reader argument order, or unresolved. Preserve the exact stored sequence; do not sort it.
- Sharing and coupling: all map consumers of an axis vector, reused axis addresses, duplicate declarations, reciprocal data/axis use, and any edit-coupled relationship.
- Structural and semantic confidence as separate fields, with exact source paths, blob hashes, ROM SHA, reader PCs and Findings/WO references.

For each unresolved map and curve, trace enough of the target reader path to classify the query source as one of:
1. Direct ROM-axis lookup.
2. Transformed RAM value (including source RAM address, width/signedness and each supported transform).
3. Timer/capture-derived input (preserve timer lineage and any unresolved clock/prescaler conversion).
4. Inline or explicit sample index.
5. Implicit/fixed helper grid with its exact raw query scale and end/clamp behavior.
6. Other/ambiguous, with the exact stop boundary recorded.

Only publish physical axis labels, engineering units or conversions when the target-side arithmetic supports them. If not, retain raw values and an honestly labelled raw/index/query domain. A reader's dynamic query must not be replaced with a plausible donor breakpoint vector.

## 3. Evidence hierarchy and donor use (amended 2026-12-05)

**Target ROM, `sub_20DCE` snapshot-bank proofs, and SH7058-native structural consensus govern working XML axes.** Once a target bank producer (such as OBD PID `0x0C` RPM at `FFFF85DA -> FFFF85B2/A9/A4`, OBD `0x43` Load at `FFFF84A4 -> FFFF849A`, or AN27/AN31 NTC channels in `FFFF8534 -> FFFF84D4`) is verified, every map/curve indexing that mirrored struct inherits that physical axis domain scaled by its reader helper shift (`×1`, `×4`, `×16`).

For tables without a direct OBD/Consult sink trace yet, **same-architecture SH7058** donors (`CF48D`, `23710-EE310`, `23710-8W83B`, `23710-EL13A`, V6 `64811000p2_m.a2l`, Juke `RFCC_2XHK19BDF1.a2l`) may supply working `[SH7058-CONSENSUS]` / `[P]` axis labels and scalings when payload/bracket/geometry and target caller arithmetic agree without contradiction (`is_target_proof=False` retained in metadata). Cross-architecture Renault/M4R shape-only matches must stay isolated and never overwrite SH7058 axes.

## 4. Inputs and frozen boundaries

Use these as pinned starting sources and refresh their current hashes before execution:

- Target image: the Library `VERSA f501.bin` copies. Two copies were independently materialized and compared on 2026-11-29; both are 1,048,576 bytes, byte-identical, MD5 `46991697c502052752a2cabcb84c9e27`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Canonical numeric structure source: `EVIDENCE/EL19A_CALIBRATION_ADDRESS_REGISTER/EL19A_CALIBRATION_ADDRESS_REGISTER_v1.json` (blob `7365d97fe1504902c55ced4bc8cb5f7dd8468c82`), with its README (blob `ff97111fcd034db21dca48ff15c96eddeafe240f`) and row-level source crosswalk. Register v1 is frozen; publish additive workstream outputs, never edit v1 in place.
- Current user-facing definition: `CALIBRATIONS/EL19A_1.0.xml` (blob `cd84845a8c8faab360cdd5ea84e8e5a9d43345db`) and `CALIBRATIONS/EL19A_1.0_manifest.md` (blob `9e9d24f8e1cf8bcf50352b140a1dd0ca8ead4678`). An older Library copy of `EL19A_1.0.xml` is stale; use current GitHub `main`, not that copy.
- Scope sources: `CALIBRATIONS/RELEASE1_SCOPE_MATRIX_R1.csv` (blob `6277072508d5c01be3536147be00c4a64f679854`), `CALIBRATIONS/RELEASE1_SCOPE_MATRIX.csv`, and `CALIBRATIONS/discovered_tables_catalog.csv` (blob `e8ee9f257e4cd114624cfc26dd08caecccdd59f7`). The 179-row catalogue is discovery staging, not a complete inventory; its `Reader-Verified` label must not be mistaken for full query/semantic verification.
- Structural readiness: `EVIDENCE/WO70031_EL19A_STRUCTURAL_READINESS.tsv` (blob `48466f4f1573f1eb227fe8d14e2665b502c24eed`), plus `CONTROL/WO70031.md`, `CONTROL/WO70051.md`, `CONTROL/WO70053.md`, `CONTROL/WO70054.md`, `CONTROL/WO65323.md` and `CONTROL/WO65324.md`.
- Current semantic authority: `FINDINGS/INDEX.md` (refresh current blob before each reconciliation), plus its linked FND/REC records. In particular reuse the existing map/axis records and prior negative boundaries; do not redo completed reader traces without a specific contradiction or a missing axis/query fact.
- Reader resources: the exact pinned EL19A annotated listing, current per-call/candidate exports, existing `EVIDENCE/READER_TRACE_V0_1/` files, RAM/ROM access indices and the specific caller/helper reports cited by each candidate. Verify each resource identity and capability before relying on it.
- Targeted donor resources: WO70017's metadata corpus, WO70026's conservation output, WO70049's XML payload crosswalk, CF48D, CF49A and V6 sources cited in the current manifest. Use only specific comparisons that answer an EL19A axis or query question.

## 5. Curve denominator and scope rule

The current 1.0 manifest says **185 one-axis curves remain deferred** from the original 189-entry one-axis set, while four ETC schedules are represented in the current definition. WO70080 must independently reproduce the exact 185-address membership from the original Release 1/scope/XML sources and reconcile the four ETC schedules. Do not assume the denominator solely from subtracting four from 189. Preserve duplicate declarations, aliases, overlays, linked curve/axis objects, excluded entries and source-only records as separate classifications.

The completed scalar/limiter sweep `0x7800–0x9B00` (WO65090) is a no-repeat boundary. This workstream is for one-axis calibration curves and their breakpoints/query domains, not a rerun of the scalar sweep. Any other one-axis candidates outside the exact 185 roster must be reported separately as additional candidates, not silently folded into the 185.

## 6. Phases and acceptance gates

### Phase A — Map axis reconciliation (WO70078)

Reconcile all structurally supported target multidimensional map candidates, not only the maps currently displayed in XML. Include current definition maps, map candidates in the canonical address register and Findings supplements. Keep structural holds, definition-only/source-only rows and overlaps visible but distinctly classified. For each object, publish both X and Y axis states, raw ROM-backed axis bytes and complete sharing/relationship links. Existing 1.0 static index axes must be classified as presentation/index constructs, not target ROM vectors.

**Exit:** every known target map has a row for each dimension with either a fully verified structural axis record or a specific unresolved reason; exact target raw values are recorded for each ROM-backed axis; all shared axes and orientation disagreements are explicit.

### Phase B — Map query and physical-domain completion (WO70079)

For every map left unresolved after Phase A, trace the actual caller-to-reader contract. Determine which query feeds X and Y, transformations, units where support exists, bounds, interpolation/search and clamp behavior, result staging and the first meaningful consumer where it discriminates the axis/domain. Reuse existing closed traces; trace only the unresolved boundary. Record whether the input is a direct ROM axis, transformed RAM, timer-derived, inline index or implicit/fixed grid. If timer frequency cannot be converted without an unproven clock/prescaler, preserve timer-domain raw values.

**Exit:** no map query/axis domain remains silently guessed. Every map is either target-domain established, raw/index-domain established, or explicitly unresolved with a bounded stop explanation. Physical units/conversions appear only where supported by target arithmetic.

### Phase C — Deferred 185-curve structure and axis completion (WO70080)

Reproduce the exact deferred 185-curve roster from source crosswalks. For every member, verify raw data extent, element width, signedness, byte order, count, raw values and either its ROM-backed breakpoint vector or an explicit implicit/fixed/dynamic/indexed query classification. Record shared/linked axis vectors and curve-to-curve coupling. Resolve any source-membership conflict before analysis; do not quietly drop a candidate to force the count.

**Exit:** exactly 185 roster entries reconcile to the current release boundary, with all four ETC schedules separately accounted for. Each curve has a verified data structure and a classified axis/query state; unresolved axis payload/domain is explicit, never omitted.

### Phase D — Deferred 185-curve reader/query and physical-domain completion (WO70081)

Trace unresolved curve readers in batches grouped by helper and caller family. Reconstruct each query source and supported transform, lookup grid, endpoint/clamp behavior and first consumer only as needed to identify the actual domain. Reuse existing evidence and prior negative results. Apply targeted CF48D/CF49A/V6 comparisons only to direct EL19A questions and preserve donor evidence typing.

**Exit:** all 185 curves have either a supported physical domain/conversion, a supported raw/index/timer/RAM-query domain or a precise unresolved boundary. No donor-derived physical breakpoints are passed off as target fact.

**Status: COMPLETE — WO70081 closed 2026-11-30.** The 286-row reader/query register covers all 185 deferred addresses, with separate call variants and explicit unresolved boundaries. Physical units remain unpromoted where target arithmetic does not prove them; FND-000035 / REC-000037 preserve the correction that strict-export source-only membership is not equivalent to absence of target bytes or reader evidence.

## 7. Canonical output contracts

The workstream outputs are additive evidence artefacts; the address register v1 and existing XML/build baselines stay immutable.

- `EVIDENCE/EL19A_AXIS_COMPLETION/map_axis_register_v1.tsv` — one row per map × axis dimension, including source object/address, X/Y role, ROM-axis address or axis kind, width, signedness, count, byte order, exact extent, raw values or raw-values sidecar reference, stored order/orientation, shared-axis group, linked object set, data/query relationship, target ROM SHA, evidence paths/hashes, confidence and unresolved fields.
- `EVIDENCE/EL19A_AXIS_COMPLETION/map_reader_query_register_v1.tsv` — one row per map × query dimension and reader variant, including call PCs, helper/reader, caller confidence, query RAM/ROM address and width, source lineage, transforms, lookup contract, physical-domain status, supported scale/conversion, result/consumer boundary, evidence anchors and unresolved reason.
- `EVIDENCE/EL19A_AXIS_COMPLETION/deferred_185_curve_register_v1.tsv` — one row per exact deferred curve address, with membership provenance, data address/storage/extent/raw values, axis/query state, axis address/width/count/byte order/raw values, sharing links, reader status, source hashes and disposition.
- `EVIDENCE/EL19A_AXIS_COMPLETION/curve_reader_query_register_v1.tsv` — one row per curve × reader/query variant, with caller/helper, query lineage and transformations, fixed/implicit/ROM-axis contract, clamp/lookup mechanics, consumer boundary, physical-domain/conversion status and evidence anchors.
- `CONTROL/WO70078.md` through `CONTROL/WO70081.md` — full methods, input pins, scope, outputs, readback checks, findings disposition, confidence and bounded unresolved boundaries.

Each tabular record must retain raw observations as well as normalized fields. Where raw vectors are too long for a TSV cell, store them in a deterministic sidecar keyed by axis/data ID and record the sidecar hash. Do not sort raw values, silently collapse duplicate/shared vectors, select a winning orientation where calls disagree, or treat a missing trace as a negative result.

## 8. Prioritization and resource rules

- Complete map axis structure first; trace only missing reader/query evidence after that. This reduces duplicated work and makes every trace answer a specific axis question.
- Batch by helper, reader and shared-axis family rather than one work order per address.
- Reuse FND/REC, catalogues, closed WOs, per-call exports and trace artefacts. Each WO must record exact no-repeat boundaries.
- Use donor XML/A2L cross-references as leads only. A cross-reference should have a concrete target-side discriminator before it is promoted.
- Preserve worker lanes and the generic SH705x implementation queue. These four WOs are coordinator-owned and are not an input/dependency to generic toolkit WOs.
- Keep ROM/LST/A2L/XML, workbooks, existing calibration definitions and existing source indexes read-only. New output files and Findings/FND/REC/index changes are permitted only to the extent specified by the individual WO and the normal Findings disposition protocol. Do not edit current definitions as part of axis discovery.

## 9. Release relationship

Axis Completion is evidence production for the EL19A definition, not a demand that every physical axis be invented. Its output will allow the owner to choose, object by object, among physical axes/conversions where proven, raw/index/query displays where semantics remain unresolved, and hold/exclude where structural conflicts remain. Any later XML successor or release update must be separately scoped, reconciled against the then-current Findings index, and validated through its own build manifest. Axis Completion itself does not modify or publish a RomRaider XML.

---

**User-directed priority:** maps first (all X/Y axes), reader/query tracing second, evidence-supported physical-domain recovery third, then the complete deferred 185 one-axis curve set using the same method. Donor definitions are targeted cross-checks, never substitutes for EL19A evidence.
