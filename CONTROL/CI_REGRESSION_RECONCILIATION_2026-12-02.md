# CI Regression Reconciliation — SH705x (WO70121)

**WO:** WO70121 — Reconcile current SH705x CI regression failures
**Status:** CLOSED — BOUNDED COMPLETE
**Owner:** aistudio-sh705x-worker2
**Branch:** main
**Date:** 2026-12-02

## Summary

Reconciled three SH705x CI regression failures exposed on `main`. Root cause: commit `93023e00` (WO70118 publication) corrected the canonical A2L `RAT_FUNC` interpretation from physical→raw inverse (`scale=f/b`, `off=-c/b`) to standards-correct raw→physical (`scale=b/f`, `off=c/f`), updated `tools/test_romraider_ref_index.py` and added `tests/test_romraider_ref_index_rat_func.py`, but missed two test files still pinning the stale physical→raw expectation, and left the scanner emitting an `"address_aliases": null` key absent from the pre-refactor golden fixture.

No rollback of WO70118's corrected formula. No ROM inputs, calibration XML, findings, family indexes or Stage 3 rankings changed.

## Root causes and fixes

### 1. `test_parse_a2l_rich_and_load_csv_addr_map` (tools/test_nissan_sh705x_workbench.py:338)

Synthetic A2L `COMP_HALF` declares `COEFFS 0 2 -10 0 0 1`. Canonical `romraider_ref_index._compute_linear_formula` now yields `x*2-10` (raw→physical: scale=2/1, offset=-10/1). The test still asserted the superseded physical→raw value `x*0.5+5`.

**Fix:** updated the test expectation to `x*2-10`.

### 2. `test_canonical_and_delegates_on_standard_a2l_and_duplicates` (tests/test_a2l_parser_equivalence.py:62,65,74,78)

Same `COEFFS 0 2 -10 0 0 1` → now `x*2-10` (was `x*0.5+5`), and `_CNV_AFR` `COEFFS 0 100 0 0 0 1` → now `x*100` (was `x*0.01`). Both canonical and workbench delegate paths inherit the corrected `_compute_linear_formula` output.

**Fix:** updated four stale assertions to `x*2-10` / `x*100` matching the raw→physical convention.

### 3. `test_pristine_golden_outputs_match_after_adaptation` (tests/test_sh705x_processor_profile_split.py:288)

The pristine golden fixture (`tests/fixtures/wo70069/pristine_parity.json`) records pre-refactor scanner output. The adapted `sh7058_cross_rom_scanner.build_scan_export` unconditionally emitted `"address_aliases": null` for every call (`call.get("address_aliases")` is always absent in `extract_calls`), a key absent from the golden record, causing a full-export mismatch.

**Fix:** `address_aliases` is now added to the call row only when non-null, matching pre-refactor output; the golden fixture is unchanged (no regeneration).

## Convention decision

The codebase's standards-correct RAT_FUNC convention is raw→physical (`y = (b/f)*x + (c/f)`), established by WO70118 in `tools/romraider_ref_index.py:_compute_linear_formula`, `tools/target_compu_method_verifier.py:rat_func_normal` (`scale = b/f`), and `tests/test_romraider_ref_index_rat_func.py` (which states "raw->physical uses b/f, not f/b"). The two failing test files were the only consumers still pinned to the superseded physical→raw expectation; they were corrected to agree with the canonical parser and verifier. No source formula was rolled back.

## Changed paths

- `tools/sh7058_cross_rom_scanner.py` — conditionally emit `address_aliases` only when non-null
- `tools/test_nissan_sh705x_workbench.py:338` — expectation `x*0.5+5` → `x*2-10`
- `tests/test_a2l_parser_equivalence.py:62,65,74,78` — expectations updated to `x*2-10` / `x*100`
- `CONTROL/CI_REGRESSION_RECONCILIATION_2026-12-02.md` — this report

## Verification

Run locally with `C:\Users\Vivian\AppData\Local\Programs\Python\Python312\python.exe -m unittest`:

- `tools.test_nissan_sh705x_workbench.WorkbenchParsersAndAnalysisTests.test_parse_a2l_rich_and_load_csv_addr_map` — PASS
- `tests.test_a2l_parser_equivalence.A2lParserAndLoaderEquivalenceTests.test_canonical_and_delegates_on_standard_a2l_and_duplicates` — PASS
- `tests.test_sh705x_processor_profile_split.ScannerAdapterParityTests.test_pristine_golden_outputs_match_after_adaptation` — PASS

Full affected modules (`tools.test_nissan_sh705x_workbench`, `tests.test_a2l_parser_equivalence`, `tests.test_sh705x_processor_profile_split`, `tools.test_romraider_ref_index`, `tests.test_romraider_ref_index_rat_func`): 61 tests, 60 pass, 1 pre-existing failure unrelated to this WO.

## Remaining bounded failure

`tools.test_nissan_sh705x_workbench.WinolsAndOsirisContainerTests.test_ref_index_cli_accepts_ems3110_pair_and_isolates_cross_arch` (line 808): `len(cross["buckets"]) == 0 != 1`. Confirmed pre-existing on clean `main` before this WO (EMS3110 CLI cross-arch bucketing, unrelated to RAT_FUNC or scanner parity). Outside WO70121 scope; not a regression introduced here.

## Disposition

**RECONCILE** — corrects stale test expectations qualified by WO70118's corrected RAT_FUNC interpretation and reconciles scanner/adapter golden parity without rolling back the standards-correct formula. No material calibration-knowledge change; no Findings record required.

## Lifecycle

WO70121 marked CLOSED — BOUNDED COMPLETE. Removed only WO70121 from Worker 2's FIFO in `CONTROL/active_work_orders.md`. Integration gate UNLOCKED at publication time.


## RAT_FUNC direction erratum — 2026-12-30

The “Convention decision” above is superseded for `RAT_FUNC`. ASAM MCD-2 MC explicitly defines this method in the **physical → internal** direction; the other COMPU_METHOD types use internal → physical. Official standard description: https://www.asam.net/standards/detail/mcd-2-mc/wiki/

Therefore, for affine `COEFFS 0 b c 0 0 f`, `b/f,c/f` is PHYS→INT, while the raw/internal→physical conversion is its inverse `f/b,-c/b` (provided `b
e0` and `f
e0`). The 2026-12-02 test reconciliation retained the then-current parser's incorrect direction label and should be read as historical test agreement, not a correct standards interpretation.

Parser v1.3.0 restores the inverse in the retained internal→physical `linear_*` fields and publishes the declared PHYS→INT equation separately. The original historical test results and commits are preserved. The new direction-specific regression suite and V3 verifier run supersede the previous conversion-direction checks; no ROM or calibration XML/XDF values are changed.


## Corrected verification result — 2026-12-30

The 2026-12-02 conversion-direction decision above remains historical and is superseded by the erratum immediately preceding this section. The corrected parser v1.3.0 and two-direction verifier were tested in [workflow run 52822973359](https://github.com/ihatealladvertising/EL19A-/actions/runs/52822973359): **37 tests passed**, 109 verifier records regenerated, 71 declared-direction and inverse-direction checks passed, zero formula disagreements. The 109 target dispositions remained unchanged. See EVIDENCE/EL19A_RAT_FUNC_DIRECTION_CORRECTION_V2_2026-12-30.md and EVIDENCE/COMPU_METHOD_TARGET_VERIFICATION_V3/verification_summary.json.
