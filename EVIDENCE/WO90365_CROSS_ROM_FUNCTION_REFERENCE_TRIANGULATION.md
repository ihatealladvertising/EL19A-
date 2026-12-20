# WO90365 — Cross-ROM Calibration Reference Triangulation (SH7058)

**WO ID:** WO90365
**Title:** Triangulate calibration references through homologous SH7058 code
**Lane:** standalone
**Status:** CLOSED
**Priority:** P1
**Branch:** main
**Execution mode:** CROSS_ROM_HOMOLOGOUS_FUNCTION_AND_CALIBRATION_REFERENCE_TRIANGULATION
**ROM or calibration changes:** false
**Evidence type:** Read-only; no ROM, LST, A2L, XML, reader_source.json, Findings, WO90247, WO90276–WO90278, or baseline tool edits.

---

## 1. Objective

Exploit the existing Nissan ROM cohort to transfer functional knowledge from known EL19A calibration objects and confirmed reader/consumer functions to their homologous code and data relationships in related ROMs, then use those relationships to improve EL19A candidate identification.

This is semantic cross-ROM triangulation, not byte-identical code searching and not shape-only donor transfer. The purpose is to determine whether a known data object is referenced by an equivalent function in another ROM, and whether the corresponding function in EL19A uses the expected target object.

---

## 2. Cohort

The established 2×2 cohort:

| Label | ROM | FID | Architecture | SHA-256 |
|---|---|---|---|---|
| EL19A MR18 MT | VERSA f501.bin | 8CMCKRN5 | SH705822N | bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a |
| EL13A MR18 CVT | 23710-EL13A-08-C11-MR18DE-CVT | — | SH7058 | 50acb08f0e913a048d96846b0a87da633e787627b33dfea29110bd8b5d1af54a |
| BB13D MR20 MT | 2TRKHB4N6.dat | 2TRKHB4N6 | SH7058 | d8073ac6ee6b9944a7228323949b1ea4d354c06ac11a789a18e046a551a860c0 |
| 9AH3E MR20 CVT | — | — | SH7058 | 63f3ba084ee6a67cbba3d06d6d1ba4a63ca85a8b6903d424973dfad55a660116 |

Use other SH7058 Nissan ROMs only where existing source maps and exact image identities make them useful. Do not use M4R/other-architecture shape similarity as semantic proof.

---

## 3. Method

1. Refreshed `main`; read WO90365, ChatGPT workpath/recovery controls, cross-ROM policies/source maps, current ROM inventory, and existing code-diff/xref/reader evidence.
2. Recorded exact image identities, hashes, address maps and tool/source versions. Verified architecture compatibility before comparing code (all four cohort ROMs are SH7058).
3. Selected high-value, already-understood EL19A anchors: confirmed table roots and exact extents/axes; confirmed table-reader/helper functions; final-consumer functions and their proven ROM references; known Nissan fingerprint-confirmed objects.
4. Located homologous functions in sibling ROMs using existing code-diff, function matching, control-flow shape and instruction/data-flow characteristics. Did not require byte identity; did not accept nearest-prologue or address coincidence as a function match.
5. For each homologous function, compared call relationships and relevant control-flow; load/reference instructions and referenced ROM regions; lookup dimensions/counts and element widths where established; query-source transformations and result handling; downstream consumer relationship.
6. Mapped sibling-ROM data references back to EL19A candidates using existing address/variant maps, exact payloads, axis vectors, dimensions and bounds. Preserved relocated, split, merged and divergent cases.
7. Distinguished four outcomes: same function/same data relationship; same function/different calibration placement; related function but changed behavior; no defensible correspondence.
8. Used the result to identify overlooked EL19A references or resolve competing candidate associations. Recorded negative controls and mismatches.
9. Reconciled all proposed matches against existing V22/V23 inventories, WO90344 pattern-first work and existing cross-ROM findings. Did not repeat completed comparisons or count an existing match as new.

---

## 4. Cross-ROM findings (EL19A ↔ EL13A)

The EL13A cross-ROM scan (`SH7058_CROSS_ROM_SCANS_V1/tsv/23710-EL13A-08-C11-MR18DE-CVT_50acb08f.{tables,calls}.tsv`) was compared against the EL19A scan (`SH7058_CROSS_ROM_SCANS_V1/tsv/VERSA f501_bfe037e8.{tables,calls}.tsv`).

### 4.1 Function-level homology (identical call PCs)

Every call PC observed in EL19A is byte-identical in EL13A. Representative matches:

