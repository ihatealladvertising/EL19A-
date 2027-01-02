# WO90270 — exact-current-head artifact reproduction (scratch record)

**Status:** local reproduction only. Nothing committed, pushed or promoted.
**Branch:** `main` (work order branch `mr20-bb13d-9ah3e-crosswalk-wo90270` is not present in this checkout).
**Source commit:** `7253c5a034dd4a93884896abc9573b9f1115d123` — "WO90278: corrected-EA inventory for DMA banks, output words and FFFF1990 state (RECORD_ONLY)".
Tracked tree clean except untracked `out/`.

## 1. Source identity

| Item | SHA-256 |
|---|---|
| `tools/nissan_mr20_crosswalk.py` | `52c8dc8be3050ac319ae608c8bba51126112a26c15f47922c1c914b5ece98183` |
| `tools/test_nissan_mr20_crosswalk.py` | `13b0d174353c7bfa516c9dec892dca0215db75499eeeb558dad7bf3a22aa0cb0` |
| `.github/workflows/mr20-firmware-comparison.yml` | see `EXACT_HEAD_REPRODUCTION.json` |

The published artifact came from `325f53bf` (an ancestor of this head). 18 commits changed the tool since then, all of them listed in `EXACT_HEAD_REPRODUCTION.json`. The listing-symbol join is `5007a0ee`.

## 2. Run command

```
python tools/nissan_mr20_crosswalk.py --repo-root . --out-dir out/wo90270_head_7253c5a0
```

Exit code 0. Output: 5/5 DAT decoded, 9 images scanned, 36 pairwise comparisons, 4,069 BB13D/9AH3E diff runs, 4,338 exact table matches, 5,208 function-profile rows, 2 donor XML leads.

## 3. Prescribed tests

`PYTHONPATH=tools python -m unittest -v tools/test_nissan_mr20_crosswalk.py` → **12 tests, OK**. This is the same test command the workflow runs.

## 4. Workflow assertions, run locally

`complete = True`, no missing, ambiguous or error DAT codes; 6 six-subsystem crosswalk rows; `EL19A` and `1TRKH1HN6` present. Same assertions as the workflow validation step. The workflow itself was not run: that needs a push.

## 5. Input identity, read back from `rom_inventory.json`

| Input | SHA-256 | Pin |
|---|---|---|
| EL19A `VERSA f501.bin` | `bfe037e8…f64fd6a` | matches the work-order pin |
| `EVIDENCE/side project/dat.zip` | `b7e9804f…a23c9e` | matches the manifest |
| EL19A `.lst` member (27,045,080 B) | `148385bb…7f4549` | matches the provider pin |
| 1TRKH1HN6 Qashqai | `6c807348…8448d2` | matches the earlier record |
| 14ME6B reference zips | `05950860…`, `707fe48d…` | match the module constants |

## 6. Comparison with the published artifact (`48901711524`)

Byte-identical: `bb13d_9ah3e_diff_runs.tsv`, `canonical_backend_cfg_candidates.tsv`, `exact_table_payload_matches.tsv`, `pairwise_diff_summary.tsv`, `six_subsystem_crosswalk.tsv`. **The byte-level results did not change.**

Changed: `function_profile_matches.tsv` (539,021 → 4,317,187 B), `donor_xml_leads.json`, `inherited_base_a2l_tables.tsv`, `rom_inventory.json`, `README.md`. The profile table now carries 23 columns and the three listing columns (`target_symbol`, `target_listing_line`, `target_listing_context`). The growth is the listing context text, not new candidate rows: the row count is still 5,208.

New in this output, absent from the published manifest: `el19a_listing_symbols.json`, `EL19A_unified_address_catalogue.json`, `EL19A_WO70090_audited_direct_reader_evidence.json`, the Qashqai direct-reader files, and `run.log`.

Full per-file hash table: `EXACT_HEAD_OUTPUT_MANIFEST.tsv`.

## 7. Listing-symbol enrichment, measured

`el19a_listing_symbols.json`: available, 1 member, 27,045,080 B, 1,698 `sub_<address>` labels, evidence class `IDA_LISTING_SYMBOL_LABEL_ONLY`.

`function_profile_matches.tsv`: 5,208 rows. 1,128 rows (21.7 %) carry a non-empty `target_symbol`; these resolve to 47 distinct labels. The other rows keep empty listing columns because no `sub_` label exists at that profile start. This is a join coverage fact, not a missing-data defect.

## 8. Determinism

Two runs into separate directories differ only in `generated_utc` in `rom_inventory.json` and the `**Generated:**` line in `README.md`. Every other output is byte-identical.

## 9. Blocker found on this Windows checkout

The first run stopped with:

```
ValueError: Git blob SHA-1 mismatch for direct_index_object_register_v1.tsv:
expected '1b14867232...', observed 58d83b2e64...
```

Cause: `core.autocrlf=true` in this checkout. The two WO70090 TSVs get CRLF line ends on disk, and `direct_reader_audit_provider.py` hashes raw bytes, not the clean-filtered bytes. On the Linux CI runner the same files are LF and the pin matches. The workaround for this run was to write both files from `git show HEAD:<path>` (exact committed bytes, blob SHA-1 verified), run, then restore the original working-tree files.

No source change was made. Remedy belongs in a separate change: add `*.tsv text eol=lf` to `.gitattributes`, or make the provider hash the normalized content.

## 10. Reproduction

```
python out/wo90270_head_7253c5a0/verify_exact_head.py
```

Regenerates `EXACT_HEAD_OUTPUT_MANIFEST.tsv` and `EXACT_HEAD_REPRODUCTION.json`.

## 11. What this does not do

- No CI artifact exists yet for this head. The workflow must run from a push or a manual dispatch to produce the retained ZIP.
- `EVIDENCE/MR20_2012_FIRMWARE_COMPARISON_V1/artifact_manifest.json` and `README.md` were not updated.
- No semantic function, table, unit or axis mapping was added or promoted. The six subsystem rows keep their open stop boundaries.
- WO90270 stays IN_PROGRESS.
