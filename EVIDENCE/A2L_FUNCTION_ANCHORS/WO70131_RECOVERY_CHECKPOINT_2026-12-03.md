# WO70131 recovery checkpoint — 2026-12-03

**Purpose:** preserve a bounded, independently verifiable continuation point for WO70131 after interrupted sessions. This is a recovery note, not a completion claim.

## Remote base and lifecycle

- Repository: `ihatealladvertising/EL19A-`
- Ref refreshed: `main` at `000ab68600e304c2c0e21b0416a1002d175f2b41` (native relation audit commit)
- Ref commit message: `WO70131: record native A2L FUNCTION_LIST relation audit`
- Integration gate: `UNLOCKED` at checkpoint refresh and before each checkpoint write (read from `CONTROL/INTEGRATION_STATUS.md`).
- WO: `CONTROL/WO70131.md`, blob `3c196675b88dff9673aac71eb88bd0ac954bbaa4`, owner `chatgpt-coordinator`, lane `aistudio`, legacy status `CLAIMED`. Leave open until the v1.2 package is complete and remotely read back.
- The live register has empty Worker 1/2/3 queues and no coordinator-reserve queue. WO70131 remains the coordinator-owned task; do not reassign or overwrite another lane's WO.
- No v1.2 package files were present in `EVIDENCE/A2L_FUNCTION_ANCHORS/`; the recovery and native-relation audit notes are checkpoints, not the v1.2 deliverables.

## Existing immutable baseline

- v1 anchors: `EVIDENCE/A2L_FUNCTION_ANCHORS/a2l_function_anchors_v1_anchors.jsonl`, blob `26619d4f52348499e55f78170f14739d91d3a706`.
- v1 brackets: `.../a2l_function_anchors_v1_brackets.tsv`, blob `36342ab9cd50663207412b750707cbf4b75d469d`.
- v1 crosswalk: `.../a2l_function_anchors_v1_donor_target_crosswalk.tsv`, blob `a01ea26757ea12e29debaf430a87c45a254ac469`.
- v1.1 anchors: `.../a2l_function_anchors_v1_1_anchors.jsonl`, blob `8bfd91c08e61be80eb944674c52cf9a46727f87b`.
- v1.1 brackets: `.../a2l_function_anchors_v1_1_brackets.tsv`, blob `5dc1b4673bf7a8f3c4999634cb6fe2165035a9e4`.
- v1.1 crosswalk: `.../a2l_function_anchors_v1_1_donor_target_crosswalk.tsv`, blob `a01ea26757ea12e29debaf430a87c45a254ac469`.
- v1.1 summary: `.../a2l_function_anchors_v1_1_summary.json`, blob `cf126d95d10682c5d36fb1a96e05a6e711ea7285`.
- v1.1 reconciliation: `.../a2l_function_anchors_v1_1_reconciliation.md`, blob `8c0d600c0436fc66e3d3995b37ef47b51db5eba6`.
- Baseline metrics: 185 normalized anchors (V6 156; CF48D 29), 2,502 bracket rows, 108 crosswalk rows, nearest-group accuracy 0.105116. Bracket accuracy is poor and must not be presented as a reliable global group-to-symbol prior. v1/v1.1 are immutable.

## Published donor candidate evidence — observed counts, not v1.2 acceptance counts

- `EVIDENCE/EL19A_DONOR_CROSSWALK/donor_symbol_candidate_crosswalk_v1.tsv`, blob `39929bfc941cf38bbe345de645e40fb196c55b85`: 1,643 data rows; 178 rows have a non-empty donor symbol; 148 rows are `DONOR_HYPOTHESIS_ONLY`; 30 are `FALSE_FRIEND`; 80 distinct target addresses and 78 distinct symbol strings across the 178 symbol-bearing rows.
- The 148 hypothesis rows span 68 target addresses and 64 symbol strings. 75 of the 178 symbol-bearing rows have HIGH target-reader confidence (32 distinct targets); 152 have HIGH or MEDIUM reader confidence (65 distinct targets). Functional-name confidence is LOW throughout; engine-relevance confidence is LOW or LOW_CROSS_ARCH throughout.
- `EVIDENCE/EL19A_DONOR_CROSSWALK/donor_axis_formula_links_v1.tsv`, blob `0c98cc0d183aa71ba5ac78ed1cfdadc32454b44a`: 304 rows over 74 targets and 67 symbols; 154 donor-axis-only rows and 150 raw formula rows retained unevaluated; all are donor hypotheses only.
- The separate v1.1 A2L anchor crosswalk has 108 rows (26 ROM-only, 4 exact-payload symbol, 48 typed V6, 6 constant false-friend, 24 geometry-only constant false-friend). It is not the same population as the 1,643-row donor-symbol crosswalk.
- De-duplicating the 178 symbol-bearing rows by `(target_address, donor_symbol)` yields exactly **119 unique pairs**. The 148 positive `DONOR_HYPOTHESIS_ONLY` rows collapse to **89 unique positive pairs**; the remaining **30 unique pairs are FALSE_FRIEND negative controls**. Thus 119 is the combined positive+negative population, not 119 positive hypotheses. Keep the full source rows and the 89/30 split; do not describe 119 as a positive-only count.

