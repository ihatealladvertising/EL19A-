# WO90305 — M4R master-tree objects absent from V22: quarantine audit

**Status:** BOUNDED COMPLETE  
**Target ROM:** VERSA f501.bin / FID 8CMCKRN5 / SH705822N  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Target file Git blob SHA-1:** `3c0b1a261a13801ecd703ba05f8f4e88d8bb4267` (Git object ID, not a SHA-256)  
**V22 XML Git blob SHA-1:** `d7c58fb9d93cca479a307d8d269cdb73afec94c0`  
**M4R master-tree XML Git blob SHA-1:** `46fefc0b4c6d6eaf5b1556cff55b0eb46b67d769`  
**M4R coverage TSV Git blob SHA-1:** `b68507e8d0349518309bc74eae94cc527fc87495`  
**Scope:** Existing M4R master tree vs exact V22 root-address inventory; no M4R tree rebuild, no XML edits, no CF48D/V6 anchoring.

## Executive result

The reported 109 objects are reproduced exactly by comparing top-level storage addresses in the committed master-tree XML against top-level storage addresses in the actual V22 XML:

| Measurement | Count |
|---|---:|
| M4R master-tree roots | 441 |
| Actual V22 roots | 374 |
| Master-tree roots at an address also present in V22 | 332 |
| Of those, exact same root geometry/storage | 328 |
| Same address but geometry/storage mismatch | 4 |
| **Absent from V22 by root address** | **109** |

The 109 absent roots split exactly as reported: **12 3D, 52 2D, 45 1D**.

Important correction to the premise: these are 109 objects emitted in the M4R master-tree XML, but the coverage crosswalk contains an explicit `m4r_top_lead` / `donor_leads` value for only **one** of the 109. Therefore they are not 109 independent M4R symbol matches. The only explicit M4R lead in this absent set is `0x0DAB6`, a weak T5 hypothesis (`Cmp_n_prs_alco_ad_fac_down`) and it remains under structural hold. M4R names/units are not transferable to the other 108.

## 1. V22 membership and geometry

The comparison was performed on the actual committed XML bytes, using top-level `<table>` roots only and normalized numeric storage addresses. Nested axes were not counted as roots.

Of the 332 same-address objects:
- 328 have matching type, storage type, sizex and sizey.
- Four have geometry/storage representation discrepancies and must remain distinct:

| Address | M4R master tree | V22 |
|---|---|---|
| 0x0F316 | 2D U8, 4 points | 2D U8, 8 points |
| 0x0F322 | 2D U8, 4 points | 2D U8, 4 points with explicit sizex=1 |
| 0x11714 | 1D U16 scalar | 2D U16, 2 points |
| 0x09392 | 2D U16, sizey=7 | 2D U16, sizex=1, sizey=7 |

The 109-row quarantine register uses `ABSENT_BY_ROOT_ADDRESS`. It does not claim that address equality alone proves object identity or semantics.

## 2. Target-ROM extent and payload screening

The target ROM was read from the repository and decoded as a 1,048,576-byte image. Every one of the 109 declared extents is in bounds. Widths and byte order were taken from the master-tree XML; U16/S16 values were decoded big-endian and signed storage was sign-extended.

Measured across the 109:
- 45 are single-value 1D scalars. A one-value scalar is **not** classified as a flat table.
- 6 multi-element arrays are byte-for-byte constant in the target ROM.
- 7 multi-element arrays have exactly two distinct decoded element values and are flagged for low-diversity review.
- 49 multi-element arrays have more than two distinct decoded values and remain target-provisional candidates.
- 2 are preserved structural holds, irrespective of their non-flat payload.

### Six constant multi-element extents

| Address | Geometry | Target values |
|---|---|---|
| 0x0E5D0 | 8×1 U8 | all 0 |
| 0x0E5D8 | 8×1 U8 | all 0 |
| 0x0E5E0 | 8×1 U8 | all 0 |
| 0x0B002 | 4×4 U8 | all 0 |
| 0x0B7D6 | 8×8 U16 | all 0x8000 |
| 0x0F2AE | 4×1 U8 | all 30 |

These are payload observations only. They do not prove that the object is never read, non-tunable, or safe to delete. Consumer/control-flow evidence is still required for those conclusions.

### Seven low-diversity arrays

`0x099F0`, `0x09A1D`, `0x0ED44`, `0x0ED4C`, `0x0F3FE`, `0x0F6B2`, `0x0F7F2`.

Each has exactly two distinct decoded element values. Keep them as low-diversity review cases, not constants.

### Forty-five scalar singletons

All 45 are one-value 1D entries (50 RAW_STRUCTURAL roots include these scalar entries). Their values are recorded in the TSV, but single-value payloads cannot be classified as flat surfaces. Their writer/consumer and tunability remain separate questions.

## 3. Structural holds

- `0x0D8D6`: 16×16 U16, target payload is non-flat (149 distinct elements). Preserve its existing structural HOLD; it is not promoted by this audit.
- `0x0DAB6`: 16×1 U16, target payload has 10 distinct elements. Preserve its ROOT_ABSENT / structural review boundary. It is the only row in this 109-object set with an explicit M4R lead, and that lead is T5 weak/unresolved. It is not an M4R semantic confirmation.

## 4. Evidence-tier breakdown

