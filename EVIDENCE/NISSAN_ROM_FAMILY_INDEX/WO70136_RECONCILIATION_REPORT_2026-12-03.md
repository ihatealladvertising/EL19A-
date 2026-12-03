# WO70136 - Donor Axis-Only and Shared-Axis Reconciliation (2026-12-03)

**Worker:** 2  
**Work order:** WO70136  
**Status:** BOUNDED COMPLETE (pending publication/readback)  
**Findings disposition:** RECORD_ONLY (structural axis leads; no target-side semantic claim).

## 1. Inputs and accessibility

- Staging directory `E:\Nissan Consult\_staging_profiles`: readable.
- Source entries: 78 (811,020,034 bytes); 36 compare JSONs and 37 profile JSONs.
- Distinct compare donor SHAs: 36.
- File-level SHA-256 inventory: `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/WO70136_SOURCE_INVENTORY_2026-12-03.tsv`.

Original staging files were opened read-only and were not modified.

## 2. Record reconstruction

- Exact axis-vector matches: **3612**.
- Classification: `{"axis_only":2077,"exact_table_and_axes":1526,"incomplete_axis":9}`.
- Published-status: `{"missing_from_published_tsv":1131,"out_of_target_population":1147,"partially_represented":77,"represented_in_published_tsv":1257}`.
- Consumer-target memberships: 4021; 2773 target the 167 unmapped population.
- Axis-only records (no exact table payload pair): **2077**.
- Axis-only records missing/partial against the published TSV: **1167**.
- Axis-only records outside the 167-target population: 831.
- Incomplete/modified axis relationships from table pairs: 609.
- Unified shared-axis QA rows: 4221.
- Exact duplicate records excluded: 0.

Each axis-only row carries donor ROM SHA-256, donor part/FID/CPU, donor table address,
donor axis address/ID/role/count/type/raw values, target VERSA SHA-256, target table,
target axis address/ID/role/count/type/raw values, source compare filename and record index.
Axis role is resolved from the profile's explicit `axis1`/`axis2` table links; unresolved
roles are labelled `unresolved_role` rather than guessed.

## 3. Reconciliation to the published target-level counts

The published `shared_axis_count_for_target` column is reproduced exactly when the
staging axis vectors are restricted to consumer targets that already have a TSV row:
the published sum is **1418** and the recomputed in-population membership sum is **2773** (of which 1418 are published and 1355 are missing).

- Reconciliation groups: 2216.
- Exact matches: 849.
- Missing from published TSV: 693.
- Out-of-population target addresses: 674.
- Value mismatches: 0.

The missing rows are the axis-only records the target-level TSV could not carry:
the TSV is keyed by target table and donor table, while the staging comparison also
records axis vectors whose target consumer table had no table-level correspondence.

WO90027 (`PROFILED_DONOR_VERSA_MATCHES_2026-12-03_QA_V1.json`) corrected the named-cohort
aggregates from the published TSV and explicitly left `shared_axes_only` at
`PENDING_ORIGINAL_COMPARE_PROFILE_RECORDS`. This WO independently reproduces the same
six checkpoints and resolves that pending item from the original staging compare/profile
JSONs; WO90027's artifact is preserved and is not overwritten.

## 4. Corrected cohort aggregates

| Cohort | Exact table+axes | Incomplete axes | Distinct targets | Checkpoint |
|---|---:|---:|---:|---|
| EE310 | 105 | 6 | 91 | REPRODUCED |
| EM62B | 41 | 6 | 37 | REPRODUCED |
| Qashqai | 74 | 10 | 67 | REPRODUCED |
| CF48D | 37 | 3 | 32 | REPRODUCED |
| Juke | 57 | 6 | 39 | REPRODUCED |
| 2JCSXKDF | 156 | 10 | 65 | REPRODUCED |

All supplied checkpoints are reproduced from the published 2,431-row TSV filtered by
full donor SHA-256. The prior `cohort_evaluation` zeros are a reporting defect, not a
data absence. `2JCSXKDF` is computed from its defined two-member set and is not derived
by summing unrelated cohort rows.

## 5. Validation

```
python tools/wo70136_donor_axis_qa.py --staging-dir "E:\Nissan Consult\_staging_profiles"
python -m unittest tests.test_wo70136_donor_axis_qa -v
```

- `EE310`: expected 105/6/91, computed 105/6/91 -> REPRODUCED.
- `EM62B`: expected 41/6/37, computed 41/6/37 -> REPRODUCED.
- `Qashqai`: expected 74/10/67, computed 74/10/67 -> REPRODUCED.
- `CF48D`: expected 37/3/32, computed 37/3/32 -> REPRODUCED.
- `Juke`: expected 57/6/39, computed 57/6/39 -> REPRODUCED.
- `2JCSXKDF`: expected 156/10/65, computed 156/10/65 -> REPRODUCED.

## 6. Outputs

| Artifact | Bytes | Rows | SHA-256 |
|---|---:|---:|---|
| `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/WO70136_SOURCE_INVENTORY_2026-12-03.tsv` | 24,425 | 78 | `ed2bb4b6481b894ba0bced4f7e951ca445b646a240784e544b09ac1a3f7fdd01` |
| `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/WO70136_AXIS_ONLY_RECORDS_2026-12-03.tsv` | 4,062,191 | 2077 | `7afa8003c7228bcfb0a123efebefcbc616b4187bdb2da113b14734815f09b694` |
| `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/WO70136_SHARED_AXIS_QA_2026-12-03.tsv` | 7,928,743 | 4221 | `e2ba42ce7541b1e91f06aa2d023d5c40ba59953603daba01ef779398e3790a7c` |
| `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/WO70136_SHARED_AXIS_COUNT_RECONCILIATION_2026-12-03.tsv` | 394,996 | 2216 | `c0c8df73ef072991d05d78985a676586e8f6154f20d25fff93bb485cb1276669` |
| `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/WO70136_COHORT_TARGET_ROWS_2026-12-03.tsv` | 161,190 | 521 | `58274ee4e66201d67ee9e3685f275529bdf03669e79aa673cb98e3422d77a49e` |
| `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/WO70136_DONOR_SHA_COHORT_MEMBERSHIP_2026-12-03.tsv` | 3,868 | 7 | `a46028584268d133b1d9e40395284b5f2f2d201a99e3039a71f562ba11845652` |
| `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/WO70136_COHORT_AGGREGATES_CORRECTED_2026-12-03.json` | 17,305 |  | `77c5fb95754439d8275299a0aa5f3142cd99b604180f5c7b7ef88ec0cd94ff4c` |
| `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/WO70136_COHORT_AGGREGATES_CORRECTED_2026-12-03.md` | 4,361 |  | `cbf36ab30b6a85aa66cad8ba93785ee17de7c7ad2a72b327dd2d5bfa172861b1` |

## 7. Unresolved boundaries

- Donor and target calibration-object names/symbols are absent from the binary staging profiles.
- Axis/table conversion (COMPU method) is absent from the binary staging profiles; no physical conversion is inferred.
- The published 2026-12-02 target-level shared-axis counts cannot be regenerated from a committed generator (no generator is in the repository); this WO reconciles them from the staging axis vectors instead.
- 1,147 axis records have no consumer target inside the 167-target unmapped population; they are preserved as out-of-population evidence.

No donor table/axis symbol, COMPU method or target semantic identity is fabricated.
No WO90026 historical artifact was overwritten.
