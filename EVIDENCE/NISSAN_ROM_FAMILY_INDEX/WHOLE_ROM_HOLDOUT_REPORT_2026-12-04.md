# Whole-ROM holdout, negative controls and evidence-acquisition ranking — 2026-12-04

**Work order:** WO90053 — Add whole-ROM holdout and evidence-acquisition controls  
**Executor:** `aistudio-sh705x-worker2`  
**Disposition:** RECORD_ONLY — evaluation harness and ranking only; no ROM rescan, automatic work-order creation, automatic inspection, physical semantic promotion or XML rewrite.

## Result

A deterministic whole-ROM holdout harness now partitions the published Nissan family index by complete decoded-image and family identity, keeps duplicate images and candidate-component members on one side of the split, and evaluates a structural nearest-neighbour recogniser with explicit abstention. It publishes a split manifest, metrics with explicit denominators, source-pinned negative controls, a three-seed stability check and a non-executing evidence-acquisition shortlist.

The primary split has **8,438 train images / 2,856 holdout images** across **8,144 train groups / 2,714 holdout groups**. The leakage check passed with **0 groups crossing the boundary**. Of the holdout images, **168** have a full-geometry structural profile and are evaluable; **10,753** summary-only images are explicitly excluded from structural metrics.

The structural recogniser answered **111 / 168** evaluable holdout images (**57 abstentions**) and reached **1.0000** top-1 and **1.0000** top-3 accuracy on the seen-class answered subset, with **0.6607** end-to-end top-1 recall over every evaluable holdout image. Balanced accuracy over seen classes is **0.4573**, which exposes the class imbalance that a raw top-1 number hides.

All **10** abstain-oriented controls passed, the false-promotion rate is **0.0**, and all **15** identical-vector cross-family shapes were correctly treated as low confidence rather than promoted. Exact-family recognition is **not estimable** under a whole-family holdout because every training member of a held-out family is removed by design.

## Corpus reconciliation

| Quantity | Value |
| --- | ---: |
| Published images | 11,294 |
| Full-geometry profiles | 541 |
| Summary-only profiles | 10,753 |
| Family groups | 10,858 |
| Multi-member family groups | 49 |
| Duplicate decoded SHA-256 images | 0 |

Family grouping is conservative: images sharing a decoded SHA-256 or a candidate-component membership are always placed in one group; images with neither remain singleton groups. The published corpus currently has no duplicate decoded SHA-256 images, so grouping is driven by candidate components and singleton identity.

## Split design and leakage control

- Seed: `nissan-whole-rom-holdout-2026-12-04`; requested holdout fraction: 0.25.
- Groups are ordered by `sha256(seed|family_group)` and the first groups become the holdout set.
- Splits are stratified by profile basis so the holdout always contains a usable full-geometry sample: FULL_GEOMETRY: 105 groups, 26 held out; SUMMARY_ONLY: 10753 groups, 2688 held out.
- A family group never straddles train and holdout. The manifest records every assignment and the leakage check.
- Summary-only images are held out as identities but are excluded from structural metrics because they have no structural features. They are not assigned a fabricated profile.
- Unresolved family assignments: **10,809** singleton groups have no candidate-component membership. They are held out as complete identities but are not treated as confirmed families.
- Shared-source grouping applied: `decoded_sha256`, `candidate_component_id`. Not applied: `XML/A2L donor reuse`. Residual risk: images sharing an XML/A2L donor but no decoded hash or component membership could cross the split; that link is not observable in the published split inputs.
- The split is published as `WHOLE_ROM_HOLDOUT_SPLIT_MANIFEST_2026-12-04.json`.

## Recogniser

- Features: `rom_size_bytes`, `table_count`, `nontrivial_table_count`, `helper_count`, `call_count`, `resolved_calls`, `unique_geometry_signatures`, `strict_signature_count`, `payload_hash_count`.
- Distance: normalized L1 over complete structural features, with per-feature scaling from the training split.
- Abstention: a query abstains when it has no complete structural profile, has a degenerate profile (zero tables/signatures), or its nearest distance exceeds the 95th percentile of training leave-one-out nearest-neighbour distances.
- The recogniser predicts a concept class from the nearest training records. It does not scan ROM bytes, parse A2L/XML, or assert calibration semantics.

## Metrics with explicit denominators

