> **Historical snapshot — superseded.** This V1 reconciliation was generated before the current V1 benchmark JSON included the pattern-association results. Its `pattern_first` statement of 0/59 association edges is stale. Use [WO90344_RECONCILIATION_V2.md](WO90344_RECONCILIATION_V2.md) and the corresponding JSON/TSV for current reconciled values.

# WO90344 Pattern-First Axis Benchmark — Reconciliation & Acceptance Evidence (V1)

- **Work order:** WO90344 (governing calibration WO90341)
- **Reconciliation schema:** `wo90344-reconciliation-v1` / schema `wo90344-pattern-first-axis-benchmark-v1`
- **Machine-readable reconciliation:** `EVIDENCE/WO90344_RECONCILIATION_V1.json`
- **Per-vector / per-anchor reconciliation:** `EVIDENCE/WO90344_RECONCILIATION_V1.tsv` (101 rows: 59 EL19A + 42 EM43A; 30 columns)
- **Benchmark being reconciled:** `EVIDENCE/WO90344_PATTERN_FIRST_AXIS_BENCHMARK_V1.json` (sha256 `91d5ccfdfee76dc0be011f4ea4c8dd63f45dfa36e14780db7dca44ad9ea88d63`) and `.md` (sha256 `3bcfac0851c843fe586b93cd59f205c4a5ecf8049dda273f53cea34eb660ca6a`)
- **Source revision:** `ce7b0f4833a977aac34cc710a07c06834dcd1f34` (main; benchmark tooling committed in `2708fea9` / `d630d812`)
- **Environment:** Python 3.12.10 (MSC v.1943 64-bit AMD64) on Windows-10-10.0.19045-SP0; invoked as `python` (`python3` not on PATH).
- **Disposition:** PARTIAL / OPEN

This reconciliation layer does **not** alter benchmark semantics. It documents (1) that every null in the V1 JSON is legitimate and mode-appropriate, (2) that every aggregate reproduces exactly from the underlying per-vector / per-anchor records, (3) the EM43A combined-vs-per-class adjudication (a counting-definition distinction, not a defect), (4) metric separation, and (5) remaining gaps honestly.

## 1. Population

| Population | Records | Denominator | Classes |
|---|---|---|---|
| EL19A verified ROM axes | 59 | 59 | uint16 44 / uint8 15; counts 8→29, 16→18, 32→12; shapes strictly_increasing 57 / non_strict 2 |
| EM43A calibration anchors | 42 | 42 | uprev_oem_source 15, uprev_mirror_page 14, helper_axis_positive 10, helper_map_positive 1, scalar_data_use_target 2 |

Benchmark runs: 5 EL19A strategies (`helper_bounded`, `helper_cfg`, `pattern_first`, `hybrid_bounded`, `hybrid_cfg`) and 5 EM43A strategies (`helper_bounded_alias`, `helper_cfg_alias`, `pattern_first_no_alias`, `pattern_first_alias`, `hybrid_cfg_alias`). Cross-ROM EL19A-vs-EM43A and EL19A-vs-M4R runs are descriptive only (`is_target_proof=false`, `semantic_equivalence_asserted=false`).

## 2. Null resolution (all 189 nulls legitimate)

Every `null` in the V1 JSON is mode-appropriate — no genuine data gaps. Classification:

| Class | Count | Meaning |
|---|---:|---|
| `map_only_field_not_applicable` | 116 | `axis_view` / `parent_map_address` are null when the vector is not map-backed. EL19A: 58/59 are scalar/compare candidates; only `AX-0CD56-2-16` (16×16 UWORD map) carries a view. |
| `scan_diff_subfield_not_produced_by_run_mode` | 22 | `alias_resolved_arguments_*` / `cfg_function_count_*` subfields exist only when scan_diff/alias resolution ran. |
| `artifact_not_produced_by_run_mode` | 19 | `artifact_hashes.*_sha256` is null when that run mode did not emit the artifact (e.g. `helper_bounded` emits neither `scan_diff` nor `pattern_axis_discovery`). |
| `expected_byte_length_not_assigned` | 13 | EM43A anchors whose calibration definition does not pin a length: 11 `helper_axis_positive` (`EM43A-AXIS-*`), 1 `helper_map_positive` (`EM43A-09D36`), 2 `scalar_data_use_target` (`EM43A-09964/0996C`). Calibration-data property, not a defect. |
| `alias_resolution_not_applicable` | 11 | `address_alias_status` null for EL19A runs (no EM43A alias map) and helper-only runs with no scan_diff. |
| `summary_not_produced_by_run_mode` | 8 | `pattern_discovery_summary` / `scan_diff_summary` root null when the mode produced neither. |
| **Total** | **189** | all legitimate |

