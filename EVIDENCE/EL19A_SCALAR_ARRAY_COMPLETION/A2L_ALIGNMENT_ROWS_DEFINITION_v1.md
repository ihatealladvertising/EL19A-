# `A2L_alignment_rows` column — definition and WO70106 re-check

**Status:** documentation fix for the previously undocumented column flagged in
`CONTROL/ARCHIVE/2026-12-06/closed-work-orders/WO70106.md` ("Undocumented input column"). No data file was changed by
this note; it defines an existing column only.

## 1. What the column records

Column: `A2L_alignment_rows` (integer count), in
`EVIDENCE/EL19A_SCALAR_ARRAY_COMPLETION/scalar_candidate_reconciliation_v1.tsv`
(one row per scalar-provider candidate, 2,739 rows).

It records the number of rows in the donor-side A2L scalar-alignment
reconciliation (`EVIDENCE/EL19A_SCALAR_ARRAY_COMPLETION` inputs, 2,680 alignment
rows per `CONTROL/SCALAR_ALIGNMENT_ENHANCEMENT_CONTRACT.md` §2 and
`CONTROL/WO70091.md`) that join to that candidate's address.

- Source population: the 2,680-row A2L scalar-alignment reconciliation
  (`EL19A_scalar_alignment_v2.tsv`), in which donor A2L declarations are matched
  to target addresses by exact integer address.
- Join key: normalized target address (ROM/file offset domain), exact match only.
  No low-bit, prefix or address-order inference.
- Value: count of donor declarations aligning at that address (0 = none). Observed
  range 0–9; 1,407 unique candidate addresses carry a non-zero count
  (WO70091 checkpoint: 1,535 alignment rows at 1,407 unique addresses).
- Donor typing is preserved: donor `name`, `unit`, `scaling`, `tier`
  (A/B/C) and `function_group` remain donor hypotheses. Target bytes, width,
  extent and payload identity are separate fields and are not set by this column.

## 2. What it is NOT

- It is **not** target evidence. Donor alignment is a donor-side hypothesis
  stream (`evidence_class="donor"`, `is_target_proof=false` per
  `CONTROL/SCALAR_ALIGNMENT_ENHANCEMENT_CONTRACT.md` §1/§4). A donor A2L
  declaration matching a target address by number does not establish that the
  target stores that scalar, its width, its units or its physical meaning.
- It is **not** a reader reference. It carries no code path, query source, index
  bound or consumer.
- It is **not** a payload-identity match. Two declarations sharing an address
  number is not a payload-hash or geometry match.
- It is **not** an A2L function-anchor crosswalk hit (that is a separate
  artifact, `EVIDENCE/A2L_FUNCTION_ANCHORS`).

## 3. Re-check: should WO70106 use it in its evidence classes?

**Decision: No. Keep it as a coverage flag, not as an evidence class.**

Reasoning:

1. WO70106's classes (`FINDINGS_ANCHORED`, `READER_REFERENCED`,
   `DONOR_CORROBORATED_ONLY`, `STRUCTURAL_ONLY`) are ordered by target-side
   strength and are first-match-wins. `DONOR_CORROBORATED_ONLY` is reserved for
   objects whose *only* published semantic attachment is donor evidence
   (WO70094 donor crosswalk rows or `A2L_FUNCTION_ANCHORS` rows). Those two
   sources provide donor symbol identity at the address level.
2. `A2L_alignment_rows` is a weaker, broader donor stream: a count of donor A2L
   declarations that happen to share an address number. Promoting it into
   `DONOR_CORROBORATED_ONLY` would reclassify roughly 1,350 of the 2,006
   candidates as donor-corroborated on the basis of address-number coincidence,
   masking the fact that none of them has a target-side reader, finding or
   payload identity. That would overstate donor support and obscure the binding
   constraint (reader tracing).
3. The column is already consumed correctly by `tools/el19a_semantic_evidence_join.py`
   as a non-class coverage flag (`A2L_ALIGNMENT_ROWS_PRESENT` in
   `evidence_flags`, counted in `semantic_evidence_summary_v1.json` as
   `a2l_alignment_rows_undocumented`). No class assignment reads it.
4. Using it would not change any promotion decision: promotion remains gated on
   target-side extent, declared width, geometry/extent product and pinned
   payload identity (WO70104 rubric). Donor alignment cannot satisfy that gate.

Conclusion: the WO70106 treatment is correct and is retained. The column stays
documented here and consumed as a flag only. If a future WO wants donor
alignment as a scheduling input, it should be reported as a separate coverage
line, not folded into the four evidence classes.

## 4. Provenance

- Column introduced by WO70091 (scalar reconciliation), populated from the
  2,680-row A2L scalar-alignment reconciliation (WO70045/WO70061).
- Flagged as undocumented in `CONTROL/ARCHIVE/2026-12-06/closed-work-orders/WO70106.md` and
  `semantic_evidence_summary_v1.json` (`a2l_alignment_rows_undocumented: 1350`).
- Definition pinned by this note. No ROM, register, XML, workbook, catalogue or
  Findings artifact was modified.