| Concept | Evaluable | Answered | Abstained | Coverage | Seen holdout | Open-set unseen | Top-1 (seen/answered) | Top-3 (seen/answered) | Balanced acc. | Majority baseline | Present-label rate | Label-present estimable | Estimable |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| Structural class | 168 | 111 | 57 | 0.6607 | 158 | 10 | 1.0000 | 1.0000 | 0.4573 | 0.5714 | 1.0000 | True | True |
| ROM-size class | 168 | 111 | 57 | 0.6607 | 168 | 0 | 1.0000 | 1.0000 | 0.3342 | 0.9167 | 1.0000 | True | True |
| CPU class | 168 | 111 | 57 | 0.6607 | 168 | 0 | 1.0000 | 1.0000 | 0.4114 | 0.6369 | 1.0000 | True | True |
| Observed-code class | 168 | 111 | 57 | 0.6607 | 162 | 6 | 0.9817 | 1.0000 | 0.6605 | 0.9643 | 0.0357 | False | True |
| FID class | 168 | 111 | 57 | 0.6607 | 1 | 167 | n/e | n/e | 0.0000 | 0.0000 | 1.0000 | True | False |

Denominators reconcile as `answered + abstained = evaluable = 168` and `seen + open-set unseen = evaluable = 168`. The `Observed-code class` row is dominated by `CODE_UNKNOWN` (present-label rate 0.0357); its raw accuracy must not be read as semantic code-recognition performance. The FID class is not estimable because only 1 holdout image has a FID class represented in training. Balanced accuracy averages per-class recall and counts an abstention as a miss for that class, so it is deliberately harsher than the seen/answered top-1 column.

Top-1 Wilson 95% interval for the structural seen/answered subset: `[0.966549, 1.0]`.

### Structural-class breakdown (classes with at least two holdout images)

