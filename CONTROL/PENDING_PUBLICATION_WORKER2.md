# Worker 2 Historical Publication Ledger

> HISTORICAL RECORD ONLY — NOT A LIVE QUEUE. This file preserves prior Worker 2 publication packages and readback notes. Current Worker 2 assignment, FIFO depth and readiness are defined only by the structured queue block in CONTROL/active_work_orders.md.

**Updated:** 2026-11-30
**Current assignment authority:** CONTROL/active_work_orders.md. This file is a historical publication record only; it is not a live queue or mandatory pending-package ledger.


## Published (no further action)

### WO70028 — Consult %6 decoder and controlled-variant regression fixtures
**Status:** CLOSED — BOUNDED COMPLETE (2026-11-27)
**Findings disposition:** NOT REQUIRED
**Published at:** commit `7636783` (fast-forward on `main` after `d64d2e6`); remote readback verified.
**Remote blobs:** report `51214758de1f5d02cac81d668a4696e7ac5f7a86`; `EVIDENCE/WO70028_fixtures.json` `514f0b2724eec4166bd30b67f6e10f0101db89f0`; `EVIDENCE/WO70028_e1br20e_vs_e1br50e_diff.json` `86570a8228e35d130e3fa3824e96d7868cbd8fe0`; `EVIDENCE/WO70028_e1br20e_vs_e1bt40a_diff.json` `87536600ca1c7a6d0fecb77238518898a846f7ed`; `EVIDENCE/WO70028_e1jd81d_overlaps.json` `aca16f01ed8782f3861f07abc3fd26dc57f80fc1`; `EVIDENCE/WO70028_synthetic_tests.json` `b74dcdf2c2aacb01ed17960b880c42320833f68a`.

### WO70022 — Python/runtime/dependency/test/CI readiness audit
**Status:** CLOSED — BOUNDED COMPLETE (2026-11-27)
**Published at:** commit `5a0d759`; **Findings disposition:** NOT REQUIRED

### WO70018 — RomRaider screenshot OCR validation
**Status:** CLOSED — BOUNDED COMPLETE (2026-11-27)
**Published at:** commit `132d964`; **Findings disposition:** NOT REQUIRED

## Published 2026-11-28 (previously PREPARED under the 2026-11-28 LOCKED gate)

### P-2.1 — WO70028 lane-row lifecycle correction in `CONTROL/active_work_orders.md`
**Package state:** PUBLISHED in the 2026-11-28 Worker 2 publication batch (parent commit `6e6957b`)
**Disposition:** NOT REQUIRED (lifecycle text only; no FND/REC)
**Problem:** the WO report and all five evidence artifacts are published at `7636783`, but the Worker 2 lane row still advertises the task as READY, so the register does not reflect that the WO is remotely closed. The ordered READY backlog table already states `Worker 2 | — | 0`, so the lane row is the only contradictory text.
**Exact edit** — in the `| Worker 2 | — | ...` row, replace:

```text
WO70028 READY — Consult %6 decoder and controlled-variant regression fixtures; FIFO after WO70022;
```

with:

```text
WO70028 CLOSED — BOUNDED COMPLETE (2026-11-27; NOT REQUIRED — four Consult %6 inputs re-decoded and validated (512 KiB, SH705520N, LOADER40, ck_std OK) with container/decoded SHA-256; E1BR20E/E1BR50E 263 identical tables and 2 differing at 0x0A58E/0x0A67E (2D_IMPL 8x1 U16) plus 46 non-table bytes in 19 clusters; E1BR20E/E1BT40A 230 identical / 35 differing / 3,232 diff bytes; E1JD81D 143/61/50 exact-payload overlaps with E1BR20E/EE310/EL19A; 8 synthetic %6 edge-case tests specified; no ROM/checksum repair, XML, workbook, catalogue, A2L, source or workflow edit; published commit `7636783`);
```

