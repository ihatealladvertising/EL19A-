# EL19A v16 coverage against the current 291-candidate scanner catalogue

**WO90079 — CLOSED.** Target ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`, FID `8CMCKRN5`, SH7058.

## Executive result

The current v16 XML contains 273 calibration objects. Numeric-address reconciliation finds 187 of 291 scanner candidates already represented and 104 absent. The WO70031 structural-readiness matrix classifies the 104 absent candidates as **102 READY_RAW_PROVISIONAL** and exactly two **HOLD_STRUCTURAL_CONFLICT**. All 102 ready additions are present in the previously strict-validated 289-object WO65324 preview.

The correct additive successor is therefore: preserve all 273 v16 objects (including 86 XML-only objects), add the 102 missing ready candidates from the validated preview, and keep `0x0D8D6` / `0x0DAB6` excluded. Expected v17 inventory: **375 unique calibration objects**.

## Pinned sources

| Source | Git blob |
|---|---|
| Current scanner catalogue | `615b85c6017338a249fbe5e8a7cae22426627c58` |
| v16 XML | `4af3438b98de20148c5d3df326a815ab98d593ab` |
| v16 manifest | `386afa7883592a01afb6fd967e9a7527c170b25c` |
| WO65324 strict preview XML | `b225c731e9e6dc3bbee4b719257d7f1921e22f74` |
| WO70031 structural-readiness matrix | `48466f4f1573f1eb227fe8d14e2665b502c24eed` |
| Stage 3 unified leads | `bb25afdf4582b4656b69052e845088f9af3fab8b` |
| 148-object donor audit | `aeebc7c0ce6c346da938dd9f3f320b1d7c5db76f` |
| WO70031 report | `2dee3d18fc4e44a03e44dccd5977b91815e6c3f9` |
| WO65324 report | `db52a3077052c6140dd1ccb82fea337325755f56` |
| Definition progress policy | `418d0b5d6b1a0001a0016ef8b4bc2704ade1469c` |

## Method

All hexadecimal addresses were parsed as integers, not compared as strings. The audit inventories category-bearing calibration objects separately from all XML table elements and storage-address declarations. It joins the current 291-candidate catalogue to v16, the strict preview, the 291 target-candidate readiness rows, Stage 3 leads and the 148-row donor audit. For v16 matches it compares storage type, dimensions and computed byte extent. Candidate and XML storage overlaps are checked separately. Donor evidence is retained only as corroboration.

## Counts

| Measure | Result |
|---|---:|
| Scanner candidates | 291 |
| Non-constant scanner candidates | 208 |
| Constant scanner candidates | 83 |
| v16 calibration-object declarations | 273 |
| v16 total XML table elements (including nested axes) | 585 |
| v16 unique storage addresses across table elements | 370 |
| Candidate addresses already in v16 | 187 |
| Candidate addresses absent from v16 | 104 |
| v16 objects with no matching scanner candidate | 86 |
| v16 match type/geometry/extent disagreements | 0 |
| Strict WO65324 preview objects | 289 |
| Preview objects already in v16 | 187 |
| Preview-only additions | 102 |
| Missing candidates present in preview | 102 |
| Missing candidates READY_RAW_PROVISIONAL | 102 |
| Missing candidates held | 2 |
| Added constant payloads | 76 |
| Added non-constant payloads | 26 |

All 187 present candidates match storage type, dimensions and declared extent exactly. The preview contains 289 unique target-candidate objects, no XML-only objects, and every one of the 102 v16-missing ready candidates. The 86 v16-only objects remain preserved.

## 102 additions eligible for v17

The exact additions are **70 `2D_IMPL`** objects and **32 `2D_AXIS`** objects with explicit axis1 link records. They comprise **76 constant +26 non-constant** target payloads. Constant-in-stock does not by itself make an object a structural hold; the governing policy and WO70031 matrix classify all 102 as RAW/PROVISIONAL ready.

**Non-constant missing addresses:** 0X0DE6E, 0X0E2ED, 0X0E434, 0X0E43C, 0X0E590, 0X0E8B0, 0X0E9E4, 0X0EB78, 0X0F536, 0X0F692, 0X0F952, 0X10266, 0X102FC, 0X1037C, 0X103AC, 0X1063C, 0X1064C, 0X1074C, 0X1075C, 0X10A34, 0X10AC4, 0X10CC2, 0X10FFA, 0X1108A, 0X12A4E, 0X12D18.

The older Stage 2 note `DEFER_CONSTANT_INDEX_STUB` for `0x10FFA` is retained in the TSV, but the newer target-byte-verified structural matrix marks it `READY_RAW_PROVISIONAL`; its unresolved role is not a structural defect. Stage 3 `HOLD_MISSING_AXIS_LOOKUP_CONVENTION` is semantic enrichment, not a structural hold. The donor geometry conflict reported for `0x1037C` is not transferred into target structural status: the matrix marks the EL19A object RAW/PROVISIONAL ready.

## Two structural holds — preserved

- `0x0D8D6`: 16×16 UWORD map, 512-byte extent.
- `0x0DAB6`: 16×1 UWORD curve, 32-byte extent.

Their intervals overlap by 32 bytes: `0x0DAB6–0x0DAD6` lies at the end of the `0x0D8D6–0x0DAD6` map extent. Both remain `HOLD_STRUCTURAL_CONFLICT`, and neither appears in the strict preview. No other candidate intervals overlap; the 102 additions do not overlap existing v16 storage ranges.

## Decision

Keep v16 immutable. Add the exact 102 READY_RAW_PROVISIONAL objects from the strict preview to v16, preserving all 273 current objects and their recent axis/display semantics. Do not add the two holds. Do not drop the 76 constant candidates solely because their stock payload is constant. Do not promote donor names, physical axes, units, conversions or control roles.

A separate workspace-intensive WO90080 is opened for a local worker to implement and strictly validate this exact merge. No XML changed in WO90079.

## Outputs

- `EL19A_v16_scanner_coverage_2026-12-05.tsv` — 291 address-level rows.
- This report — counts, method, evidence boundaries and exact additive-release decision.
