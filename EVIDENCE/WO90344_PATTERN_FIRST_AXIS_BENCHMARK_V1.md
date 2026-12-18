# WO90344 — Pattern-First Calibration Axis Discovery & Binding Benchmark (V1)

**Work Order:** `WO90344` (Parent: `WO90338`; Calibration ledger: `WO90341` / `EVIDENCE/TOOL_CALIBRATION_1_0.json`)  
**Generated UTC:** `2026-12-18T17:48:19Z`  
**Held-out SH705x Portability:** **UNVERIFIED** — no separately held-out SH705x ROM with paired independent axis truth is available in this workspace.  
**Semantic & Target Proof Boundary:** Pattern discovery, table-edge scoring, and cross-ROM/M4R correspondence set `is_target_proof=false` and `semantic_equivalence_asserted=false`; no physical domain, unit, conversion, or XML/ROM mutation is performed.

## 1. Pinned Inputs & Tool Fingerprints

| Artifact | Path | SHA-256 |
|---|---|---|
| el19a_rom | `VERSA f501.bin` | `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` |
| el19a_verified_axes | `EVIDENCE\EL19A_AXIS_COMPLETION\curve_axis_vectors_v1.jsonl` | `101867af12c4cd06ad8f879b7f8d6e215a9b14aa8797137dea5d7793f3ff93cf` |
| em43a_rom | `EVIDENCE\osiris\EM43A.OsirisROM.romdata.bin` | `a5df3efd5425442362184664be3daeb107d66509bd4b6a3019d0127270b361ca` |
| em43a_alias_map | `EVIDENCE\osiris\EM43A_RAM_ROM_ALIAS_MAP_2026-12-01.json` | `5334ac84c9600c69d71ba7bdbe123c7b6be5513607b7ceb777ea75bd1c22c485` |
| em43a_calibration_anchors | `EVIDENCE\EM43A_SCANNER_CALIBRATION_ANCHORS_V1.json` | `6e1e7aa10d1efec3373058b0dccd9bf4fa7621ae740749a10972fa84fb8e70f7` |
| m4r_donor_axis_catalogue | `EVIDENCE\M4R_MR18_FAMILY_FOLLOWUP\m4r_axis_catalogue_v1.tsv.gz` | `c89c8f4be9b21cf18c54f450ff26527eadf26bbcf4294bf5f73a4f46b57956e4` |
| tool:pattern_axis_discovery | `lib\romtool\pattern_axis_discovery.py` | `50494054086dfe64653d7937de12e10129b74b46d2521a3b8c193a2afebb9c09` |
| tool:context_scan | `lib\romtool\context_scan.py` | `40128a78e726eea2cc5989ea9ba711b24fb2a7ac9ab3e14c17a94354cd68406b` |
| tool:context_aware_scantool | `tools\context_aware_scantool.py` | `b8c9e58dd654e6c0afc001e20b5ca9d61bc1650660224b7c181c2b72d815b444` |
| tool:evaluate_wo90344_pattern_axis | `tools\evaluate_wo90344_pattern_axis.py` | `6964fd06b09bfb40737b325350a0b334bcac3007af720c5b7ef6aabb45b3723c` |

### Saved Run Source State

The report tool pins identify the current evaluation source. Saved run manifests record the scan-time source. Mismatched scan artifacts were not regenerated; full per-run manifest hashes are in `run_source_state` in the JSON report.

| Run | Reused Existing Artifacts | Scan-Time `context_aware_scantool` SHA-256 | Matches Report Tool Pins | Mismatched Tools |
|---|---:|---|---:|---|
| `el19a_helper_bounded` | True | `8e174f6fbd35693a4417b235aa4df3cf5bb1b05605ced9b45ae047929af74428` | No | `context_aware_scantool` |
| `el19a_helper_cfg` | True | `8e174f6fbd35693a4417b235aa4df3cf5bb1b05605ced9b45ae047929af74428` | No | `context_aware_scantool` |
| `el19a_pattern_first` | True | `8e174f6fbd35693a4417b235aa4df3cf5bb1b05605ced9b45ae047929af74428` | No | `context_aware_scantool` |
| `el19a_hybrid_bounded` | True | `8e174f6fbd35693a4417b235aa4df3cf5bb1b05605ced9b45ae047929af74428` | No | `context_aware_scantool` |
| `el19a_hybrid_cfg` | True | `8e174f6fbd35693a4417b235aa4df3cf5bb1b05605ced9b45ae047929af74428` | No | `context_aware_scantool` |
| `em43a_helper_bounded_alias` | True | `8e174f6fbd35693a4417b235aa4df3cf5bb1b05605ced9b45ae047929af74428` | No | `context_aware_scantool` |
| `em43a_helper_cfg_alias` | True | `8e174f6fbd35693a4417b235aa4df3cf5bb1b05605ced9b45ae047929af74428` | No | `context_aware_scantool` |
| `em43a_pattern_first_no_alias` | True | `8e174f6fbd35693a4417b235aa4df3cf5bb1b05605ced9b45ae047929af74428` | No | `context_aware_scantool` |
| `em43a_pattern_first_alias` | True | `8e174f6fbd35693a4417b235aa4df3cf5bb1b05605ced9b45ae047929af74428` | No | `context_aware_scantool` |
| `em43a_hybrid_cfg_alias` | True | `8e174f6fbd35693a4417b235aa4df3cf5bb1b05605ced9b45ae047929af74428` | No | `context_aware_scantool` |
| `el19a_vs_em43a_pattern` | True | `8e174f6fbd35693a4417b235aa4df3cf5bb1b05605ced9b45ae047929af74428` | No | `context_aware_scantool` |