## Implementation state

- `tools/a2l_function_anchors.py` blob `3bd754cf001a678ff0d38b3bbb4ff63a16337ddc` still generates broad min/max address intervals from donor metadata `function_group` labels. Its duplicate-family argument normalizer is present, but there is no native A2L relational grouping, code-lineage anchor join, or local-island bracket engine in this version.
- `tools/a2l_structural_matcher.py` blob `b6b6112b7524e1d3251a9a5e20a32fc751df6caa` is a console-only matcher; the prior checked-in report documents 45 dual V6/Juke consensus functions and other structural leads, but that is not yet a reproducible v1.2 anchor dataset.
- `tools/romraider_ref_index.py` blob `98c0c96dab35be4b2edbf886527c9a36cfc89760` retains FUNCTION/GROUP/REF_CHARACTERISTIC/CHARACTERISTIC/AXIS_PTS/RECORD_LAYOUT/COMPU_METHOD/COMPU_TAB but does **not** parse CHARACTERISTIC-level `FUNCTION_LIST`. The V6 A2L has 366 FUNCTION blocks, zero GROUP blocks, 4,456 CHARACTERISTICs and 158 AXIS_PTS. It contains 5,143 native FUNCTION_LIST links across 3,440 CHARACTERISTICs: 2,517 single-member and 923 multi-member records; all 5,143 names resolve to 318 declared FUNCTION names. The metadata projection populated `function_group` for the 2,517 single-member rows and omitted the 923 multi-member rows. Juke has 0 FUNCTION, 0 GROUP and 0 FUNCTION_LIST links. See `WO70131_NATIVE_RELATION_AUDIT_2026-12-03.md` (blob `94c4ece8a846e1ccf0e173b4bf5ec4ad4830731c`) for exact counts, pins and methods.
- Existing `tools/test_a2l_function_anchors.py` covers grouping, basic brackets, duplicate CLI family args and deterministic output, but does not yet cover FUNCTION_LIST arrays, missing and multi-membership relations, nested/overlapping intervals, held-out target-linked evaluation or a negative control.

## Next bounded steps

1. The 119 candidate count is reconciled: 89 unique positive target/symbol pairs plus 30 unique false-friend controls, deduped by `(target_address, donor_symbol)`.
2. Extend `romraider_ref_index.py` to parse and preserve all CHARACTERISTIC `FUNCTION_LIST` values (multi-valued and separate from FUNCTION/DEF/REF/GROUP). Add focused parser and regression tests. The native-link audit is the exact baseline.
3. Use only the V6 A2L/HEX pair for native function anchors unless another exact A2L/image pair is independently proven. Juke has no native function/group links; retain its typed symbols as donor crosswalk candidates without creating fake function anchors. CF48D is XML/BIN, not A2L; exclude it from A2L native anchor populations.
4. Build target-linked function/code-lineage leads separately from donor-only FUNCTION_LIST anchors. Require unique donor correspondence and consistent call/helper signature evidence.
5. Implement measured local-island brackets and held-out evaluation with overlap, nested/adjacent and negative-control tests. Keep the v1.1 interval baseline only if no improved rule is supported.
6. Publish additive v1.2 anchor JSONL, bracket TSV, donor-target crosswalk TSV, summary JSON and reconciliation/report; preserve source rows, ties, aliases, non-contiguous groups and unresolved gaps.
7. Verify all hashes, denominators, focused tests and remote readback. Only then update WO70131 status to CLOSED.

## Stop boundary

No donor symbol, unit, axis, conversion formula or physical description is to be transferred into EL19A definitions. No calibration XML, ROM, Findings, workbook or unrelated work order is to be modified by this WO.
