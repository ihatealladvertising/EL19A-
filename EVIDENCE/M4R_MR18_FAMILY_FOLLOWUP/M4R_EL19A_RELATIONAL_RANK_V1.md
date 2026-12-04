# M4R → EL19A relational candidate ranking — v1

**Status:** Deterministic research ranking; all donor records remain hypotheses, not target proof.
**Target ROM:** `VERSA f501.bin` / `8CMCKRN5`.

## Method and guardrails

Each row is a target candidate × source-scoped donor CHARACTERISTIC declaration. The donor's axis evidence is admitted only by resolving that exact characteristic's own `AXIS_PTS_REF` in the same source A2L and joining its resulting AXIS_PTS `symbol_id` to the crosswalk row for the target axis. An unrelated globally similar donor axis cannot contribute.

The score separates target-value shape (25), exact own-axis relationship (30), source-side donor declaration coherence (15, including characteristic inverse-conversion consistency, axis-to-measurement conversion/input agreement and source FUNCTION edges), variant concordance (5; the M4R variants are correlated, not independent confirmations), and target-side mapping (10). Target conversion agreement and target FUNCTION mapping remain explicitly `UNKNOWN` unless an exact target mapping exists; unknown is not counted as positive evidence. The remaining headroom is deliberately unscored and no tier means semantic equivalence.

Donor-side conversion/function coherence means the declared AXIS_PTS input quantity can be resolved to a source-local MEASUREMENT and conversion/unit/formula declarations agree, plus any source-local FUNCTION definition edge. It does not establish a target-side function match.

## Input and output counts

- Target/donor join rows ranked: **11,207**.
- Source relational records: 36797
- Source CHARACTERISTIC rows: 12405
- Donor own-axis crosswalk rows available: 33866

### Tier distribution

| Tier | Rows |
|---|---:|
| `T2_OWN_AXIS_AND_VALUE_LEAD_WITH_DONOR_CONFLICT` | 2 |
| `T3_OWN_AXIS_ONLY_LEAD` | 2 |
| `T4_VALUE_SHAPE_ONLY` | 217 |
| `T5_WEAK_OR_UNRESOLVED` | 10,986 |

### Own-axis evidence

| Own-axis class | Rows |
|---|---:|
| `MULTI_AXIS_TARGET_SLOT_UNRESOLVED` | 688 |
| `NO_OWN_AXIS_CROSSWALK_ROW` | 8,116 |
| `OWN_AXIS_AFFINE_NORMALIZED_SHAPE_ONLY` | 4 |
| `OWN_AXIS_GENERIC_SHAPE_ONLY` | 213 |
| `OWN_AXIS_NO_MATCH` | 1,869 |
| `OWN_AXIS_RAW_VALUES_UNAVAILABLE` | 51 |
| `OWN_AXIS_WEAK_CORRELATION` | 266 |

## Top-ranked donor hypotheses

Rows are collapsed by target address + donor symbol for this summary; source-specific declarations remain separate in the TSV.

