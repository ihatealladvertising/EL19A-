# EL19A M4R Quarantine Validation V1 — Complete V7 Population Census

**Status:** BOUNDED COMPLETE for target-reader existence and existing query/sink evidence reconciliation; **M4R semantic equivalence remains unproven for all 36**.  
**Date:** 2026-12-06  
**Integrator:** ChatGPT  
**Parent:** WO90043  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, big-endian, 1 MiB  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## 1. Scope pin and count reconciliation

The population validated here is the **36 root objects carrying `[M4R-QUARANTINED:…]` in the current V7 XML**, fetched from `CALIBRATIONS/EL19A_SH7058_tunable_v7.xml` (blob `88ef1f4490a7ca061d822a341d8183556df34e52`). The machine-readable row inventory is `EVIDENCE/EL19A_M4R_QUARANTINE_VALIDATION_V1.tsv`.

This is not the same population as the separate `EL19A_M4R_master_tree_v1.xml` quarantine overlay, which contains 25 objects. The 25-root overlay is not used as the V7 denominator.

The V7 extraction produced 36 distinct roots and 36 distinct addresses. No address is duplicated in the extracted set.

## 2. Validation result

**All 36/36 roots have EL19A target-side reader evidence** in the pinned target evidence corpus:

- 33 are classified `Reader-Verified` in `INDEX/catalog_179_consumer_summary.tsv`.
- 2 are classified `Query-Traced` in that register (`0x0E934`, `0x1501C`).
- `0x0E8B0` is independently covered by the Stage-2 Release-2 triage and reader-trace batch evidence, including the offset-derived pointer, exact reader call and downstream blend sink.

The records identify the helper, target call PC, caller/function, query inputs where recovered, first result/destination and known downstream reads. The full per-root detail is in the TSV. These are target-read existence/geometry/mechanics findings; they do not by themselves establish a calibration's engineering identity.

## 3. Interpretation: what is and is not validated

The old phrase “M4R-only quarantine” is too broad if interpreted as “no EL19A reader exists”: that is false for this V7 population. All 36 have target reader evidence.

The quarantine remains justified **as a cross-architecture semantic-transfer hold**. The M4R leads are EMS3110/TriCore shape/name/Pearson hypotheses. None of the cited evidence establishes that the M4R symbol, units, conversion, control role or tunability transfers to the SH7058 object. Target reader existence does not establish equivalence to the donor's function.

Therefore the safe disposition for every row is:

- EL19A target object/read path: **confirmed**.
- M4R symbol/physical-semantic equivalence: **not proven**.
- M4R unit/scaling transfer: **prohibited**.
- Production XML promotion or renaming based on M4R: **not authorized**.
- Retain raw-only quarantine unless an independent EL19A target trace supports a separately reviewed reclassification.

This is consistent with the repository's cross-architecture rule: no M4R EMS3110 shape-only transfer without independently agreeing donor axes and SH7058 context.

## 4. Existing work reused; no-repeat boundary

The following existing evidence was reused rather than re-traced:

- `CONTROL/WO65110.md`: target helper/callsite inventory and ranking, including the V7 roots.
- `CONTROL/WO65133.md`: donor candidate comparison and fixed-grid/axis hypotheses; these remain donor hypotheses.
- `CONTROL/WO65239.md` and `INDEX/catalog_179_consumer_summary.tsv`: query inputs, reader sites, result RAM and downstream-reader census.
- `EVIDENCE/STAGE2_RELEASE2_15TABLE_TRIAGE.md/.tsv`: exact caller/query/sink trace for `0x0E8B0`.
- `EVIDENCE/READER_TRACE_BATCH/index_joins.tsv`: target-hash-pinned reader/extent join, including the six roots separately assigned under WO90133–WO90138.
- `CONTROL/WO65058.md`: detailed query/result/consumer trace for `0x1501C`.
- `CONTROL/WO65290.md`: detailed paired-reader and output-staging evidence for `0x0E708`.
- `CONTROL/WO70094.md`: explicitly shape-only M4R/Kangoo correlations for selected objects; not target semantics.

The six dedicated work orders WO90133–WO90138 remain OPEN for their explicitly requested deeper instruction/branch/caller/sink completion. Their existence is not evidence that their work has been executed. This V1 census does not close those deeper trace assignments or claim full CFG coverage.

## 5. Limits and next validation layer

The current row corpus is sufficient to reject “unread/no target counterpart” as a blanket description, but not to prove all 36 complete call paths. Remaining deeper work is to reconcile, for each root where incomplete, the entire branch-sensitive caller set, exact argument construction, query producer provenance, all output stores and first meaningful consumers. Where the target evidence ends at a dead store, status-only update or unconsumed result, retain that bounded-negative result rather than inventing a physical role.

No M4R name, unit, scale, axis conversion or subsystem assignment is promoted by this report. No XML, ROM, LST, scanner source, or protected baseline was modified.

## 6. Source pins

- V7 XML blob: `88ef1f4490a7ca061d822a341d8183556df34e52`
- Query/consumer register blob: `2e23f9104f19611e60139aeff254593ae1c1b0bf`
- Stage-2 triage TSV blob: `54420ee501472c8d06a71361204e6e8dbe399638`
- Reader-trace batch index blob: `f8631cfc31df2973a956cde3968933460ac09519`

