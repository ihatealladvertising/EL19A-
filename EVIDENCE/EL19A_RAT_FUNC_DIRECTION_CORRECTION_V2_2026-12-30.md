# EL19A A2L RAT_FUNC direction correction and verification — V2

**Date:** 2026-12-30  
**Target:** VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N, 1 MiB  
**Target SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Disposition:** IMPLEMENTED AND VERIFIED — parser v1.3.0; bidirectional V3 verifier passed.  
**Boundary:** Donor conversion conformance is not EL19A target-unit proof. No ROM or calibration definition was modified.

## 1. Standards direction

ASAM MCD-2 MC specifies RAT_FUNC in the **physical → ECU-internal** direction. This is the exception to the usual direction used by other COMPU_METHOD conversion types. The declared equation is:

    INT = (a*PHYS^2 + b*PHYS + c) / (d*PHYS^2 + e*PHYS + f)

For the affine constant-denominator case (a=d=e=0, f!=0, b!=0):

    Declared A2L direction:  INT = (b*PHYS + c) / f
    Inverse direction:       PHYS = (f*INT - c) / b

Accordingly:
- b/f, c/f are **physical → internal** scale and offset.
- f/b, -c/b are **internal/raw → physical** scale and offset.

Official standard reference: https://www.asam.net/standards/detail/mcd-2-mc/wiki/

## 2. Defect corrected

The 2026-12-02 WO70118 change replaced the previously used inverse f/b,-c/b with b/f,c/f, then labelled the latter raw→physical. That reversed the declared conversion direction. The V2 verifier's “71 disagreements → 0” therefore established internal agreement with the same wrong direction, not standards conformance. The original source coefficients were not defective.

The historical V2 JSONL/TSV/summary are retained unchanged. Dated errata have been appended to:
- CONTROL/WO70118.md
- CONTROL/CI_REGRESSION_RECONCILIATION_2026-12-02.md

## 3. Canonical parser v1.3.0

Updated tools/romraider_ref_index.py (blob SHA-1 666e459aaf6de98e5c22e674c4f30df5ca83d538) and bumped parser/index schema versions to 1.3.0.

The parser now:
1. Retains all six source coefficients and the original raw_coeffs text.
2. Sets conversion_direction=PHYSICAL_TO_INTERNAL for RAT_FUNC.
3. Keeps the established linear_formula, linear_scale, and linear_offset projection for **internal/raw → physical**, using f/b, -c/b only when the affine form is invertible.
4. Adds explicit rat_func_physical_to_internal_formula/scale/offset fields (with exact numerator/denominator fields) for the A2L-declared direction b/f,c/f.
5. Labels the direction of the linear_formula projection explicitly and records the raw COMPU_METHOD declaration on symbol and axis records.
6. Does not call non-affine rational forms affine. A zero numerator slope is retained as a forward affine conversion without inventing an inverse; an identically-zero denominator is classified as invalid by the verifier.

A pre-existing workbench/A2L helper in lib/romtool/nissan_kb.py already inverted the affine case using f/b,-c/b; its direct coefficient path is consistent with the corrected parser. tools/export_m4r_relational_a2l.py also already uses the correct inverse for its bounded display path.

## 4. Regression coverage