| Target | Donor | Best source row | Score | Tier | Own axis | Value | Variant status |
|---|---|---|---:|---|---|---|---|
| `0X1003E` | `Ctp_raw_p_d_fac` | M4R-712 | 39.0 | `T2_OWN_AXIS_AND_VALUE_LEAD_WITH_DONOR_CONFLICT` | `OWN_AXIS_AFFINE_NORMALIZED_SHAPE_ONLY` | `PEARSON_GE_0_950` | `DUAL_VARIANT_DECLARATION_CONFLICT` |
| `0X110DA` | `Ctp_raw_p_d_fac` | M4R-712 | 39.0 | `T2_OWN_AXIS_AND_VALUE_LEAD_WITH_DONOR_CONFLICT` | `OWN_AXIS_AFFINE_NORMALIZED_SHAPE_ONLY` | `PEARSON_GE_0_950` | `DUAL_VARIANT_DECLARATION_CONFLICT` |
| `0X1003E` | `Ctp_is_d_err_fac` | M4R-712 | 34.0 | `T3_OWN_AXIS_ONLY_LEAD` | `OWN_AXIS_AFFINE_NORMALIZED_SHAPE_ONLY` | `PEARSON_GE_0_900` | `DUAL_VARIANT_DECLARATION_CONFLICT` |
| `0X110DA` | `Ctp_is_d_err_fac` | M4R-712 | 34.0 | `T3_OWN_AXIS_ONLY_LEAD` | `OWN_AXIS_AFFINE_NORMALIZED_SHAPE_ONLY` | `PEARSON_GE_0_900` | `DUAL_VARIANT_DECLARATION_CONFLICT` |
| `0X1501C` | `Ctd_inj_efy_dz` | M4R-712 | 40.0 | `T4_VALUE_SHAPE_ONLY` | `NO_OWN_AXIS_CROSSWALK_ROW` | `PEARSON_GE_0_990` | `DUAL_VARIANT_DECLARATION_CONCORDANT` |
| `0X110DA` | `Ctp_sta_off_ofs` | M4R-746 | 37.0 | `T4_VALUE_SHAPE_ONLY` | `OWN_AXIS_NO_MATCH` | `NORMALIZED_16_BIN_EXACT_SHAPE` | `DUAL_VARIANT_DECLARATION_CONFLICT` |
| `0X1040C` | `ip_cur_ad_sp_tra` | M4R-712 | 36.0 | `T4_VALUE_SHAPE_ONLY` | `OWN_AXIS_NO_MATCH` | `PEARSON_GE_0_970` | `DUAL_VARIANT_DECLARATION_CONCORDANT` |
| `0X104EC` | `Ctp_ajs_gear_rat` | M4R-746 | 36.0 | `T4_VALUE_SHAPE_ONLY` | `OWN_AXIS_GENERIC_SHAPE_ONLY` | `PEARSON_GE_0_990` | `DUAL_VARIANT_DECLARATION_CONFLICT` |
| `0X10974` | `Ctd_inj_efy_dz` | M4R-712 | 36.0 | `T4_VALUE_SHAPE_ONLY` | `NO_OWN_AXIS_CROSSWALK_ROW` | `PEARSON_GE_0_970` | `DUAL_VARIANT_DECLARATION_CONCORDANT` |
| `0X10BC8` | `ip_cur_ad_sp_tra` | M4R-712 | 36.0 | `T4_VALUE_SHAPE_ONLY` | `OWN_AXIS_NO_MATCH` | `PEARSON_GE_0_970` | `DUAL_VARIANT_DECLARATION_CONCORDANT` |
| `0X10E6A` | `ip_cur_ad_sp_tra` | M4R-712 | 36.0 | `T4_VALUE_SHAPE_ONLY` | `NO_OWN_AXIS_CROSSWALK_ROW` | `PEARSON_GE_0_970` | `DUAL_VARIANT_DECLARATION_CONCORDANT` |
| `0X12B0E` | `Ctp_ajs_gear_rat` | M4R-746 | 36.0 | `T4_VALUE_SHAPE_ONLY` | `OWN_AXIS_GENERIC_SHAPE_ONLY` | `PEARSON_GE_0_990` | `DUAL_VARIANT_DECLARATION_CONFLICT` |
| `0X1003E` | `Ctp_ajs_etc_coup_clos` | M4R-746 | 35.0 | `T4_VALUE_SHAPE_ONLY` | `OWN_AXIS_RAW_VALUES_UNAVAILABLE` | `PEARSON_GE_0_990` | `SINGLE_VARIANT_ONLY` |
| `0X1003E` | `Ctp_ajs_etc_coup_sli` | M4R-746 | 35.0 | `T4_VALUE_SHAPE_ONLY` | `OWN_AXIS_RAW_VALUES_UNAVAILABLE` | `PEARSON_GE_0_990` | `SINGLE_VARIANT_ONLY` |
| `0X104EC` | `Ctp_ajs_etc_coup_clos` | M4R-746 | 35.0 | `T4_VALUE_SHAPE_ONLY` | `OWN_AXIS_RAW_VALUES_UNAVAILABLE` | `PEARSON_GE_0_990` | `SINGLE_VARIANT_ONLY` |

## Required interpretation limits

- `target_conversion_agreement` and `target_function_agreement` are not inferred from donor declarations. They are `UNKNOWN` in this version because no general target-to-donor conversion/function map has been established.
- M4R-746 and M4R-712 are related variants; dual-version declaration concordance is grouped as correlated support, never treated as two independent votes.
- Pearson/normalized shape evidence is capped at 25/100 and cannot create a high tier without own-axis evidence.
- Missing own axes, missing crosswalk rows and explicit axis conflicts are separately labelled.
- No EL19A symbol, unit, scaling, conversion, physical domain or XML field is changed by ranking.

## Input SHA-256

- `relational_jsonl_gz`: `4f3c0c6825b606039f38a665d22ad3208d7c1cd7379e3c29065c0b59c8c5f85e`
- `target_join_tsv_gz`: `df955d9669190c4fc292968d237cd5ac55f3052cc1c5705e5570f775476b9073`
- `axis_crosswalk_tsv_gz`: `1a1b65873bef28862ec66c600e986e1e9bc839fa099cecdc47f8f7377f32e421`

Generated by `tools/rank_m4r_el19a_relational_candidates.py`; output manifest records exact counts and hashes.
