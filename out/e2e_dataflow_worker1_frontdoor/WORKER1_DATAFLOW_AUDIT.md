# Worker 1 — End-to-end data-flow audit: scanner, providers and candidate dossier

**Mode:** READ_ONLY / RECORD_ONLY. Scratch output only.
**Repository:** `main` at `e429f5fb7bea4f97871b1e051158f742992eb8fe` (refreshed from `7253c5a0` before the audit).
**Target used for the live run:** `VERSA f501.bin`, decoded SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
**Output directory:** `out/e2e_dataflow_worker1_frontdoor/`.

No repository source, test, workflow, CONTROL, EVIDENCE, XML, ROM, LST, A2L or work-order file changed. `git status` shows only the untracked `out/` tree.

## Result in one paragraph

The main path is sound from input decode to the structural catalogue, and most optional evidence classes reach the candidate record. Two defects are confirmed by executable test. First, `ReaderTraceProvider` throws away every TSV row except the first. Second, no provider row is ever attached to a candidate object, and no output field reports that state. A reader source can therefore be `available` while no candidate gains one record. The direct-reader scan is implemented and audited but the main CLI never calls it. The two required canaries cannot run end to end through the main CLI, because neither address is a scanner candidate.

## Part A — Real execution and data-flow map

The path has four layers.

1. `tools/context_aware_scantool.py` decodes the target, runs the helper scan and writes `scan_export.json` and `catalogue.json`.
2. Optional stages load their own inputs: reference index, MasterROM context, reader and variant providers, access and diagnostic providers, cross-ROM profiling.
3. `lib/romtool/context_scan.build_run_dossier` composes `evidence_dossier.json`.
4. `build_run_manifest` writes `run_manifest.json` with source and artifact hashes.

Row 1 of `WORKER1_COMPONENT_HANDOFF_MATRIX.tsv` per class gives the loader, the identity check, the output shape, the consumer, the preservation state, the attachment state, the missing-input behaviour, the class label and the test coverage.

Live run on the EL19A target with two reader-trace JSON sources:

| Measure | Value |
|---|---|
| scan stage | completed |
| helpers / calls | 34 / 377 |
| resolved / unresolved calls | 369 / 8 |
| candidate count | 293 |
| axis count | 147 |
| implicit grids in `catalogue.json` | 11 |
| `implicit_grids` in `evidence_dossier.json` | absent |
| reader provider state | `available` |
| candidate records with a reader key | 0 |
| stages failed | 0 |

Class summary:

| Evidence class | Class label | Byte of proof |
|---|---|---|
| target ROM and structural scan | GENERATED_AND_CONSUMED | catalogue feeds every candidate record |
| helper calls and CFG alternatives | CANDIDATE_LEVEL_JOINED (bounded mode) | observations per call PC |
| direct-reader evidence | NOT_INVOKED_BY_MAIN_CLI | no `direct_reader` symbol in the CLI source |
| reader-trace data | CONSUMED_BUT_REDUCED (TSV), RUN_LEVEL_ONLY (JSON) | Part B test |
| static access index | RUN_LEVEL_ONLY | contract states this limit |
| diagnostic index | RUN_LEVEL_ONLY | contract states this limit |
| variant and corpus leads | CANDIDATE_LEVEL_JOINED for the pinned corpus TSV, CONSUMED_BUT_REDUCED otherwise | full corpus rows kept |
| A2L and XML reference matches | CONSUMED_BUT_REDUCED | per-candidate `reference_evidence` |
| MasterROM context | CANDIDATE_LEVEL_JOINED | per-candidate identity ref |
| cross-ROM profiles and matches | CANDIDATE_LEVEL_JOINED | target hash must be endpoint A |
| implicit grids | GENERATED_BUT_NOT_CONSUMED | 11 grids never reach the dossier |
| stage-4 contextual graph | NOT_INVOKED_BY_MAIN_CLI | nine fixed path inputs |

## Part B — Provider handoff, proved by execution

Test fixture: a TSV with 4 distinguishable rows and a JSON document with 3 records. Both carry distinct `object_id`, `address` and `reader_pc` values. Both are hash-pinned.

| Source | Input rows | Rows in payload | Verdict |
|---|---|---:|---|
| `synthetic_reader_trace.tsv` | 4 | 1 | CONFIRMED_ROW_LOSS |
| `synthetic_reader_trace.json` | 3 | 3 | full pass-through, run level only |
| access index, 3 files x 3 rows | 9 | 3 | documented run-level summary |
| diagnostic index, 4 files x 3 rows | 12 | 4 | documented run-level summary |
| generic variant TSV | 2 | 1 | CONFIRMED_ROW_LOSS |

Defect 1, exact location: `lib/romtool/evidence/reader_trace_provider.py`, `ReaderTraceProvider._load_payload`. For a `.tsv` source it stores only `row_count`, `columns` and `first_row`. Rows 2 to n are dropped before any consumer sees them. `payload_reference` holds only the joined file names. Source paths and source hashes do survive. The JSON branch stores the whole document, so the two formats do not have equal fidelity.

Defect 2, exact location: `lib/romtool/context_scan.build_run_dossier`. The provider list is copied to `dossier["providers"]` and nothing else reads it. There is no address join from provider rows to `candidate_evidence`. In the test, 2 candidates and 7 reader records gave 0 attached candidates. The dossier has no key in `candidate_evidence` and no counter in `summary` that states the effective attachment count. `summary` carries only `provider_count` and `provider_unavailable_count`. So the output cannot show the difference between "available and joined" and "available and unused".

Access and diagnostic index: the reduction is the same, but `CONTROL/CONTEXT_AWARE_SCANTOOL.md` states that these providers "only expose source-pinned row-count/column/first-row summaries" and "are attached at run level". This is a documented design limit, not a bug. The reader-trace contract has no such statement. The contract calls the dossier a per-candidate explanation, so the reader reduction is a defect against its own contract.