**Other required changes:** none. No FND/REC, no index row, no inventory pointer (routine fixture reproduction).
**Base to apply against at publication:** current `CONTROL/active_work_orders.md` on `origin/main` (`838d118`); re-read the lane row and its blob immediately before the write, since the register is under active coordinator modification.
**Local worktree note:** the checked-out register here is 55 commits behind `origin/main`, so the edit was deliberately not written into the stale worktree file; only these verbatim strings are prepared.

## Local changes recorded in this ledger
- `CONTROL/WO70028.md` — status line now carries the publishing commit and report blob; added the canonical `FINDINGS DISPOSITION:` block required by `CONTROL/WORKER_PROTOCOL.md` (the published version carried the disposition only as prose) and a `Publication identity` section recording the blobs and the outstanding lane-row residue.
- `CONTROL/PENDING_PUBLICATION_WORKER2.md` — this ledger.

## Notes
- No ROM/checksum repair, XML, workbook, catalogue, A2L, source-script, workflow, Findings or other lane's report/lifecycle edit was made.
- Synthetic %6 tests remain delivered as specification only; the repository test path was not authorized by WO70028.

## Pending 2026-11-28 (PREPARED under the WO70044 LOCKED gate)

### WO70041 — Advisory audit of SH-2 reader-analysis reuse and test coverage
**Package state:** PUBLISHED — prepared under the WO70044 lock and published on its release in the single consolidated commit whose parent is `14a857e991ecd6d02137fb85b1419cb45b21d79a`; remote readback of report, TSV, register and gate followed immediately after the push
**Gate observed:** `LOCKED` (first `**State:**` line of `CONTROL/INTEGRATION_STATUS.md` at `origin/main` = `e3652de`, integrator lock for WO70044 acquired 2026-11-28T05:19:12.386Z), so nothing was staged or pushed while locked; the lock was released and the first `**State:**` line re-read as `UNLOCKED` at `62bf498` and re-checked immediately before the push.
**Disposition:** NOT REQUIRED (code-architecture and test-coverage audit; no FND/REC draft needed)
**Report:** `CONTROL/WO70041.md` — 361 lines, status line `CLOSED — BOUNDED COMPLETE (2026-11-28)`; local readback before publication.
**Output:** `EVIDENCE/READER_TRACE_V0_1/WO70041_reuse_map.tsv` — 30 lines (header + 29 anchored rows), 8 columns (`area`, `capability`, `anchor_file`, `anchor_symbol`, `anchor_lines`, `status`, `reuse_verdict`, `limitation`), LF line endings, no CR.
**Inputs:** only the seven files named by the WO, pinned by blob SHA-256 at `origin/main` (`rom_access_indexer.py` 56a31c21…, `build_static_indices.py` f609dcef…, `test_rom_access_indexer.py` 48b2a634…, `reader_trace_graph.py` 6b4bb19a…, `test_reader_trace_graph.py` 0feba136…, `SH705X_WORKBENCH_INTEGRATION_PLAN.md` 1b77e150…, `SH705X_DATA_MODEL_SPEC.md` f5a81567…).
**Register change required at publication:** in the Worker 2 lane row replace `[WO70041](WO70041.md) — READY (P3; advisory/non-blocking)` with `—` plus the WO70041 CLOSED summary; change the ordered backlog row `| Worker 2 | WO70041 (advisory/non-blocking) | 1 |` to `| Worker 2 | — | 0 |`; append one `**WO70041 closeout (2026-11-28):**` paragraph naming the publishing commit's parent.
**Prepared register text:** `/tmp/wo70041/reg_out.md`, generated from the register at `origin/main` with the three exact substitutions asserted (lane row, backlog row, closeout paragraph). Regenerate against the then-current `main` tip if it advances before release.
**Other required changes:** none. No FND/REC, no index row, no inventory pointer, no Findings change.
**Read-back required after release:** `CONTROL/WO70041.md`, `EVIDENCE/READER_TRACE_V0_1/WO70041_reuse_map.tsv` and the Worker 2 lane row in `CONTROL/active_work_orders.md`, plus confirmation that the gate is still `UNLOCKED`.