## 3. Aggregate reproducibility (proofs)

### EL19A — per-vector records (59) × 5 stages reproduce per-run counters

| Run | per-vector detected | per-run combined_exact_tuple_count | match | per-vector bound | per-run combined_bound_count | match |
|---|---:|---:|---|---:|---:|---|
| el19a_helper_bounded | 55 | 55 | OK | 55 | 55 | OK |
| el19a_helper_cfg | 59 | 59 | OK | 59 | 59 | OK |
| el19a_pattern_first | 59 | 59 | OK | 0 | 0 | OK |
| el19a_hybrid_bounded | 59 | 59 | OK | 59 | 59 | OK |
| el19a_hybrid_cfg | 59 | 59 | OK | 59 | 59 | OK |

Provider attribution sums to 59 in every run. `MISSED_ALL_STAGES` = 0 (no vector is missed by all five strategies).

### EM43A — per-anchor records (42) × 5 stages reproduce per-run totals

| Run | per-anchor detected | Σ by_anchor_class.combined_any_hit | combined_any_address_hits | match |
|---|---:|---:|---:|---|
| em43a_helper_bounded_alias | 17 | 17 | 17 | OK |
| em43a_helper_cfg_alias | 18 | 18 | 18 | OK |
| em43a_pattern_first_no_alias | 23 | 23 | 23 | OK |
| em43a_pattern_first_alias | 23 | 23 | 23 | OK |
| em43a_hybrid_cfg_alias | 26 | 26 | 26 | OK |

All 189 nulls and all aggregate proofs are machine-checked in `WO90344_RECONCILIATION_V1.json` (`aggregate_reproduction.*.all_reproduce = true`).

## 4. EM43A combined-hit vs per-class totals — counting-definition distinction, NOT a defect

**Question:** reconcile `combined_any_address_hits` against per-class totals; is the difference a counting-definition distinction or a genuine defect?

