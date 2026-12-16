# Whole-ROM Holdout Acceptance

**Status:** Completed with a failed negative control  
**Date:** 2026-12-15  
**Work order:** WO90317  
**Canonical input commit:** `1cce36041e1a7dde6a0c2899b7716aa8f9ac8c13`  
**Input snapshot:** `INPUT_SNAPSHOT/`

## Input integrity and execution

The initial worktree-byte check reported mismatches because `core.autocrlf=true` checked out CRLF text while the family-index manifest pins canonical LF Git blobs. The five required snapshot files were reconstructed from exact Git blobs at the recorded commit. All 108 outputs in the family-index manifest then matched; zero mismatches remained. The live family index was neither rebuilt nor modified. `snapshot_provenance.json` records each canonical byte size, blob ID, SHA-256, source commit, and verification result.

The unchanged synthetic suite passed: `python -m unittest -v tests.test_whole_rom_holdout` (12 tests, Python 3.12.10). The production benchmark used seed `nissan-whole-rom-holdout-2026-12-15`, holdout fraction `0.25`, and the canonical snapshot:

```text
python lib/romtool/holdout_controls.py --index-dir EVIDENCE/NISSAN_ROM_FAMILY_INDEX/HOLDOUT_ACCEPTANCE_2026-12-15/INPUT_SNAPSHOT --family-manifest EVIDENCE/NISSAN_ROM_FAMILY_INDEX/HOLDOUT_ACCEPTANCE_2026-12-15/INPUT_SNAPSHOT/nissan_rom_family_index_manifest.json --out-dir EVIDENCE/NISSAN_ROM_FAMILY_INDEX/HOLDOUT_ACCEPTANCE_2026-12-15 --seed nissan-whole-rom-holdout-2026-12-15 --date-tag 2026-12-15
```

## Results

The corpus contains 11,292 images in 10,856 groups; 49 groups have multiple members. It contains 542 full-geometry profiles and 10,750 summary-only profiles. The split is 8,465 train / 2,827 holdout images across 8,142 / 2,714 groups, with zero groups crossing the split.

Only 139 holdout images had structural profiles sufficient for evaluation. The recognizer answered 30 and abstained on 109; all 30 answers were correct among seen structural classes. Eight unseen classes were explicitly treated as open-set, not as correct predictions. Structural-class coverage and top-1 recall over all evaluable holdout were 21.58%, below the 23.74% majority-class baseline; answered-case top-1 accuracy was 100% (30/30), and balanced accuracy across seen classes was 18.20%. Exact-family recognition is not estimable because whole-family holdout removes every training member of each held-out family.

The negative-control bundle contains 12 controls. All 10 controls whose expected result was strict abstention passed, with 0/10 false promotions. The `COMMON_SHAPE_IDENTICAL_VECTOR` control failed: 2 of 15 identical-vector cross-family groups were promoted above the low-confidence margin (13.33%). Reproduced examples had margin `0.999999875` despite identical vectors across different family groups:

| Structural vector | Train image / family | Holdout image / family |
|---|---|---|
| `[1048576,273,0,34,365,352,26,273,206]` | `ROMIMG:81419d32ba869002` / `…8e9cb8bdc062` | `ROMIMG:f30f437ec2f48954` / `…40992e3c7869` |
| `[1048576,273,0,34,365,352,26,273,209]` | `ROMIMG:4e02bc4ce0ab6922` / `…8e9cb8bdc062` | `ROMIMG:b2c3588b4d03807c` / `…40992e3c7869` |

The near-duplicate same-FID control passed: same-FID images remained distinct family groups. The harness has no M4R cross-architecture semantic control. M4R/A2L shape-only promotion is **not measured**, not passed; this whole-ROM structural classifier does not evaluate table semantics, axes, units, or definition eligibility.

The acquisition shortlist contains 132 unique images with sequential ranks; every row is marked `auto_execute=False` and `non_executing=True`. A repeated benchmark run produced byte-identical hashes for all five generated benchmark artifacts. The exact pins are in `artifact_hashes.json`.

## Failure disposition and limits

The highest-impact measured failure is overconfidence on identical structural vectors. The smallest focused follow-up is a regression fixture with the two repeated vectors assigned to distinct families, requiring abstention or low confidence; first establish whether this whole-ROM recognizer's output is consumed by the evidence-to-definition bridge. Do not translate family recognition into calibration semantics.

Evaluation coverage is limited by the corpus: 10,750 summary-only images were excluded, leaving 139 evaluable holdout images. The smallest way to improve this measurement is to acquire full-geometry profiles for a representative set of existing holdout images, not to count summary-only records as structural evidence.

This benchmark measures whole-ROM structural-class recognition and abstention only. It does not measure EL19A table/axis definition coverage, the M4R architecture boundary, or the accuracy of A2L/XML semantic transfers. Its results do not establish that the current calibration definition is complete.