## Pending 2026-11-29 — WO70049 exact XML-table payload crosswalk

**Package state:** `PUBLISHED / CLOSED` — Worker 2 artifact batch published and read back from remote `main`; live-register lifecycle edit applied only after that readback.
**Local execution base:** `d7188fba1a4a5fc75ad3f75d5244634728918f87`
**Publication parent:** `02dbead13e348648c781af32aaaf8ce2286fb1f2` (latest `origin/main` re-fetched immediately before staging)
**Gate observed:** `UNLOCKED` (first `**State:**` line of `CONTROL/INTEGRATION_STATUS.md` at `origin/main` = `02dbead13e348648c781af32aaaf8ce2286fb1f2`)
**Lane state:** Worker 2 FIFO is empty after this package; WO70049 was the only eligible publication and is now closed. No other Worker 2 lifecycle change was made.
**Artifact publication commit:** `0a001c6f9fc95c598a6b64e0396701beae8da6d3`
**Report:** `CONTROL/WO70049.md` — 30,365 bytes, SHA-256 `ccd33f1c32ddf58d1eba08ddae39727f16c74a60c789358c47f7b45723d0892e`, Git blob `c84ee3c820dfc772aa2070f6f09528eb7d780d6a`
**Findings disposition:** NOT REQUIRED — `FND: none`, `REC: none`, `INDEX: not applicable`, `INVENTORY: not applicable`.
**Remote lifecycle:** `CLOSED — BOUNDED COMPLETE` at `2026-11-29T04:54:02Z` after artifact readback. The post-publication workflow regeneration at `8fd6e66dfa1c9af438e02a8304e2ffdc933fd953` was verified from `main` and preserved, not overwritten. Only the WO70049 row/summary and regenerated dashboard changed in this lane.

### Verified package contents

- `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_xml_table_payload_crosswalk.tsv` — 7926 rows × 60 columns, 6447397 bytes, SHA-256 `efeff4ce5edd1a35beb1a02b4d8dee95b528a9590674e50d4b78bf39e553e4c1`; all rows are `UNLINKED_XML_IDENTITY`, `DONOR_COUNTERPART_TARGET_ROLE_UNRESOLVED` and `is_target_proof=False`; pinned-target counterpart rows 0.
- `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_family_index_manifest.json` — 205350 bytes, SHA-256 `9f1bc4550ee463a1bfa2e41f93f022d577661d805946b11aa33530c43c9f039c`; 15/15 output hashes, 6/6 tool-source pins, 9/9 direct-input pins, all reference inputs (11 XML, 148 ROM, 4 A2L, 8 EMS3110, 1 WO70017), 147 decoded-ROM pins and 2/2 target-provenance sources match disk with 0 mismatches.
- `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/run_summary.json` — 204902 bytes, SHA-256 `1571104fa9e65b4e0a2199e57239ff5089800ee50eada77b2d47d183fe225a40`; 14 output hashes because a file cannot contain its own final SHA-256, with the final summary hash recorded in the manifest.
- `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/workbench/rr_roms_reference_index.json` — 45034053 bytes, SHA-256 `fb61f49a32544915c4c48fadde98ccea31508f201d3edb8bf8b45d7a183adeb9`; size-bounded publishable projection retaining schema `1.2.0`, all provenance, 319 XML documents, 148 decoded donor records, XML payload records, M4R references and downstream lookup maps, with omitted build-time lookup entry counts recorded explicitly; 0 exact ECUID/FID links.
- M4R scope: 12 loose files pinned; 5 isolated `cross_arch_donor` EMS3110 decoded states; 5 reference buckets; 2 retained duplicate source refs; all `sh705x_compatible=false` and `is_target_proof=false`. `ems3110_format_equivalences` verifies 5 equivalent encodings, 1 regional subset and 2 byte-identical A2L relationships from committed bytes.
- Test logs: `test_romraider_ref_index` 13 tests OK; `test_nissan_rom_family_index` 14 tests OK; `py_compile` PASS; final runner stderr 0 bytes.

### Exact publication scope