The M4R coverage crosswalk classifies the 109 as:
- 58 `TARGET_PROVISIONAL`.
- 50 `RAW_STRUCTURAL`.
- 1 `DONOR_HYPOTHESIS`.

Payload and membership are separate dimensions. The target ROM scan can establish that a span exists, is in bounds and has a particular raw diversity; it cannot turn an M4R symbol into target semantics.

## 5. Ranked follow-up shortlist

This is a **target-side structural shortlist**, not a ranking of proven M4R semantic matches. It prioritizes multi-element, non-flat target-provisional objects by payload diversity and existing structural context:

1. `0X0A382` — P Temperature Compensation Table (Selected Default Bank 0A382) (3D, 64 bytes, 26 distinct elements).
2. `0X0B4A2` — P Signed 8x8 Direct-Indexed Surface (0B4A2) (3D, 128 bytes, 18 distinct elements).
3. `0X0B422` — P Signed 8x8 Direct-Indexed Surface (0B422) (3D, 128 bytes, 17 distinct elements).
4. `0X0DAD6` — P Engine Operating Correction Curve (0DAD6) (2D, 32 bytes, 16 distinct elements).
5. `0X0F092` — P Engine Operating Correction Curve (0F092) (2D, 16 bytes, 16 distinct elements).
6. `0X0B5A2` — P Signed 8x8 Direct-Indexed Surface (0B5A2) (3D, 128 bytes, 16 distinct elements).
7. `0X0B522` — P Signed 8x8 Direct-Indexed Surface (0B522) (3D, 128 bytes, 14 distinct elements).
8. `0X0EB40` — P Operating Correction Falling Curve S (EB40) (2D, 16 bytes, 13 distinct elements).
9. `0X0F2F2` — P Engine Operating Correction Curve (0F2F2) (2D, 16 bytes, 13 distinct elements).
10. `0X0ECDE` — P Idle Coolant Compensation Curve Slow Rise S (ECDE) (2D, 16 bytes, 13 distinct elements).
11. `0X0F36E` — P Idle Decay Rate Curve 4 S (F36E) (2D, 16 bytes, 11 distinct elements).
12. `0X0EA3C` — P Decay Curve B S (EA3C) (2D, 16 bytes, 11 distinct elements).
13. `0X0ECFE` — P Idle Coolant Compensation Curve Fall B S (ECFE) (2D, 16 bytes, 11 distinct elements).
14. `0X0F2B2` — P After-Start Correction vs Rotations S mTTNKAS (F2B2) (2D, 16 bytes, 10 distinct elements).
15. `0X0E510` — P Operating Correction Rising Curve S (E510) (2D, 16 bytes, 9 distinct elements).
16. `0X0DE5E` — P Coolant-Temperature Compensation Curve (0DE5E) (2D, 16 bytes, 9 distinct elements).
17. `0X0F34E` — P Idle Decay Rate Curve 2 S (F34E) (2D, 16 bytes, 9 distinct elements).
18. `0X0F35E` — P Idle Decay Rate Curve 3 S (F35E) (2D, 16 bytes, 9 distinct elements).
19. `0X0FEA0` — P Bounded Array 8x1 UINT16 (0FEA0) AX-001 (2D, 16 bytes, 8 distinct elements, SCALAR_ARRAY_COMPLETION).
20. `0X0FEB0` — P Bounded Array 8x1 UINT16 (0FEB0) AX-002 (2D, 16 bytes, 8 distinct elements, SCALAR_ARRAY_COMPLETION).

No physical label, unit, M4R symbol, or axis meaning is promoted by this ranking. The 45 scalar singletons should be followed through their writers/consumers as scalar candidates, not treated as 1D curves.

## 6. Exact-payload and geometry-only donor status

The committed `EL19A_M4R_master_tree_coverage.tsv` records object attributes, evidence tier, Findings references and donor lead text; it does not provide a per-row M4R source payload hash/byte vector for these 109. Consequently:
- **Exact M4R-to-target payload matches independently verified in this task: 0.**
- **Geometry-only M4R donor matches independently verified in this task: 0.**
- The 328 same-address/same-geometry objects elsewhere in the 441-root tree are address/geometry correspondence, not donor payload equivalence.
- The four same-address geometry conflicts are explicitly listed above.
- 109 absent rows remain quarantined from V22; 108 have no explicit M4R lead in the coverage crosswalk and one (0x0DAB6) has only a weak T5 hypothesis.

This is an evidence-availability boundary, not a claim that no exact donor payload exists elsewhere in the larger corpus.

## 7. Acceptance

- [x] Reproduced 441 master roots and 374 V22 roots from the actual XML files.
- [x] Reproduced 109 absent roots: 12 3D / 52 2D / 45 1D.
- [x] Reconciled 332 same-address roots: 328 geometry/storage matches and four explicit conflicts.
- [x] All 109 extents checked against the 1 MiB target ROM; zero out-of-bounds extents.
- [x] Constant/flat arrays, low-diversity arrays, scalar singletons, structural holds and target-provisional candidates separated.
- [x] M4R source identity kept distinct; only one explicit weak M4R lead exists in the 109.
- [x] No exact-payload or geometry-only donor match claimed without source payload evidence.
- [x] No M4R-only address imported into V22.
- [x] No XML, ROM, LST, A2L, scanner, Findings or M4R tree changes.

**Result:** WO90305 bounded quarantine objective satisfied. All 109 are accounted for; M4R semantics remain quarantined.