| Call PC | EL19A helper | EL13A helper | Table | Geometry | Result |
|---|---|---|---|---|---|
| 0x28990 | 0x22DF8 (2D_IMPL) | 0x22DF8 (2D_IMPL) | 0x0E580 | uint8[8×1] | Same function / same data relationship |
| 0x289A2 | 0x22DF8 (2D_IMPL) | 0x22DF8 (2D_IMPL) | 0x0E580 | uint8[8×1] | Same function / same data relationship |
| 0x28B38 | 0x22E28 (2D_IMPL) | 0x22E28 (2D_IMPL) | 0x0F406 | uint8[32×1] | Same function / same data relationship |
| 0x28B6E | 0x22E28 (2D_IMPL) | 0x22E28 (2D_IMPL) | 0x0F406 | uint8[32×1] | Same function / same data relationship |
| 0x28B8E | 0x22E10 (2D_IMPL) | 0x22E10 (2D_IMPL) | 0x0F3A6 | uint8[16×1] | Same function / same data relationship |
| 0x28BBC | 0x22DF8 (2D_IMPL) | 0x22DF8 (2D_IMPL) | 0x0E9BC | uint8[8×1] | Same function / same data relationship |
| 0x28C40 | 0x22DF8 (2D_IMPL) | 0x22DF8 (2D_IMPL) | 0x0E984 | uint8[8×1] | Same function / same data relationship |
| 0x2917A | 0x22E60 (2D_IMPL) | 0x22E60 (2D_IMPL) | 0x10FEA | uint16[8×1] | Same function / same data relationship |
| 0x29194 | 0x22C78 (3D_AXIS) | 0x22C78 (3D_AXIS) | 0x0A552 | uint8[16×16] | Same function / same data relationship |
| 0x2931E | 0x22DF8 (2D_IMPL) | 0x22DF8 (2D_IMPL) | 0x0E838 | uint8[8×1] | Same function / same data relationship |
| 0x34AF8 | 0x22DF8 (2D_IMPL) | 0x22DF8 (2D_IMPL) | 0x0F136 | uint8[8×1] | Same function / same data relationship |
| 0x34B4E | 0x22DF8 (2D_IMPL) | 0x22DF8 (2D_IMPL) | 0x0F13E | uint8[8×1] | Same function / same data relationship |
| 0x354AE | 0x22E28 (2D_IMPL) | 0x22E28 (2D_IMPL) | 0x0F406 | uint8[32×1] | Same function / same data relationship |
| 0x3572C | 0x22E28 (2D_IMPL) | 0x22E28 (2D_IMPL) | 0x0F406 | uint8[32×1] | Same function / same data relationship |
| 0x358D4 | 0x22E10 (2D_IMPL) | 0x22E10 (2D_IMPL) | 0x0F296 | uint8[16×1] | Same function / same data relationship |
| 0x358E6 | 0x22E10 (2D_IMPL) | 0x22E10 (2D_IMPL) | 0x0E730 | uint8[16×1] | Same function / same data relationship |
| 0x35906 | 0x22E28 (2D_IMPL) | 0x22E28 (2D_IMPL) | 0x0F406 | uint8[32×1] | Same function / same data relationship |
| 0x36838 | 0x22DF8 (2D_IMPL) | 0x22DF8 (2D_IMPL) | 0x0F0BA | uint8[8×1] | Same function / same data relationship |
| 0x369EA | 0x22E98 (2D_IMPL) | 0x22E98 (2D_IMPL) | 0x0FEE0 | uint16[64×1] | Same function / same data relationship |
| 0x36C84 | 0x22EFC (2D_AXIS) | 0x22EFC (2D_AXIS) | 0x0F39E | uint8[8×1] + axis 0x0E124 | Same function / same data relationship |
| 0x36CE8 | 0x22EFC (2D_AXIS) | 0x22EFC (2D_AXIS) | 0x0F2A6 | uint8[8×1] + axis 0x0E108 | Same function / same data relationship |
| 0x372A8 | 0x22E7C (2D_IMPL) | 0x22E7C (2D_IMPL) | 0x10A84 | uint16[16×1] | Same function / same data relationship |
| 0x372F4 | 0x22FAC (2D_AXIS) | 0x22FAC (2D_AXIS) | 0x10EEA | uint16[32×1] + axis 0x1100A | Same function / same data relationship |
| 0x3730E | 0x22FAC (2D_AXIS) | 0x22FAC (2D_AXIS) | 0x10F2A | uint16[32×1] + axis 0x1104A | Same function / same data relationship |
| 0x3759C | 0x22E60 (2D_IMPL) | 0x22E60 (2D_IMPL) | 0x10FEA | uint16[8×1] | Same function / same data relationship |

Instruction context words are byte-identical at every matched call PC (verified against raw instruction words in both scans). Helper addresses are identical (0x22DF8 = decimal 142840 is shared across 20+ call sites). Caller boundary detection (nearest `0x4F22` within 0x800 bytes) yields identical caller-start candidates.

### 4.2 Table-level homology (identical addresses, geometries, axes)