## Part C — Direct-reader integration

| Item | Finding |
|---|---|
| Implementation | `lib/romtool/processors/sh705x_direct.discover_direct_rom_reads` |
| Audited evidence loader | `lib/romtool/evidence/direct_reader_audit_provider.load_direct_reader_audit` |
| Current invocation | `tools/sh705x_layout_audit.py` (Qashqai live scan, EL19A audited import) and `tools/nissan_mr20_crosswalk.py` (EL19A unified catalogue) |
| Main CLI | `tools/context_aware_scantool.py` has no `direct_reader` or `sh705x_direct` reference and no related flag |
| Output contract | candidates with effective-address expressions, access width, register origins and path alternatives; audited objects and reader paths with Git blob pins |
| Downstream consumers | the two tools above; the stage-4 graph takes the resulting catalogues as inputs |
| Needed for a unified run | an opt-in flag in the main CLI, an explicit data window, and a join from direct-reader objects into `candidate_evidence` |

This is a modular boundary that the roadmap expects to close at Stage 2 ("merge their object references ... into one address catalogue"). It is not a hidden failure: the main CLI never imports the module. No patch was made.

## Part D — Canaries

Both canaries need target objects that the helper scanner does not find. On the live run, `0x10BAE` and `0x0F316` hold no candidate and no axis. The control `0x0AFF2` is a candidate. See `WORKER1_KNOWN_ANSWER_CANARIES.md` for what is established, what is unresolved and what each layer keeps.

## Part E — Acceptance quality

Tests that only prove that the run succeeded, that the output is stable and that the hashes are valid:

- `tests/test_context_aware_scantool.py`: asserts exit codes, stage states, dossier keys, source pins and artifact hashes. One test asserts `payload["wo65115_validation.tsv"]["row_count"] == 1`, which accepts the reduced payload instead of testing it.
- `tests/test_context_scan.py`: asserts determinism of two dossier builds, conflict counts, cross-ROM endpoint filtering and the donor flags. It feeds a provider that is `unavailable`, so no attachment path is exercised.
- `tests/test_evidence_providers.py`: asserts `available` and `unavailable` states, reasons and hash mismatch. No test compares input rows with payload rows.

Missing checks, and the minimum test for each:

| Missing proof | Minimum synthetic test |
|---|---|
| full source-row preservation | TSV with 4 rows; assert every row is in the payload |
| correct object attachment | 2 candidates, 1 reader row per address; assert each candidate has its row |
| available with zero attached is visible | reader row at an address with no candidate; assert the dossier counts it |
| exact address-space join | rows in `file_offset` and `rom_ea` for the same number; assert no cross-space join |
| dossier changes when evidence changes | two runs that differ only in a provider row; assert a different `deterministic_id` and a different candidate block |
| alternatives and unresolved survive | two competing reader PCs for one address; assert both remain |

## Reproduction

```bash
cd EL19A-
git fetch origin main && git merge --ff-only origin/main

# 1. live canary run on the target
python tools/context_aware_scantool.py --rom "VERSA f501.bin" \
  --out-dir out/e2e_dataflow_worker1_frontdoor/run_el19a_canary --profile SH7058 \
  --reader-source EVIDENCE/READER_TRACE_V0_1/EL19A_F501_0AFF2_2AXIS.reader_trace.json \
  --reader-source EVIDENCE/READER_TRACE_V0_1/EL19A_F501_0F10E.reader_trace.json

# 2. part B and part C proofs, plus canary facts
python out/e2e_dataflow_worker1_frontdoor/worker1_dataflow_harness.py \
  --out-dir out/e2e_dataflow_worker1_frontdoor \
  --run-dir out/e2e_dataflow_worker1_frontdoor/run_el19a_canary
```

The harness writes only into its own output directory and uses a temporary folder for fixtures. Both commands finished well inside one minute on this machine.

## Boundaries and limits

- The live run used an unpinned reader source on purpose, to test the provider handoff. A pinned run adds `--expected-reader-hash NAME=SHA256`.
- The audit does not test the A2L/XML match rows against a real donor index (G10), or a cross-ROM axis join that carries only a hex address (G11).
- The audit reads the WO70090 TSVs with the committed bytes from `git show`, because this checkout has `core.autocrlf=true` and the working-tree CRLF bytes fail the Git blob pin. The same cause was recorded under WO90270. It is not fixed here.
- Confidence is limited to the files and the two canaries named above. No other target image was run.

## Files in this delivery

| File | Content |
|---|---|
| `WORKER1_DATAFLOW_AUDIT.md` | this report |
| `WORKER1_COMPONENT_HANDOFF_MATRIX.tsv` | 12 components, 14 columns |
| `WORKER1_PROVIDER_ROW_PRESERVATION.tsv` | five provider fixtures with input and payload counts |
| `WORKER1_CANDIDATE_ATTACHMENT_TESTS.tsv` | attachment test result |
| `WORKER1_KNOWN_ANSWER_CANARIES.md` | canary 1 and canary 2 |
| `WORKER1_GAP_AND_FIX_REGISTER.tsv` | 11 gaps with owner, fix and test |
| `worker1_dataflow_harness.py` | the harness for Part B, C and D |
| `WORKER1_HARNESS_RESULTS.json` | raw harness output |
| `run_el19a_canary/` | live run package |
| `canary_load.stdout.txt` | audited-object load for the canaries |
| `WORKER1_SOURCE_MANIFEST.tsv` | pinned source files with SHA-256 |
| `WORKER1_OUTPUT_HASHES.tsv` | hashes of every delivered file |
