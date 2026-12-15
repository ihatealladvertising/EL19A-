# EL19A SH7058 Tunable V21 — FFFF85A4 query-domain and axis reconciliation

**Status:** CI-VALIDATED on main. V21 passed the pinned-ROM XML audit, exporter regression (27/27), and work-order registry validation. V20 and earlier baselines remain immutable.

- Target ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
- Source V20 XML blob: f6b1921aabe2aa1dd1e5459e9d226f7782ecf748
- Source V20 reader-source blob: daf5945cc2e39a4d7f4b56615b4858adeaf05dac
- V21 XML blob: a1ca96459a5a917c4e37c00214011d9ffdba3e0f
- V21 reader-source blob: d4d9000122e3f09b993952b9402d10a98ecb76af
- V21 reader-source SHA-256: 5bd5b589141e7ce8ed09df8c96338eba6c7a43c4f537ac485736770b6336acd1
- Parent work order: CONTROL/WO90232.md

## V21 changes

1. **23 direct U8[FFFF85A4] axes** now use the target-derived RPM bucket display Axis_RPM_x400_P (expression x*400, inverse x/400). Affected roots: 0x0A0E2, 0x0A452, 0x0A652, 0x0AB62, 0x0AB72, 0x0AC12, 0x0AC62, 0x0ACA2, 0x0ACE2, 0x0AD22, 0x0ADF2, 0x0AF72, 0x0AFF2, 0x0B012, 0x0B112, 0x0B212, the conditional flat family 0x0F16E/0x0F176/0x0F17E/0x0F18E/0x0F196/0x0F19E, and 0x0F4C2.
2. **0x0ECEE** is handled separately. Its query is q=min(max(U8[FFFF85A4]-8,0)<<1,255); the static query grid is displayed using RPM=3200+200*q, not the old x*25+400 relationship.
3. **Transient maps 0x0AC62/0x0ACA2/0x0ACE2/0x0AD22** retain ROM axis addresses/orientation but now put RPM on Y/R5 0x0F226 and the caller-specific raw stack byte derived from U16[FFFF8494] on X/R6 0x0F22E. The obsolete FFFF84A0 description is withdrawn.
4. **0x0A452** keeps X/R6 0x0F57E queried by U8[FFFF84BA] and Y/R5 0x0F576 queried by U8[FFFF85A4]. The X-axis label is neutral AN27 NTC temperature; the ECT-versus-IAT sensor assignment remains unresolved.

## FFFF85A4 RPM derivation and limits

The pinned target listing establishes U16[FFFF85DA]=U16[FFFF8596]>>3 (store in the delay slot at 0x3477A); it also establishes U8[FFFF85CC]=min(U16[FFFF85CE]>>5,255) at 0x34798. The sub_20DCE/sub_21FFC mirror copies FFFF85CC into FFFF85A4. Mode 01 PID 0x0C reads U16[FFFF85DA], multiplies by 50 and emits that two-byte value; the SAE PID formula divides by four. On this known writer/mirror path:

U8[FFFF85A4] = min(U16[FFFF85DA]>>5,255) = min(floor(RPM/400),255).

The display is therefore a 400-RPM floor bucket with saturation. This does not establish that FFFF85A4 is globally single-writer or always fresh: the mirror is periodic, and the bounded writer search did not prove absence of computed-pointer/callback or alternate-base writers. V21 leaves all table Z scalings, map roles, payload bytes, geometry and storage extents unchanged.

## Structural counts and delta

| Measure | V20 | V21 |
|---|---:|---:|
| Calibration roots | 362 | 362 |
| Child axes | 372 | 372 |
| Inline scaling elements | 734 | 734 |
| Raw-scaled roots | 333 | 333 |
| Non-raw-scaled roots | 29 | 29 |
| Raw-scaled axes | 271 | 271 |
| Non-raw axes | 101 | 101 |
| Roots updated | — | 24 |
| Direct x400 axis displays | — | 23 |
| Transformed static query grids | — | 1 |

V20 and all earlier XML/reader-source builds remain immutable. No cell scaling, geometry, target bytes, or map functional name/category was changed in V21.

## Validation

V21 validation run: 48655611091 (head f9ca8b5ce44b538df0053d59ef640c8cd564e605). Pinned-ROM audit: valid=True; errors=0; swapped=0; unresolved=0; duplicate_axis_name=0; 362 tables; 372 axes; 140 orientations consistent and 222 unverified (static/no-storage). Warnings: 163 diagnostics; unavailable=0. RomRaider exporter regression: 27/27 PASS. Work-order registry: PASS. Audit artifact: el19a-v21-xml-audit (ID 16460716170).