**Method:** for each run, compare `combined_any_address_hits` to `Σ by_anchor_class[*].combined_any_hit` and to per-anchor records (any-hit OR'd across the five state fields).

**Result:** reconciles exactly for all five runs (table above). Anchor classes are mutually exclusive (each anchor has exactly one class), so there is no cross-class double-counting and no dropped address. `combined_any_address_hits` is the total across classes; per-class `combined_any_hit` sums to it; per-anchor detection records reproduce both.

**Conclusion:** COUNTING-DEFINITION DISTINCTION, not a genuine defect.

**Correction to a prior informal note:** an earlier note claimed `helper_cfg_alias` showed 18 vs 20 (miscounted 9+10+1). Verified data: `helper_cfg_alias` per-class is `uprev_mirror_page=7`, `helper_axis_positive=10`, `helper_map_positive=1`, sum 18 = combined. The 9 figure belongs to `hybrid_cfg_alias` (uprev_mirror_page 9). No discrepancy exists.

## 5. Metric separation (do not conflate)

| Metric | EL19A | EM43A | Definition / caveat |
|---|---|---|---|
| Vector discovery recall | 55/59 (helper_bounded) → 59/59 (helper_cfg/pattern_first/hybrid) | 17/42 → 26/42 across runs | exact tuple / any-hit detected by a stage. **pattern_first discovers 59/59 but binds 0/59** — discovery does not imply table association. |
| Table association recall | helper_bound 55→59; pattern_edge 0→59 (hybrid) | per-anchor `pattern_association_edges` / `helper_axis` | combined_bound_count = helper consumer_tables OR pattern association edges. |
| Binding accuracy | helper_bounded 55/55=1.0 among detected; pattern_first 0/59=0.0 | helper/CFG bind via helper_axis; pattern via edges | bound ÷ detected. Pattern-first emits no edges, so binding is 0 despite full discovery. |
| Candidate population | pattern runs emit 16,647 vectors (unique raw payloads 10,022) | same review-load proxy | Candidate additions without an adjudicated negative set are review-load proxies, **not false-positive rates** (`precision_claimed=false`). |
| Negative controls | not separately enumerated (V1 ground truths are positives) | `0x0C0440`, `0x0C0768` | `0x0C0440`: clean negative in helper_bounded, becomes a legitimate helper axis under CFG. `0x0C0768`: clean negative across helper runs. |

Cross-ROM results are descriptive only: EL19A-vs-EM43A exact-raw-typed 97,268; affine-normalized 212,861; no-match/unavailable 54,867,477 (truncated at 5,000 pairs). EL19A-vs-M4R donor: exact-raw-typed 2, affine-normalized 97, normalized-shape 677, partial-subsequence 4,119 (`related_family_non_independent=true`, `cross_architecture=true`).

## 6. Reproducible manifest

- **Driver:** `python tools/evaluate_wo90344_pattern_axis.py --keep-work-dir` (long post-processing; >10 min for 77–124 MB `pattern_axis_discovery.json`; use a 3600000 ms timeout). Retained outputs: `C:\tmp\wo90344_bench\` (11 run directories).
- **Per-run template:** `python tools/context_aware_scantool.py --rom <rom> --profile <profile> --scan-strategy <strategy> --compare-run-dir <work_dir>/<prior> --out-dir <work_dir>/<run>`
- **Example:** `python tools/context_aware_scantool.py --rom "VERSA f501.bin" --profile SH7058 --scan-strategy pattern-first --compare-run-dir <work_dir>/el19a_helper_bounded --out-dir <work_dir>/el19a_pattern_first`
- **Hashes:** input pins and tool pins are preserved in the V1 JSON (`input_pins`, `tool_pins`). Retained run artifacts were re-hashed and matched to `run_summaries[].artifact_hashes` (verified OK for `el19a_pattern_first` and `em43a_helper_bounded_alias`; null artifacts are mode-appropriate). Per-run artifact hashes are recorded in the reconciliation JSON `manifest.output_hashes.per_run_artifact_hashes`.
- **Safety/scope:** labels joined after discovery only; expected positives not used as seeds; target ROM/XML not modified; helper-first preserved unchanged; unmapped addresses not coerced; not a target proof; semantic equivalence not asserted.

## 7. Remaining gaps (honest)

| ID | Status | Detail |
|---|---|---|
| `neg_set` | OPEN | No independently adjudicated negative set; precision/specificity not claimed. |
| `heldout_sh705x` | OPEN | No held-out SH705x ROM with independent paired axis ground truth; portability = UNVERIFIED. |
| `pattern_first_binding` | KNOWN_GAP | pattern_first discovers 59/59 EL19A but binds 0/59 (no edges); hybrid_cfg binds 59/59. Do not infer binding from discovery. |
| `em43a_scalar` | KNOWN_GAP | scalar_data_use_target 0/2 in every run (`EM43A-09964`, `EM43A-0996C`). |
| `em43a_uprev_oem` | KNOWN_GAP | uprev_oem_source 6/15 best (pattern_first/hybrid_cfg_alias); 9/15 undetected. |
| `em43a_uprev_mirror` | PARTIAL | uprev_mirror_page 7/14 (helper_bounded/cfg) → 9/14 (hybrid_cfg_alias). |

## 8. Reproduction

1. Regenerate V1 benchmark: `python tools/evaluate_wo90344_pattern_axis.py --keep-work-dir` (from repo root; retains `C:\tmp\wo90344_bench`).
2. Regenerate this reconciliation: `python EVIDENCE/WO90344_RECONCILIATION_V1_gen_json.py` and `python EVIDENCE/WO90344_RECONCILIATION_V1_gen_tsv.py` (or consume the committed JSON/TSV directly).
3. Verify: all `aggregate_reproduction.*.all_reproduce = true`; `em43a_combined_vs_per_class.result = reconciles_exactly_for_all_runs`; null taxonomy totals 189 with zero genuine gaps.

**Disposition remains PARTIAL / OPEN.** This reconciliation establishes internal consistency, null legitimacy, metric separation, and the EM43A counting-definition adjudication. It does not close the substantive gaps (adjudicated negative set, held-out SH705x corpus, pattern-first binding gap, EM43A scalar/uprev_oem detection gaps).