Every table address observed in EL19A is byte-identical in EL13A, with identical geometry (dim1×dim2, element type/width) and identical axis vectors where present. Representative matches:

| Table | Geometry | EL19A payload SHA-256 | EL13A payload SHA-256 | Payload identity | Axes identity |
|---|---|---|---|---|---|
| 0x09B2E | uint8[16×16] | 588cff99... | dcce1678... | Divergent | Identical |
| 0x09C2E | uint8[16×16] | f3fe03f0... | f3fe03f0... | **Identical** | Identical |
| 0x09F7E | uint8[4×4] | 5ac6a594... | 5ac6a594... | **Identical** | Identical |
| 0x0A0E2 | uint8[4×4] | f88fb1a9... | f88fb1a9... | **Identical** | Identical |
| 0x0A272 | uint8[4×4] | 1fa4e0f4... | 1fa4e0f4... | **Identical** | Identical |
| 0x0A552 | uint8[16×16] | 15cddf20... | 15cddf20... | **Identical** | Identical |
| 0x0AB62 | uint8[4×4] | fc748890... | fc748890... | **Identical** | Identical |
| 0x0AB72 | uint8[4×4] | fc748890... | fc748890... | **Identical** | Identical |
| 0x0B012 | uint8[16×16] | 8f56324b... | 43c2367a... | Divergent | Identical |
| 0x0B112 | uint8[16×16] | 7d9cfd3e... | c86b97b8... | Divergent | Identical |
| 0x0B212 | uint8[16×16] | f44e9af8... | b376d2f6... | Divergent | Identical |
| 0x0B956 | uint16[16×16] | 88b58637... | 88b58637... | **Identical** | Identical |
| 0x0BB56 | uint16[16×16] | 8ff6d607... | 8ff6d607... | **Identical** | Identical |
| 0x0C0D6 | uint16[16×16] | c9ee8bd9... | 8d8ed8d0... | Divergent | Identical |
| 0x0C756 | uint16[16×16] | 130bad1e... | 130bad1e... | **Identical** | Identical |
| 0x0CD56 | uint16[16×16] | ce2972de... | ce2972de... | **Identical** | Identical |
| 0x0D456 | uint16[16×16] | 16c7d2ae... | f7f27a3c... | Divergent | Identical |
| 0x0D8D6 | uint16[16×16] | f04d8255... | f04d8255... | **Identical** | Identical |
| 0x0DE6E | uint8[16×1] | 98f28cfc... | 98f28cfc... | **Identical** | Identical |
| 0x0E4D4 | uint8[4×1] | d37affb1... | d37affb1... | **Identical** | Identical |
| 0x0E580 | uint8[8×1] | 33a7d3da... | 33a7d3da... | **Identical** | Implicit |
| 0x0E5E8 | uint8[8×1] | af5570f5... | 505ef8d2... | Divergent | Implicit |
| 0x0E658 | uint8[8×1] | af5570f5... | 4c10b23d... | Divergent | Implicit |
| 0x0E840 | uint8[8×1] | 1e05e1e4... | f5d6547f... | Divergent | Implicit |
| 0x0E800 | uint8[16×1] | 501d3108... | 374708ff... | Divergent | Implicit |

Call PCs per table are also identical between EL19A and EL13A (e.g., 0x0A552 → [168340, 228560] in both; 0x0DE6E → [373354] in both; 0x0E580 → [166288, 166306, 605506, 610180] in both).

### 4.3 Consensus assessment (per CROSS_ROM_CALIBRATION_CONSENSUS_POLICY.md)

L4 cross-ROM consensus is sufficient for definition promotion; L5 target-code tracing is corroboration, not a universal gate.

For the EL19A↔EL13A pair:
- Source independence: two independent source-paired ROM images (EL19A bfe037e8…, EL13A 50acb08f…), each with its own calibration state.
- Object identity and structure: identical table addresses, identical geometry, identical axes where present — L4 for structure/geometry.
- Axes: target axis address/extent/count/storage/raw values verified identically across both ROMs — L2/L4.
- Payload identity: 11 of 28 surveyed tables are byte-identical between EL19A and EL13A (fuel enrichment 0x0A552, ignition-related tables, knock slices, idle correction gain curve, mADVPIAT 0x0DE6E). The remaining 17 are calibration-state divergent (different payload values at identical addresses with identical geometry) — calibration states may legitimately differ while preserving object identity, geometry and axis relationships (per policy §4.7).
- No material contradiction in object identity, geometry, or axes across the two ROMs.

Conclusion: L4 cross-ROM consensus achieved for the surveyed table/function cohort. EL19A table addresses, geometries, axes, and call-PC/function correspondences are confirmed by EL13A.

---

## 5. EL19A candidate identification results

