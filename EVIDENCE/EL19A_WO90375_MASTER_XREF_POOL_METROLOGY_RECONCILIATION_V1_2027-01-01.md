# WO90375 — Master Xref Pool metrology reconciliation for the AF72 / ADF2 / A452 group

**Date:** 2027-01-01  
**Disposition:** RECORD_ONLY — cross-reference reconciliation; no ROM, calibration, XML/XDF, axis, or hardware changes.  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058–SH705822N / 1 MiB  
**ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Pinned Stage-16 listing SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

## 1. Scope and authority

This pass compares the target-side traces for 0x0AF72, 0x0ADF2 and 0x0A452 against the repository's Master Xref Pool and its linked V23/M4R cell crosswalk. Target ROM/listing/reader evidence remains authoritative for EL19A behavior. Donor names, function hierarchy, axes, payload geometry and similarity scores remain source-specific leads; none independently proves target semantics.

The curated Target Metrology Register files are not a complete map-axis register:
- REFERENCE_POOL/target_metrology_register_v1.tsv has eight data rows.
- REFERENCE_POOL/target_metrology_register_v2.tsv has eleven data rows.
- Neither version has a direct entry for 0x0AF72, 0x0ADF2, 0x0A452, or their axes 0x0F4AE, 0x0F50A, 0x0F4CA, 0x0F576 and 0x0F57E.

Therefore, the correct direct-register disposition for this group is **NOT REGISTERED**, not a guessed match. The broader crosswalk was then consulted as a separate source-preserving index.

## 2. Stock target query and axis metrology

### 2.1 FFFF85A4 is a diagnostic-RPM coordinate at x50 on the documented writer path

The controlling target-side source is EVIDENCE/EL19A_FFFF85A4_RPM_SCALE_ERRATUM_2026-12-31.md. Its pinned-instruction arithmetic establishes the known producer and snapshot path:

- U8[FFFF85A4] is the snapshot of U8[FFFF85CC].
- The known writer forms FFFF85CC = min(U16[FFFF8596] >> 8, 255).
- The same source word is reflected in FFFF85DA = U16[FFFF8596] >> 6.
- PID 0C serialization/decoding establishes 12.5 diagnostic RPM per FFFF85DA count. Since FFFF85A4 is the same source shifted two additional bits, the documented FFFF85A4 coordinate is 50 diagnostic-RPM per count, up to byte saturation.

This is the stock target's diagnostic representation for the known producer path. It is not derived from a desired redline and does not imply that a stock calibration parameter reaches 7,000 RPM. The external capture-clock calibration, complete alternate-writer exclusion and unconditional sample freshness remain bounded/open as stated in the erratum.

### 2.2 AF72 / ADF2 stock axes

Both tables query U8[FFFF85A4] directly on Y and U16[FFFF8494] >> 8 on X (with the existing constant-0xFF alternate X branch retained as described in the operational model).

| Object | Axis | Raw breakpoints | Stock query display |
|---|---|---|---|
| 0x0ADF2 | Y, 0x0F4AE | 24, 40, 56, 64, 72, 80, 88, 104 | 1,200; 2,000; 2,800; 3,200; 3,600; 4,000; 4,400; 5,200 diagnostic RPM |
| 0x0AF72 | Y, 0x0F4AE | 24, 40, 56, 64, 72, 80, 88, 104 | Same shared Y display |
| 0x0ADF2 | X, 0x0F4CA | 25, 31, 38, 45, 60, 76, 96, 120 | Raw query coordinate; physical unit unresolved |
| 0x0AF72 | X, 0x0F50A | 25, 31, 38, 60, 76, 96, 121, 128 | Raw query coordinate; physical unit unresolved |

The ROM helper clamps beyond the final breakpoint; it does not extrapolate. AF72's last Y row is all 0x80, so this stock surface returns its neutral final row above the final stock Y knot. This is a statement about the stock map's own axis extent, not a proposed future Stage-1 limit.

The FFFF8494 high byte is sourced from an A552-corrected TP-like working value. Its engineering unit remains unassigned. It is not promoted to load, air mass, injector duration or throttle angle.

### 2.3 A452 stock axes and effective use

The V23/M4R cell crosswalk records 0x0A452 as an 8×8 UBYTE object with:
- X axis 0x0F57E queried by U8[FFFF84BA], raw knots 65, 80, 100, 120, 130, 140, 150, 155.
- Y axis 0x0F576 queried by U8[FFFF85A4], raw knots 20, 24, 32, 40, 56, 72, 88, 112. Under the stock diagnostic representation these correspond to 1,000, 1,200, 1,600, 2,000, 2,800, 3,600, 4,400 and 5,600 diagnostic RPM.

All eight rows of the stock 0x0A452 payload are identical: [97, 96, 80, 91, 94, 96, 99, 100]. Its Y coordinate is therefore numerically inert in the stock image. The X coordinate is the temperature representation already established for FFFF84BA (degrees C = raw − 50).

The actual target consumer in sub_AEE10 stages the returned byte and uses it in an unsigned divide-by-100 composition on the centered request. This makes it a temperature-dependent internal ratio/coefficient in the traced stock path. It does not prove donor percentage units, and it falsifies treating the raw byte as a signed/offset cam-angle value.

## 3. Master Xref Pool comparison

The controlling crosswalk is EVIDENCE/EL19A_V23_M4R_XDF_CELL_CROSSWALK_V1.tsv (blob 2a00ac4a94ff53cd4d8013b0b1054c4d529ac426). The linked M4R symbol-tree index is CALIBRATIONS/EL19A_M4R_master_symbol_tree_index.tsv (blob 3628e7e776840f7b015963cb0c5063867b1c1752).