Mismatched tool files:

- `context_aware_scantool`: report pin `b8c9e58dd654e6c0afc001e20b5ca9d61bc1650660224b7c181c2b72d815b444`; scan-time pin(s) `8e174f6fbd35693a4417b235aa4df3cf5bb1b05605ced9b45ae047929af74428`; affected runs: 11.


## 2. EL19A Controlled Comparison (`VERSA f501.bin`, 59 Verified `ROM_AXIS` Vectors)

Notice vector-discovery recall and table-binding recall are reported separately. Candidate counts added by `pattern-first` are reported as **review-load proxies**, not precision or false-positive rates.

| Run | Strategy | Flow | Helper Axes | Pattern Vectors (Unique Payloads) | Vector Exact Recall (Combined) | Pattern Exact Recall | Combined Table-Bound | Assoc Edges (Unbound Vectors) |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `el19a_helper_bounded` | `helper-first` | `bounded` | 147 | — | **55/59** (93.2%) | 0/59 | 55/59 (93.2%) | — |
| `el19a_helper_cfg` | `helper-first` | `cfg` | 207 | — | **59/59** (100.0%) | 0/59 | 59/59 (100.0%) | — |
| `el19a_pattern_first` | `pattern-first` | `bounded` | 0 | 16647 (10022) | **59/59** (100.0%) | 59/59 | 59/59 (100.0%) | 45289 (13005) |
| `el19a_hybrid_bounded` | `hybrid` | `bounded` | 147 | 16647 (10022) | **59/59** (100.0%) | 59/59 | 59/59 (100.0%) | 61028 (11600) |
| `el19a_hybrid_cfg` | `hybrid` | `cfg` | 207 | 16647 (10022) | **59/59** (100.0%) | 59/59 | 59/59 (100.0%) | 65765 (11418) |

### EL19A Table-Binding Decision Outcomes (Separate From Vector Discovery)

Candidate dispositions come from the durable `table_binding_decisions.json` adjudication stage. They are not semantic proof.

| Run | Decisions | Accepted | Provisional | Ambiguous | Rejected | Abstained | Verified Axes: Accepted/Prov/Amb/Rej/No-Edge |
|---|---:|---:|---:|---:|---:|---:|---:|
| `el19a_helper_bounded` | 0 | 0 | 0 | 0 | 0 | 0 | 0/0/0/0/59 |
| `el19a_helper_cfg` | 0 | 0 | 0 | 0 | 0 | 0 | 0/0/0/0/59 |
| `el19a_pattern_first` | 45289 | 0 | 275 | 41076 | 2169 | 1769 | 0/59/0/0/0 |
| `el19a_hybrid_bounded` | 61028 | 0 | 377 | 55593 | 2395 | 2663 | 0/59/0/0/0 |
| `el19a_hybrid_cfg` | 65765 | 3 | 360 | 60220 | 2566 | 2616 | 3/56/0/0/0 |

### EL19A `pattern-first` Recall Breakdown (Helper Disabled, 59 Verified `ROM_AXIS`)

| Axis Slice | Total | Pattern Exact Recall | Bound to Table Edge |
|---|---:|---:|---:|
| storage `uint16` | 44 | 44/44 | 44/44 |
| storage `uint8` | 15 | 15/15 | 15/15 |
| count `8` | 29 | 29/29 | 29/29 |
| count `16` | 18 | 18/18 | 18/18 |
| count `32` | 12 | 12/12 | 12/12 |
| shape `strictly_increasing` | 57 | 57/57 | 57/57 |
| shape `non_strict_increasing` | 2 | 2/2 | 2/2 |