Stage only these explicit paths:

- 10 of the 25 authoritative generated/source/doc/workflow pins in the `CONTROL/WO70049.md` table are already byte-identical at publication parent `02dbead13e348648c781af32aaaf8ce2286fb1f2` and require no new blob; the other 15 paths are staged.
- `CONTROL/WO70049.md` (this report) and `CONTROL/PENDING_PUBLICATION_WORKER2.md` (this ledger).
- Total staged paths: 17.
- No register file in the artifact commit; `CONTROL/active_work_orders.md` is edited only after remote artifact readback and only for the WO70049 row/closeout paragraph.
- `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/workbench/scans/` remains a local generated directory (292 files, 322,411,030 bytes). It is not a manifest output or required WO artifact and is not staged.
- No ROM/BIN/S19/HEX/DAT/OLS source, A2L, XML definition, workbook, catalogue, Findings/REC record, prior scan evidence or other lane lifecycle is staged.

### Verification performed

- `python -m py_compile` on all three modified tools and both modified test modules — PASS.
- Final focused suites: 13/13 RomRaider reference-index tests OK; 14/14 family-index tests OK.
- Final deterministic runner completed with empty stderr at local base `d7188fba1a4a5fc75ad3f75d5244634728918f87`.
- Final local readback found 0 mismatches for manifest outputs, tool sources, direct inputs, reference inputs, decoded-ROM pins, target provenance, M4R package pins, EMS3110 state isolation and format equivalences.
- Local `git status --porcelain=v1` before staging contains 26 modified tracked files and 2 untracked generated entries; nothing staged.
- Final remote readback after the workflow regeneration verified 15/15 refreshed manifest output hashes, both size-bounded JSON projections, 7,926 crosswalk rows × 60 fields with 0 target-proof claims and 0 pinned-target counterparts, and 5 M4R buckets all marked `cross_arch_donor` / `sh705x_compatible=false` / `is_target_proof=false`.

### Publication and readback sequence

1. Re-fetch `main`; re-read the first `**State:**` line of `CONTROL/INTEGRATION_STATUS.md`. If `LOCKED`, stop and preserve this pending package.
2. If `UNLOCKED`, create one artifact commit with parent `02dbead13e348648c781af32aaaf8ce2286fb1f2`, using only the explicit paths above. Do not mark WO70049 CLOSED in that commit.
3. Fetch/read back every published artifact's blob SHA and size from remote `main`; confirm the gate remains `UNLOCKED` and that the register still has WO70049 `RESERVED`/READY.
4. Only then make the minimal register lifecycle edit for WO70049 and update this ledger/report publication identity. Read back the register, report and gate from remote `main`.
5. On a rejected push, fetch, reconcile and retry once; never force-push. If the safe retry fails, preserve this package as pending and record the exact blocker.

## WO70099 — initial pending package (2026-11-30; later partially published)

> **Superseded:** The first partial package was published on 2026-12-01 in commit `021356f25d0f677e34304a2bec29220784b27aa0`. This historical ledger entry is not a live blocker or queue. See `CONTROL/WO70099.md` for the reconciled current report and outstanding acceptance gaps.


**Package state:** PREPARED — local execution complete, publication blocked by integration lock.
**Report:** `CONTROL/WO70099.md` — execution results added (101 lines), local readback verified.
**Findings disposition:** NOT REQUIRED — `FND: none`, `REC: none`, `INDEX: not applicable`, `INVENTORY: not applicable`.
**Dependencies:** WO90001 (CLOSED), WO70089 (CLOSED).
**Gate observed:** `LOCKED` (first `**State:**` line of `CONTROL/INTEGRATION_STATUS.md` at `origin/main`, integrator lock acquired 2026-11-30T17:38:54.608Z for control-only dependency-graph and FIFO-order repair). Nothing staged or pushed while locked.

### Inputs verified (pinned by hash)
- ROM `VERSA f501.bin`: MD5 `46991697c502052752a2cabcb84c9e27`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` — matches expected
- Stage-16 listing member `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst` from `EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip`: SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549` — matches expected
- Catalogue `CALIBRATIONS/discovered_tables_catalog.csv`: present, 185 rows