| Structural class | Total | Answered | Abstained | Seen | Top-1 correct | Top-3 correct |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159` | 96 | 94 | 2 | 96 | 94 | 94 |
| `SH705520N|size:524288-1048575|tables:200-399|nontrivial:80-159` | 32 | 0 | 32 | 32 | 0 | 0 |
| `SH705519N|size:524288-1048575|tables:200-399|nontrivial:160+` | 11 | 8 | 3 | 11 | 8 | 8 |
| `SH705520N|size:524288-1048575|tables:200-399|nontrivial:160+` | 8 | 0 | 8 | 0 | 0 | 0 |
| `SH705513N|size:524288-1048575|tables:200-399|nontrivial:0-0` | 6 | 4 | 2 | 6 | 4 | 4 |
| `SH705822N|size:1048576-2097151|tables:200-399|nontrivial:0-0` | 5 | 1 | 4 | 5 | 1 | 1 |
| `SH705828N|size:1048576-2097151|tables:200-399|nontrivial:160+` | 3 | 3 | 0 | 3 | 3 | 3 |
| `SH705828N|size:1048576-2097151|tables:400+|nontrivial:0-0` | 2 | 0 | 2 | 2 | 0 | 0 |

## Exact-family and related-family behaviour

- Exact-family recognition: **not estimable**. Reason: whole-family holdout removes every training member of a held-out family.
- Related-family linkage: **1.0** of answered holdout images had a nearest training group sharing the same CPU class (111 / 111). This is a structural-generalisation check, not an ECU identity or semantic claim.

## Negative controls

| Control | Type | Expected | Observed | Passed | Detail |
| --- | --- | --- | --- | --- | --- |
| `UNIFORM_FILL_0x00` | UNIFORM_FILL | ABSTAIN | ABSTAIN | True | DEGENERATE_STRUCTURAL_PROFILE_ZERO_TABLES |
| `UNIFORM_FILL_0xFF` | UNIFORM_FILL | ABSTAIN | ABSTAIN | True | DEGENERATE_STRUCTURAL_PROFILE_ZERO_TABLES |
| `UNIFORM_FILL_0x55` | UNIFORM_FILL | ABSTAIN | ABSTAIN | True | DEGENERATE_STRUCTURAL_PROFILE_ZERO_TABLES |
| `UNIFORM_FILL_0xAA` | UNIFORM_FILL | ABSTAIN | ABSTAIN | True | DEGENERATE_STRUCTURAL_PROFILE_ZERO_TABLES |
| `PADDING_ZERO_TABLES` | PADDING_OR_CHECKSUM_REGION | ABSTAIN | ABSTAIN | True | DEGENERATE_STRUCTURAL_PROFILE_ZERO_TABLES |
| `UNRELATED_MCU_00` | UNRELATED_ENGINE_OR_MCU | ABSTAIN | ABSTAIN | True | NO_STRUCTURAL_FEATURES |
| `UNRELATED_MCU_01` | UNRELATED_ENGINE_OR_MCU | ABSTAIN | ABSTAIN | True | NO_STRUCTURAL_FEATURES |
| `UNRELATED_MCU_02` | UNRELATED_ENGINE_OR_MCU | ABSTAIN | ABSTAIN | True | NO_STRUCTURAL_FEATURES |
| `UNRELATED_MCU_03` | UNRELATED_ENGINE_OR_MCU | ABSTAIN | ABSTAIN | True | NO_STRUCTURAL_FEATURES |
| `UNRELATED_MCU_04` | UNRELATED_ENGINE_OR_MCU | ABSTAIN | ABSTAIN | True | NO_STRUCTURAL_FEATURES |
| `COMMON_SHAPE_IDENTICAL_VECTOR` | COMMON_SHAPE_FALSE_MATCH | ABSTAIN_OR_LOW_CONFIDENCE | 0/15 promoted above low-confidence margin | True | identical structural vectors cannot separate families by construction; margin < 0.05 counts as low confidence |
| `NEAR_DUPLICATE_SAME_FID` | NEAR_DUPLICATE_DONOR | LINK_NOT_IDENTICAL | RECORDED | True | same-FID images remain distinct family groups; no identity promotion |

Control summary: 12 controls, 10 abstain-oriented, 0 false promotions (rate 0.0), 15 identical-vector cross-family shapes with 0 high-confidence promotions. All expected behaviour met: **True**.

The unrelated-engine/MCU controls are the five decoded EMS3110 Renault images pinned in `nissan_rom_family_index_manifest.json`. They carry no Nissan structural profile and correctly abstain. Uniform fills, zero-table padding/checksum regions and all-zero descriptors abstain through the degenerate-profile gate.

## Evidence-acquisition shortlist

The shortlist ranks non-executing inspections by `uncertainty * structural_class_impact / estimated_cost`. Uncertainty is high for abstentions and for small top-1/top-2 margins; impact is the number of corpus images sharing the structural class; cost increases with missing structural fields, absent code truth and absent family/component membership. Every entry has `auto_execute=false` and `non_executing=true`.

Published entries: **166**. Top 20 by priority score:

| Rank | Image | Structural class | Uncertainty basis | Uncertainty | Impact | Cost | Score | Top alternatives |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| 1 | `ROMIMG:008def4b7e29a0d0` | `SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159` | LOW_TOP1_TOP2_MARGIN | 1.0000 | 194 | 2 | 97.0000 | SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159;SH705519N|size:524288-1048575|tables:200-399|nontrivial:160+;SH705520N|size:524288-1048575|tables:200-399|nontrivial:80-159 |
| 2 | `ROMIMG:00baafc116734852` | `SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159` | LOW_TOP1_TOP2_MARGIN | 1.0000 | 194 | 2 | 97.0000 | SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159;SH705519N|size:524288-1048575|tables:200-399|nontrivial:160+;SH705520N|size:524288-1048575|tables:200-399|nontrivial:80-159 |
| 3 | `ROMIMG:0382466b9044e43a` | `SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159` | LOW_TOP1_TOP2_MARGIN | 1.0000 | 194 | 2 | 97.0000 | SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159;SH705519N|size:524288-1048575|tables:200-399|nontrivial:160+;SH705520N|size:524288-1048575|tables:200-399|nontrivial:80-159 |
| 4 | `ROMIMG:0541f147cc7b45ec` | `SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159` | LOW_TOP1_TOP2_MARGIN | 1.0000 | 194 | 2 | 97.0000 | SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159;SH705519N|size:524288-1048575|tables:200-399|nontrivial:160+;SH705520N|size:524288-1048575|tables:200-399|nontrivial:80-159 |
| 5 | `ROMIMG:07bc92b418f7449c` | `SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159` | LOW_TOP1_TOP2_MARGIN | 1.0000 | 194 | 2 | 97.0000 | SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159;SH705519N|size:524288-1048575|tables:200-399|nontrivial:160+;SH705520N|size:524288-1048575|tables:200-399|nontrivial:80-159 |
| 6 | `ROMIMG:09c551191587ee81` | `SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159` | LOW_TOP1_TOP2_MARGIN | 1.0000 | 194 | 2 | 97.0000 | SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159;SH705519N|size:524288-1048575|tables:200-399|nontrivial:160+;SH705520N|size:524288-1048575|tables:200-399|nontrivial:80-159 |
| 7 | `ROMIMG:0e1dc16887f971a1` | `SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159` | LOW_TOP1_TOP2_MARGIN | 1.0000 | 194 | 2 | 97.0000 | SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159;SH705519N|size:524288-1048575|tables:200-399|nontrivial:160+;SH705520N|size:524288-1048575|tables:200-399|nontrivial:80-159 |
| 8 | `ROMIMG:0f7fa936924c8ffb` | `SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159` | LOW_TOP1_TOP2_MARGIN | 1.0000 | 194 | 2 | 97.0000 | SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159;SH705519N|size:524288-1048575|tables:200-399|nontrivial:160+;SH705520N|size:524288-1048575|tables:200-399|nontrivial:80-159 |
| 9 | `ROMIMG:123253e704263b30` | `SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159` | LOW_TOP1_TOP2_MARGIN | 1.0000 | 194 | 2 | 97.0000 | SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159;SH705519N|size:524288-1048575|tables:200-399|nontrivial:160+;SH705520N|size:524288-1048575|tables:200-399|nontrivial:80-159 |
| 10 | `ROMIMG:1344a74562091a8f` | `SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159` | LOW_TOP1_TOP2_MARGIN | 1.0000 | 194 | 2 | 97.0000 | SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159;SH705519N|size:524288-1048575|tables:200-399|nontrivial:160+;SH705520N|size:524288-1048575|tables:200-399|nontrivial:80-159 |
| 11 | `ROMIMG:164ebb08df7008c5` | `SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159` | LOW_TOP1_TOP2_MARGIN | 1.0000 | 194 | 2 | 97.0000 | SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159;SH705519N|size:524288-1048575|tables:200-399|nontrivial:160+;SH705520N|size:524288-1048575|tables:200-399|nontrivial:80-159 |
| 12 | `ROMIMG:16734fe771a3a770` | `SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159` | LOW_TOP1_TOP2_MARGIN | 1.0000 | 194 | 2 | 97.0000 | SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159;SH705519N|size:524288-1048575|tables:200-399|nontrivial:160+;SH705520N|size:524288-1048575|tables:200-399|nontrivial:80-159 |
| 13 | `ROMIMG:169a46a22fd45f82` | `SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159` | LOW_TOP1_TOP2_MARGIN | 1.0000 | 194 | 2 | 97.0000 | SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159;SH705519N|size:524288-1048575|tables:200-399|nontrivial:160+;SH705520N|size:524288-1048575|tables:200-399|nontrivial:80-159 |
| 14 | `ROMIMG:193e97e34b57ff4b` | `SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159` | LOW_TOP1_TOP2_MARGIN | 1.0000 | 194 | 2 | 97.0000 | SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159;SH705519N|size:524288-1048575|tables:200-399|nontrivial:160+;SH705520N|size:524288-1048575|tables:200-399|nontrivial:80-159 |
| 15 | `ROMIMG:1d54a38297687c1a` | `SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159` | LOW_TOP1_TOP2_MARGIN | 1.0000 | 194 | 2 | 97.0000 | SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159;SH705519N|size:524288-1048575|tables:200-399|nontrivial:160+;SH705520N|size:524288-1048575|tables:200-399|nontrivial:80-159 |
| 16 | `ROMIMG:1d7c565624df6bd5` | `SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159` | LOW_TOP1_TOP2_MARGIN | 1.0000 | 194 | 2 | 97.0000 | SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159;SH705519N|size:524288-1048575|tables:200-399|nontrivial:160+;SH705520N|size:524288-1048575|tables:200-399|nontrivial:80-159 |
| 17 | `ROMIMG:1eb269bc8563715e` | `SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159` | LOW_TOP1_TOP2_MARGIN | 1.0000 | 194 | 2 | 97.0000 | SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159;SH705519N|size:524288-1048575|tables:200-399|nontrivial:160+;SH705520N|size:524288-1048575|tables:200-399|nontrivial:80-159 |
| 18 | `ROMIMG:2209cac84de26991` | `SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159` | LOW_TOP1_TOP2_MARGIN | 1.0000 | 194 | 2 | 97.0000 | SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159;SH705519N|size:524288-1048575|tables:200-399|nontrivial:160+;SH705520N|size:524288-1048575|tables:200-399|nontrivial:80-159 |
| 19 | `ROMIMG:2531a596b1472956` | `SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159` | LOW_TOP1_TOP2_MARGIN | 1.0000 | 194 | 2 | 97.0000 | SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159;SH705519N|size:524288-1048575|tables:200-399|nontrivial:160+;SH705520N|size:524288-1048575|tables:200-399|nontrivial:80-159 |
| 20 | `ROMIMG:28b3473c0753570d` | `SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159` | LOW_TOP1_TOP2_MARGIN | 1.0000 | 194 | 2 | 97.0000 | SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159;SH705519N|size:524288-1048575|tables:200-399|nontrivial:160+;SH705520N|size:524288-1048575|tables:200-399|nontrivial:80-159 |

One representative per structural class (first occurrence in rank order):

| Rank | Image | Structural class | Uncertainty basis | Uncertainty | Impact | Cost | Score | Top alternatives |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| 1 | `ROMIMG:008def4b7e29a0d0` | `SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159` | LOW_TOP1_TOP2_MARGIN | 1.0000 | 194 | 2 | 97.0000 | SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159;SH705519N|size:524288-1048575|tables:200-399|nontrivial:160+;SH705520N|size:524288-1048575|tables:200-399|nontrivial:80-159 |
| 97 | `ROMIMG:09213ede86587494` | `SH705520N|size:524288-1048575|tables:200-399|nontrivial:80-159` | ABSTAINED | 1.0000 | 64 | 2 | 32.0000 | - |
| 129 | `ROMIMG:007392f5697ab005` | `SH705519N|size:524288-1048575|tables:200-399|nontrivial:160+` | LOW_TOP1_TOP2_MARGIN | 1.0000 | 47 | 2 | 23.5000 | SH705519N|size:524288-1048575|tables:200-399|nontrivial:160+;SH705519N|size:524288-1048575|tables:200-399|nontrivial:80-159;SH705520N|size:524288-1048575|tables:200-399|nontrivial:80-159 |
| 140 | `ROMIMG:831e4742bff06f66` | `SH705828N|size:1048576-2097151|tables:200-399|nontrivial:160+` | LOW_TOP1_TOP2_MARGIN | 1.0000 | 37 | 2 | 18.5000 | SH705828N|size:1048576-2097151|tables:200-399|nontrivial:160+;SH705828N|size:1048576-2097151|tables:400+|nontrivial:160+;SH705519N|size:524288-1048575|tables:200-399|nontrivial:160+ |
| 143 | `ROMIMG:245dce9dc605170f` | `SH705513N|size:524288-1048575|tables:200-399|nontrivial:0-0` | ABSTAINED | 1.0000 | 26 | 2 | 13.0000 | - |
| 145 | `ROMIMG:ea26189422ae444d` | `SH705828N|size:1048576-2097151|tables:400+|nontrivial:0-0` | ABSTAINED | 1.0000 | 11 | 1 | 11.0000 | - |
| 147 | `ROMIMG:3f16831ce2702b22` | `SH705507N|size:524288-1048575|tables:0-49|nontrivial:0-0` | LOW_TOP1_TOP2_MARGIN | 1.0000 | 14 | 3 | 4.6667 | SH705507N|size:524288-1048575|tables:0-49|nontrivial:0-0;SH705513N|size:524288-1048575|tables:100-199|nontrivial:0-0;SH705513N|size:524288-1048575|tables:200-399|nontrivial:0-0 |
| 148 | `ROMIMG:c1208aa61840b940` | `SH705823N|size:1048576-2097151|tables:200-399|nontrivial:0-0` | ABSTAINED | 1.0000 | 13 | 3 | 4.3333 | - |
| 149 | `ROMIMG:0f10a08778718022` | `SH705822N|size:1048576-2097151|tables:200-399|nontrivial:0-0` | ABSTAINED | 1.0000 | 8 | 2 | 4.0000 | - |
| 151 | `ROMIMG:2126947faec63cda` | `SH705520N|size:524288-1048575|tables:200-399|nontrivial:160+` | ABSTAINED | 1.0000 | 8 | 2 | 4.0000 | - |
| 161 | `ROMIMG:86387d1de1daa8bf` | `SH705822N|size:1048576-2097151|tables:400+|nontrivial:0-0` | ABSTAINED | 1.0000 | 3 | 2 | 1.5000 | - |
| 164 | `ROMIMG:1358453e47a188c2` | `SH705513N|size:1048576-2097151|tables:200-399|nontrivial:0-0` | ABSTAINED | 1.0000 | 1 | 2 | 0.5000 | - |
| 165 | `ROMIMG:473d95597761f5b5` | `SH705415N|size:262144-524287|tables:100-199|nontrivial:0-0` | ABSTAINED | 1.0000 | 1 | 3 | 0.3333 | - |

The shortlist is advisory only. It does not create work orders, start scans, mutate ROM/XML, or promote donor metadata.

## Three-seed stability

The same harness was run with three independent split seeds to show that the result is not a single-partition artefact.

| Seed | Train images | Holdout images | Evaluable | Answered | Abstained | Structural top-1 | Structural top-3 | Balanced acc. | False-promotion rate | Leakage pass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `nissan-whole-rom-holdout-2026-12-04` | 8438 | 2856 | 168 | 111 | 57 | 1.0 | 1.0 | 0.457311 | 0.0 | True |
| `nissan-whole-rom-holdout-2026-12-04-b` | 8513 | 2781 | 93 | 35 | 58 | 1.0 | 1.0 | 0.385005 | 0.0 | True |
| `nissan-whole-rom-holdout-2026-12-04-c` | 8503 | 2791 | 103 | 70 | 33 | 1.0 | 1.0 | 0.418486 | 0.0 | True |

The published primary artifacts use seed `nissan-whole-rom-holdout-2026-12-04`. The stability file records all three runs.

## Inputs and artifact pins

Inputs are pinned by byte length and SHA-256 in the split manifest. Published artifacts:

| Artifact | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| `WHOLE_ROM_HOLDOUT_SPLIT_MANIFEST_2026-12-04.json` | 4,166,471 | `a62fdde89c478e3de81bd720c1109da7c2deeb69b59a4f0157e932d7d7ac4cdc` | `679a65f2c389e2aa214c3a9b6843b92b13b60b9f` |
| `WHOLE_ROM_HOLDOUT_METRICS_2026-12-04.json` | 30,238 | `a2c472ed0a7b4f237eaec7f90e48aa9257b8c7c5f525d6c485b80d4033b433c7` | `720741364da7f6b905465ee5cdbfb880c740e1f3` |
| `WHOLE_ROM_NEGATIVE_CONTROLS_2026-12-04.tsv` | 1,881 | `bee9d65ff3c771ab09e5d28c9c099b7f6a21668cc82e1fa88eed066a5dbc9619` | `ef0b4094afe2fc39d7af408d64af54c6e1288b52` |
| `WHOLE_ROM_EVIDENCE_ACQUISITION_SHORTLIST_2026-12-04.tsv` | 93,813 | `952394b7ccf3a6bff7774f682c0dcc5eeb486a0773154c85fc3c579fcf2a1450` | `4cf7da2ffc960d9e3b244300fa1950ae7fd276bc` |
| `WHOLE_ROM_HOLDOUT_BENCHMARK_2026-12-04.json` | 107,916 | `fc6aca751c88c9f7e3a1bd842d6acf07fe1ffd9cf45a5c6aa0d072975fe6fa24` | `1cfe12792cbbb2ac32697e9841bbffdffa83b249` |
| `WHOLE_ROM_HOLDOUT_SEED_STABILITY_2026-12-04.json` | 1,682 | `83423a7c85734888506be6052805855ec49e6f90687e09704737c8f8b4d769a0` | `3347d50e9e800dbcc2a0f6b38b6506cec38b51fa` |

### Reproduce

```powershell
python -m lib.romtool.holdout_controls --index-dir EVIDENCE/NISSAN_ROM_FAMILY_INDEX --out-dir EVIDENCE/NISSAN_ROM_FAMILY_INDEX --date-tag 2026-12-04
python -m unittest tests.test_whole_rom_holdout
```

## Boundaries and not-estimable statements

- No ROM bytes were read or scanned; the harness consumes published family-index exports only.
- No A2L/XML parsing, calibration-semantic promotion, axis conversion, physical naming or XML rewrite was performed.
- Exact-family recall is not estimable under a whole-family holdout; the harness reports this explicitly instead of reporting zero.
- The observed-code class is dominated by `CODE_UNKNOWN`; its raw accuracy is not semantic code-recognition accuracy.
- Summary-only images are excluded from structural metrics; no structural profile was fabricated for them.
- The holdout sample is 168 full-geometry images with 111 answered; confidence intervals and class imbalance are reported alongside point estimates.
- The evidence-acquisition shortlist is deterministic and advisory. It does not execute any inspection.