### EL19A `hybrid` (`cfg`) Provider Attribution (59 `ROM_AXIS`): `both=59`, `helper_only=0`, `pattern_only=0`, `neither=0`.

## 3. EM43A Controlled Comparison (`EM43A.OsirisROM.romdata.bin`, 42 Calibration Anchors)

Explicit RAM/ROM alias map preservation in `pattern-first`: decoded vector identity set identical across no-alias vs `--address-map` = **True** (alias provenance preserved when supplied; unmapped addresses never coerced).

| Run | Strategy | Flow / Alias | Helper Axes | Pattern Vectors (Unique Payloads) | `helper_axis_positive` (10) | `uprev_oem_source` (15) Pattern Starts | `uprev_mirror_page` (14) Pattern Starts | `helper_map_positive` (1) | `scalar` (2) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| `em43a_helper_bounded_alias` | `helper-first` | `bounded` / `None` | 147 | — | **10/10** | 0/15 | 0/14 | 0/1 | 0/2 |
| `em43a_helper_cfg_alias` | `helper-first` | `cfg` / `None` | 209 | — | **10/10** | 0/15 | 0/14 | 1/1 | 0/2 |
| `em43a_pattern_first_no_alias` | `pattern-first` | `bounded` / `None` | 0 | 19255 (9976) | **10/10** | 6/15 | 6/14 | 1/1 | 0/2 |
| `em43a_pattern_first_alias` | `pattern-first` | `bounded` / `None` | 0 | 19255 (9976) | **10/10** | 6/15 | 6/14 | 1/1 | 0/2 |
| `em43a_hybrid_cfg_alias` | `hybrid` | `cfg` / `None` | 209 | 19255 (9976) | **10/10** | 6/15 | 6/14 | 1/1 | 0/2 |

## 4. Cross-ROM Vector Correspondence (Address-Independent, Phase D)

### 4.1 EL19A (`VERSA f501.bin`) vs EM43A (`EM43A.OsirisROM.romdata.bin`) via `--compare-rom`

| Correspondence Class | Pair Count |
|---|---:|
| `EXACT_RAW_TYPED` | 97268 |
| `EXACT_RAW_COMPATIBLE_ALTERNATE_DECL` | 85942 |
| `AFFINE_NORMALIZED_MATCH` | 212861 |
| `NORMALIZED_SHAPE_OR_NONLINEAR_ONLY` | 7556810 |
| `PARTIAL_SUBSEQUENCE_MATCH` | 97 |
| `MORPHOLOGY_ONLY_CANDIDATE` | 26265696 |
| `NO_MATCH_OR_UNAVAILABLE` | 54867477 |

### 4.2 EL19A (59 Verified `ROM_AXIS`) vs M4R-712/746 Donor Catalogue (574 `AXIS_PTS`, 557 Raw Available)

`cross_architecture=true`, `related_family_non_independent=true`, `is_target_proof=false`, `semantic_equivalence_asserted=false`.

| Correspondence Class | Pair Count |
|---|---:|
| `EXACT_RAW_TYPED` | 2 |
| `EXACT_RAW_COMPATIBLE_ALTERNATE_DECL` | 0 |
| `AFFINE_NORMALIZED_MATCH` | 97 |
| `NORMALIZED_SHAPE_OR_NONLINEAR_ONLY` | 677 |
| `PARTIAL_SUBSEQUENCE_MATCH` | 4119 |
| `MORPHOLOGY_ONLY_CANDIDATE` | 882 |
| `NO_MATCH_OR_UNAVAILABLE` | 28089 |

## 5. Reproduction Commands