Dedicated workflow: [ASAM RAT_FUNC Direction Verification](https://github.com/ihatealladvertising/EL19A-/actions/runs/52822973359)

**PASS — 37 focused tests in 1.243 seconds.** Covered:
- Identity, non-unit slope, nonzero offset and negative coefficients in both directions.
- Exact rational coefficients and preservation of source COEFFS.
- Non-invertible zero-slope affine functions.
- Zero denominators, quadratic numerators and variable denominators.
- Nissan examples including COMP_0009 (100/128%), COMP_0144 (1/2048 ms) and the fixed coolant axis COMP_0278_S.
- Canonical parser, reference-index, A2L delegate/equivalence and workbench projections.

## 5. New verifier run — V3

The corrected verifier was run against the pinned crosswalk, A2L reference index and two target traces. It checks the exact rational normal form in the declared PHYS→INT direction and, when invertible, the analytic INT→PHYS inverse.

| Check | Result |
|---|---:|
| Original target/donor records | 109 |
| Exact link records | 108 |
| Hypothesis-only records | 1 |
| Affine RAT_FUNC checks | 71 |
| Declared PHYS→INT checks agreeing | 71 / 71 |
| Inverse INT→PHYS checks agreeing | 71 / 71 |
| Formula disagreements | 0 |

The 109 target dispositions are unchanged from V2:

| Disposition | V2 / V3 |
|---|---:|
| MATCH_TARGET_ARITHMETIC | 0 |
| PARTIAL_MATCH_MISSING_FACTOR | 2 |
| CONTRADICTED | 0 |
| DONOR_ONLY | 1 |
| UNAVAILABLE | 106 |

This result corrects the donor conversion interpretation. It does **not** promote any of those 109 donor conversions into EL19A target physical semantics. The target verifier still has no full target arithmetic match in its bounded two-trace population.

Full V3 JSONL/TSV and generated summary are stored in the workflow artifact:
- Run: [52822973359](https://github.com/ihatealladvertising/EL19A-/actions/runs/52822973359)
- Artifact: el19a-rat-func-direction-verification-v3, artifact ID 18270324352
- Artifact ZIP SHA-256: 15414337267737d5d481ee4321e623d96a30f5f62ab8c70b20feeb336a53dd9a
- JSONL SHA-256: cafeced9ad882cddf18183cc6cad6472fd98aebcdd48b54d77a33dad832a3768
- TSV SHA-256: c1c4c385f4606623a0e3a003ba25efab1289617af28808ed595266b08229db88
- Generated summary SHA-256: 37bff8ae89529796d6a3b0b1957319942455c4a2bbb2248816fc037a98d3a12f

The committed compact record is EVIDENCE/COMPU_METHOD_TARGET_VERIFICATION_V3/verification_summary.json.

## 6. Master pool v1.3 rebuild

The master xref pool was rebuilt using canonical parser version 1.3.0 and now emits a separate, source-pinned:

REFERENCE_POOL/generated/a2l_compu_methods.jsonl.gz

Coverage and provenance:
- 5,633 COMPU_METHOD declarations from 7 unique parsed A2L contents.
- 134,410 A2L symbol/axis/measurement declarations.
- 292 unique source contents; 329 path aliases.
- 189 archive containers scanned; zero archive-scan errors.
- Six parse errors remain the same known incompatible Renault OLS variants; no Nissan A2L/XDF/EMS parser failure is indicated by this summary.
- The output records original source coefficients, unit, method type, direction, internal→physical inverse when supported, and physical→internal declared conversion.

Build run: [52822786870](https://github.com/ihatealladvertising/EL19A-/actions/runs/52822786870)  
Artifact: el19a-master-xref-pool, ID 18269867837  
ZIP SHA-256: b2462f3dcd42f8609ae87105865ddb27486b3397998ec0851b3ab5c8ed52c775

The builder manifest records a2l_parser_version=1.3.0. Its trigger now includes changes to tools/romraider_ref_index.py, so later parser changes cannot silently leave the pool artifact at an old parser version.

## 7. Explicit non-changes

- No ROM bytes were edited.
- No V23 or V24 XML/XDF table cells, axes, scalings, labels or definitions were changed by this work.
- No donor conversion was promoted to target physical truth.
- Historical V2 verifier outputs remain immutable; V3 is a separate run and output directory.
- The existing metrology register still treats target Z factors and candidate scalar units as provisional where target-side arithmetic is not closed.

**Current state:** the RAT_FUNC direction defect is corrected, explicitly represented in the canonical parser, regression-tested, rerun against the pinned 109-record verifier population, and included in a rebuilt master xref pool.
