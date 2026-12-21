> **Historical V1-only reconciliation.** This document corrects the V1 benchmark's earlier stale 0/59 association-edge summary. It is not the fresh V2 benchmark result. Current fresh-run V2 results are in [WO90344_PATTERN_FIRST_AXIS_BENCHMARK_V2.md](WO90344_PATTERN_FIRST_AXIS_BENCHMARK_V2.md) and [WO90344_RECONCILIATION_V2.md](WO90344_RECONCILIATION_V2.md).

# WO90344 — Reconciliation & Acceptance Evidence V2

**Disposition:** PARTIAL / OPEN
**Source benchmark:** EVIDENCE/WO90344_PATTERN_FIRST_AXIS_BENCHMARK_V1.json (generated 2026-12-18T17:48:19Z; Git blob 55a7df87ff44ba9216e8b12bae877afbbc2248b5)
**Governing calibration ledger:** WO90341
**Replaces:** the earlier V1 reconciliation interpretation, not the underlying V1 benchmark.

## Why this correction is required

The committed V1 benchmark was subsequently updated with table-association results, but the V1 reconciliation generated earlier was not regenerated. That older reconciliation and the WO text claimed pattern-first had zero association edges for the 59 EL19A axes. The current benchmark JSON contradicts that statement.

This V2 reconciliation is computed directly from the current benchmark's 59 EL19A per-vector records and 42 EM43A per-anchor records. It distinguishes candidate discovery, structural table association, and strongest final disposition.

## Corrected EL19A result

| Strategy | Exact discovery | Bound via consumer/association evidence | Strongest disposition among 59 known axes |
|---|---:|---:|---|
| Helper bounded | 55/59 | 55/59 | 55 helper-consumer bounds; 4 missed |
| Helper CFG | 59/59 | 59/59 | 59 helper-consumer bounds |
| Pattern-first | 59/59 | 59/59 structural association edges | **0 accepted / 59 provisional** |
| Hybrid bounded | 59/59 | 59/59 | **0 accepted / 59 provisional** |
| Hybrid CFG | 59/59 | 59/59 | **3 accepted / 56 provisional** |

For pattern-first, the full graph contains 45,289 association edges over 512 target-local literal table candidates. 3,642 emitted vector candidates have at least one association edge; 13,005 remain unbound. The graph contains ambiguity and conflicts, including 7,300 weak-proximity-only edges and 2,169 edge conflicts.

**Correct interpretation:** pattern-first recovers every known EL19A axis and structurally connects each of the 59 positive axis records to a table candidate, but none of those 59 links is accepted as a final definition; all remain provisional. This is materially different from the obsolete 0/59-edges statement and equally different from claiming 59 accepted bindings.

## Corrected EM43A result

| Strategy | Anchors detected |
|---|---:|
| Helper bounded, alias-aware | 17/42 |
| Helper CFG, alias-aware | 18/42 |
| Pattern-first, no alias map | 23/42 |
| Pattern-first, alias map | 23/42 |
| Hybrid CFG, alias-aware | 26/42 |

Best pattern-first detection remains 6/15 UpRev OEM-source anchors, 6/14 mirror-page anchors and 0/2 scalar targets; hybrid CFG improves mirror-page combined detection to 9/14. Alias and non-alias pattern-first vector identity sets are reported identical. These remain anchor-detection observations, not precision estimates or semantic proof.

All five per-anchor combined counts reproduce from the anchor records and class subtotals: helper_bounded_alias 17; helper_cfg_alias 18; pattern_first_no_alias 23; pattern_first_alias 23; hybrid_cfg_alias 26.

## Provenance qualification

The benchmark report's context_aware_scantool pin is b8c9e58dd654e6c0afc001e20b5ca9d61bc1650660224b7c181c2b72d815b444, but all 11 saved V1 run manifests record scan-time SHA 8e174f6fbd35693a4417b235aa4df3cf5bb1b05605ced9b45ae047929af74428. The per-vector/per-anchor metrics reconcile internally, but the source mismatch remains a reproducibility gap.

A separate provenance addendum reports fresh V2 runs using scan-time SHA db6bef11e66918fe85c0e626ba5de9497ccb7226ef27971cdf187bb828a2bbea and local V2 evaluator files. Those two V2 reports and the 11 raw run bundles are not published in the repository, and the exact commit for that source hash remains unidentified. V2 report contents are therefore not substituted here.

## Reconciliation checks

- EL19A: each of five run summaries reproduces from all 59 per-vector records for both discovery and combined table association.
- EM43A: each of five run summaries reproduces from all 42 per-anchor records and class totals.
- Combined-vs-per-class totals reconcile for all five EM43A runs.
- Precision/specificity remains unmeasured because no independently adjudicated negative population is available.
- Held-out SH705x portability remains unverified.
- Generation control: per-run summaries use corpus-prefixed IDs, while per-record state dictionaries use the short strategy name. The explicit mapping above was applied; all ten aggregate checks pass. This corrects an initial generation pass that failed those checks.

## Remaining work

1. Publish the two V2 evaluator outputs and 11 fresh V2 run bundles, preserving manifests and artifact hashes.
2. Resolve the exact source commit for db6bef11... or rerun the evaluation from a published immutable commit.
3. Preserve the corrected distinction: 59/59 provisional structural links; 0 accepted for pattern-first EL19A.
4. Keep negative-set adjudication and held-out SH705x portability open.
5. Continue EM43A scalar, UpRev OEM-source and mirror-page residual work without promoting donor-only semantics.

The V1 benchmark remains a historical dataset with its recorded scan-time source qualification. This V2 reconciliation corrects the stale summary interpretation; it does not certify production binding, precision, or cross-ROM portability.