- `el19a_helper_bounded`: `python3 tools/context_aware_scantool.py --rom "VERSA f501.bin" --profile SH7058 --scan-strategy helper-first --helper-call-flow-mode bounded --out-dir <out_dir>/el19a_helper_bounded`
- `el19a_helper_cfg`: `python3 tools/context_aware_scantool.py --rom "VERSA f501.bin" --profile SH7058 --scan-strategy helper-first --helper-call-flow-mode cfg --compare-run-dir <work_dir>/el19a_helper_bounded --out-dir <out_dir>/el19a_helper_cfg`
- `el19a_pattern_first`: `python3 tools/context_aware_scantool.py --rom "VERSA f501.bin" --profile SH7058 --scan-strategy pattern-first --compare-run-dir <work_dir>/el19a_helper_bounded --out-dir <out_dir>/el19a_pattern_first`
- `el19a_hybrid_bounded`: `python3 tools/context_aware_scantool.py --rom "VERSA f501.bin" --profile SH7058 --scan-strategy hybrid --helper-call-flow-mode bounded --compare-run-dir <work_dir>/el19a_helper_bounded --out-dir <out_dir>/el19a_hybrid_bounded`
- `el19a_hybrid_cfg`: `python3 tools/context_aware_scantool.py --rom "VERSA f501.bin" --profile SH7058 --scan-strategy hybrid --helper-call-flow-mode cfg --compare-run-dir <work_dir>/el19a_helper_cfg --out-dir <out_dir>/el19a_hybrid_cfg`
- `em43a_helper_bounded_alias`: `python3 tools/context_aware_scantool.py --rom EVIDENCE\osiris\EM43A.OsirisROM.romdata.bin --profile SH7058 --scan-strategy helper-first --helper-call-flow-mode bounded --address-map EVIDENCE\osiris\EM43A_RAM_ROM_ALIAS_MAP_2026-12-01.json --out-dir <out_dir>/em43a_helper_bounded_alias`
- `em43a_helper_cfg_alias`: `python3 tools/context_aware_scantool.py --rom EVIDENCE\osiris\EM43A.OsirisROM.romdata.bin --profile SH7058 --scan-strategy helper-first --helper-call-flow-mode cfg --address-map EVIDENCE\osiris\EM43A_RAM_ROM_ALIAS_MAP_2026-12-01.json --calibration-anchors EVIDENCE\EM43A_SCANNER_CALIBRATION_ANCHORS_V1.json --compare-run-dir <work_dir>/em43a_helper_bounded_alias --out-dir <out_dir>/em43a_helper_cfg_alias`
- `em43a_pattern_first_no_alias`: `python3 tools/context_aware_scantool.py --rom EVIDENCE\osiris\EM43A.OsirisROM.romdata.bin --profile SH7058 --scan-strategy pattern-first --out-dir <out_dir>/em43a_pattern_first_no_alias`
- `em43a_pattern_first_alias`: `python3 tools/context_aware_scantool.py --rom EVIDENCE\osiris\EM43A.OsirisROM.romdata.bin --profile SH7058 --scan-strategy pattern-first --address-map EVIDENCE\osiris\EM43A_RAM_ROM_ALIAS_MAP_2026-12-01.json --calibration-anchors EVIDENCE\EM43A_SCANNER_CALIBRATION_ANCHORS_V1.json --compare-run-dir <work_dir>/em43a_pattern_first_no_alias --out-dir <out_dir>/em43a_pattern_first_alias`
- `em43a_hybrid_cfg_alias`: `python3 tools/context_aware_scantool.py --rom EVIDENCE\osiris\EM43A.OsirisROM.romdata.bin --profile SH7058 --scan-strategy hybrid --helper-call-flow-mode cfg --address-map EVIDENCE\osiris\EM43A_RAM_ROM_ALIAS_MAP_2026-12-01.json --calibration-anchors EVIDENCE\EM43A_SCANNER_CALIBRATION_ANCHORS_V1.json --compare-run-dir <work_dir>/em43a_helper_cfg_alias --out-dir <out_dir>/em43a_hybrid_cfg_alias`
- `el19a_vs_em43a_pattern`: `python3 tools/context_aware_scantool.py --rom "VERSA f501.bin" --profile SH7058 --scan-strategy pattern-first --compare-rom EVIDENCE\osiris\EM43A.OsirisROM.romdata.bin --compare-address-map EVIDENCE\osiris\EM43A_RAM_ROM_ALIAS_MAP_2026-12-01.json --out-dir <out_dir>/el19a_vs_em43a_pattern`

## 6. Portability & Explicit Limits

- **Held-out SH705x portability:** **UNVERIFIED** (no valid paired held-out SH705x ROM with independent axis truth exists in this repo execution).
- **Non-target / review-load boundary:** Emitted `pattern-first` vectors and edges without adjudicated negative labels measure candidate generation and review load, not precision or false-positive rate.
- **Direct-reader note:** Orthogonal EM43A CFG alias-aware direct-reader full-ROM telemetry remains pinned in `EVIDENCE/TOOL_CALIBRATION_1_0.json` (`TC1-EM43A-CFG-ALIAS-DIRECT-READER-V3-001`, `V4`, `V5`); this benchmark did not alter target ROMs, LST, A2L, ECU state, or calibration XML.