| Target object | Crosswalk result | Donor evidence and interpretation |
|---|---|---|
| 0x0AF72 | M4R candidate count 0; best tier NO_RANKED_M4R_ROW | Lower-ranked full-pool suggestions include unrelated ignition/dwell objects, not a demonstrated VVT map correspondence. Do not promote them. |
| 0x0ADF2 | M4R candidate count 0; best tier NO_RANKED_M4R_ROW | No M4R donor row is attached. The 64 target cells are all 0x80 and the target call pairs it with AF72 as the neutral companion. |
| 0x0A452 | M4R candidate count 0; best tier NO_RANKED_M4R_ROW | Historical V6 structural leads include mMKPVTCL and mTAMADRET. The target divide-by-100 arithmetic contradicts the mTAMADRET raw-minus-128 degree conversion. mMKPVTCL remains vocabulary only; target percentage units are not proven. |

### 3.1 Relevant M4R VVT declarations are not target matches

The M4R master symbol tree contains actual intake-VVTC setpoint-map declarations:
- Cmp_n_tq_cwup_vvtc_in_angl — M4R-746, MAP/UWORD, crank-angle unit, intake-VVT relative-angle setpoint linked to catalyst warm-up.
- Cmp_n_tq_vvtc_in_angl — M4R-746, MAP/UWORD, crank-angle unit, intake-VVT relative-angle setpoint for warm-engine operation.

Both entries remain UNMAPPED_IN_EL19A in the symbol index. They provide useful same-engine-family functional context, but neither is ranked or linked by the target crosswalk to 0x0AF72, 0x0ADF2 or 0x0A452. Their UWORD crank-angle declarations do not establish that EL19A's 8×8 UBYTE surfaces are cam-angle tables.

M4R-712 and M4R-746 are related calibration variants and must not be counted as two independent confirmations. The pool's seed crosswalk explicitly marks the M4R-746 → EL19A connection CANDIDATE_ONLY.

## 4. Semantic disposition

### 0x0AF72

Retain as a varying raw 8×8 state/correction surface in the AF72/ADF2 paired lookup. The target-side operational trace establishes its temperature blend, alternate-source gates, hold/neutral behavior, and downstream request conditioning. The Master Xref Pool does not supply a direct M4R VVT map match. No Z conversion into cam degrees or solenoid duty is established.

### 0x0ADF2

Retain as the all-0x80 neutral companion in the paired lookup. The crosswalk title “Cold Intake Cam Timing Map [CONST 0x80 Neutral; Donor 15-ROM Match]” is not substantiated by the Master Xref Pool rows inspected here: there is no ranked M4R match or attached donor symbol record for this object. Treat that title as an unverified historical label, not as evidence of function. This pass does not mutate the crosswalk or XML.

### 0x0A452

Retain as raw UBYTE with no physical Z unit. Its stock target arithmetic uses it as a temperature-dependent unsigned ratio/coefficient in the centered request path. The V6 mTAMADRET degree-offset candidate is contradicted; the mMKPVTCL percentage candidate is unproven. No intake-cam/VVT angle function is established.

### Pair-level conclusion

The pool comparison does not support the earlier superficial 350Z screenshot interpretation as a stock EL19A RPM-by-load intake-cam map. Target-side evidence supports a paired state/correction lookup feeding a conditioned internal request path, but does not yet establish the physical actuator, the electrical command-to-cam transfer, or a cam-phase measurement loop. The M4R source confirms that an intake-VVT setpoint architecture exists in a related MR-family ECU; it does not identify these three EL19A objects as its equivalents.

## 5. Calibration boundary

This pass is stock-ROM metrology only. It does not alter any stock axis or propose calibration values. Any planned Stage-1 RPM-axis rescaling is a later calibration operation and must be applied deliberately to the relevant axes then. Do not back-project a planned engine-speed target into the current stock definitions.

For the investigated objects, the stock AF72/ADF2 Y axis ends at 5,200 diagnostic RPM and the A452 Y axis ends at 5,600 diagnostic RPM. These are the existing axes' current endpoints; no 7,000-RPM stock parameter is asserted or inferred here.

## 6. Source pins

- REFERENCE_POOL/README.md — authority and evidence-class rules for the Master Xref Pool.
- REFERENCE_POOL/target_metrology_register_v1.tsv — blob 2bc19f42722f2509420f2c090e5f8481ce783376.
- REFERENCE_POOL/target_metrology_register_v2.tsv — blob a65c6eb040c1f472b09ddd54bef71f89080058b4.
- EVIDENCE/EL19A_V23_M4R_XDF_CELL_CROSSWALK_V1.tsv — blob 2a00ac4a94ff53cd4d8013b0b1054c4d529ac426.
- CALIBRATIONS/EL19A_M4R_master_symbol_tree_index.tsv — blob 3628e7e776840f7b015963cb0c5063867b1c1752.
- EVIDENCE/EL19A_FFFF85A4_RPM_SCALE_ERRATUM_2026-12-31.md — blob 72b24184856e64a6d3e2fa47b974a20292600b99.
- EVIDENCE/EL19A_THEORY_CONFIRMATION_SPOTCHECK_Z18_2026-12-27.md — blob 32e1cec56bf47d8d74a980479cd6bea2bce3805a.
- EVIDENCE/EL19A_WO90375_AF72_OPERATIONAL_MODEL_AND_ONE_SHOT_READINESS_V1_2027-01-01.md — blob 015e54ba2011b423fe5b61657a0cb81ca9cc9c24.

**No ROM, calibration value, XML/XDF, A2L, ECU state, hardware, or existing Master Xref Pool asset was modified.**