### Tools executed and results

**`tools/build_static_indices.py`** — PASS
- `INDEX/wo65115_validation.tsv`: 10/10 checks PASS, PC concordance 141/141
- `INDEX/function_gbr_map.tsv`: 1,218 ldc-gbr sites (1,215 resolved)
- `INDEX/catalog_179_consumer_summary.tsv`: 185 tables (traced_readers=168, traced_dest=136, downstream_readers=99, pid_sem=24)

**`tools/export_reader_trace_static_flow.py`** — verified functional for single-target export
- Target `0x0F10E`, call PC `0x85B2E`, helper `sub_22E10`: PASS
- Per-call JSON SHA-256: `4bc116a1b478841a6aa367886279b3f0b906ac8b16aeb51ab4945adab24ed432`
- Manifest SHA-256: `9071743146c87a6b228bcdae57d4b3795f0d254618bb837c90513b4bab942051`
- Production enriched graph SHA-256: `f24ad612e5477b7458983158fbfc11b477fbce01d7c3add3383ddee792933ccc`
- Target `0x10F8A` at call PC `0x85B2E`: no tracker row found — target not in current catalogue/tracker set

### Outputs produced (local, uncommitted)
- `INDEX/wo65115_validation.tsv`, `INDEX/function_gbr_map.tsv`, `INDEX/catalog_179_consumer_summary.tsv` — updated in place in working copy
- `EVIDENCE/READER_TRACE_BATCH/EL19A_F501_0F10E.reader_trace.json` — golden graph fixture (copied from READER_TRACE_V0_1)
- `EVIDENCE/READER_TRACE_BATCH/EL19A_F501_0F10E.reader_trace.production_enriched.json` — production enriched graph, SHA-256 `d4b105c13b07681653ba84238d01a3753556c6d7eafcc7fb50a165ddd2e10f34`
- `EVIDENCE/READER_TRACE_BATCH/EL19A_F501_0F10E_static_flow_calls.json` — per-call static flow document, SHA-256 `4bc116a1b478841a6aa367886279b3f0b906ac8b16aeb51ab4945adab24ed432`
- `EVIDENCE/READER_TRACE_BATCH/EL19A_F501_0F10E_static_flow_manifest.json` — deterministic manifest, SHA-256 `4fdee854e8a1145be6b2dbcf0f512ea0cbcd189dae08bab512b8b46779b55c29`
- Per-call/path JSONL and TSV conversion not yet emitted; `tests/test_reader_trace_batch.py` not yet written; exact INDEX joins pending

### Blockers and publication-time allocations
- Integration gate `LOCKED` — no staging, commits, or pushes to shared `main`; Worker 2 cannot publish even when unlocked without separate authorization
- Export tool handles one target per invocation and requires a golden graph fixture (`{target}.reader_trace.json`) per target; fixtures exist for 0F10E and 10F8A only; batch over 291 targets not completed in this session
- Per-call/path JSONL/TSV, `tests/test_reader_trace_batch.py`, and exact INDEX joins remain outstanding WO70099 acceptance outputs
- No register lifecycle change made while locked; WO70099 remains `RESERVED`/READY in the live FIFO

### Publication and readback sequence (deferred until gate releases)
1. Re-fetch `main`; re-read the first `**State:**` line of `CONTROL/INTEGRATION_STATUS.md`. If `LOCKED`, stop and preserve this pending package.
2. If `UNLOCKED`, complete remaining WO70099 acceptance outputs (READER_TRACE_BATCH JSONL/TSV, INDEX joins, test module), then create one artifact commit with explicit paths only.
3. Fetch/read back every published artifact's blob SHA from remote `main`; confirm gate remains `UNLOCKED`.
4. Only then make the minimal register lifecycle edit for WO70099 and update this ledger/report publication identity.
5. On a rejected push, fetch, reconcile and retry once; never force-push.