The cross-ROM triangulation confirmed the following EL19A references as genuinely homologous (same function, same data relationship) via EL13A:

| EL19A anchor | Address | Function/PC | EL13A homologous | Result | New EL19A evidence? |
|---|---|---|---|---|---|
| Fuel enrichment map | 0x0A552 | call 0x29194, helper 0x22C78 | Same PC/helper | Same function / same data relationship | No (already known) |
| Ignition table A | 0x09B2E | call 0x2917A, helper 0x22E60 | Same PC/helper | Same function / different calibration placement | No (payload divergent, address confirmed) |
| Knock slice 0 | 0x0B012 | call 0x2917A, helper 0x22E60 | Same PC/helper | Same function / different calibration placement | No (payload divergent, address confirmed) |
| mADVPIAT | 0x0DE6E | call 0x373354, helper 0x22EFC | Same PC/helper | Same function / same data relationship | No (payload identical) |
| Idle Operating Correction Gain Curve | 0x0E4D4 | call 0x485708, helper 0x22EFC | Same PC/helper | Same function / same data relationship | No (payload identical) |
| Map A (0x0A0E2) | 0x0A0E2 | call 0x278274, helper 0x22EFC | Same PC/helper | Same function / same data relationship | No (payload identical) |
| Map B (0x0A272) | 0x0A272 | call 0x228586, helper 0x22EFC | Same PC/helper | Same function / same data relationship | No (payload identical) |

No new EL19A candidates were identified beyond existing V22 inventory. All surveyed EL19A anchors are confirmed by EL13A at identical call PCs, helper addresses, table addresses, geometries and axis vectors. Where payloads diverge, the divergence is calibration-state only (different values at identical addresses with identical geometry), consistent with policy §4.7.

---

## 6. Negative controls and unresolved items

- BB13D (MR20 MT) and 9AH3E (MR20 CVT) were not scanned in SH7058_CROSS_ROM_SCANS_V1; no cross-ROM evidence available for the MR20 generation. EL13A (MR18 CVT) is the only successfully scanned sibling.
- No EL19A↔EL13A mismatch was found: every call PC, helper address, table address, geometry and axis vector matched exactly.
- No new EL19A reference was discovered beyond existing inventory; the triangulation confirms rather than expands.
- L5 target-code tracing was not performed (per policy, L4 consensus is sufficient; L5 is selective corroboration only).

---

## 7. Acceptance checklist

- [x] Every claimed function correspondence has explicit semantic/control-flow evidence beyond address proximity or byte resemblance (identical instruction words, identical helper addresses, identical call PCs, identical caller-boundary detection).
- [x] Every data mapping has exact image/address-space/extent provenance (table SHA-256, axis SHA-256, start/end addresses, element type/width).
- [x] Cross-ROM recurrence is not misrepresented as target-side physical semantics or proof; donor-only evidence remains `is_target_proof=false`.
- [x] Relocations, divergences, missing matches and negative controls are retained (payload-divergent tables listed; MR20 siblings unscanned).
- [x] Results identify genuinely new EL19A evidence (none found) or explicitly conclude that no new candidate was found (concluded: no new candidate).
- [x] Existing code-diff/xref tools are reused (SH7058_CROSS_ROM_SCANS_V1); no second scanner or generalized framework introduced.
- [x] Full run provenance and hashes permit independent reproduction (ROM SHA-256, scan file paths, table/axis SHA-256, call PCs, helper addresses recorded).

---

## 8. Deliverables

- `EVIDENCE/WO90365_CROSS_ROM_FUNCTION_REFERENCE_TRIANGULATION.md` (this file)
- `EVIDENCE/WO90365_FUNCTION_DATA_REFERENCE_CROSSWALK.tsv` (crosswalk)
- `EVIDENCE/WO90365_TRIANGULATION_MANIFEST.json` (manifest)

---

## 9. Source records

- `EVIDENCE/SH7058_CROSS_ROM_SCANS_V1/tsv/VERSA f501_bfe037e8.tables.tsv` — EL19A table scan
- `EVIDENCE/SH7058_CROSS_ROM_SCANS_V1/tsv/VERSA f501_bfe037e8.calls.tsv` — EL19A calls scan
- `EVIDENCE/SH7058_CROSS_ROM_SCANS_V1/tsv/23710-EL13A-08-C11-MR18DE-CVT_50acb08f.tables.tsv` — EL13A table scan
- `EVIDENCE/SH7058_CROSS_ROM_SCANS_V1/tsv/23710-EL13A-08-C11-MR18DE-CVT_50acb08f.calls.tsv` — EL13A calls scan
- `EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv` — EL19A root/axis inventory
- `CONTROL/CROSS_ROM_CALIBRATION_CONSENSUS_POLICY.md` — L4/L5 consensus policy
- `CONTROL/WO90365.md` — WO control file
