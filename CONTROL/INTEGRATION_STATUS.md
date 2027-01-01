# 2027-01-01 CHECKPOINT — Z11 follow-on cartography and 0x05A3B8 correction

**Execution:** additive static cartography; RECORD_ONLY. No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

- Published `EVIDENCE/ROM_CARTOGRAPHY_2027-01-01/EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01.md` and `.tsv` (17 data rows, 11 columns, validated).
- Resolved `0x05A3B8`: it is a two-byte `80 46` orphan after `RTS 0x05A3B6`; the real entry is `0x05A3BA`, ending `RTS 0x05A440`. `0x05A3B0` is an internal continuation block, not an entry.
- Mapped `0x05A48C–0x05AFEE`: `0x05A48C–0x05AAC6` saves `r8-r14/pr/macl/gbr` but its epilogue restores only `gbr/macl/pr/r14-r9`; `0x05AAC8` is an unreachable trailing `r8` restore, and `r8`/SP balance is unresolved. `0x05AACA–0x05ACDC` saves `r9-r14/pr/macl/gbr`, branches to `0x05ACCA`, and its epilogue restores only `gbr/macl/pr/r14-r10`; `0x05ACDE` is an unreachable trailing `r9` restore, and `r9`/SP balance is unresolved. `0x05ACE0–0x05AD06` no-prologue entry; `0x05AD0E`/`0x05AD68` GBR-only routines with no visible in-body GBR restore; `0x05ADE6` unreachable trailing GBR restore; `0x05ADE8–0x05AFEE` full routine; `0x05AFF0` NOP.
- Identified `0x05AFF2–0x05B120` as the next routine: it saves `r9-r14/gbr` and its epilogue `0x05B114–0x05B120` restores only `gbr/r14-r10`; `0x05B122` is an unreachable trailing `r9` restore, and `r9`/SP balance is unresolved. `0x05B124–0x05B1F0` is preliminary; `0x05B1F4` is the next entry. 32 boundary checks returned `ALL_OK`; `0x05B1F0/1F2/1F4` were checked separately.
- Updated the Z11 census addendum with a `2027-01-01` correction note and next-step changes; updated the evidence index.
- Next: resolve the missing `r8`/`r9` restores and one-longword SP imbalance in `0x05A48C`/`0x05AACA`, the missing GBR restore for `0x05AD0E`/`0x05AD68`, the missing `r9` restore/one-longword SP imbalance in `0x05AFF2`, and the `0x05B124` GBR/r14 imbalance; map `0x05B1F4`'s body and far literal `0x05B410`.
- This checkpoint was prepared before the cartography commit; see commit history for the resulting hash.

---

# 2026-12-31 CHECKPOINT — Z11 gap closure and follow-on entries

**Execution:** additive static cartography reconciliation; RECORD_ONLY. No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

- Published `EVIDENCE/ROM_CARTOGRAPHY_2026-12-31/EL19A_Z11_GAP_CLOSURE_AND_FOLLOW_ON_ENTRIES_2026-12-31.md` and `.tsv`.
- Closed the `0x0599AE–0x059D92` interval: it is not a gap but a dense cluster of the tiny `0x0599AE` helper, padding stubs, the large `0x0599F0` and `0x059B58` routines, the `0x059C48` continuation, the `0x059CAE` trampoline, and the large `0x059CC4` routine.
- Corrected the Z11 census addendum: `0x0599AC` and `0x059FFC` are unreachable trailing restores after `RTS`, not delay slots; `0x059D94` is interior to `0x059CC4–0x059FFA`; `0x059CC4` is a confirmed entry; the routine has an internal pool `0x059EBA–0x059EF8` plus final pool `0x059FFE–0x05A018`.
- Recorded follow-on entries through `0x05A48C`, including `0x05A020`, `0x05A066`, `0x05A0BE`, `0x05A160`, `0x05A270`, `0x05A29C`, `0x05A348`, `0x05A3B0`, and provisional `0x05A3B8`; identified 2-byte `4F 17` orphans before several entries and trailing restores after `RTS`.
- Next: resolve the `0x05A3B8` entry/orphan question, then continue from `0x05A48C`.

---

# 2026-12-29 CHECKPOINT — Flash-service ingress / Path-B caller reconciliation

**Execution:** additive static evidence reconciliation; RECORD_ONLY. No ROM, calibration, XML/XDF, A2L, workbook, scanner or tooling changes.

- Published `EVIDENCE/EL19A_FLASH_SERVICE_INGRESS_CALLER_RECONCILIATION_V1_2026-12-29.md`; opened `CONTROL/WO90391.md` (OPEN/P1) for the next narrow trace.
- Path B's `VBR=0x20004` alternate table contains SCI1 ERI1/RXI1 entries to `0x2B82C`. This is vector-routing proof only; live SCI1 enable/priority and actual accepted frame remain unproven. The later `sub_2C634` SCR1 setup is conditional, not an unconditional consequence of Path-B reset.
- Reconciled SCI1 RDR1 receive staging to the shared command buffer under selector/index gates. Complete command framing through `FFFF8003..FFFF800A` remains unobserved.
- Correct direct-caller map: `sub_2B4A4` callers are `sub_2B306` and `sub_31070`; address `0x2B6F0` is inside `sub_2B4A4`, not a separate function. State 5 → `sub_2C220` → `sub_2C574` is distinct from state 6 → `sub_2C2C0` → command/state handling via `sub_30B2C`.
- Reconfirmed `FFFF83AD.bit3` must be SET for the `sub_1C5C` CRC/copy path; correct the earlier active-low wording. No actual packet, complete micro-ROM staging, valid handler pointer, or flash operation is demonstrated.
- Protected V23 XML/XDF and ROM baselines untouched. WO90391 remains OPEN pending the focused eligibility/R4/destination trace.

---

# 2026-12-27 CHECKPOINT — Current curated V23 definition pointer and release-integrity status

**Current canonical working definition:** `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml` and matching `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xdf`.

- XML: 657,222 bytes; SHA-256 `b4651b7787f11d70450c632a15416846feb16ac56e4659befa4a55c847dce3cf`; 472 roots (330 2D, 66 3D, 76 1D) and 462 nested axes.
- XDF: 737,290 bytes; SHA-256 `77e9729db09d977450d87169a27d6d6449897e870c12e9a96d4804b952256f6a`; 472 items / 462 axes. The authoritative export summary is `EVIDENCE/EL19A_8CMCKRN5_curated_v23_xdf_export_manifest.json`.
- `EL19A_SH7058_tunable_v22.xml` remains frozen at 374 roots / 384 axes as a comparison baseline, not the active definition.
- WO90358 remains `IN_PROGRESS`; WO90381 is CLOSED / RECORD_ONLY. The older V23 bridge builder, CI workflow and tests still pin earlier hashes/counts. Do not alter those artifacts or regenerate the pair under this checkpoint; a separate V24/release-integration work order is required.
- This pointer sync changes documentation only. No ROM, XML/XDF, calibration values, builder scripts, CI workflows or tests were modified.

---

# 2026-12-22 CHECKPOINT — Tooling, Web Workbench & Administrative Ledger Sync

**Execution:** `RECORD_ONLY` tool completion, web workbench sync, and administrative ledger reconciliation. Protected immutable baselines (`VERSA f501.bin` `bfe037e8...`, `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml` `82a279ca...`, `WORKBOOK/*.xlsx`, `CONTROL/active_work_orders.md`, `CONTROL/WO_LIVE_INDEX.md`, `CONTROL/registry_pins.json`) remain untouched.

- **Regenerated `out/` bundles:**
  - `out/ncfc/ncfc_unified_index_v1.json.gz`: SHA-256 `c742d64202ae53e157fdcc670a46aada4e090e73f55d176b575b302a718eb983` (`deterministic_id: "cdf2df760f9e3d5c"`, `742` EM43A rows quarantined; EL19A V22 `758` targets: `342` exact, `176` near, `6` axis exact, `5` CFG/lead, `3` low-conf, `226` local-only).
  - `out/wo90358_v23_reconciliation.json`: SHA-256 `3885eed5012a5b05d9d1076933cd6e9b49eb769b30f0e1be9210073e3f5bd2d4` (`inventory_rows: 374`, `materialized_missing_from_v22: 1`, `raw_scalar_records: 3`, `store_anchor_corrections: 1`, `el19a_benchmark_status: "POSITIVE_BENCHMARK_VERIFIED_PRECISION_OPEN"`, `59/59` recall on `helper_cfg`/`hybrid`/`pattern_first`, `55/59` `helper_bounded`, `precision: null`, `el91a_calibration_status: "SUPERSEDED_BY_EL19A_TYPO_CORRECTION"`).
  - `out/v23_staging/el19a_repro_v1/`: `1,128` candidates, `0` silent drops (`build_manifest.json` SHA-256 `6c60f81ff07ba0c5b202a71d82456f2909a65ff87601543413ecfc1f38625083`).
  - `out/v23_staging/wo90358_v2/`: `preview_roots: 378`, `preview_axes: 385`, `new_tables_added: 4`, `audited_description_updates: 299`, `refinement_updates: 281`, `silent_drops: 0`, `passed: true`, `xml_audit_valid: true`, `errors: 0` (`EL19A_SH7058_tunable_v23.preview.xml` SHA-256 `ee8aae9d29793bee2bae6850f7a5700e04443eb5a5fa91835e1d72c609de06b6`).
- **Live WO Register (`646` root `CONTROL/WO*.md` files):** `289` `CLOSED`, `24` `IN_PROGRESS`, `15` `OPEN` (including active `WO90373`–`WO90376`), `4` `BLOCKED` (`WO90247`, `WO90326`, `WO90327`, `WO90359`), `1` `CLAIMED` (`WO70130`), `313` legacy `NO_META`. `python3 tools/wo_registry.py validate` PASS; `tests/` **705 tests OK (`skipped=6`)**.
- **Web Workbench & Findings Index:** Updated `server.ts` + `src/` to parse `WO_META_START` JSON, serve `V22 Baseline` alongside latest `V23 Staging` XML, replace hardcoded WO metrics, and fix swapped ignition axes (`Y = 0xE4BC` RPM `x*50`, `X = 0xE4AC` Load `x*200/255`). Reconciled `FINDINGS/INDEX.md` (`FND-000077`/`REC-000079` and actual disk file inventory).

---

# 2026-12-14 CHECKPOINT — Phase C batch (WO90270 V2, WO90228 V30, WO90232 V7)

**Execution:** additive SH-2 LST/CFG tracing and cross-ROM reconciliation (`RECORD_ONLY`; no ROM, LST, A2L, XML, `reader_source.json`, `Findings`, `WO90247`, `WO90276`–`WO90278`, or baseline tool edits). All three WOs remain **IN_PROGRESS**.

- **WO90270 (`EVIDENCE/MR20_2012_FIRMWARE_COMPARISON_V1/SIX_SUBSYSTEM_CROSSWALK_RECONCILIATION_V2.{tsv,md}`):** Reconciled EL19A Loop 1–4 anchors, full SH7058 ATU-II/`ADCR2_B`/32B-NTC parity, `TCNT7A` MT-vs-CVT split (`0x08E76=33` vs `1`), donor linked-CFG counts (`BB13D: 131/861`, `9AH3E: 138/884`, `Qashqai: 132/865`, `4ME6B: 121/871`, `9SA1A: 138/913`, `3HN8A: 102/588`), and twin-pair counts (`101/63/21/65/42`). Every donor row preserves `is_target_proof=false`; `14ME6B` zips are absent locally and CI artifact regeneration remains open.
- **WO90228 (`EVIDENCE/EL19A_WO90228_43_ROOT_RECONCILIATION_V30.{tsv,md}`):** Reconciled **44/44** rows (`43` V6 roots + `0x0EDA0`) with **43/44** first-consumer/inert closures (`11` newly resolved in V30: `0x0E800` VSS erratum, `0x0E904`/`0x0E914`, `0x0EDF0`, `0x0EFA4`, `0x0F062`+`0x1033C` PID `0x04` join, `0x0F426`, `0x100BE`, `0x10266`/`0x10D42`, `0x12A0E`); `0x0E974` (`WO90141 V2`), `0x0A272` (`WO90255`), `FFFF10CE`, `0x000001FA`, and active VSL search (`0x08570=0xFF`) remain open.
- **WO90232 (`EVIDENCE/EL19A_WO90232_CFG_QUERY_EXPANSION_V7.{tsv,md}`):** Resolved **19** target tables via pinned LST tracing, including `EL19A != EL13A` root `0x0C0D6` (`sub_A95BA`: `0x0FBF0`=12.5 RPM `U16[FFFF85B2]`, `0x0FB02`=`U16[FFFF8494]` -> `U16[FFFF2936]` -> `U32[FFFF2930]` -> `U32[FFFF2434]`), `0x0E800` PID `0x0D` VSS erratum, the 11-table `U16[FFFF9878]` batch (`0x09F7E`, `0x10206/226/246`, `0x10CC2/CE2`, `0x12A4E/A6E/A8E`, `0x12D18/D38` via `0x065226 -> sub_20DCE -> sub_6F69E/sub_6F8EC -> U16[FFFF1000]`), `0x0E904/0E914`, `0x0F062/1033C`, and `0x100BE/12A0E`.

---

# 2026-12-14 CHECKPOINT — WO90284 99/99 micro-packet axis-graph ingestion & adjudication queue

**Execution:** automated, idempotent bulk intake via `tools/ingest_wo90284_packets.py` (`tests/test_ingest_wo90284_packets.py` PASS) into `EVIDENCE/NISSAN_CALIBRATION_AXIS_KNOWLEDGE_GRAPH_V1/`. **WO90284 remains IN_PROGRESS** (`RECORD_ONLY`; no ROM/LST/A2L/XML/Findings/tuning changes).

- **Graph readback:** **8,002 nodes / 17,942 edges / 25,944 records / 0 duplicate IDs / 0 dangling edges / 0 donor-proof violations** (`graph_blob_sha` `3cfd1f5d3cb95e7304d27395881b17a982cb6bdb`). Repeat run verified idempotent (`packets_newly_ingested=0`).
- **Packet & counterpart coverage:** **99/99** `WO90271`–`WO90275` micro-packets ingested (**249** `target_table_packet_record` placements across **214** unique EL19A V22 tables, preserving `packet:wo90271:01` verbatim); **2,527** unique `donor_cfg_reader_call` nodes across 9 donor ROMs (`3HN8A`, `4ME6B`, `8W83B`, `9AH3E`, `9SA1A`, `BB13D`, `EL13A`, `EM43A`, `Qashqai`), all enforcing `is_target_proof=false` and `semantic_equivalence_asserted=false`.
- **Adjudication queue:** `UNRESOLVED_ADJUDICATION_QUEUE_V1.{tsv,md}` prioritizes **90** surfaces (**15** `EL19A != EL13A` raw-axis roots, **28** differing unresolved-query tables, **47** non-constant unresolved-query tables) for `WO90271`–`WO90275`.

---

# 2026-12-14 CHECKPOINT — MAP-AB62 / MAP-AB72 structural pair

The axis graph now contains a target-side relationship node for two distinct adjacent 4×4 UBYTE maps:

- `0x0AB62` and `0x0AB72` have identical verified payload SHA-256 `fc748890f384f6580d98ec165be97c1035444ca3cb4f3c6b68f2fc404d98b9c2`, contiguous extents, and the same registered raw X/Y vectors `[0,23,40,45]` / `[0,44,70,80]`.
- WO90271 packet 1 reports shared query RAM `FFFF85A4`, but target reader-query evidence still leaves the immediate caller query source unresolved. Their post-call stores differ: `FFFF2B4B@0x6E708` and `FFFF2BF7@0x6E6C2`.
- The packet's counterpart rows reuse 16 donor CFG callsite nodes across the two target records. Donor rows remain `is_target_proof=false`; no semantic merge or physical-unit claim.
- Current graph readback: **1,108 nodes / 1,759 edges / 0 dangling edges**.

See `EVIDENCE/NISSAN_CALIBRATION_AXIS_KNOWLEDGE_GRAPH_V1/README.md` and `CONTROL/WO90284.md`.

---

# 2026-12-14 CORRECTION — map identity normalization in axis graph

The initial axis graph keyed maps by formatted address and overstated reader-only candidates. The map-axis and map-reader registers use different zero-padding, so the join is now keyed by source `map_id` with address retained as an attribute. Exact result: **64 structural map IDs / 64 reader map IDs / all 180 reader rows linked / 0 reader-only candidates**; 64 map IDs occupy 58 unique start addresses. The packet's six target rows join to existing map IDs. Current graph readback: **1,107 nodes / 1,738 edges / 0 dangling edges**. This supersedes the earlier 58+50 map count. WO90284 remains IN_PROGRESS; no XML/ROM/LST/A2L/Findings changes.

---

# 2026-12-14 CHECKPOINT — WO90271 packet 1/42 axis-graph intake

**Execution:** one uploaded micro-packet ingested into `EVIDENCE/NISSAN_CALIBRATION_AXIS_KNOWLEDGE_GRAPH_V1/`. WO90284 remains IN_PROGRESS. No ROM/LST/A2L/V22/Findings/tuning-value changes.

- Packet source ZIP SHA-256 `0ad04656cf0da4c89f1577b6503b144ae8fe754a5f4d8f8136362bbfbeb368e1`; packet SHA-256 `19769b2abefba979ca69cdebc195b1c96f2cf63ad6806df6a0362da4beaa39a7`.
- 6 target table rows, 44 donor CFG call rows, 28 unique donor reader-call nodes across eight donor ROM labels. Donor ROM hashes are not in the packet and remain unpaired; every donor node/edge remains `is_target_proof=false`.
- The target pair `0x0AB62` / `0x0AB72` shares `FFFF85A4` but has separate post-call stores `FFFF2B4B` / `FFFF2BF7`. The same donor callsite families are linked to both target placements without merging them.
- Packet denominator 99; one ingested, 98 remain. Intake is staged packet-by-packet.
- Current graph readback: **1,151 nodes / 1,742 edges / 0 dangling edges**.

**Source record:** `CONTROL/WO90284.md` and graph manifest.

---

# 2026-12-14 CHECKPOINT — Nissan calibration-axis knowledge graph v1.1

**Execution:** additive evidence graph published and readback-validated under `EVIDENCE/NISSAN_CALIBRATION_AXIS_KNOWLEDGE_GRAPH_V1/`. WO90284 remains IN_PROGRESS. No V22/XML, ROM, LST, A2L, Findings or tuning-value changes.

- Graph schema: `nissan-calibration-axis-knowledge-graph-v1.1`; target `VERSA f501.bin` / FID `8CMCKRN5` / SH705822N; ROM SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`; LST SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- Readback: **1,039 nodes / 1,573 edges / 0 duplicate IDs / 0 dangling edges**. Graph JSONL blob SHA-1 `e451626c273c5ecf2ed0838b32b0fdf6c6213639`; manifest records the complete source pins and validation counts.
- Inputs: map-axis register v2 (128 rows), map reader/query register v7 (180), curve reader/query register v1 (286), corrected curve query-grid reconciliation (61 rows). Graph contains 58 structurally registered map nodes plus 50 reader-only map candidates, 59 map-axis vectors, 59 curve-axis vectors, 147 exact reader-to-axis-vector links, 31 query RAM cells plus six curve producer-lineage RAM references, 61 raw query grids and 72 exact reader-to-grid links.
- M4R-first donor context: 574 source-scoped M4R-712/M4R-746 AXIS_PTS declarations and 33,866 crosswalk pair rows remain source-pinned. Ten leading candidate edges across six donor-axis nodes are materialized; all donor facts remain `is_target_proof=false`, cross-architecture and non-transferable. The 0x0E09A / 0x0EBE8 exact-vector match to both `ldp_tco_ip_nr_mpl` donors is retained as a structural lead only; EL19A query provenance and physical units remain unresolved.
- Uploaded micro-packet index identifies 99 packets / 249 target placements across WO90271–WO90275. Packet-by-packet ingestion remains staged; the index says to feed one packet per turn. The current graph does not claim those donor CFG callsites have been fully ingested.

**Source record:** `CONTROL/WO90284.md` — “Axis-graph overlay checkpoint — 2026-12-14”.

---

# 2026-12-12 CHECKPOINT — WO90279 corpus-lead scanner integration

**Execution state:** WO90279 CLOSED / BOUNDED COMPLETE. V22 calibration XML remains unchanged.

**New release evidence:** [EL19A_CORPUS_LEADS_SCANNER_JOIN_V2.md](../EVIDENCE/EL19A_CORPUS_LEADS_SCANNER_JOIN_V2.md) and [EL19A_CORPUS_LEADS_SCANNER_JOIN_V2.tsv](../EVIDENCE/EL19A_CORPUS_LEADS_SCANNER_JOIN_V2.tsv).

**Integration:** The Nissan corpus sweep now writes a deterministic hash-pinned sidecar manifest. `VariantProvider` loads the complete corpus-lead TSV only when the lead TSV and manifest pins validate and the manifest target SHA-256 matches the scanned target. The context-aware scanner passes its decoded target SHA into the provider and attaches role-aware joins to candidate/axis dossier entries. Exact joins require same `file_offset`, extent and payload SHA-256; cross-type overlaps, conflicts, absent counterparts and unavailable sources stay explicit.

**Pinned target result:** `VERSA f501.bin` / `8CMCKRN5` / SH705822N / SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`. Live scan: 293 table candidates, 147 axes, 11 implicit grids, 34 helpers, 377 call observations (369 resolved / 8 unresolved), zero failed required stages, zero unavailable providers. Corpus join: 292 rows; 178 exact table matches, 90 exact axis matches, 3 cross-type address-only overlaps (`0x10BD8`, `0x12B9E`, `0x12BDE`), 21 with no scanner counterpart, zero same-role extent/hash conflicts. `0x0F4CA` is now an exact 8-byte raw-axis match.

**Validation:** GitHub Actions run `49000104956`: focused provider/dossier/sweep/CLI tests PASSED; manifest-backed sweep-to-scanner acceptance PASSED; dossier artifact uploaded as `el19a-corpus-enabled-scan-cb3b6404de0c1a82b9c09ad131ed5a6136ecba20` (artifact ID `16628030787`). The overall broader workflow remains red later at the pre-existing calibration-recognition full-geometry pin mismatch (expected `3ae7d3c...`, observed `d1fa12f...`); this is outside WO90279 and remains visible, not suppressed.

**Safety boundary:** RECORD_ONLY tooling/evidence; no ROM, LST, A2L, calibration XML, tuning values, Findings or workbook changes. Every corpus lead remains donor-only (`is_target_proof=false`, `semantic_equivalence_asserted=false`); no physical units or semantics were promoted.

---

# 2026-12-12 CHECKPOINT — WO90278 DMAC2 / A-D2 hardware boundary

**Execution state:** WO90278 OPEN / IN_PROGRESS · P1 · RECORD_ONLY. Integration gate remains UNLOCKED. No ROM, LST, A2L, calibration XML, workbook, or tuning-value changes.

**New evidence:** [EVIDENCE/EL19A_WO90278_DMAC2_AD2_CAPTURE_HARDWARE_TRACE_V1.md](../EVIDENCE/EL19A_WO90278_DMAC2_AD2_CAPTURE_HARDWARE_TRACE_V1.md)

**Reconciliation:** The latest pre-publication `main` head was `1ba2dbb3b83a3c199f793b23bd89c9b332c79ae0`. The additive loop-closure/hardware-map push (`0822c8e2...`) and subsequent Nissan/Renault corpus sweep (`1ba2dbb3...`) were retained unchanged; neither changed WO90278. The earlier `ddec491` pointer-initialization correction is preserved.

**Resolved hardware configuration:** Target `sub_43964` and rearm `0x43B30–0x43B4A` configure DMAC2 with SAR2=`FFFFF840`, DAR2=`FFFF885C + 0x80 × U8[FFFF1A6C]`, DMATCR2=`0x80`, and CHCR2=`0x010D110D`; the channel is disabled during handoff with `0x010D1108`. CHCR2 decodes to A/D2 on-chip request, byte transfers, source/destination increment, burst mode, source reload after four transfer units, completion interrupt and channel enable. The separate initialization path `sub_246EC → sub_25898` writes `1` to DMAOR (`FFFFECB0`), setting global DME.

**A/D2 and bank geometry:** ADCSR2=`0x59` selects ADM=`01` and CH=`001`; the SH7058 channel table identifies AN24 and AN25 for this selection. ADCR2_B is set to `0x3F` to start continuous scanning. Each A/D2 request burst reads the four bytes `FFFFF840–FFFFF843` (the two 16-bit ADDR24/ADDR25 result words) and reloads SAR2; `0x80` byte transfers comprise 32 four-byte groups in a 0x80-byte bank. `FFFF8971` selects which 16-bit word lane is extracted by `sub_425B0`. The selector `FFFF1A6C` implements the ping-pong destination choice between `FFFF885C` and `FFFF88DC`.

**Counter correction:** `FFFFECE8` is DMATCR2 (remaining transfer count), not a timer register. `sub_43B6C` computes `(0x80 - DMATCR2_remaining) >> 2`, adds that progress delta to `FFFF1ADA`, and clamps at `0x100`. Elapsed-time semantics are not assigned.

**Limits:** The eight outputs at `FFFF895C..FFFF896B` remain structurally identified only. The comprehensive corrected-EA state/buffer inventory, `sub_436F6` branch equations, DAD6 selector maximum/extent and physical meaning of output values remain open. `0x0DAB6` remains `HOLD_STRUCTURAL_CONFLICT_BANK0`. The prior checkpoint's statement that the DMA source/geometry were unresolved is superseded by this additive hardware trace; its other boundaries (including WO65803 historical parity NOT RUN) remain. WO90271 / `FFFF3348` and its child work orders remain separate and untouched.

**Lifecycle:** WO90278 remains IN_PROGRESS / RECORD_ONLY. No protected calibration or ROM payload was changed.

---

# 2026-12-12 CHECKPOINT — WO90278 Gemini-led FFFF1990 / DMAC2 path

**Execution state:** WO90278 OPEN / IN_PROGRESS · P1 · RECORD_ONLY. Integration gate remains governed by the existing status below; no ROM or calibration changes.

**New evidence:** [EVIDENCE/EL19A_GEMINI_FFFF1990_DMA_CAPTURE_AND_INDEXED_STATE_TRACE_V1.md](../EVIDENCE/EL19A_GEMINI_FFFF1990_DMA_CAPTURE_AND_INDEXED_STATE_TRACE_V1.md)

**Summary:** Followed Gemini's corrected WO65803 RAM-xref lead into sub_434C4, sub_43964, INT_DMAC2_DEI2, the 0x42838 buffer-conversion entry, and the separate INT_ATU02_ICI0A → sub_43B6C → sub_436F6 selector pipeline. The observed bank pointer alternates between FFFF885C and FFFF88DC; the selected pointer is passed to sub_42838/sub_425B0 and consumed into working arrays FFFF19E0 and FFFF1A20, then eight UWORD values are staged at FFFF895C..FFFF896B. The separate DAD6 lookup uses FFFF85C4 / FFFF85DA and remains structurally bounded to a 0x20-byte, 16-UWORD row; selector-0 row 0x0DAB6 remains HOLD_STRUCTURAL_CONFLICT_BANK0.

**Important limits:** Gemini's WO65803 run recorded 306,688/306,688 raw-opcode PC concordance and 12/12 anchor checks, but historical parity against WO65118 was not run. The DMA hardware source/transfer geometry and physical identities of buffers/results remain unresolved. The LST's broad IDA extent around sub_42838 contains a separate dispatcher entry at loc_42994 for the paired 0x9C2E/0x9DAE lookup path; these are not conflated.

**Next work:** WO90278 continues with descriptor/peripheral transfer-register provenance, corrected read/write inventories for the bank and FFFF1990 structures, selector/counter equations, and DAD6 extent discrimination. Existing WO90271 / FFFF3348 residuals remain separate.

---

**Integrator:** ChatGPT — WO90271 service-source writer residual audit (2026-12-12)
**Purpose:** UNLOCKED — added a bounded provenance audit for the three service source pairs and FFFF3348. Corrected the stale sub_64D3A address interpretation (FFFF2F94, not FFFF3028), ruled out literal offset lookalikes with different pointer bases, and preserved the unresolved indexed-writer residuals and initialization boundary. RECORD_ONLY; no calibration or ROM changes.
**Updated artifacts:** `EVIDENCE/EL19A_WO90271_SERVICE_SOURCE_WRITER_AUDIT_V1.md` (blob 79cccf51a34cf883318b7a9f4e99c3248c72e154); `CONTROL/WO90271.md` (blob 7544fce01986358fcf5ae6836660570e173fddf3); `EVIDENCE/EL19A_MR18_MR20_SIGNAL_PATH_ATLAS_V1.md` (blob fc82a2abe78b58a5dc7470135f25840896a5d42c).
**Readback:** all three outputs fetched from current main. Parent structured metadata and visible status both remain IN_PROGRESS. Gate remains UNLOCKED.
**Key residual accounting:** WO65117 EADICT: 129 resolved rows based at FFFF2F00, of which 67 are writes; 252 unresolved indexed-store candidates in the unresolved EADICT subset. WO65118 unresolved RAM xref separately contains 397 indexed store sites annotated with base FFFF2F00 across 101 functions. These are different populations and are not additive. WO65803 corrected direct-address index reports zero resolved hits overlapping the six source bytes or FFFF3348. A previous EADICT apparent FFFF3028 UWORD overlap is opcode-corrected to FFFF2F94.
**Remaining:** upstream writer/initialization paths for FFFF2FE3/2FE4, FFFF3029/302A and FFFF30BB/30BC; startup/other dynamic or copy writers for FFFF3348. No physical VSS/odometer meaning, unit, cadence or complete writer exclusion is claimed.
**Lifecycle:** WO90271 remains IN_PROGRESS / RECORD_ONLY. Four child WOs remain untouched and IN_PROGRESS in metadata; their visible body status lines still show OPEN.
**State:** UNLOCKED

---

**Integrator:** ChatGPT — WO90271 service-record dispatch and distance indexed-access resolution (2026-12-12)
**Purpose:** UNLOCKED — recovered the pinned EL19A LST from Library and verified its exact SHA-256; resolved dispatcher pointer/selector construction, three service-handler source-pair effective addresses, five `sub_B0850` indexed-store EAs and the `sub_35F38` indexed reads/writeback. All changes are RECORD_ONLY. No ROM/LST/A2L/XML/calibration/tool/Findings/family-index changes.
**Updated artifacts:** `EVIDENCE/EL19A_WO90271_SERVICE_RECORD_DISTANCE_INDEXED_TRACE_V1.md` (blob 312fe2e5837cb548e08f43415ae46c011e2ac926); `CONTROL/WO90271.md` (blob b32c222d26cf9a576b2ea291faea11b7ba166c8e); `EVIDENCE/EL19A_MR18_MR20_SIGNAL_PATH_ATLAS_V1.md` (blob 8e44fc97bd3d9a95277e35500e7614233ac65d7f).
**Readback:** report, parent and atlas fetched from current main. Listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`, MD5 `99635224d16ab7705445e27bf233e549`. Parent `WO90271` structured metadata and visible body status both read `IN_PROGRESS`.
**Technical disposition:** dispatcher iterates 30 records at `FFFF9A66 + 4*i`; selectors `0x5080/0x5000/0x6A80` route to the three service handlers, whose source pairs are `FFFF2FE3/2FE4`, `FFFF3029/302A` and `FFFF30BB/30BC`. The five indexed `sub_B0850` stores resolve to `FFFF331F/FFFF320D/FFFF3127/FFFF317D/FFFF331E`, all outside those source pairs (bounded negative only). The two `sub_35F38` indexed reads and writeback resolve to `FFFF3348`, a local previous-sample byte compared with and refreshed from `U8[FFFF8591]`.
**Remaining:** upstream writers and physical meanings of the three service source pairs; `FFFF3348` initialization/other-writer census; physical meaning and cadence. No VSS/odometer sensor identity is asserted. PID 0x31 accumulator `FFFFA34C` remains owned by `sub_3661A`; PID 0x21 `FFFFA36C` remains owned by `sub_361D0`.
**Lifecycle reconciliation:** this checkpoint supersedes the older top-level note below that said all five WOs were OPEN. Current structured metadata for WO90271–WO90275 is `IN_PROGRESS`; WO90271's visible status line is now synchronized. The four child work orders are left untouched; their visible body status lines still say OPEN, so that metadata/body hygiene mismatch remains to be corrected by their active executors. The integration gate remains UNLOCKED.
**State:** UNLOCKED

---

**Integrator:** ChatGPT — MR18 ↔ MR20 four-loop, cross-source Signal-Path Atlas (WO90271–WO90275)
**Purpose:** UNLOCKED — expanded the parent sprint from three vertical traces to four linked loops plus a front-loaded 2x2 Twin Matrix, six-image MR20 axis-first conservation batch, populated Nissan definition/A2L hypothesis seeds, M4R physical-curve hypothesis oracle and mandatory ADC/CKP-CMP/timer/actuator hardware-boundary check. WO90272 traces sensor acquisition/conditioning; WO90273 traces normal fuel/injector scheduling; WO90274 traces ignition/dwell/coil scheduling; WO90275 traces ETC, torque, airflow and IVT. All five WOs remain OPEN, with no hard child dependencies. The twin-matrix and count results are required work, not claimed completed by this status note.
**Published work orders:** CONTROL/WO90271.md (latest commit 16187049471249fba6eaa4dd2b237c58bcb31863; readback blob a2e83bd774c2f10cfa33f3864785e0257c866a91); CONTROL/WO90272.md (commit 4e9aa1a6846bd7f9dca425b63d2cb7f4905f37e3; blob 033b80b3ee8f542e3beb69b1ffb96588372e31e6); CONTROL/WO90273.md (commit 50446b592fd010216a6c5f6e60c3ce55a4a06631; blob 736a5a400462f78795fb928b5950b605a2acc860); CONTROL/WO90274.md (commit e5be53ad5ba19c5b4121b7a8b436647e08974bfc; blob 38740e71cff53b28c8a17256a2dba59eb310e962); CONTROL/WO90275.md (latest commit f0e08688045350c05a01b369a40c795cd35475e3; readback blob 61ea7359d18d77b75326f6072f1fc375c94ddc05).
**Design boundary:** retain EL19A/EL13A MR18 and BB13D/9AH3E MR20 as the four primary MT/CVT images; add the other three decoded DAT siblings 4ME6B/9SA1A/3HN8A, Qashqai and both 14ME6B reference revisions, plus 8W83B/EE310 MR18 controls. Include ZG59B/6Z55A/ZB070/CF48D/A2L.xml and V6 A2L only as provenance-labelled hypothesis seeds. M4R-712/M4R-746 remain cross-architecture physical-curve hypotheses only; no donor identity, unit or scale transfers to SH7058. Related/inherited sources are not counted as independent votes without source-lineage analysis.
**Baseline and guardrails:** EL19A V22 remains read-only; its 374 roots / 384 axes are not conflated with the parent-reported 114-table / 99-axis census or WO90258 Population B (fixed at 158). WO90258, WO90265, WO90228, WO90232 and WO90270 remain unmodified. No ROM/LST/A2L/XML/tool/Findings/workbook/family-index changes. WO90270's decoded DAT outputs remain usable with their exact-head artifact and semantic-closure caveats. The user's MR18 ECU starts/runs MR20 engine observation remains owner-supplied compatibility context, not complete hardware or full-range validation.
**Readback:** all five work orders are to remain OPEN until their bounded outputs are published and read back. The 2x2 classifications, 84/99 + 45/99 + 97 table joins, 15/114 table candidates, M4R curve normalization and four hardware-boundary families are still required investigations. Integration gate remains UNLOCKED.
**State:** UNLOCKED

**Integrator:** ChatGPT — WO90258 static query producer map V7 (alternate U16[FFFF85D8] writer)
**Purpose:** UNLOCKED — published a bounded instruction-level expansion of V6's second D8 writer. V7 distinguishes the initial 0x3BD12 write from the later conditional 0x3BFA6 overwrite/zero/bypass paths, verifies target ROM gates (ROM[0x8CD3]=0x80, ROM[0x899D]=0x00), and records the UWORD byte-view/copy relationships without assigning engineering units. WO90258 remains IN_PROGRESS.
**Updated artifacts:** EVIDENCE/EL19A_STATIC_QUERY_REGISTER_PRODUCER_MAP_V7.md; EVIDENCE/EL19A_STATIC_QUERY_REGISTER_PRODUCER_MAP_V7_WRITER_LEDGER.tsv; CONTROL/WO90258.md; CONTROL/INTEGRATION_STATUS.md.
**Readback basis:** VERSA f501.bin SHA-256 bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a; pinned LST SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549. Exact PCs, widths, effective addresses, branch polarity, and target ROM constants were checked against the target listing and bytes.
**Publication boundary:** RECORD_ONLY. No calibration XML/reader-source, ROM, LST, A2L, scanner/tool, Findings, or Population-B denominator changes. The integration gate remains UNLOCKED; WO90258 remains IN_PROGRESS because Population A is partial.
**Prior index workflow:** Nissan ROM Master Index & Structural Families run 48891055558, attempt 2 — SUCCESS for the earlier V4/V5 index integration. This V7 evidence-only commit will be checked against its own resulting repository CI runs.
**State:** UNLOCKED

**Integrator:** ChatGPT — WO90258 static query producer map V6 (FFFF85D8/D9 and FFFF85DA/DB)
**Purpose:** UNLOCKED — reclassified V4's apparent byte-level residuals into two UWORD fields. sub_3BC68 writes U16[FFFF85D8] at 0x3BD12 and 0x3BFA6; loc_3470C writes U16[FFFF85DA] from U16[FFFF8596]>>3 in the 0x3477A BSR delay slot. The 40-byte copy maps those words to U16[FFFF85B0] and U16[FFFF85B2], explaining the exact V4 byte reads. Alternate D8 formula path and full writer exclusion remain open. WO90258 remains IN_PROGRESS; no XML/calibration change.
**Updated artifacts:** EVIDENCE/EL19A_STATIC_QUERY_REGISTER_PRODUCER_MAP_V6.md; CONTROL/WO90258.md; CONTROL/INTEGRATION_STATUS.md.
**Readback basis:** target ROM SHA-256 bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a; pinned LST SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549. The report identifies exact effective addresses, access widths, delay-slot semantics and remaining boundaries.
**Publication boundary:** RECORD_ONLY. No ROM/LST/A2L/XML, calibration baseline, scanner, tool, Findings or Population-B denominator changes.
**Gate:** UNLOCKED.
**State:** UNLOCKED


**Integrator:** ChatGPT — WO90258 static query producer maps V4/V5 (FFFF11B8 / FFFF11BC / FFFF858A / FFFF8558)
**Purpose:** UNLOCKED — published V4 immediate query-register producer paths and V5 upstream source writers. V4 resolves U8[FFFF11B8] at 0x451FA and U8[FFFF11BC] at 0x4521A for the 0x0E700/0x0E708 sub_22DF8 consumers. V5 resolves U8[FFFF858A] at 0x35A2C and U16[FFFF8558] at 0x396C0, including branch gates and copy destinations. Residual writers FFFF85D8/D9/DB and FFFF99F0.bit6 semantics remain open. WO90258 remains IN_PROGRESS; no calibration XML or reader-source changes.
**Updated artifacts:** EVIDENCE/EL19A_STATIC_QUERY_REGISTER_PRODUCER_MAP_V4.md; EVIDENCE/EL19A_STATIC_QUERY_REGISTER_PRODUCER_MAP_V5.md; CONTROL/WO90258.md; CONTROL/INTEGRATION_STATUS.md.
**Readback basis:** Target ROM SHA-256 bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a; pinned LST SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549. V4/V5 reports retain exact PCs, effective addresses, width, gate and formula boundaries.
**Index validation:** Nissan ROM Master Index & Structural Families run 48891055558, attempt 2 — SUCCESS; all nine steps passed, including regression suites, the 541-image structural build, Stage 3 crossmatch, validation and final publication guard. The earlier attempts failed only because main advanced during the scan.
**Other triggered validation:** V3's cross-ROM exports, work-order metadata, V8-V22 calibration validation and inbound reference audit had passed before this extension. The current V4/V5 commit will be checked against fresh runs.
**Publication boundary:** RECORD_ONLY; no ROM/LST/A2L/XML, calibration baseline, scanner, tool, Findings or Pop-B denominator changes. Gate remained UNLOCKED.
**Lock:** Not required for additive evidence.
**State:** UNLOCKED


**Integrator:** ChatGPT — WO90258 static producer-map V3 (FFFF85D1 / FFFF85A9)
**Purpose:** UNLOCKED — added a bounded static producer-chain addendum. The callback path from sub_209A6 table entry 0x2185C to sub_3470C and sub_346E0 now resolves U8[FFFF85D1] = min(U16[FFFF8596] >> 7, 0xFF); the 40-byte snapshot maps it to U8[FFFF85A9]. The separate U16[FFFF85D6] -> U16[FFFF85AE] shift-six path is preserved. WO90258 remains IN_PROGRESS; no physical-unit claim or global writer exclusion.
**Updated artifacts:** EVIDENCE/EL19A_STATIC_QUERY_REGISTER_PRODUCER_MAP_V3.md; CONTROL/WO90258.md; CONTROL/INTEGRATION_STATUS.md.
**Readback basis:** Target ROM SHA-256 bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a; pinned LST SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549. Exact PCs and effective addresses are listed in V3.
**Index workflow:** Nissan ROM Master Index & Structural Families run 48837425818, attempt 2 — SUCCESS. All tests, 541-image index build, Stage 3 crossmatch, validation and artifact upload passed. Final publication step passed with generated outputs already current; artifact 16577435918 retained. The prior attempt failed only because main advanced during the scan.
**Publication boundary:** RECORD_ONLY. No ROM/LST/A2L/XML, calibration baseline, scanner/tool, Findings, Pop-B denominator, or index payload changes.
**Lock:** Not required for this additive evidence update.
**State:** UNLOCKED


**Integrator:** ChatGPT — WO90269 Nissan NTB09-116 C11 application reconciliation
**Purpose:** UNLOCKED — parsed Nissan EC09-024 / NTB09-116 (2009-10-23), extracted all 74 Table A ECM part-number/configuration rows for 2007 and 2008/2009 Versa C11 MR18DE, and attached exact-suffix bulletin overlays to the 213-row C11 firmware identifier register. EL19A and EL13A part-number applications are now directly corroborated; the separate UpRev-code and binary filename conflicts remain explicitly bounded.
**Updated artifacts:** EVIDENCE/NISSAN_ROM_FAMILY_INDEX/NTB09-116_VERSA_C11_MR18DE_ECM_APPLICATION_CROSSWALK.tsv; EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_ecu_firmware_identifier_register.tsv; EVIDENCE/NISSAN_ROM_FAMILY_INDEX/UPREV_ECUS_C11_FIRMWARE_INDEX_RECONCILIATION_2026-12-11.md; tools/nissan_rom_family_index.md; CONTROL/MASTERROM_APPLICATION_CONTEXT_MODEL.md; CONTROL/WO90269.md.
**Readback:** Remote verification passed: 74 unique bulletin rows (34 for 2007, 40 for 2008/2009); 213 source records retained with 56 columns and 213 unique source IDs; 24 exact Table A overlays on 24 distinct suffixes. Target mappings EL19A, EL13A/B, EL52D and EL54D were checked. Crosswalk blob 5c57ae1ae3345e18dedf4ccd97b52c76b346f88d; updated register blob e6babebb17f1c7aed2ff403996815fdbfde49c95; report blob 3a0973c77165656d083d398eb3c3d5fcd408c635.
**Publication boundary:** Service-bulletin evidence only. No changes to canonical UpRev ROM-code or MasterROM group data, ROMs, LST, A2L/XML, binary filenames, generated application-context snapshot, tools or workflows. The bulletin's P1421 Table A is not treated as a complete fitment catalogue; absent codes are not treated as non-fitment.
**Lock:** Not required — additive evidence and documentation only.
**State:** CLOSED

**Integrator:** ChatGPT — WO90268 C11 firmware register and EL19A/EL13A/EM43A slot crosswalk
**Purpose:** UNLOCKED — published a source-attributed supplemental register for all 213 C11 firmware-listing rows from the edited `EVIDENCE/uprev ecus.txt`. The register preserves 210 23710 ECM part numbers, one 23701 ROM-data ID and two 31036 TCM part numbers; 7 exact 23710 suffixes join to existing UpRev ROM-code rows, with 4 metadata-conflicting records left explicit. The authoritative UpRev code crosswalk and MasterROM group assignments remain unchanged.
**Additional technical result:** Reproduced the built-in EM43A slot fingerprint/reference join against the pinned EL19A target: 15/15 slot payload fingerprints found among 2,842 referenced calibration targets; 14 of the 15 selected extents are byte-identical in EL13A, while one 14-byte slot has four changed bytes at 0x974A–0x974D.
**Updated artifacts:** EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_ecu_firmware_identifier_register.tsv; EVIDENCE/NISSAN_ROM_FAMILY_INDEX/UPREV_ECUS_C11_FIRMWARE_INDEX_RECONCILIATION_2026-12-11.md; EVIDENCE/EL19A_EL13A_EM43A_UPREV_SLOT_CROSSWALK_V1.md; tools/nissan_rom_family_index.md; CONTROL/MASTERROM_APPLICATION_CONTEXT_MODEL.md; CONTROL/WO90268.md.
**Readback:** The 213-row register was fetched from main and validated at 43 columns, 213 unique source record IDs, namespace counts 210/1/2, 205 distinct 23710 identifiers, 7 exact UpRev joins, 4 conflicting exact joins, and five duplicate part-number groups. Both reports and both documentation updates were fetched from main. Source pins: edited list blob ad88a647fcc84854da190fe4bb50877d64b538ee; UpRev crosswalk blob 98e697db830b9b4e3529a84b792a7d80f36a441d.
**Publication boundary:** No changes to ROMs, LSTs, A2L/XML definitions, the canonical UpRev ROM-code crosswalk, MasterROM group register, external EPC claims ledger, generated application-context snapshot, scripts or workflows. The C11 listing remains a supplemental third-party firmware source, not an official EPC or binary-equivalence claim.
**Lock:** Not required — record-only data/documentation integration; gate remained UNLOCKED.
**State:** UNLOCKED

**Integrator:** ChatGPT — WO90267 V22 ETC/pedal calibration promotion
**Purpose:** UNLOCKED — V22 package published, fetched back from main, and validated against the pinned VERSA f501.bin target. The final V22 audit has 374 tables and 384 axes, valid=true, errors=0, swapped=0, unresolved=0 and duplicate-axis-name warnings=0. Exporter regression tests, work-order metadata validation and inbound-reference audit all passed. WO90267 is CLOSED. Population B remains 158; 42/91 explicit raw axes were promoted across 32 pre-existing roots, with six static-grid matches kept separate; 12 requested roots were added. Preserve V21, source evidence, ROM/LST/A2L, tools and unrelated releases.
**Updated artifacts:** CALIBRATIONS/EL19A_SH7058_tunable_v22.xml; CALIBRATIONS/EL19A_SH7058_tunable_v22_reader_source.json; CALIBRATIONS/EL19A_SH7058_tunable_v22_manifest.json; CALIBRATIONS/EL19A_SH7058_tunable_v22_manifest.md; EVIDENCE/EL19A_V22_POPB_42_AXIS_SLOT_RECONCILIATION_V1.tsv; EVIDENCE/EL19A_V22_ADDED_ACTIVE_ETC_PEDAL_TABLES_V1.tsv; .github/workflows/el19a-tunable-validation.yml; CONTROL/WO90267.md.
**Readback:** V22 XML and reader-source, both V22 manifests, both reconciliation TSVs, validation workflow, WO90267 and integration status were fetched from current main. All package blob IDs matched the generated objects. Original V21 calibration XML and reader-source remain unchanged.
**CI:** EL19A Tunable V8-V22 Validation run 48784582965 — SUCCESS (head 457c318692928c6ec103ee1f0c0fdee1979c1e56; V22 audit artifact 16522418490). Work-Order Metadata Validation run 48784583029 — SUCCESS. Work-Order Inbound Reference Audit run 48784582956 — SUCCESS.
**Lock released:** 2026-12-11 — V22 package readback and CI validation complete.
**State:** UNLOCKED
**Integrator:** ChatGPT — WO90267 V22 ETC/pedal calibration promotion
**Purpose:** LOCKED — publish the additive V22 XML, V22 reader-source supplement, V22 JSON/Markdown manifests, the 42-slot Pop-B reconciliation, the 12-table register, the V22-specific pinned-target validation workflow step, and this work-order checkpoint. Authorized changed paths: CONTROL/INTEGRATION_STATUS.md; CONTROL/WO90267.md; CALIBRATIONS/EL19A_SH7058_tunable_v22.xml; CALIBRATIONS/EL19A_SH7058_tunable_v22_reader_source.json; CALIBRATIONS/EL19A_SH7058_tunable_v22_manifest.json; CALIBRATIONS/EL19A_SH7058_tunable_v22_manifest.md; EVIDENCE/EL19A_V22_POPB_42_AXIS_SLOT_RECONCILIATION_V1.tsv; EVIDENCE/EL19A_V22_ADDED_ACTIVE_ETC_PEDAL_TABLES_V1.tsv; .github/workflows/el19a-tunable-validation.yml. Preserve V21 and all source evidence, ROM/LST/A2L files, other calibration releases, other WOs, Findings, tools, and unrelated workflow configuration.
**Lock acquired:** 2026-12-11 — refreshed main at 0354e8499d20ac1ff8107c85549f43a4df28e435; previous gate state UNLOCKED. WO90267 remains IN_PROGRESS.
**State:** LOCKED

**Integrator:** ChatGPT — WO90265 V19 computed-destination and callback-101 stack-alias evidence
**Purpose:** UNLOCKED — published and read back the bounded V19 computed-store tranche. The 29-PC sub_A6E1C store body census, 28 callsite argument census, callback-101 stack/computed destination ledger, seven terminal target review rows and V19 derivation report are present on main; WO90265 checkpoint is present and remains IN_PROGRESS. The V4 callback-root CFG identity totals and existing Population A/B join are unchanged. The 0x497D8 DATA/.sdata target remains effect-unresolved. No global computed-destination or all-root stack-alias closure is claimed.
**Updated artifacts:** EVIDENCE/EL19A_WO90265_SUB_A6E1C_EFFECTIVE_STORE_CENSUS_V19.tsv (29 rows; blob 1064428043780196f895861fb915a708f8d7ed9b); EVIDENCE/EL19A_WO90265_SUB_A6E1C_CALLSITE_ARGUMENT_CENSUS_V19.tsv (28 rows; final blob 78f6d0659e0abb904b844472ad16fcb94722638d); EVIDENCE/EL19A_WO90265_CALLBACK101_COMPUTED_DESTINATION_STACK_ALIAS_V19.tsv (14 rows; blob 2bb8b304e3651a70ae5ba37cef2dc8256ea22ef4); EVIDENCE/EL19A_WO90265_CALLBACK_TERMINAL_LEAF_REVIEW_V19.tsv (7 rows; final blob 0c7ff29754c747e8be8ad687f9b9678cea0a05e0); EVIDENCE/EL19A_WO90265_COMPUTED_DESTINATION_RECHECK_V19.md (blob a2814bf184ef92a7ba73f511f7b61e76065b90cc); CONTROL/WO90265.md (blob bf9260881db682212703bdaf4eff77d92bdd17d5).
**Readback:** All six published V19 files were fetched from current main. Counts and uniqueness checks passed: 29/29 store PCs unique; 28/28 call PCs unique; 14 callback-101 alias rows; 7 terminal targets. The fixed Population A/B source join was independently fetched and remains 195 rows (37 A + 158 B), with one exact extent match and 157 B residuals. The preliminary V4 writer-root join draft was removed rather than retained as a source-unsupported result.
**Lock released:** 2026-12-11 — V19 bounded publication/readback complete.
**State:** UNLOCKED

**Integrator:** ChatGPT — WO90265 V19 computed-destination, callback-101 stack-alias and terminal-leaf evidence
**Purpose:** LOCKED — publish an additive bounded computed-destination tranche for sub_A6E1C, its 28 unique call PCs / argument alternatives, callback-slot-101 exact stack-relative destination resolution, and the seven V4 terminal leaf body reviews. Append a V19 checkpoint to CONTROL/WO90265.md. Authorized changed paths: CONTROL/INTEGRATION_STATUS.md; CONTROL/WO90265.md; new EVIDENCE/EL19A_WO90265_SUB_A6E1C_EFFECTIVE_STORE_CENSUS_V19.tsv; new EVIDENCE/EL19A_WO90265_SUB_A6E1C_CALLSITE_ARGUMENT_CENSUS_V19.tsv; new EVIDENCE/EL19A_WO90265_CALLBACK101_COMPUTED_DESTINATION_STACK_ALIAS_V19.tsv; new EVIDENCE/EL19A_WO90265_CALLBACK_TERMINAL_LEAF_REVIEW_V19.tsv; new EVIDENCE/EL19A_WO90265_COMPUTED_DESTINATION_RECHECK_V19.md. Preserve WO90258, Population B denominator, Population A/B source/join artifacts, ROM/LST/A2L/XML, tools, manifests, Findings, other WOs and all earlier baselines.
**Lock acquired:** 2026-12-11 — refreshed main; prior gate state was UNLOCKED, WO90265 remains IN_PROGRESS. Evidence scope is static instruction/CFG/address derivation only; branch feasibility and runtime execution are not proved.
**State:** LOCKED

**Integrator:** ChatGPT — WO90258 Population-A sink expansion V7.1 (PCDR store-PC correction)
**Purpose:** UNLOCKED — corrected the PCDR bit4 store-PC in the V7 sink inventory, dependency matrix, sink-expansion checkpoint, dual-population census and WO90258. The actual write is 0x5F19A; 0x5F198 is the preceding OR-immediate instruction. V7 remains 14 partial Population-A roots, 169 dependencies, 37 A sources and a 195-row join (37 A + 158 B); Population B remains fixed at 158, WO90258 remains IN_PROGRESS and no XML/calibration baseline changed.
**Readback:** corrected writer-PC fields and the V7.1 erratum were fetched from main. Verified 14 sink rows, 169 dependency rows with consistent 12-column schema, 37 A sources, 195 join rows partitioned 37+158, and WO90258 IN_PROGRESS.
**Updated artifacts:** CONTROL/WO90258.md; EVIDENCE/EL19A_WO90258_CONSUMER_SINK_INVENTORY_V1.tsv; EVIDENCE/EL19A_WO90258_CONSUMER_INPUT_DEPENDENCY_MATRIX_V1.tsv; EVIDENCE/EL19A_WO90258_DUAL_POPULATION_DEPENDENCY_CENSUS_V1.md; EVIDENCE/EL19A_WO90258_POPULATION_A_SINK_EXPANSION_CHECKPOINT_V7.md.
**Publication commits:** 0f14e4bf428f6a80e716299fad8171f68612eec9; 488fa17f7028fac1959d24805896b469528bbd2f; f709c30915bcf6f43f82fd55ec1a6843046b3325; a937fdf80bdc504938cf95863dbcfa7200fbabd0; 0e1a55f35e56094808e056747ed8faa8c612284f.
**Lock released:** 2026-12-10 — corrected artifacts read back successfully.
**State:** UNLOCKED
**Integrator:** ChatGPT — WO90258 Population-A sink expansion V7.1 (PCDR store-PC erratum)
**Purpose:** LOCKED — correct the PCDR bit4 writer PC in the V7 sink inventory, dependency matrix, checkpoint and census after instruction-level readback. Authorized paths: CONTROL/INTEGRATION_STATUS.md; CONTROL/WO90258.md; EVIDENCE/EL19A_WO90258_CONSUMER_SINK_INVENTORY_V1.tsv; EVIDENCE/EL19A_WO90258_CONSUMER_INPUT_DEPENDENCY_MATRIX_V1.tsv; EVIDENCE/EL19A_WO90258_DUAL_POPULATION_DEPENDENCY_CENSUS_V1.md; EVIDENCE/EL19A_WO90258_POPULATION_A_SINK_EXPANSION_CHECKPOINT_V7.md. No other scope changes.
**Lock acquired:** 2026-12-10 — V7 publication/readback exposed that 0x5F198 is OR #0x10; the following instruction 0x5F19A is the PCDR store.
**State:** LOCKED
**Integrator:** ChatGPT — WO90258 Population-A sink expansion V7
**Purpose:** UNLOCKED — published and fetched back the additive sink-first tranche. Population A now has 14 partial sink roots, 169 dependency rows and 37 reachable ROM/literal sources. The A/B join has 195 rows: 37 A sources + 158 B axes; 1 exact match at 0x0FA62, 36 A sources absent from B, 1 B axis with a discovered consumer and 157 B residuals in the current partial envelope. Population B remains fixed at 158 and complete only within that cohort. WO90258 remains IN_PROGRESS; no XML or calibration baseline change.
**Updated artifacts:** CONTROL/WO90258.md; EVIDENCE/EL19A_WO90258_CONSUMER_SINK_INVENTORY_V1.tsv; EVIDENCE/EL19A_WO90258_CONSUMER_INPUT_DEPENDENCY_MATRIX_V1.tsv; EVIDENCE/EL19A_WO90258_POPULATION_A_ROM_SOURCE_INVENTORY_V1.tsv; EVIDENCE/EL19A_WO90258_POPULATION_A_B_RECONCILIATION_V1.tsv; EVIDENCE/EL19A_WO90258_DUAL_POPULATION_DEPENDENCY_CENSUS_V1.md; EVIDENCE/EL19A_WO90258_POPULATION_A_SINK_EXPANSION_CHECKPOINT_V7.md.
**Readback:** all seven artifacts fetched from main. Verified 14 unique sink IDs, 169 unique dependency IDs, 37 unique A source IDs, 195 join rows partitioned into 37 A sources +158 B axes; Population-B axis census remains 158 rows; exact match and residual cardinalities reconcile. WO90258 still IN_PROGRESS. No changes to XML, calibration baseline, reader-source, ROM, LST, A2L, tooling, scanner, manifest, Findings/index or WO90247.
**Publication commits:** c02ea178f6d80916515e108db097aacc6849ea56; af3fa666d4fc2a8bc1f3804c792182a7d5a923ef; f0600d0efda2f65819015d1a7bdfc59f125e7faf; 38a6fff68c96dd28f8c3c65959665e91801f0d84; 9346c6b7bbdfd5020d9f031be80013b1f0ed7952; 988e29c7612d306f4255c8e3c556926011c7f0d6; ddf344393b0e291901038c02c074820afc198625.
**Lock released:** 2026-12-10 — publication and remote readback passed.
**State:** UNLOCKED
**Integrator:** ChatGPT — WO90258 Population-A sink expansion V7 (SCI/ports/timers/diagnostic event state)
**Purpose:** LOCKED — publish an additive Population-A expansion only. Authorized paths: CONTROL/INTEGRATION_STATUS.md; CONTROL/WO90258.md; EVIDENCE/EL19A_WO90258_CONSUMER_SINK_INVENTORY_V1.tsv; EVIDENCE/EL19A_WO90258_CONSUMER_INPUT_DEPENDENCY_MATRIX_V1.tsv; EVIDENCE/EL19A_WO90258_POPULATION_A_ROM_SOURCE_INVENTORY_V1.tsv; EVIDENCE/EL19A_WO90258_POPULATION_A_B_RECONCILIATION_V1.tsv; EVIDENCE/EL19A_WO90258_DUAL_POPULATION_DEPENDENCY_CENSUS_V1.md; new EVIDENCE/EL19A_WO90258_POPULATION_A_SINK_EXPANSION_CHECKPOINT_V7.md. Keep Population B fixed at 158 and WO90258 IN_PROGRESS. No XML, reader-source JSON, ROM, LST, A2L, tooling, scanner, manifest, Findings/index, WO90247, WO90232, WO90265 or protected FIFO changes.
**Lock acquired:** 2026-12-10 — current top gate was UNLOCKED; refreshed from main. Technical scope: SCI1/SCI2 TDR writes, PC/PL/PF port data register writes, Timer1/5 compare writes, Timer8 channel-O conditional write, and indexed event-status state. No external device/pin identities inferred.
**State:** LOCKED

**Integrator:** ChatGPT — WO90258 Population-A callback-sink integration V6
**Purpose:** UNLOCKED — two callback-derived sinks and the bounded FFFF361C.bit2 source chain are integrated into the authoritative Population-A inventories. The corrected bidirectional join contains 193 rows: 35 A sources and 158 B axes; 1 exact extent/consumer-path match at 0x0FA62, 34 A sources absent from B, 1 B axis with a consumer and 157 B-axis residuals. The former 0x093DA table-start match is withdrawn. Population B remains fixed at 158. WO90258 remains IN_PROGRESS; no system-wide completeness claim.
**Updated artifacts:** CONTROL/WO90258.md; EVIDENCE/EL19A_WO90258_CONSUMER_SINK_INVENTORY_V1.tsv (6 rows); EVIDENCE/EL19A_WO90258_CONSUMER_INPUT_DEPENDENCY_MATRIX_V1.tsv (143 rows); EVIDENCE/EL19A_WO90258_POPULATION_A_ROM_SOURCE_INVENTORY_V1.tsv (35 rows); EVIDENCE/EL19A_WO90258_POPULATION_A_B_RECONCILIATION_V1.tsv (193 rows); EVIDENCE/EL19A_WO90258_DUAL_POPULATION_DEPENDENCY_CENSUS_V1.md; EVIDENCE/EL19A_WO90232_FFFF361C_BIT2_PROVENANCE_V1.md and .tsv (12 rows).
**Publication commit:** 78c6ffa4d58b174b917fb9c6b8a9f8e0f519c566.
**Readback:** All eight artifacts fetched from current main. Row counts, unique sink/input/source IDs, A/B classification cardinalities, exact 0x0FA62 extent join, and withdrawn 0x093DA false match were verified. WO90258 remains IN_PROGRESS. No XML, reader-source, ROM, LST, A2L, scanner, tooling, manifest, Findings or Population-B denominator changes.
**Lock released:** 2026-12-10 — publication and readback passed.
**State:** UNLOCKED

**Integrator:** ChatGPT — integrate callback DTC sinks and FFFF361C provenance into Population A (WO90258 V6)
**Purpose:** LOCKED — publish the two callback-derived sink paths, the FFFF361C.bit2 backward-provenance trace, corrected exact-extent A/B reconciliation, and synchronized WO90232/WO90258/WO90265 checkpoints. Authorized changed paths: CONTROL/INTEGRATION_STATUS.md; CONTROL/WO90258.md; CONTROL/WO90232.md; CONTROL/WO90265.md; EVIDENCE/EL19A_WO90258_CONSUMER_SINK_INVENTORY_V1.tsv; EVIDENCE/EL19A_WO90258_CONSUMER_INPUT_DEPENDENCY_MATRIX_V1.tsv; EVIDENCE/EL19A_WO90258_POPULATION_A_ROM_SOURCE_INVENTORY_V1.tsv; EVIDENCE/EL19A_WO90258_POPULATION_A_B_RECONCILIATION_V1.tsv; EVIDENCE/EL19A_WO90258_DUAL_POPULATION_DEPENDENCY_CENSUS_V1.md; EVIDENCE/EL19A_WO90232_P1715_CALLBACK_DTC_SINK_V1.md; new EVIDENCE/EL19A_WO90232_FFFF361C_BIT2_PROVENANCE_V1.md; new EVIDENCE/EL19A_WO90232_FFFF361C_BIT2_PROVENANCE_V1.tsv. Population B remains fixed at 158. No XML, reader-source, ROM, LST, A2L, tooling, scanner, manifest or Findings/index changes.
**Lock acquired:** 2026-12-10 — refreshed main at e52ee4b3c56dc56922d4d24330258ed86fc67e6a; current gate top record was UNLOCKED. WO90258 remains IN_PROGRESS; WO90232 and WO90265 remain IN_PROGRESS. Scope is additive sink/input/source reconciliation and one bounded bit-provenance trace. No physical signal meaning or runtime occurrence is inferred.
**State:** LOCKED

**Integrator:** ChatGPT — WO90265 slot-36 V8–V17 store-PC union and corrected-xref reconciliation V18
**Purpose:** UNLOCKED — published the deduplicated V8–V17 slot-36 store-PC union, companion report, and additive V18 checkpoints in the WO90265 work order and structural report. The union contains 374 unique store PCs from 422 source references (393 V8–V17 ledger rows plus 29 indexed-writer audit candidates). It reconciles 48 repeated references, preserves distinct PCs that write the same span, and has zero width/EA conflicts. Corrected-xref join: 104/374 exact write rows, 270/374 with no xref row retained on independent ledger evidence, zero mismatches. All 29 callback-slot-36 audit candidates carry corrected-xref PASS_ROM_OPCODE rows; eight are new to the per-path ledger union and remain static CFG candidates only. Four-window result is 0/374. WO90265 remains IN_PROGRESS; global computed-destination, indirect callback-target, stack-alias, hardware/state-sink and Population A/B work remains open. Population B remains 158 (one exact witness; 157/158 residual).
**Updated artifacts:** `EVIDENCE/EL19A_WO90265_SLOT36_V8_V17_STORE_PC_UNION_V18.tsv` (374 unique rows; blob be47c302615c86ba39bb2a8fbb457e915ac2a5fd); companion report `EVIDENCE/EL19A_WO90265_SLOT36_V8_V17_STORE_PC_UNION_V18.md` (blob 9d2dbb4916bd60900c2ae0f54905631378700fb0); `CONTROL/WO90265.md` (blob f4c5b76af1b6d2588dbda001ad8779d301f53cdf); `EVIDENCE/EL19A_WO90265_STRUCTURAL_UNBLOCK_V1.md` (blob bba11dc121dd543ebf47d9baa8e5f7d9f0ca4174).
**Publication commits:** lock 7aa6719b84cf1a7eba6dcf389f91bfcc5d9a70b8; union ledger ce499fb136c33b9e40510782bb00e451b0d50f64; companion report 7b68dea55e65bb6142a4b14ad4e8cfedba997447; WO checkpoint 62df224179cfdfa8eec1f772efc8e7c6f8c56122; structural checkpoint 7671f4256dd692e2d8e81f96e97383ecc204e2d8.
**Readback:** union ledger fetched from current main at 374 lines/374 unique PC keys; companion report fetched and checked against the 374-PC/104 exact/270 absent/0 mismatch/0 blocker result; WO and structural checkpoints fetched; WO90265 remains IN_PROGRESS.
**Lock released:** 2026-12-10 — all authorized artifact readbacks passed.
**State:** UNLOCKED

**Integrator:** ChatGPT — WO90265 slot-36 V8–V17 ledger union and corrected-xref reconciliation V18
**Purpose:** LOCKED — publish a deduplicated 374-PC callback slot-36 union with source/version provenance, corrected global xref joins, and the eight previously unrepresented callback-root candidate stores. Append additive checkpoints to CONTROL/WO90265.md and EVIDENCE/EL19A_WO90265_STRUCTURAL_UNBLOCK_V1.md. Authorized changed paths: CONTROL/INTEGRATION_STATUS.md; CONTROL/WO90265.md; EVIDENCE/EL19A_WO90265_STRUCTURAL_UNBLOCK_V1.md; new EVIDENCE/EL19A_WO90265_SLOT36_V8_V17_STORE_PC_UNION_V18.tsv; new EVIDENCE/EL19A_WO90265_SLOT36_V8_V17_STORE_PC_UNION_V18.md. Do not change source ledgers, corrected xref, callback audit, ROM/LST/A2L/XML, tools, Findings/indexes, other WOs, Population B denominator or protected registry.
**Lock acquired:** 2026-12-10 — refreshed main at 3759b79832aaa06327c403ac2a0f2acc4b5bda63; gate UNLOCKED; WO90265 remains IN_PROGRESS. Source reconciliation: V8/V9/V11–V17 = 311 unique PCs; V10 adds 55 more to the V8–V17 union (366 unique); the 29-row callback-36 indexed-writer audit has 21 already represented and 8 additional PCs, producing 374 unique PCs overall. No ledger destination/width conflicts or four-window intersections. The 8 additional entries are static callback CFG candidates, not runtime proof.
**State:** LOCKED

**Integrator:** ChatGPT — WO90265 V17 expanded slot-36 ledger companion
**Purpose:** UNLOCKED — the root-uploaded expanded 54-row TSV is published as an additive EVIDENCE companion, with a detailed report and read-back checkpoints in the WO90265 parent report and work order. The expanded ledger is the same 54-PC/effective-span set as the previously published compact V17 ledger (53 direct stores plus one conditional helper PC 0x21B78); it adds row-level callsite/instruction/base-offset/control/provenance fields and claims no additional store coverage. WO90265 remains IN_PROGRESS. Global computed-destination, stack-alias, hardware/state-sink and Population A/B work remains open. Population B remains 158, one exact witness and 157/158 residual.
**Updated artifacts:** `EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_SUB4110C_SUB4128A_TAIL_STORE_CENSUS_V1.tsv` (54 rows; blob d987b5569c556033714c9216b9a1b6c4e158a633); companion report `EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_SUB4110C_SUB4128A_TAIL_STORE_CENSUS_V1.md` (blob 92ddcd0168aec9f00928d0672727301ca2958fa2); structural report `EVIDENCE/EL19A_WO90265_STRUCTURAL_UNBLOCK_V1.md` (blob a3824dbca9b3003b466461f3641899436d10999a); WO checkpoint `CONTROL/WO90265.md` (blob 622f7743dea851644e79d00bcc31e9189f17ef8b).
**Publication commits:** lock d479287ebc3b60ad2cfd0cde37a049be8822c0e1; raw TSV 0b00765b69c2f7f36668dfd69f27f03ad101e4cf; detail report 123ad0a64a6a8b5fc5840f2e20f6de05e201752b; structural report 5767b6961684fb76a40657c244278a04da083b8b; WO checkpoint 9dc6cb5aedfafa870cf9e77d94ffd3b899cfe90b.
**Readback:** expanded EVIDENCE TSV equals the root-uploaded TSV exactly (54 data rows); detail report contains no stale publication-pending claim; parent report and WO checkpoint fetched with the added V17 supplemental section; WO90265 status remains IN_PROGRESS. Existing compact V17 mirror `EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_FINAL_HELPER_STORE_CENSUS_V1.tsv.gz.b64` remains unchanged (blob 9bd25d314e22c74fa7f7a609d8ecd8b2a8ddbaa6).
**Lock released:** 2026-12-10 — all authorized artifact readbacks passed.
**State:** UNLOCKED

**Integrator:** ChatGPT — publish WO90265 V17 slot-36 expanded ledger/provenance companion
**Purpose:** LOCKED — canonicalize the root-uploaded 54-row slot-36 ledger as an additive EVIDENCE TSV, publish the corresponding detailed report, append a factual V17 schema/provenance checkpoint to WO90265 and its parent structural report, read back all changed files, then release. Authorized changed paths: CONTROL/INTEGRATION_STATUS.md; CONTROL/WO90265.md; EVIDENCE/EL19A_WO90265_STRUCTURAL_UNBLOCK_V1.md; new EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_SUB4110C_SUB4128A_TAIL_STORE_CENSUS_V1.tsv; new EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_SUB4110C_SUB4128A_TAIL_STORE_CENSUS_V1.md. Preserve the existing compact V17 mirror and every other work order, index, ROM/LST/A2L/XML, tool, calibration and Population B denominator.
**Lock acquired:** 2026-12-10 — refreshed main at 70a39e3debf97e522339488a49593f65ef0693b0; the current gate's top record was UNLOCKED. WO90265 is IN_PROGRESS. The root-upload ledger has 54 rows; reconciliation against the previously published V17 compact ledger shows the same 54 store PCs and effective spans. This is a schema/callsite-provenance companion, not new store coverage.
**State:** LOCKED

**Integrator:** ChatGPT — publish WO90232 P1715 snapshot-source writer reconciliation V1
**Purpose:** UNLOCKED — published supplemental snapshot-source and writer/gate reconciliation for the P1715 callback sink. It distinguishes two pinned-ROM-suppressed formula writers from the one target-compatible event-0x4A60 sentinel path; FFFF858A has identified consumers but no direct literal writer in the bounded scan. The report/matrix and WO90232 checkpoint were fetched/read back from main. WO90232 remains IN_PROGRESS. WO90258 and WO90265 files, DTC indexes, Population B denominator 158, calibration XML/reader-source, ROM and LST were not modified.
**Evidence commit:** 8afbde7f051cb5c82dee2df8ba283b4ba5ecfdaa.
**Evidence blobs:** report 2abf38d5fcd991f953ae1e4d4855615bccddb47d; 15-row matrix 126a7144e2e1019c4a9358b1273f73702934196f; WO90232 checkpoint cf082eb856ac73915bd9451248b719ca842690fe.
**Readback:** report, matrix and WO90232 parent checkpoint fetched from main; gate pre-release was LOCKED under this exact WO90232 publication.
**Lock released:** 2026-12-10 — bounded source-lineage package passed remote readback.
**State:** UNLOCKED

**Integrator:** ChatGPT — publish WO90232 P1715 snapshot-source writer reconciliation V1
**Purpose:** LOCKED — publish one additive target-side query-source report, a compact producer/gate matrix, and a WO90232 checkpoint. Allowed changed paths: CONTROL/INTEGRATION_STATUS.md; CONTROL/WO90232.md; EVIDENCE/EL19A_WO90232_P1715_QUERY_SOURCE_LINEAGE_V1.md; EVIDENCE/EL19A_WO90232_P1715_QUERY_SOURCE_MATRIX_V1.tsv. No WO90258/WO90265 files, DTC indexes, ROM/LST, XML/reader-source/manifests, Population B denominator, protected work-order registry or other work-order files may change.
**Lock acquired:** 2026-12-10 — refreshed main at 96b536f76cfa8bfe349a1d9012ff35d6768c7b9f; confirmed WO90232 remains IN_PROGRESS and claimed by ChatGPT, with the shared integration gate UNLOCKED. Scope is supplemental static-source lineage only; no calibration definition change.
**State:** LOCKED

**Integrator:** ChatGPT — publish WO90265 slot-36 sub_4110C/sub_4128A/loc_411E4 final-helper store census V1
**Purpose:** UNLOCKED — published an additive 54-row callback-local store ledger for slot 36's final sub_4110C, sub_4128A and loc_411E4 paths. It contains 53 direct external store PCs (29 byte, 24 UWORD) and one conditional sub_21AC0 marker-store candidate at 0x21B78 → FFFF983C–FFFF983F, guarded by U16[FFFF85AC]==0. **0/54** direct/candidate spans intersect FFFF84EA, FFFF8494, FFFF119C–FFFF11A3 or FFFF1D3E–FFFF1D3F. Corrected two stale FFFF1028 references: opcodes 0x41196 (85 2A) and 0x41204 (85 5A) both read FFFF1014 because encoded word displacement 0x0A scales to byte offset 0x14. sub_412B8 is not reached from this callback path. Stack-relative destinations remain unassigned to absolute RAM. This is path-local evidence only; slot36 cross-ledger reconciliation and WO90265's global computed-destination census remain open. WO90265 remains IN_PROGRESS; Population B remains 158 with one exact witness and 157/158 residual. No ROM/LST/XML/A2L/tools/Findings/WO90258/WO90233/denominator changes.
**Evidence:** EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_FINAL_HELPER_STORE_CENSUS_V1.tsv.gz.b64 — blob 9bd25d314e22c74fa7f7a609d8ecd8b2a8ddbaa6; 2,848-character Base64 mirror; decoded TSV SHA-256 90f29adcee09c2439ba17df0ceb43f69124327a925e37874c4b5dab9d97367eb; gzip SHA-256 fea02ec4560e4e139daaf21baf4e14e5276bffbde8f9631759cb8926a2fdd9e2.
**Publication commit:** 674d0a5a1f04e8b7a52d08beeeb1797a7d27d1b7; WO90265 blob 7b3970aab39231e618d6d811e34ac29a81a5cc2c; structural report blob 62d4cebae32a8fbc8c550880378b79e40ce6da7a.
**Readback:** WO90265 V17 checkpoint, structural-report V17 section and complete 2,848-character evidence mirror fetched from main. WO status remains IN_PROGRESS; all path-local bounds and the conditional-store caveat passed readback.
**Lock released:** 2026-12-10 — all three changed artifacts passed remote readback; integration gate released.
**State:** UNLOCKED

**Integrator:** ChatGPT — publish WO90232 P1715 callback DTC sink reconciliation V1
**Purpose:** UNLOCKED — published supplemental callback-rooted P1715/slot-90 DTC sink evidence and 22-row gate/write matrix; appended checkpoint and publication/readback reference to WO90232. Corrected the matrix's ambiguous P1720 prerequisite wording to `bit7=0`. The two P1715 callsites are `0x86572` and `0x86662`; slot base `FFFFA182) is distinguished from member byte `FFFFA183); actual P1715 branch selects `sub_72884`, not `sub_722FE`, and skips `sub_8081C` while calling `sub_80884`. This remains a bounded static sink path with upstream dynamic-gate producers open. WO90232 remains IN_PROGRESS; WO90258's 4-root/80-input/24-source checkpoint and Population B denominator 158 remain unchanged. No ROM/LST/XML/A2L/tools/Findings/indexes/other WOs changed.
**Evidence publication commit:** 15765bf944ac2457f89e41a498ea286b810085a0.
**Evidence blobs:** report 7ac2cc2039096ec2da350c49b63d8d171156623d; gate matrix 6a6062e9e94f9ac95fc7a5381ee3fe55b8754aec (corrected matrix blob is recorded by the release commit).
**Readback:** all three original changed paths were fetched from main; report contents, 22-row matrix, and WO90232 IN_PROGRESS status verified. The matrix correction and publication note are included in this release commit.
**Lock released:** 2026-12-10 — publication package read back and the bounded gate/write reconciliation retained.
**State:** UNLOCKED

**Integrator:** ChatGPT — publish WO90232 P1715 callback DTC sink reconciliation V1
**Purpose:** LOCKED — publish one additive target-side DTC sink report, branch-gate matrix, and WO90232 checkpoint. Allowed changed paths: CONTROL/INTEGRATION_STATUS.md; CONTROL/WO90232.md; EVIDENCE/EL19A_WO90232_P1715_CALLBACK_DTC_SINK_V1.md; EVIDENCE/EL19A_WO90232_P1715_CALLBACK_DTC_GATE_MATRIX_V1.tsv. No WO90258/WO90265 files, DTC indexes, ROM/LST, XML/reader-source/manifests, A/B denominator, or protected work-order registry changes.
**Lock acquired:** 2026-12-10 — refreshed main at 9926533dcf6fe8623c081776fb54680f0ca9cb98; verified WO90232 remains IN_PROGRESS and claimed by ChatGPT, with the integration gate UNLOCKED. Scope is supplemental sink evidence only; no calibration definition change.
**State:** LOCKED

**Integrator:** ChatGPT — publish WO90265 slot-36 sub_401E2 + sub_4035C helper-store reconciliation V1
**Purpose:** UNLOCKED — published a two-row callback-local helper-store ledger for slot 36's direct sub_401E2 and sub_4035C calls. sub_401E2 → loc_401B0 writes byte FFFF12B0 at PC 0x401DC; sub_4035C writes UWORD FFFF1408–FFFF1409 at PC 0x403B6. These are existing V8 fixed-store sites, now reconciled by call path. 0/2 spans intersect the four blocker windows. Corrected the stale V8 delay-slot wording: 0x401DC is an ordinary instruction before RTS; 0x401E0 is the RTS delay slot and 0x401E4 is the BRA delay slot. WO90265 remains IN_PROGRESS; other slot-36 direct callees and global computed-destination census remain open. Population B remains 158 with one exact witness and 157/158 residual. No ROM/LST/XML/A2L/tools/Findings/WO90258/WO90233/denominator changes.
**Evidence:** EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_SUB401E2_SUB4035C_STORE_TRACE_V1.tsv.gz.b64 — blob 994858d22dc392de40bffd8ec46a382530feeef3; 720-character Base64 mirror; decoded TSV SHA-256 8d0383290e0cdf6469790f5c263d0c89f2418abf2217cb1347b8c03d2368ee91; gzip SHA-256 366dc5bd38df3f393848378a3ea7027eba7e2d6d029c8ad9b19fc160005b5980.
**Publication commits:** V16 WO/report/evidence commit 7ecea64f2fbe997d983c3cff931c96be348569e2; corrected evidence-mirror commit 785b7d12ad73364dfc74de724239635c294fc964. WO blob 45faa9b948f32678a93a60675530c7410c1ae48d; report blob ad9198e7b5cde0a6387819979b4f49353b852474.
**Readback:** WO90265 V16 checkpoint, report V16 section and complete 720-character evidence mirror fetched from main. WO remains IN_PROGRESS; exact destinations, widths, two helper call paths and corrected delay-slot explanation passed readback.
**Lock released:** 2026-12-10 — all three artifacts passed remote readback; integration gate released.
**State:** UNLOCKED

**Integrator:** ChatGPT — publish WO90265 slot-36 sub_401F4 direct-helper store trace V1
**Purpose:** UNLOCKED — published an additive 13-row exact external-store ledger for callback slot 36's sub_401F4 path. The function has 8 byte and 5 UWORD store PCs with fixed effective spans FFFF2057, FFFF1E76, FFFF12B4–FFFF12B9 and FFFF117A–FFFF117B. Two previously omitted sites are captured: 0x4021C → FFFF2057 and 0x40234 → FFFF1E76. The two sub_22DF8 invocations route to loc_23508/sub_231C8 arithmetic with no external stores. 0/13 store spans intersect FFFF84EA, FFFF8494, FFFF119C–FFFF11A3 or FFFF1D3E–FFFF1D3F. Stack-relative stores remain unassigned to absolute RAM. This is helper-local only; remaining slot-36 direct callees and global computed-destination census remain open. WO90265 remains IN_PROGRESS; Population B remains 158 with one exact witness and 157/158 residual. No ROM/LST/XML/A2L/tools/Findings/WO90258/WO90233/denominator changes.
**Evidence:** EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_SUB401F4_STORE_TRACE_V1.tsv.gz.b64 — blob 610256dd40a1a93550e5bdf09c4f9697adeb9c5a; 1,716-character Base64 mirror; decoded TSV SHA-256 75d3c61ac051c16321c68b20ebe2f5905b90424d05b5139f227e14f09bd264e3; gzip SHA-256 d23c2852f9a12ed6d880520c84dff6967b6c36b9c756498823787f79f476dc39.
**Publication commit:** 9310ecea0053a2086ab4ad1928ed76c44a2ef31f; WO90265 blob 1faf543f9f0f9c93d01d4bdfa77eb90947ef6d78; structural report blob 5311379abab3775a7773bec26d919eaa5a3493ad.
**Readback:** WO90265 V15 checkpoint, structural-report V15 section and complete 1,716-character evidence mirror fetched from main. WO remains IN_PROGRESS; the 13 exact store rows, both new destinations and helper-local boundary passed readback.
**Lock released:** 2026-12-10 — all three changed artifacts passed remote readback; integration gate released.
**State:** UNLOCKED

**Integrator:** ChatGPT — publish WO90265 slot-36 sub_3D9FC + sub_3C590/sub_3D4DA descendant store census V1
**Purpose:** UNLOCKED — published an additive 115-row external-store ledger for callback slot 36's direct sub_3D9FC path and its sub_3C590/sub_3D4DA descendants. The count is 68 stores in sub_3C590, 43 in sub_3D4DA, 3 in sub_3D9FC and one unique sub_3C554 helper store reached from four call sites. All are byte-width with fixed destinations; 0/115 intersect FFFF84EA, FFFF8494, FFFF119C–FFFF11A3 or FFFF1D3E–FFFF1D3F. The sub_21AC0 marker store is not reachable from this invocation because R0=0x14. Stack-relative addresses remain unresolved. This is path-local only; remaining slot-36 callees and global computed-store census remain open. WO90265 remains IN_PROGRESS; Population B remains 158 with one exact witness and 157/158 residual. No ROM/LST/XML/A2L/tools/Findings/WO90258/WO90233/denominator changes.
**Evidence:** EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_SUB3D9FC_DESCENDANT_STORE_CENSUS_V1.tsv.gz.b64 — blob 1a5dcf941fd39ce641a1c140325c15366c2b938f; 3,272-character Base64 mirror; decoded TSV SHA-256 47e4cd20f5a1216aece63723dcb99a05b2d66770ffb5b632bf43c6b8c4612654; gzip SHA-256 008055973c554caf43dda9db455a922946215573c7ffe6202a39596129f33b88.
**Publication commit:** b00bc5cfc96edb6cf67b1b90246b7b8f7738e448; WO90265 blob bfe674b7b1d6d7b4f7604bf043e96600d5909519; structural report blob 668747ea2f0af5a87bd8d49508133c1247940f10.
**Readback:** WO90265 V14 checkpoint, structural-report V14 section and complete 3,272-character evidence mirror fetched from main. WO status remains IN_PROGRESS; destination widths, fixed offsets, helper call context, 0/115 blocker intersections and stack uncertainty passed readback.
**Lock released:** 2026-12-10 — all three changed artifacts passed remote readback; integration gate released.
**State:** UNLOCKED

**Integrator:** ChatGPT — publish WO90265 slot-36 sub_3E2D2/sub_3DB16 + loc_3DD50 store census V1
**Purpose:** UNLOCKED — published an additive 62-row external-store ledger for callback slot 36's sub_3E2D2 call path, including the sub_3DB16 body and loc_3DD50 continuation. All 62 external store PCs have exact fixed destination spans (36 byte, 10 word, 16 long); 0/62 intersect FFFF84EA, FFFF8494, FFFF119C–FFFF11A3 or FFFF1D3E–FFFF1D3F. Calls at 0x3DFB4/0x3DFD0 resolve to bounded pure bit/shift helpers with no additional external stores. Stack-relative save/spill/local writes remain unassigned to absolute RAM because SP high-water is not proven. This result is path-local only; other slot-36 direct callees and the global computed-destination census remain open. WO90265 remains IN_PROGRESS; Population B remains 158 with one exact witness and 157/158 residual. No ROM/LST/XML/A2L/tools/Findings/WO90258/WO90233/denominator changes.
**Evidence:** EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_SUB3E2D2_COMPUTED_STORE_TRACE_V1.tsv.gz.b64 — blob e835f6b1f638d082294ae58f2f1865d6357fc3ec; 2,396-character Base64 mirror; TSV SHA-256 32d1e57e4abd82c4d8cbd53eef0ed6dc18f8e13b0b0762257a60a328486c7f48; gzip SHA-256 c73f1eef82f339232127d55ca1544742349b2dee9f049d1886973f324948339f.
**Publication commit:** 8048586dc18d3ca97be3cf0233f0094bd723a816; WO90265 blob d2657afa07434473979d0b1901c0d3d9b51bf312; structural report blob accaa8890c91b31f69a8f1d12aa9b08fe3e0f92f.
**Readback:** WO90265 V13 checkpoint, structural-report V13 section and full 2,396-character evidence mirror fetched from main. WO90265 remains IN_PROGRESS; exact store spans, helper boundaries, stack-pointer uncertainty and path-local-only disposition passed readback.
**Lock released:** 2026-12-10 — all three changed artifacts passed remote readback; integration gate released.
**State:** UNLOCKED

**Integrator:** ChatGPT — publish WO90265 slot-36 sub_3E30C/sub_3E390 fixed-store trace V1
**Purpose:** UNLOCKED — published a five-row callback-local store ledger for slot 36's direct sub_3E30C and sub_3E390 helper paths. sub_3E30C has three store PCs, all reaching FFFF1E73; sub_3E390 has two branch-exclusive RMW store PCs, both reaching FFFF1D7C. No spans intersect FFFF84EA, FFFF8494, FFFF119C–FFFF11A3 or FFFF1D3E–FFFF1D3F. The larger sub_3E2D2/sub_3D9FC descendant scopes remain open, as do the other slot-36 direct callees and the global computed-destination census. WO90265 remains IN_PROGRESS; Population B remains 158 with one exact witness and 157/158 residual. No ROM/LST/XML/A2L/tools/Findings/WO90258/WO90233/denominator changes.
**Evidence:** EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_SUB3E30C_SUB3E390_STORE_TRACE_V1.tsv.gz.b64 — blob a43631f4266143d2d0d41bfb19fd110c0ba9920b; 628-character Base64 mirror; decoded TSV SHA-256 4da9a7834451a1b8da2e90e117411139cd0ea5c420b95109ebd857bec91e3d63; gzip SHA-256 7eb5e271cb85deb283535fdc852ec5db45d2abbcdcb01bb8d981454413bdf36f.
**Publication commit:** f9ca8b5ce44b538df0053d59ef640c8cd564e605; WO90265 blob 46180d7a62963b9d64b6df80d7ba2fe09f79436e; structural report blob b1acdfca674ac24e7d2914144397e11564cebc9f.
**Readback:** WO90265 V12 checkpoint, structural report V12 section and complete 628-character ledger mirror fetched from main; WO status remains IN_PROGRESS and the helper-only boundary is explicit.
**Lock released:** 2026-12-10 — all three changed artifacts passed remote readback; integration gate released.
**State:** UNLOCKED

**Integrator:** ChatGPT — publish WO90265 slot-36 sub_3F390/sub_3F3FC store trace V1
**Purpose:** UNLOCKED — published a four-row callback-local external-store ledger for slot 36's direct sub_3F390 and sub_3F3FC paths plus sub_21AC0's conditional FFFF983C marker store. The four stores are at 0x3F3BA → FFFF1FD8 (byte), 0x3F3D8 → FFFF1420–1421 (UWORD RTS delay slot), 0x3F44E → FFFF1432 (byte), and conditional 0x21B78 → FFFF983C–983F (U32). None intersects FFFF84EA, FFFF8494, FFFF119C–FFFF11A3 or FFFF1D3E–FFFF1D3F. This closes only these two helper paths; slot 36 overall and the global computed-destination census remain open. WO90265 remains IN_PROGRESS; Population B remains 158 with one exact witness and 157/158 residual. No ROM/LST/XML/A2L/tools/Findings/WO90258/WO90233/denominator changes.
**Evidence:** EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_SUB3F390_SUB3F3FC_STORE_TRACE_V1.tsv.gz.b64 — blob 62d5970b96abb22a565011b873d9699f6c0e1735; 796-character Base64 mirror; decoded TSV SHA-256 e9588e31c95ec3547b03ec9dc5b1b0bf1706a96cfb064a4bab4f5b19bb5b3c4b; gzip SHA-256 ac27705b9a2410da92db5a7fc099df11d24f00e1bda5c4caf362460af818e1f7.
**Publication commit:** 20105549d56f5e4f041cbb7454979ba405c022e7; WO90265 blob 617c9191c368659c355d60cd767faccdfcdd1ed7; structural report blob a88bde8aebe599f86a6d1b9761c77a3a012eceaa.
**Readback:** WO90265 V11 checkpoint, structural report V11 section and complete 796-character evidence mirror fetched from main; WO90265 metadata/body remain IN_PROGRESS. Store destination/width provenance and the helper-local boundary passed readback.
**Lock released:** 2026-12-10 — all three changed artifacts passed remote readback; integration gate released.
**State:** UNLOCKED

**Integrator:** ChatGPT — publish WO90265 slot-36 sub_3F500 subtree store census V1
**Purpose:** UNLOCKED — published and read back a 67-row store-destination ledger for callback slot 36's sub_3F500 call tree. The census includes sub_3F52E, sub_3F700, sub_3FF2E, sub_3FF8E, sub_3F998, sub_3FAE8, sub_3FE2A, sub_3FFB2, sub_40074, sub_400E0, nested sub_3F478 and loc_4015E. All 67 fixed effective spans have 0 intersections with FFFF84EA, FFFF8494, FFFF119C–FFFF11A3 and FFFF1D3E–FFFF1D3F. The result is subtree-local only; other slot-36 direct callees and the global computed-destination census remain open. WO90265 remains IN_PROGRESS; Population B remains 158 with one exact witness and 157/158 residual. No ROM/LST/XML/A2L/tools/Findings/WO90258/WO90233/denominator changes.
**Evidence:** EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_SUB3F500_STORE_CENSUS_V1.tsv.gz.b64 — blob 4f9dc59fe81c8645386a0fdbf978ddc9d167071c; 2,204-character Base64 mirror; TSV SHA-256 74e6dc768d1e86b75661bdc0ae5a569c194ea936222cf8f252d22371f5af704c; gzip SHA-256 216508b7da824344048fb60e58c68154e819d996cc71ea5a3f7917836519f69e.
**Publication commit:** 8ce1d52599e78d1cc17ce0e3e385231547dc197d; WO90265 blob 419d08fc3c62d71a2ca17986ab04f086844da0cf; structural report blob 1596b96e7a5072de1876b30f69e97dcaaf82b1df.
**Readback:** V10 checkpoint, report section and 2,204-character evidence mirror fetched from main; WO status verified IN_PROGRESS. All 67 store rows are retained; branch scope boundary remains explicit.
**Lock released:** 2026-12-10 — all three V10 artifacts passed remote readback. Integration gate released.
**State:** UNLOCKED

**Integrator:** ChatGPT — publish WO90265 slot 36 FFFF1054 helper-store closure V1
**Purpose:** UNLOCKED — published and read back the explicit FFFF1054-rooted store census for slot-36 helpers sub_3E67C and sub_403D8. The 43-row ledger records 25 sub_3E67C stores and 18 sub_403D8 stores; all effective spans are fixed literal-derived destinations with 0/43 intersections against FFFF84EA, FFFF8494, FFFF119C–FFFF11A3 and FFFF1D3E–FFFF1D3F. This result is helper-local only; other slot-36 helper paths and the global computed-destination census remain open. WO90265 remains IN_PROGRESS; Population B remains 158 with one exact witness and 157/158 residual. No ROM/LST/XML/A2L/tools/Findings/WO90258/WO90233/denominator changes.
**Evidence:** EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_BASE1054_HELPER_DESTINATIONS_V1.tsv.gz.b64 — blob 19e71520fd70015b3d9b90365cafcf499115208d; 1,400-character Base64 mirror; decoded TSV SHA-256 b926c1581d498b6bfa8c5e7a863cc63f31504771a6952003256c131e38deb5dd; gzip SHA-256 75dc40fd8fa21edd12b5ede2b8b791d9be17f6452662c73cd252e3677c62706a.
**Publication commit:** 6396743cf9ee9e5f59f39077cd2fd5fd1ef93d52; WO90265 blob 3a19aa96bdf621bdfff4b5d0828747cc47d4f1d2; structural report blob 27e5620875b7dd19587a6c24e3588350ebc84de9.
**Readback:** WO90265 V9 checkpoint, report V9 section and 1,400-character evidence mirror fetched from main; WO90265 status remains IN_PROGRESS. Exact helper-local boundaries and remaining slot/global blockers preserved.
**Lock released:** 2026-12-10 — all three V9 artifacts passed remote readback. Integration gate released.
**State:** UNLOCKED

**Integrator:** ChatGPT — publish WO90265 callback slot 36 fixed-store coverage correction V1
**Purpose:** UNLOCKED — published an additive 28-row fixed-store ledger and V8 checkpoints to WO90265 and its structural report. The older 29-row screening subset was corrected: the xref added two previously omitted sub_28C36 stores, and manual LST analysis added 28 fixed destinations. The added 28 rows have 0/28 blocker-window intersections, but slot 36 remains unresolved because sub_3E67C and sub_403D8 contain additional indexed-store paths whose index ranges are not fully bounded. WO90265 remains IN_PROGRESS; the global computed-destination census and 158-axis A/B reconciliation remain open. No ROM/LST/XML/A2L/tools/Findings/WO90258/WO90233/denominator changes.
**Evidence:** EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_FIXED_STORE_ADDITIONS_V1.tsv.gz.b64 — blob 1f36403d2fa6a2f0b8336a9998be64d50d6bd989; 1,656-character Base64 mirror; decoded TSV SHA-256 222b62ac9bdc1fa4babb5a4b85ebd771ec8498292482e6c35d75e930d528f42d; gzip SHA-256 84f7e5d2ce3b0bfeedd683e0b3fa5f03fb3d4b878bb2649a5b9cd08a48f28795.
**Publication commit:** caba03bd8c9fceb38a9eeaeeae8eaff200b63153; WO90265 blob 755d6b28a9c6400c93f868f4da474c07c8934d41; structural report blob b1b4b4d874376cad6b94af4cbd1e55c76f850ac7.
**Readback:** WO90265 V8 checkpoint, structural-report V8 section and 1,656-character evidence mirror fetched from main. WO90265 status remains IN_PROGRESS. The remaining computed-index coverage boundary is explicitly retained in both records.
**Lock released:** 2026-12-10 — all three changed artifacts passed remote readback. Integration gate released.
**State:** UNLOCKED

**Integrator:** ChatGPT — publish WO90265 callback slot 24 computed-store trace V1
**Purpose:** UNLOCKED — added an additive callback-local store-destination ledger and V7 checkpoints to WO90265 and its structural report. Slot 24 (0x218D8 → 0x660CC) now has 102 exact external store PCs traced; 0/102 intersect FFFF84EA, FFFF8494, FFFF119C–FFFF11A3 or FFFF1D3E–FFFF1D3F. The closest write is FFFF1198–FFFF1199, with a two-byte gap before the FFFF119C window. WO90265 remains IN_PROGRESS; global computed-destination census and the 158-axis A/B reconciliation remain open. No ROM/LST/XML/A2L/tools/Findings/WO90258/WO90233/denominator changes.
**Evidence:** EVIDENCE/EL19A_WO90265_CALLBACK_SLOT24_COMPUTED_STORE_TRACE_V1.tsv.gz.b64 — blob bdb22d8dc76414d48b54a9945e5bdffbe52a51ee; decoded TSV SHA-256 58cb378c59e3d156be8c512d89faeb68fa5040304bdf359226d4ee8a30fcc115.
**Publication commit:** e32f940225d82a837545347664e9ef8fbb0a1d25; WO90265 blob e461e6dc863bea15eb5936117c7edb1084358d88; structural report blob 5f0c269a92f5d3324871fe4ead9ebda7f9c4282e.
**Readback:** WO90265 V7 checkpoint, report V7 section and 4,460-character evidence mirror fetched from main. WO status remains IN_PROGRESS. Readback identifies exact 0/102 blocker-window intersections and preserves the callback-local/static-CFG boundary.
**Lock released:** 2026-12-10 — all three changed artifacts passed remote readback. Integration gate released.
**State:** UNLOCKED

**Integrator:** ChatGPT — regenerate and publish complete WO90265 122-root callback CFG with recovered target identities V4
**Purpose:** UNLOCKED — V4 callback-local CFG regenerated from the pinned NEXT6_16 listing and committed/read back. All 122 roots; 7,093/7,093 indirect encounters resolved; 173/173 formerly unmapped sites resolved; 515/515 prior root/site occurrences covered; 0 unresolved indirect target EAs; 0 direct branch operands missing. WO90265 remains IN_PROGRESS. The four compressed ledgers and decode manifest are committed as Base64 text mirrors; the compact binary transfer graph and full edge expansions are supplied as local attachments. Terminal targets 0x224A0 (no LST code/data row) and 0x497D8 (LST DATA/.sdata) remain explicit leaves. Computed data-store destination census and Population A/B reconciliation remain open. No ROM/LST/XML/A2L/tools/Findings/WO90258/WO90233/denominator changes.
**Lock acquired:** 2026-12-10 — refreshed main at a2e218615bf8904ce90c2592090d9c1b6b7c5809; verified WO90265 IN_PROGRESS and prior V3 gate UNLOCKED. Allowed paths were narrowed to the V4 checkpoint/report, existing callback ledger and four Base64 mirrors plus manifest.
**Publication commits:** report 340b33f5da165f7aa584b2aad719e5cb5ce17e45; WO90265 checkpoint 698a5687b05171997918a401a584a5bab57c1c21; target-resolution mirror 7a01cfab0a04d3605834a58cf210c35091f7e8a4; per-root CFG mirror 72bfe945c0b635154f93cb733f66f2514b0a59dc; edge-kind mirror 6bd1cc15953c67383f70bf47c6e9c9c379fa830a; aggregate summary mirror 20468e0919ac375ac844d0aecefbdd703a716c7b; decode manifest 47461b0b1300687df2afb60b10fbf3f9887a5369.
**Readback:** WO90265 V4 checkpoint, structural report, all four Base64 mirrors and decode manifest fetched from main. Target-resolution mirror length 7,205 bytes including trailing newline (7,204 Base64 characters); per-root 6,828; edge-kind map 356; summary 4,400. Manifest includes a Python decoder and decoded-gzip SHA-256 pins. Local compact graph gzip SHA-256 a8a0ab68337c764d11220f4ebeacfcadbdecf131dae0555d7c457808fcb2db8e; full edge expansion gzip SHA-256 96079840bb511b2ac3a0903232fb66f02d5f25778ca3e8d00afaa8c55ca3bbd5; full per-root JSONL gzip SHA-256 0fda82d63908e3202c04c96c3bfe2fa00673d7b5609236fd66a2d5ef909d7229.
**Lock released:** 2026-12-10 — all V4 checkpoint/report and repository mirrors/manifest passed remote readback. WO90265 remains IN_PROGRESS; remaining blockers are stated above.
**State:** UNLOCKED

**Lock acquired:** 2026-12-09 — refreshed main head 336c4b900f18046cec1bc223b00f31c7214d2af4; verified this gate UNLOCKED and WO90265 absent on main. Unified task avoids per-address producer WOs for FFFF84EA/FFFF8494/FFFF1000.
**Lock released:** 2026-12-10 — user-directed release of the stale V1 integration lock; V1 remains published, and WO90265 remains IN_PROGRESS.
**State:** UNLOCKED


**Integrator:** ChatGPT — publish WO90233 FFFF1D3E indexed-writer audit V15
**Purpose:** UNLOCKED — V15 evidence report and WO90233 checkpoint were committed to main and fetched back. The report records the five direct UWORD reads, the corrected 19-root FFFF1D12 GBR census, all 36 resolved indexed writes and 19 symbolic GBR references, the helper-mediated 1D12→1CA8 snapshot, and the remaining callback/computed-pointer uncertainty. WO90233 remains IN_PROGRESS; WO90251 remains CLOSED and unchanged. No ROM, LST, XML, A2L, tool, index, Findings or protected FIFO changes.
**Evidence report:** EVIDENCE/EL19A_WO90233_FFFF1D3E_INDEXED_WRITER_AUDIT_V15.md — blob b7dedfd5ac5eea304886060b5a876d273f55bc4a.
**Parent work order:** CONTROL/WO90233.md — blob dcd15960e92dc0b5f6a481a5eb667c5e251b1b49; status IN_PROGRESS.
**Publication commits:** report 86228f7852a897bb6e836344ceae4c5a73ca2c37; parent checkpoint 6b4b10abb40e91ac123b765c6c9d4f87255c0b11.
**Readback:** Both artifacts fetched from main; report content matched byte-for-byte; parent V15 checkpoint and IN_PROGRESS metadata verified. Only this gate, the parent work order and the new V15 report changed.
**Lock released:** 2026-12-09 — V15 readbacks passed.
**State:** UNLOCKED
**Integrator:** ChatGPT — publish WO90233 FFFF1D3E indexed-writer audit V15
**Purpose:** LOCKED — publish one additive, read-only evidence report and append its checkpoint to the existing WO90233 parent. Allowed changed paths: CONTROL/INTEGRATION_STATUS.md; CONTROL/WO90233.md; EVIDENCE/EL19A_WO90233_FFFF1D3E_INDEXED_WRITER_AUDIT_V15.md. No edits to closed WO90251, ROM, LST, XML, A2L, tooling, indexes, calibration manifests, Findings, or the protected legacy FIFO.
**Lock acquired:** 2026-12-09 — refreshed main; verified this gate UNLOCKED and WO90233 IN_PROGRESS. Parent remains open because no source writer or physical signal identity has been proven.
**State:** LOCKED
**Integrator:** ChatGPT — publish bounded follow-up local-worker package WO90245–WO90255 and reconcile active parent work orders
**Purpose:** UNLOCKED — all eleven new work orders and all four parent-record updates were fetched back from main. Every new child has matching structured/body status OPEN, priority P1, empty dependencies, no owner field, named report/matrix outputs, and RECORD_ONLY/no-XML boundaries. Parent WO90228, WO90232, WO90233 and WO90234 remain IN_PROGRESS. WO90234 V4 explicitly reconciles the former V3 child package: WO90235–WO90244 are all CLOSED. No ROM, LST, XML, A2L, tooling, calibration manifest, Findings/index or protected FIFO changes.
**Published work orders:** CONTROL/WO90245.md through CONTROL/WO90255.md (11 OPEN assignments; parents: WO90245–WO90249 → WO90232; WO90250–WO90253 → WO90233; WO90254–WO90255 → WO90228).
**Parent updates:** CONTROL/WO90228.md (WO90254–WO90255 map); CONTROL/WO90232.md (WO90245–WO90249 map); CONTROL/WO90233.md (WO90250–WO90253 map); CONTROL/WO90234.md (V4 closure-status reconciliation).
**Publication commits — WOs:** 8a6537a4f5afd274313cdb4b6e824b28ef3b17fd; f31c5ffcae184093268f53370f2368b6117c6947; c2bf83faf6e64d7069f22658e806ed2721a306a8; 7845e5530aa9e98c7ebec060dfa32d74c95e523f; 2a886befb1b58b2b1decf607f924fd371415845f; e5b301ba457bfcff0e0cac47a11140826564e6d6; f330308ef54f16c457bfc7ee94dd38be1bc27d6c; 0cd92a217b6c827eebf25a08d8844f1382e78158; 4fcc6396860600c10c537757dfdbf41350a76ad4; 56adcb7b76956895b0400c8e0abd47be3f909fe1; d6fc25c24000bf10afd4f2f804859f56220d06a7.
**Parent update commits:** 1bada622c20c3b34ffb12bca3aeb73c3ef0987f6; 4d1906a4d9563f099e3004bfc64475151f31ef4f; 24592638ca406d8e48d68501ab6855767bdbe7b4; ed6f2e6d730adf071e550b6ed2739646282f08c2.
**Readback:** All eleven child records and four parent records fetched from main after publication. Metadata/body lifecycle matched; parent statuses remained IN_PROGRESS. Integration gate released after readback.
**Lock released:** 2026-12-09 — package and parent reconciliation verified.
**State:** UNLOCKED

**Integrator:** ChatGPT — publish bounded follow-up local-worker package WO90245–WO90255 and reconcile active parent work orders
**Purpose:** LOCKED — publish eleven independent OPEN / RECORD_ONLY work orders across WO90228, WO90232 and WO90233; append task maps/checkpoints to those three parents; add a closure reconciliation note to WO90234 for its completed WO90235–WO90244 V3 child package. Allowed changed paths: this gate; CONTROL/WO90228.md; CONTROL/WO90232.md; CONTROL/WO90233.md; CONTROL/WO90234.md; CONTROL/WO90245.md through CONTROL/WO90255.md. No XML, ROM, LST, A2L, tooling, calibration manifest, Findings/index, or protected legacy FIFO changes.
**Lock acquired:** 2026-12-09 — refreshed main; verified WO90228, WO90232, WO90233 and WO90234 remain IN_PROGRESS; verified WO90235–WO90244 all have structured status CLOSED; previous package gate showed UNLOCKED. New tasks are non-overlapping follow-ups; prior completed traces will not be reopened.
**State:** LOCKED

**Integrator:** ChatGPT — publish consumer-first bounded-trace local-worker package WO90235–WO90244
**Purpose:** UNLOCKED — ten independent OPEN / RECORD_ONLY local-worker work orders and the WO90234 V3 package map were committed to main and fetched back. The package applies the required sink-first / backward-to-ROM protocol; source-forward is validation only; cross-ROM diffs, exact payload, same-address and geometry comparisons are final correlation aids only. WO90234 remains IN_PROGRESS.
**Published work orders:** CONTROL/WO90235.md through CONTROL/WO90244.md (all OPEN; no owner fields; no dependencies; parent WO90234).
**Readback:** All ten WOs fetched from main; structured status OPEN; protocol sections present; numbered steps formatted; source-forward validation and cross-ROM limitations confirmed. WO90242 additionally read back with the V12 selector-0x4E downstream boundary.
**Parent:** CONTROL/WO90234.md — V3 package appendix fetched back; status IN_PROGRESS; V12 evidence retained.
**Publication commit:** 38900d950d7f7d3e302e0f02dd463a97db67f845; subsequent formatting/readability corrections on WO90235–WO90244 also fetched back. Latest WO90242 correction commit 015fe5188275db42f09446b02792b10965dd4356.
**Lock released:** 2026-12-08 — package and parent readbacks passed.
**State:** UNLOCKED

**Integrator:** ChatGPT — publish consumer-first local-worker trace package WO90235–WO90244
**Purpose:** LOCKED — atomically publish ten independent OPEN / RECORD_ONLY work orders and append their refreshed task map/protocol to parent WO90234. Allowed changes are CONTROL/WO90235.md through CONTROL/WO90244.md, CONTROL/WO90234.md and this integration-status gate. No ROM, LST, XML, A2L, calibration manifest, Findings, scanner/index/tooling, protected FIFO, or unrelated work-order changes.
**Lock acquired:** 2026-12-08 — refreshed main; parent WO90234 verified IN_PROGRESS through V12; previous integration gate already LOCKED for this package.
**State:** LOCKED

**Integrator:** ChatGPT — publish consumer-first local-worker trace package WO90235–WO90242
**Purpose:** LOCKED — atomically publish eight independent OPEN / RECORD_ONLY work orders and append their task map/protocol to parent WO90234. Allowed changes are CONTROL/WO90235.md through CONTROL/WO90242.md, CONTROL/WO90234.md and this integration-status gate. No ROM, LST, XML, A2L, calibration manifest, Findings, scanner/index/tooling, protected FIFO, or unrelated work-order changes.
**Lock acquired:** 2026-12-08 — refreshed main at 6005e18401dfb7fd92805bbdda56e5ffa4be3f99; parent WO90234 verified IN_PROGRESS; prior integration gate explicitly UNLOCKED.
**State:** LOCKED

**Integrator:** ChatGPT — publish WO90234 C756/C956 +0x606 direct-reference and caller-followthrough V9
**Purpose:** UNLOCKED — V9 report and WO90234 checkpoint were committed to main and fetched back in full. Evidence report blob 9bed75e2e81e43d9a5b1e4100caed6252bbcdc9c; parent WO blob b850bc9cee2f1b6190e38bb73a5ded0eceb1cd86. Report commit 7ff66829df9b24dc3374d132b6d715c7eede98d8; WO checkpoint commit 32702b6b56a9bb3c80b84fc8ce88c18b3412c726. Readback content matched both authored artifacts. Only the report, parent WO and integration-status gate changed.
**Evidence report:** EVIDENCE/EL19A_WO90234_PLUS606_DIRECT_XREF_AND_CALLER_FOLLOWTHROUGH_V9.md
**Work order:** CONTROL/WO90234.md — remains IN_PROGRESS.
**Lock released:** 2026-12-08 — report and parent work-order readbacks passed.
**State:** UNLOCKED

**Integrator:** ChatGPT — publish WO90234 C756/C956 +0x606 direct-reference and caller-followthrough V9
**Purpose:** LOCKED — publish one additive read-only evidence report and append its checkpoint to CONTROL/WO90234.md. Only EVIDENCE/EL19A_WO90234_PLUS606_DIRECT_XREF_AND_CALLER_FOLLOWTHROUGH_V9.md and CONTROL/WO90234.md may change. V17 remains untouched. No ROM, LST, XML, A2L, workbook, calibration catalog, Findings/index, tooling, or work-order queue changes.
**Lock acquired:** 2026-12-08 — refreshed main at 0b4ba971e877e4eece81819d444185f9d16e9e9e; prior integration gate explicitly UNLOCKED.
**State:** LOCKED

**Integrator:** ChatGPT — release standalone UpRev EM43A resident-patch review package
**Purpose:** UNLOCKED — remote readback verified the isolated 374-row disassembly (blob 3d8e3e165eaed5ef931508365adf494e7c598075), extraction manifest (blob 85a281a1e786d4916ec083231fe8c4ef5f3e52d2), and reproducible Base64 mirror (blob 0d02dde157c990a612ba83f293c8e3206bc61400). The 748-byte standalone binary was generated locally and SHA-256 verified as 4b70be66c33fb1e0f9a75811a736892d0fc0f486570ce6976661b85e534ef33d; raw .bin is attached to this conversation, while main retains the exact Base64 mirror. Address interval [0x0BE424, 0x0BE710), 374 contiguous big-endian SH-2 words. Corrected the prior 752-byte arithmetic discrepancy in the manifest. Original ROM/image, tools, XML, Findings and worker queues remain unchanged.
**Lock released:** 2026-12-01 — remote companions read back and validated; local binary and review ZIP were created and checksum-verified.
**State:** UNLOCKED

**Integrator:** ChatGPT — publish standalone UpRev EM43A resident-patch review package
**Purpose:** LOCKED — add only the isolated 748-byte patch image, its address-scoped disassembly and extraction manifest. Source ROMs, decoder/parser code, calibration XML/Findings/workbook and worker FIFO remain read-only.
**Lock acquired:** 2026-12-01 (Montevideo local date) — refreshed `main` at `a05c06dffc530cc6e6c4feae245d3f022d557645`; gate was UNLOCKED.
**State:** LOCKED

**Integrator:** ChatGPT — release Osiris decryption and UpRev resident-protocol closeout
**Purpose:** UNLOCKED — published WO90007 and its additive OEM SCI/request-response evidence report. Remote readback verified both complete files: WO blob af8a6ce2fc0257b38409c51824415a2dd93d1be5; protocol report blob faeabb56906f28dbed5a7ad1e9fe044340ecf9a1. Publication commit 5928272311a5de1c4dc7ed28e223e3a7d2c3b3cf. Existing decoder, parser, ROM inputs, calibration XML, Findings, workbook and worker FIFO remain unchanged. The callback correction and unresolved scheduler boundary are explicit in the report.
**Lock released:** 2026-12-01 — both artifacts fetched from remote main and blob identities matched.
**State:** UNLOCKED

**Integrator:** ChatGPT — publish completed Osiris decryption and UpRev resident-protocol work order
**Purpose:** LOCKED — publish a coordinator-owned bounded closeout and additive evidence report consolidating the already verified Osiris container/ROM decryption and EM43A resident UpRev patch analysis, including the latest OEM SCI buffer/frame/callback trace and explicit unresolved scheduling boundary. No ROM binaries, parser/tool code, calibration XML, Findings, workbook, or active worker FIFO will be modified.
**Lock acquired:** 2026-12-01 — refreshed main at 602cd7c3db238230d81f1c0502c704c5df11c27c; prior gate explicitly UNLOCKED.
**State:** LOCKED

**Integrator:** ChatGPT — release Osiris page 0x0A000 dual-operator cross-donor verification
**Purpose:** UNLOCKED — independently reran the hash-pinned stock/tuned Osiris and three MR18 donor files using corrected 0x74 ROMData slices. On page 0x0A000, compared both T XOR S and (T-S) mod 2^32 against all five same-offset donor XOR/subtraction streams. Both Osiris operators produced zero exact matches against every donor stream across 1,024 aligned big-endian words. Page T-S values are 1,024/1,024 unique. No source ROM, parser, calibration XML, Findings, workbook or active worker FIFO changed.
**Evidence commits:** machine-readable addendum 9939fbcc8610df63402d071836fc4f087a0f5733; report addendum 2baeb2bff6f2e47f3b26a83b0b10cad08c286714.
**Readback blobs:** JSON acdf907cd4d5c0cdc21e37e97d4236f50ba52093; report 137e474d323213f26372ad07e30738be35a84d6f.
**Validation:** Independently extracted the 0x74 payloads from the uploaded MR18 archive and Osiris archive. All five source SHA-256 pins matched existing evidence. Reproduced page metrics: 16 T==S bytes; 2,247/4,096 three-donor consensus bytes; 1,024 aligned words; 557 unique T XOR S values; 1,024 unique (T-S) mod 2^32 values. The five donor streams tested were EL13A XOR 8W83B, EL13A XOR f501, 8W83B XOR f501, EL13A-minus-8W83B mod 2^32 and EL13A-minus-f501 mod 2^32. Each has 0/1,024 equality with T XOR S and 0/1,024 equality with T-S. Donor consensus remains comparative evidence, not verified plaintext.
**Unchanged operational authority:** CONTROL/active_work_orders.md remains blob d3bb1087a53c74440077c4628bda3aabe4ea9f86.
**Final pre-release branch head:** 2baeb2bff6f2e47f3b26a83b0b10cad08c286714.
**Lock released:** 2026-11-30 — JSON/report readbacks passed.
**State:** UNLOCKED

**Integrator:** ChatGPT — append T-S versus cross-donor arithmetic cross-check
**Purpose:** LOCKED — add the independently rerun result for both T XOR S and (T-S) mod 2^32 versus all five same-offset donor XOR/subtraction streams on page 0x0A000, using the corrected 0x74 payload slices and hash-pinned files. No source ROM, parser, calibration XML, Findings, workbook or active worker FIFO changes.
**Lock acquired:** 2026-11-30 — latest main `f36d73ecb58f6fa8c6f699d00a71edc2a450fdeb`; previous gate explicitly UNLOCKED.
**State:** LOCKED

**Integrator:** ChatGPT — release independent UpRev Keys and section-trailer investigation
**Purpose:** UNLOCKED — published a read-only report and reproducible probe for the two SHA-pinned Osiris samples. The report separates UpRev ECU security-key documentation from the .OsirisROM Keys TLV, records the three-word payloads and all section trailers, and preserves bounded digest/CRC/HMAC candidate tests. No source ROM, parser, calibration XML, Findings, workbook or active worker FIFO changed.
**Integration commits:** report a8266c78404851c55cef8d27670495bbe18acf16; probe 9f75c8dd0234bd0b0328e381325f9a2916c7704f.
**Readback blobs:** report beecfb879e91784a8c3198c282ae0f4903142362; probe 2c8d2eceb1072ad42ada119ccb10278dc018267a.
**Validation:** both records were parsed at the corrected 0x74 ROMData offset and input hashes matched the pins. The committed probe was fetched from main, syntax-checked and run locally against both source containers. It reproduced all nonzero Keys words and returned no direct checksum/digest, HMAC-SHA256 or seeded IEEE CRC32 matches for any four-byte section trailer. The bounded source-digest test found no 12-byte digest identity for either Keys payload. Vendor manual inspection establishes an ECU-unlock use for two security keys plus a zero third field; it does not identify the .OsirisROM Keys payload or ROMData key schedule.
**Static-analysis limitation:** official V3/legacy installer URLs were found on UpRev's public support page, but installer bytes were not obtainable in this environment. No UpRev binary was decompiled or statically inspected.
**T/S cross-reference:** the separate 0x09000–0x11FFF stock/tuned and donor analysis is already published in EVIDENCE/osiris/OSIRIS_TS_DONOR_DIFFERENTIAL_2026-11-30.md (commit 5101b304487d06fe6ec15997deca009d3c5d8748); no duplicate was created.
**Unchanged operational authority:** CONTROL/active_work_orders.md remains blob d3bb1087a53c74440077c4628bda3aabe4ea9f86.
**Final pre-release branch head:** 9f75c8dd0234bd0b0328e381325f9a2916c7704f.
**Lock released:** 2026-11-30 — report/probe readbacks confirmed and integration status reconciled.
**State:** UNLOCKED

**Integrator:** ChatGPT — publish independent UpRev Keys and section-trailer investigation
**Purpose:** LOCKED — publish a read-only, SHA-pinned examination of the two Osiris Keys payloads, Verify/CELData2 records and per-section trailers; preserve bounded direct-digest/CRC/HMAC tests and the independent-source limitation. No source ROM, parser, calibration XML, Findings, workbook or active worker FIFO changes.
**Lock acquired:** 2026-11-30 — latest main refreshed at `23cbc59789edbbfbcd04e55048bab04e14993b57`; prior gate explicitly UNLOCKED.
**State:** LOCKED

**Integrator:** ChatGPT — release Osiris T/S and MR18 donor differential evidence
**Purpose:** UNLOCKED — published a read-only, hash-pinned comparison of corrected stock/tuned Osiris ROMData over payload-relative 0x09000–0x11FFF. Results reproduce the supplied 36,739 differing bytes, 125 identical bytes, 104 non-zero spans of at least 16 bytes, and all nine per-page T==S / donor-consensus counts. Added 32-bit modular subtraction, same-offset cross-donor XOR/subtraction, recurring-mask alignment and fixed donor-byte transition tests. No source ROM, parser, calibration XML, Findings, workbook, or active worker FIFO changed.
**Evidence commits:** probe 06e3ebe13058ff7e76ce3c6a971b3ecdea43aa9d; JSON summary 1ccc91ec72ca3faf43cfe024515aaac6600231da, with representative occurrence addendum f2cef34b1998ff8571e99ba7f53fc6ba098f6cea; report 5101b304487d06fe6ec15997deca009d3c5d8748.
**Readback blobs:** probe e8c44fc721b91e717fe41ab99045a72dc8d83a3f; JSON 16da0d93e235ba1f29398434e34bcf913f869342; report cabe992b15b083e1eb81829a3892bd1a5cdef836.
**Validation:** all three artifacts fetched from remote main and checked. Input hashes are pinned; the probe checks corrected 0x74 payload framing. Results: 9,216 aligned words, 9,211 unique big-endian (T−S) mod 2^32 values (maximum multiplicity 2); 0x0A000 page has 1,024 unique modular differences and zero same-offset T XOR S matches with the tested donor XOR/subtraction streams. Recurring masks have distinct S/T words; 0x183C6370 occurs only at unaligned starts. Donor consensus is not treated as known plaintext.
**Test limitation:** the full workbench suite / GitHub Actions run was not executed or confirmed for this evidence-only batch; no CI pass is claimed.
**Unchanged operational authority:** CONTROL/active_work_orders.md remains blob d3bb1087a53c74440077c4628bda3aabe4ea9f86.
**Final pre-release branch head:** f2cef34b1998ff8571e99ba7f53fc6ba098f6cea.
**Lock released:** 2026-11-30 — all three evidence artifacts read back.
**State:** UNLOCKED

**Integrator:** ChatGPT — publish Osiris T/S and MR18 donor differential analysis
**Purpose:** LOCKED — publish a read-only, hash-pinned comparison of stock/tuned Osiris ROMData over payload-relative 0x09000–0x11FFF, test T XOR S recurrences against donor consensus bytes, compare big-endian (T−S) mod 2^32, and preserve same-offset cross-donor XOR/subtraction results. No ROM inputs, parser, calibration XML, Findings, workbook, or active worker FIFO changes.
**Lock acquired:** 2026-11-30 — latest main fetched; previous integration gate explicitly UNLOCKED.
**State:** LOCKED

**Integrator:** ChatGPT — release corrected Osiris record framing and rank-13/K-page evidence
**Purpose:** UNLOCKED — corrected the prior erroneous 0x78 boundary to the observed record format (tag + three LE u32 fields + payload + trailing bytes), updated the canonical parser and regression fixture, replaced the rank-13 probe/crosswalk/report with 0x74-aligned results, and added a bounded K_page model test. No ROM inputs, EL19A calibration XML, Findings, workbook, or active worker FIFO changed.
**Correction commits:** parser 9671ae87ee969e797cb102f1d06764ad93fa954a; regression fixture dc944e274fb66bf6d0b69a7ba0bb8e65ec46f201; rank-13 probe beb5a2791306cc71a93c15ba819090ed14cfebc0; TSV 2f8bbde930c5c83374a0828bd2725cfc2a5f7af3; corrected JSON 46823f1a2570b011348ec5d9c6ecd78fe602bb63; corrected report a3cd7e666af6e7fdf9b561acd13424327de50817; K-page JSON 71afca0d3a5453d3828317b7bf198c192a12b44d; K-page probe 0fc9b09e95686ebe9f6eb390c808d4885ba8dd9f; workbench import correction 97c6f2de28a2750cf143368615a8c29c24444316.
**Final branch head:** 0fc9b09e95686ebe9f6eb390c808d4885ba8dd9f.
**Readback blobs:** parser bd957bb2ad573cce86cd83aae5342e9c6ce3e402; regression test 8da5c12763138ddc38f2c4540a10e3bda10f4547; rank-13 probe 4173246441b38d0ca318330faa3b893d27391bb6; page TSV a9dba7ca38002774bc830fcd2a97981963aa157f; page JSON 4f2e17226d4e69de88b21e94d7239903492fd5be; report 4ab43559d7a837c6ab684ba9cdd9e1f70d7fdd8d; K-page JSON fd02dc7110d2a8e0d77d0ecbdeebdee7dfde46dd; K-page probe 5d47b0a98f0aa491863c56974107719a4d87fc74; import correction 207c81ae69b988209a4a894f8377b1e9dfcc26f1.
**Validation:** Correct source parser extraction returned payload offset 0x74, length 0x100000, and SHA-256 86fb284f...cb867dc (stock) / 9bdff333...96ac77d (tuned). A synthetic payload-plus-trailer record fixture parsed with the expected payload boundary. The corrected rank-13 probe compiled and ran: rank 13, 1,023/1,023 transitions, 1,024/1,024 words, 14 stock / 12 tuned pages, and 23/26 common all-FF donor offsets. The K-page probe ran locally: no bounded metadata digest/CRC/HMAC matches; page-index model 2/32 (stock) and 3/32 (tuned) consistent output planes; 64 KiB model 0/32 and 1/32; no complete predictor. Held-out prediction was not performed because the training model was inconsistent/rank-deficient. Remote readback confirmed every changed artifact.
**Test limitation:** the full repository test suite and a GitHub Actions pass were not confirmed. The commit-run lookup returned no run records; no CI pass is claimed.
**Unchanged operational authority:** CONTROL/active_work_orders.md remains blob d3bb1087a53c74440077c4628bda3aabe4ea9f86.
**Lock released:** 2026-11-30 — corrected artifacts read back and integration status reconciled.
**State:** UNLOCKED

**Integrator:** ChatGPT — correct Osiris payload framing and rank-13/K-page evidence
**Purpose:** LOCKED — correct the parser and its regression fixture to treat the three LE u32 fields as the complete section header, with payload immediately after them and section trailer after the payload; replace the superseded 0x78 rank-13 probe/crosswalk/report with 0x74-boundary results and append a K_page model test. No ROM inputs, calibration XML, Findings, workbook, or worker FIFO changes.
**Lock acquired:** 2026-11-30 — latest main fetched at `481f253ce8672a926c81efbb8a4395aafe3fc244`; previous gate explicitly UNLOCKED.
**State:** LOCKED
**Integrator:** ChatGPT — release rank-13 Osiris / MR18 known-padding crosswalk
**Purpose:** UNLOCKED — published the read-only Osiris page scan, exact page crosswalk TSV/JSON and research report. The report records corrected 0x78 payload framing, stock/tuned phase schedules, 23/26 common-0xFF donor-page matches, the negative 113-calibration-object overlap, and the bounded K-page-model test. No production workbench code, parser, calibration XML, ROM, Findings, workbook or worker FIFO was changed.
**Integration commit:** 7219927a652cc78d6c5fec1ee3b0e671c052abe1; report readback addendum commit 008dc42e74eafd9096d65259bf34cf9697aca7e9.
**Artifacts / remote blobs:** probe `EVIDENCE/osiris/osiris_rank13_known_plaintext_probe.py` — `f9c38a62eed5433f8f897f471ed1e9fc1d54834c`; page TSV — `73b00b03d3d083c7ffe1e72e352f4acc2e6d5cea`; page JSON — `9dd83ea134993495fc9e1e0f635b9751c6644b15`; report — `4066550f919a1a0bef5262c9d691b4e7659cd3a7`.
**Validation:** Local read-only probe was syntax-checked and run against SHA-pinned inputs. Remote readback confirmed 26 TSV rows / 26 JSON hit records, identical page/phase/K identities, 1,024/1,024 word and 1,023/1,023 transition fits for every hit, 23 common-FF overlaps and 69 donor common-FF pages.
**Lock released:** 2026-11-30T21:30:00Z — all four research artifacts read back and reconciled.
**State:** UNLOCKED

**Integrator:** ChatGPT — publish rank-13 Osiris / MR18 known-padding test
**Purpose:** LOCKED — publish a reproducible read-only analysis script, aligned-page TSV/JSON and technical report for the corrected 0x78 Osiris payloads and MR18 donor page comparison. No source ROM, parser, workbench test, calibration XML, Findings, workbook or active worker FIFO is being changed.
**Lock acquired:** 2026-11-30T21:15:00Z — latest main refreshed; previous integration gate explicitly UNLOCKED.
**State:** LOCKED

**Integrator:** ChatGPT — release Osiris workbench ingestion batch
**Purpose:** UNLOCKED — integrated the Osiris record-boundary correction, regression coverage and corrected donor-payload reconciliation derivative. Existing Osiris/MR18/f501 binaries were confirmed already tracked and were not duplicated. Added `EVIDENCE/osiris/OSIRIS_WORKBENCH_IMPORT_2026-11-30.md`; retained the original WO70019 matrix and added `CONTROL/WO70019_PAYLOAD_RECONCILIATION_CORRECTED_2026-11-30.tsv`. No EL19A calibration XML, Findings, workbook or active worker FIFO was changed.
**Integration commits:** parser `660f9a87563a87b2fdd288a715d07ceb92b0572d`; regression `2bafeb11b8848d8362131375e1b9d6a9ff103a52`; corrected fixture `bfe1d7968847880dc64af241ac8132dc3163408a`; payload reconciliation `a6bead91a7ceb31ab868be947cd87d992b4e41e6`; research report `f535d1048db1d4dfea11c3113edd1d4dfb0dadb8`.
**Validation:** SH705x Scanner & Workbench Regression Tests run #120 (`46512786221`) — SUCCESS; compilation and Stage-16 helper-window extraction passed; 315 tests passed, 2 skipped. Remote readback confirmed parser blob `76d8518008f3bde38048ed338e8efe57cf0b1b33`, test blob `b946cb29ffcd7344d0578f341ba75b25a9da9322`, corrected TSV blob `1158ee13e075b09785a96d0817628afd1abbdd72` and report blob `901834b0745d3d290b3a1b05a45421b95b3a087a`.
**Lock released:** 2026-11-30T21:05:00Z — all required artifacts read back and CI passed.
**State:** UNLOCKED

**Integrator:** ChatGPT — Osiris workbench ingestion and record-boundary correction
**Purpose:** LOCKED — integrate the two new Osiris research notes, preserve archive provenance, correct the shared Osiris record parser's four-byte payload-boundary error, and add regression coverage. Existing ROM binaries and the MR18 donor set are already tracked and will not be duplicated. No EL19A calibration XML, Findings, workbook, or active worker FIFO changes are included.
**Lock acquired:** 2026-11-30T21:00:00Z — refreshed main; prior gate explicitly UNLOCKED; no competing lock at read time.
**State:** LOCKED

**Integrator:** ChatGPT — release residual donor-only dependency cleanup
**Purpose:** UNLOCKED — WO70097 and WO70101 no longer wait for WO70094's donor crosswalk; their exact target/function prerequisites remain. Control changes are in 2b458d37c01dac7f315225d5dc90b232f7676552. Ownership workflow #46476901334 passed WO validation, all registry unit tests, legacy metadata tests and deterministic dashboard rebuild; its register publication was withheld while LOCKED and is now permitted.
**Integration commit:** 2b458d37c01dac7f315225d5dc90b232f7676552
**Lock released:** 2026-11-30T17:46:14.311Z
**State:** UNLOCKED

**Integrator:** ChatGPT — remove residual donor-only start gates
**Purpose:** LOCKED — narrow second control batch removing WO70094 as a prerequisite from two tasks that explicitly describe its donor crosswalk as optional context; preserve target-evidence prerequisites and regenerate the dashboard.
**Lock acquired:** 2026-11-30T17:45:20.283Z — latest main fetched; previous batch UNLOCKED; no other integration lock active.
**State:** LOCKED

**Integrator:** ChatGPT — release dependency simplification batch
**Purpose:** UNLOCKED — dependency authoring policy and seven work-order dependency records were published in e326bb33a689a75b0395ffbd9bd5d452bfd7038c. Work-Order Ownership & Auto-Register run #46476480937 completed SUCCESS: main WO validation, all registry unit tests, legacy metadata sidecar tests and deterministic dashboard rebuild passed. Generated register publication was correctly withheld while LOCKED; unlocking permits the workflow to publish it. No technical ROM/calibration evidence or definition artifacts were changed.
**Integration commit:** e326bb33a689a75b0395ffbd9bd5d452bfd7038c
**Lock released:** 2026-11-30T17:44:09.383Z
**State:** UNLOCKED

**Integrator:** ChatGPT — simplify dependency graph and work-order authoring rules
**Purpose:** LOCKED — publish a bounded control-only batch: clarify hard prerequisites versus optional inputs/FIFO order, remove only verified nontechnical dependency edges, and rebuild the live dashboard. No ROM/LST/A2L/XML/workbook/Findings/calibration evidence or technical result is changed.
**Lock acquired:** 2026-11-30T17:38:54.608Z — latest main fetched; current gate was UNLOCKED; no other integration lock is active.
**State:** LOCKED

**Integrator:** ChatGPT — autonomous work-order simplification and WO70006 scanner evidence publication
**Purpose:** UNLOCKED — routine work is worker-autonomous; ChatGPT is limited to research, bounded work-order generation and exceptions workers cannot clear. The registry now keeps explicit BLOCKED status separate from READY, validates claims against dependencies, and exposes a single generated Exception Watch (not another queue). No manager approval is required for a worker to self-clear a resolved blocker.
**Lock acquired:** 2026-11-30T15:20:36Z — latest main fetched; previous gate UNLOCKED; no other integrator lock active.
**Registry validation:** GitHub Actions Work-Order Ownership run #553 (commit c1593da53d5552831cd9e1393c829dff02b1ae7d) — SUCCESS. Main metadata validation, all 12 registry unit tests, legacy metadata sidecar tests, deterministic register/dashboard rebuild all passed. The register publication step correctly withheld generated-file changes while this gate was LOCKED.
**Scanner evidence:** SH7055/SH7058 Cross-ROM Machine Exports run #46454497650 — SUCCESS; artifact 15396475309 (4,421,836 bytes; SHA-256 142b7c8f97a0d6d05d7053c61ccdd8d34f35e7fa5cd0c97d209892000abb431d). All 25 export-manifest files and all 31 reconciliation-manifest files were present and SHA/size verified from the retained artifact. It contains eight ROM scans, 34 EL19A helpers, 377 call records, 362 resolved calls, 15 unresolved/out-of-window calls and 291 unique EL19A bases. No synthetic substitute was used.
**Publication action:** Gate released so the existing export workflow reruns against UNLOCKED and publishes the validated scanner package to EVIDENCE/SH7058_CROSS_ROM_SCANS_V1. WO70006 remains BLOCKED/open until all published files are read back from remote main and its remaining classification/closeout is recorded. No ROM, LST, A2L, XML definition, workbook or calibration catalogue was edited.
**Lock released:** 2026-11-30T16:46:00Z — registry checks passed; publication lock released for evidence export.
**State:** UNLOCKED

**Integrator:** ChatGPT — user-directed queue/eligibility repair
**Purpose:** UNLOCKED — repaired the READY/RESERVED interpretation and Worker 2 FIFO eligibility. Worker 2 must start WO70084; its `WO_META.status: RESERVED` is normal and its effective state is READY. WO70085 → WO70086 → WO70088 are dependency-gated; the retained tool backlog WO70068 → WO70071 → WO70073 → WO70075 → WO70076 is explicitly behind that sequence. Worker 1's WO70077 correctly remains WAITING_DEPS; no Worker 1 READY task exists.
**Verified implementation:** `CONTROL/WORKER_PROTOCOL.md` now defines lifecycle vs effective state and FIFO eligibility; the quick-start in `CONTROL/active_work_orders.md` now directs workers to effective state and explicit ownership. Predecessor links were added to WO70068/70071/70073/70075/70076, and the Worker 2 current FIFO was updated to show the full chain. `tools/wo_registry.py` now renders lane/owner and effective state, and `tools/test_wo_registry.py` contains a RESERVED-but-READY regression test.
**Validation / generated readback:** GitHub Actions Work-Order Ownership run #508 (`46330536645`) — SUCCESS. `tools/wo_registry.py validate` PASS; deterministic dashboard/register rebuild PASS. Generated commit `f9fc6ad246d3b88c8f4be8e1f60f75954fa41c7a`; `CONTROL/WO_LIVE_INDEX.md` blob `c252b6363c612d06da2b411a0a6b1e5e6c25ee8d`; `CONTROL/active_work_orders.md` blob `60956828deb759c69516a6abebfb61f3b7db1a78`.
**Other readback blobs:** `CONTROL/WORKER_PROTOCOL.md` `10cd5be17c803cb1f78d72ab229ad62d457e0d9a`; `tools/wo_registry.py` `7248fea0e56de60d356c1a1cbd5909c28276f56e`; `tools/test_wo_registry.py` `0d032216ae59e1868f18d7b78fced1e82bbbbc7e`; `WO70068` `1fcbeef854004051f9b9785b8525caee8d763ec6`; `WO70071` `e52f21daa26850878562c3b5a14edb0d13ab1263`; `WO70073` `d81447fd2894c04249e5db4e38845a329d667316`; `WO70075` `fe22009499e30c2bdd41cb68c2740dcb5756e2dd`; `WO70076` `c778d57856694ed3b93990e673a797753e8f9ae2`.
**Test scope note:** The new regression case was committed, but run #508's push job only executed the metadata validator and deterministic rebuild; the `tools/test_wo_registry.py` unittest suite was not run in this batch.
**Side-workflow note:** The gate-lock change also triggered Nissan ROM Master Index run #87 (`46330508606`); it failed during the inventory build at step 5, and all later export/validation/artifact/commit steps were skipped. No Stage 3 outputs were published by that run.
**Lock released:** 2026-11-30T00:44:34.509Z — verified the final generated dashboard, live register and changed work-order metadata on remote main. No calibration XML, ROM/LST/A2L, workbook, Findings content or technical definition scope was modified.
**State:** UNLOCKED

<!-- Previous gate history retained below -->
**Integrator:** ChatGPT — release WO70078 publication gate after failed transfer
**Purpose:** UNLOCKED — WO70078 evidence files remain local/session attachments; the GitHub publication attempt did not commit the two required TSV/JSONL outputs or the final report. The gate is released so repository work is not blocked. WO70078 remains RESERVED / READY and must not be marked CLOSED until all required files are published and read back. No calibration XML, ROM/LST/A2L, frozen address register, Findings, workbook, catalogue or worker FIFO was changed.
**Lock released:** 2026-11-29T18:59:19.684Z — source file transfer from the working container into the GitHub API was unavailable in this session.
**State:** UNLOCKED
<!-- Previous gate history retained below -->
**Integrator:** ChatGPT — publish WO70078 EL19A map-axis evidence package
**Purpose:** LOCKED — publish the completed WO70078 report and the two verified plain-text evidence outputs to their authorized paths, then update the WO lifecycle only after remote readback. No calibration XML, ROM/LST/A2L, frozen address register, Findings record, workbook, catalogue or worker FIFO changes are included.
**Lock acquired:** 2026-11-29T18:55:58.740Z — latest gate fetched from main; prior state UNLOCKED; local report/TSV/JSONL exist and their SHA-256 values have been checked.
**State:** LOCKED
<!-- Previous gate history retained below -->
**Integrator:** ChatGPT — WO70078 EL19A map-axis reconciliation batch
**Purpose:** UNLOCKED — bounded technical reconciliation is complete locally, but the evidence files could not be published through the available text-only GitHub write interface. No compressed substitute was committed under an uncompressed filename. WO70078 remains RESERVED / READY; do not mark CLOSED until both required evidence files and the final report are published and read back.
**Publication lock acquired:** 2026-11-29T18:32:46.132Z
**Publication attempt result:** Both required remote evidence paths were checked and returned 404; no output artifact or report commit was made. The complete local package is preserved at /mnt/data/wo70078 with byte lengths and SHA-256 recorded in the local WO report.
**Gate released:** 2026-11-29T18:42:03.838Z
**State:** UNLOCKED
<!-- Previous gate history retained below -->
**Integrator:** ChatGPT — WO70078 EL19A map-axis reconciliation publication
**Purpose:** LOCKED — publishing the two verified Phase A axis evidence outputs, WO70078 report, and coordinator lifecycle/dependency updates. No worker FIFO, calibration definition, ROM/LST/A2L, workbook, frozen address register, catalogue or prior Findings record is being changed.
**Lock acquired:** 2026-11-29T18:32:46.132Z — latest `main` and live gate read; WO70078 package locally validated and ready for publication.
**State:** LOCKED
<!-- Previous gate history retained below -->
**Integrator:** ChatGPT — Stage 3 541-image XML and EL19A cross-match batch (WO70082)
**Purpose:** CLOSED — BOUNDED COMPLETE. GitHub Actions run #68 successfully built, validated, uploaded and committed the 541-image full-geometry corpus, 431,940-row compressed XML payload crosswalk and Stage 3 ranked EL19A reports in commit ddacff26bb67d805d33ccd06e2f836743f8663a1. The WO register validator also passed after the execution claim timestamp was recorded; WO70082 is CLOSED in the live register. The gate is UNLOCKED. No Worker 1/2/3 FIFO, calibration XML, ROM/LST/A2L, workbook, address register or Findings item was modified.
**Readback:** WO70082, the coordinator lifecycle row, auto-generated dashboard, family-index outputs and Stage 3 outputs verified from remote main; exact hashes and result metrics are recorded in CONTROL/WO70082.md.
**Lock released:** 2026-11-29 — no pending integration publication remains.
**State:** UNLOCKED
<!-- Previous gate entry (retained as history; Stage 3 now owns the active pause) -->
**Integrator:** ChatGPT — establish dedicated EL19A Axis Completion workstream
**Purpose:** Publish a dedicated, coordinator-owned EL19A axis-completion plan and four sequenced work orders: complete X/Y map-axis structural reconciliation; map reader/query-domain classification; full deferred 185-curve structural/axis inventory; and curve reader/query-domain completion. This workstream is independent of generic SH705x tool-development WOs and does not consume, reorder or reassign any worker-lane FIFO. Two Library copies of VERSA f501.bin were freshly rehashed and byte-compared; both match MD5 46991697c502052752a2cabcb84c9e27 and SHA-256 bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a. No ROM/LST/A2L/XML/calibration/workbook/tool-source changes are authorized by these work orders.
**Lock acquired:** 2026-11-29 — latest main gate freshly read UNLOCKED; current register refreshed; WO70078–WO70081 and plan paths confirmed absent.
**State:** LOCKED
**Integrator:** ChatGPT — release workbench plan programme-direction alignment
**Purpose:** Updated and remote-readback verified `CONTROL/SH705X_WORKBENCH_INTEGRATION_PLAN.md`. It now treats the EL19A RomRaider definition and reusable SH705x toolkit as co-equal deliverables; existing tool implementation gates and WO70020–WO70022 FIFO remain unchanged. Direct EL19A definition progress using current assets is explicitly allowed in parallel. No code, test, workflow, ROM, LST, A2L, calibration XML, workbook, Findings, catalogue or queue lifecycle was changed.
**Readback identity:** CONTROL/SH705X_WORKBENCH_INTEGRATION_PLAN.md — commit 5532ea7ea387e9e7f2b744243a61727e1559915e / blob 45b97a0bd21084b54af9a65c12393057dbd5eea2.
**Lock released:** 2026-11-29 — workbench integration plan fetched and compared to intended content.
**State:** UNLOCKED
**Integrator:** ChatGPT — align workbench integration plan to 2026-11-29 programme direction
**Purpose:** Remove the remaining live tool-planning statement that EL19A definition completion is merely a generated byproduct. Preserve existing workbench/tool integration sequence and all current WO assignments; no technical evidence, calibration artifacts, tool source or tests are changed.
**Lock acquired:** 2026-11-29 — latest main gate freshly read as UNLOCKED.
**State:** LOCKED
**Integrator:** ChatGPT — release 2026-11-29 programme-direction control updates
**Purpose:** Released after remote-main readback of the updated strategic direction, worker protocol, SH705x architecture charter, calibration release guide, repository README, project-state checkpoint and live work-order register. The seven files now express the 2026-11-29 co-equal deliverable decision: a usable EL19A definition proceeds in parallel with the reusable SH705x toolkit; structural inclusion does not require complete semantics, while practical tuneability requires defensible cell selection and observable correlation. Existing WOs, dependencies, lane ownership and FIFO order were preserved. No ROM, LST, A2L, calibration XML, workbook, Findings, tool source, test or workflow was modified.
**Readback identities:**
CONTROL/PROJECT_DIRECTION_2026-11-26.md — commit f48285ee531dcc0e30b731123eab15605edf4c8a / blob 5508e4180a3d68bab777941cbd1b483c85cc79f0
CONTROL/WORKER_PROTOCOL.md — commit 5ca4838da82a0c189a07578391852ec466f82259 / blob a513ba728c8a7b7e90d2371a527764bd6f844c98
CONTROL/SH705X_ROM_TOOL_PLAN.md — commit 0a0260e2e94c73fe70fe4d71ae0520082a9334eb / blob 93e646d6c5372aaa6b9cb395a6f86459c01e71de
CALIBRATIONS/README.md — commit a0cd63962404576bf7d486d425d5f7dc42e747bb / blob 158c8af4b71c349c2d1444e30e30283d90a05f7b
README.md — commit 6bf21af4a1d37215eb6985c9dc338095234f4d5a / blob 7e4ab9f806647b241ebc67bf8a0eea37a8ef6455
PROJECT_STATE.md — commit 6df2e34151c8e6187790d7f710bb00dcc11ccd75 / blob a056de50c93b3ce1ab2d87b3c60bfc8175693f14
CONTROL/active_work_orders.md — commit 9fcadcd5348c5682c4dd7f35d203d874728606a3 / blob b719dec48668d47be1a8f2f19829c6f40ff37175
**Lock released:** 2026-11-29 — final control-register commit 9fcadcd5348c5682c4dd7f35d203d874728606a3; all seven file updates were fetched and compared to intended content.
**State:** UNLOCKED
**Integrator:** ChatGPT — publish 2026-11-29 programme-direction control updates
**Purpose:** Align the active project direction, worker protocol, SH705x architecture charter, calibration guidance, repository overview and project-state checkpoint around the user's decision that a usable EL19A definition is a reachable deliverable alongside the reusable ROM toolkit. Preserve existing WOs/FIFOs and all protected calibration/evidence artifacts; no queue lifecycle or XML/workbook/ROM/A2L/tool-code changes are authorized by this control update.
**Lock acquired:** 2026-11-29 — freshly read main gate UNLOCKED; current operational register read; no work-order lifecycle edits planned beyond a strategic guidance note outside the generated dashboard.
**State:** LOCKED

**Integrator:** ChatGPT — release after SH705x R1–R8 and automation work-order allocation
**Purpose:** Published WOs 70065–70077 and the Worker 1/2 FIFO continuation note in allocation commit 13c49c19701e38ef9e819027f2ce276260474ba5. Work-order registry validation and deterministic dashboard/live-index rebuild completed successfully in run 46232847620; generated register commit 5dce441b0fd0d5742c9f6761a840e95dd4621cd1. All 13 new reports, metadata, queue rows, dependency states and live register readbacks verified. 836 records (41 structured v4, 795 legacy); no active CLAIMED WOs or scope locks. Worker 1 current WO70057, Worker 2 current WO70056; Worker 3 unchanged with WO70048 reservation preserved. WO70073 remains WAITING_DEPS on blocked WO70006.
**Lock released:** 2026-11-29T06:18:54.983Z — post-rebuild main 5dce441b0fd0d5742c9f6761a840e95dd4621cd1; work-order validator and rebuild success.
**State:** UNLOCKED

**Integrator:** ChatGPT — publish additional SH705x implementation and automation work orders
**Purpose:** Register WOs 70065–70077 and append the Worker 1/2 FIFO allocations. This is reservation only; it does not claim or close any new WO. Preserve WO70050's already-published CLOSED state and WO70048's existing Worker 3 reservation.
**Lock acquired:** 2026-11-29T06:14:26.951Z — latest main 184975e35d315b8e27fc163d10bc352979c5d2d3; prior gate state UNLOCKED; live register showed no active CLAIMED WOs or scope locks.
**State:** LOCKED

**Integrator:** ChatGPT — release two-worker SH705x workbench improvement allocation (2026-11-29)
**Purpose:** Work orders WO70056–WO70064 and Worker 1/2 FIFO entries were published at d0343e95ad9bc31f409c366a17a7cefdaf693aab; automatic registry validation/rebuild run 46231719071 completed successfully and the generated register and live index were read back.
**Lock released:** 2026-11-29T06:03:17Z — post-rebuild main aca281825b557c754d30884f57853f5f6241d587; WO reports, lane assignments, dependency states and generated dashboard verified.
**State:** UNLOCKED

**Integrator:** ChatGPT — two-worker SH705x workbench improvement allocation (2026-11-29)
**Purpose:** Register WOs 70056–70064 for XML audit/regression coverage, address dossier tooling, scalar/donor safeguards, non-destructive legacy metadata backfill and post-feature refactoring. Worker 1 and Worker 2 only; preserve Worker 1's existing WO70050 as FIFO head and all unrelated lane reservations.
**Lock acquired:** 2026-11-29T05:56:55Z — latest main verified at b04157bddbf6b0d53d8fb5d5ba4ed0822ab942b4; prior gate state UNLOCKED; no active CLAIMED work orders or scope locks.
**State:** LOCKED

**Integrator:** AI Studio — WO70046 address-order audit closeout release (2026-11-28)
**Purpose:** Published `EVIDENCE/WO70046_address_order_adjacency.tsv` (858,299 B, SHA-256 `fbe222705899a6f93be6e21834b6caacb5ae668265799a6aeaeebe45b4cea91a`), closed `WO70046.md`, repaired `WO70045.md` `claimed_at`, and rebuilt `CONTROL/WO_LIVE_INDEX.md` + `CONTROL/active_work_orders.md`.
**Lock released:** 2026-11-28 — `wo_registry.py validate` and unit tests PASS.
**State:** UNLOCKED

**Integrator:** ChatGPT — WO70046 address-order audit closeout (2026-11-28)
**Purpose:** Publish verified V6/Juke A2L ordering statistics, summary manifest, code/test sources, and a bounded TSV-publication blocker. Do not modify A2Ls, ROMs, XML, Findings, workbook, scanner or CI workflows.
**Lock acquired:** 2026-11-28 — latest main gate read back as UNLOCKED.
**State:** LOCKED

**Integrator:** ChatGPT — scalar work-order allocation release (2026-11-28)
**Purpose:** WO70045 and WO70046 were published and read back; the auto-generated live index/dashboard now lists both as READY in coordinator FIFO order. No calibration, Findings, XML, ROM, A2L, workbook or tool-source artifact was changed.
**Lock released:** 2026-11-28 — both WO reports and generated register read back from remote main.
**State:** UNLOCKED

**Integrator:** ChatGPT — register two bounded scalar evidence work orders (2026-11-28)
**Purpose:** Publish WO70045 Release 1 scalar-alignment/scope reconciliation and WO70046 donor address-order correlation reproduction. No technical findings or protected calibration artifacts are changed in this allocation batch.
**Lock acquired:** 2026-11-28 — latest main gate read back as UNLOCKED; serialize work-order registration.
**State:** LOCKED

**Integrator:** ChatGPT — final WO70044 integration release (2026-11-28)
**Purpose:** Final report narrative, target outputs, test result and generated register all verified on main. WO70044 CLOSED; auto-register run 46112937250 passed and the updated WO record is read back in Recent Closed; no active claims/scope locks remain. Final production run 46112588137 and closeout regression run 46112824006 passed. No pending file publication remains in this work batch.
**Lock released:** 2026-11-28T05:37:58.360Z — latest main 01de687c8f345262f880aa96714aa1158d22a9a0; closeout state verified.
**State:** UNLOCKED

**Integrator:** ChatGPT — WO70044 closeout narrative correction (2026-11-28)
**Purpose:** Correct one stale sentence in the CLOSED WO70044 report to reflect the successful auto-register run 46112823979 and verified live-index/dashboard readback. No technical evidence or calibration interpretation changes.
**Lock acquired:** 2026-11-28T05:37:08.414Z — latest main f27063c6aa8fcb540d7a83017fa331e45ba93cb1; prior gate state UNLOCKED; no active claims or scope locks.
**State:** LOCKED

**Integrator:** ChatGPT — WO70044 closeout release (2026-11-28)
**Purpose:** Closeout complete. WO70044 is CLOSED; final production run 46112588137 passed and all six output files match the retained artifact's computed Git blob IDs and manifest SHA-256 values; closeout regression run 46112824006 passed 155 tests (2 optional skips); generated live index and dashboard readback list WO70044 under Recent Closed with no active CLAIMED work orders or scope locks. No further shared changes in this work batch remain pending.
**Lock released:** 2026-11-28T05:36:35.074Z — latest main 7772064646a036b7d82ad4c4a95797c548d72180; closeout and generated register verified.
**State:** UNLOCKED

**Integrator:** ChatGPT — WO70044 closeout integration (2026-11-28)
**Purpose:** Publish verified production per-call evidence closeout for EL19A F501 target 0x10F8A. Final production run 46112588137 passed and all six output artifacts were byte-for-byte matched against remote main Git blob IDs. Scanner regression run 46112237955 passed 155 tests with 2 optional skips. Worker 2 WO70041 advisory closed independently while this transaction was prepared; its files are outside this batch and preserved. No other active CLAIMED WOs or scope locks were present immediately before this closeout lock.
**Lock acquired:** 2026-11-28T05:34:26.676Z — latest main 7defc15c2340f13e2a36eaa950ed00fcaf1bef94; prior gate state **State:** UNLOCKED.
**State:** LOCKED

**Integrator:** ChatGPT — WO70044 production output publication release (2026-11-28)
**Purpose:** Release the publication gate for the production Actions rerun of the validated 10F8A per-call workflow. The locked preflight run 46112147883 completed both 0F10E and 10F8A exports and retained artifacts but correctly refused publication under LOCKED. Follow-up regression run 46112237955 passed 155 tests (2 optional skips), including both new 10F8A provenance-resolution tests. WO70044 is the only active CLAIMED task; no other active claims or scope locks were present at release.
**Lock released:** 2026-11-28T05:29:22.566Z — release solely to permit the production workflow to publish its hash-pinned outputs; WO70044 remains CLAIMED until report/output/register readback and closeout. The workflow serializes on `wo-register-main` and refuses publication if main advances.
**State:** UNLOCKED

**Integrator:** ChatGPT — WO70044 production-backed per-call trace for EL19A 0x10F8A (2026-11-28)
**Purpose:** Serialize the target-specific production static-flow exporter/workflow extension and its evidence/report publication. Scope is the 0x10F8A graph call at 0x648D8 / sub_22FAC only; preserve the golden graph and existing 0x0F10E production outputs. No calibration XML, ROM, A2L, workbook, catalogue, or physical-semantic promotion is authorized.
**Lock acquired:** 2026-11-28T05:19:12.386Z — latest main verified; prior gate state UNLOCKED; no active scope locks or CLAIMED work orders.
**State:** LOCKED

**Integrator:** ChatGPT — WO70039 final closeout and work-order registry migration-baseline correction (2026-11-28)
**Purpose:** Publish the verified WO70039 closeout and restore the v4 registry automation without altering the generated register directly. Grandfather the existing unstructured historical backlog through WO70038; all newly changed/added WO files remain strictly validated. The closeout package includes the report, metadata, bounded validator/pin/protocol regression and generated-register readback. No calibration, ROM, worker FIFO, Findings or workbook changes.
**Lock acquired:** 2026-11-28 — latest main `7fd97ed64a149fe3e92e104b20148a503c5f2677` and gate UNLOCKED were verified immediately before acquisition.
**State:** UNLOCKED

**Lock released (2026-11-28):** WO70039 is CLOSED — BOUNDED COMPLETE after post-closeout generated-register readback. Canonical closeout PR #49 merged at `e3552e76a8590d242c0e3d6a9d7ab7a24d227fa0`; final closed-state register trigger PR #51 merged at `bd8fe217fc08094d0acc4b0ca952e665cbab7412`. Main auto-register runs `46106329945`, `46106420391` and `46106515349` succeeded. Closed-state register materialization commit: `4a3418dc3dc1100bad5c172b84a1a0c76790e81b`. Readback: `CONTROL/WO_LIVE_INDEX.md` blob `d40a9d5080003eb1b7f7df08cfa4ca0e5b4bc2f9`; `CONTROL/active_work_orders.md` blob `94d475d7e09bdaa294c466b5aeb80800fcedc99e`. Both show 798 parsed records; WO70039 is absent from Active Claims / scope locks and present in Recent Closed Structured Work Orders. Registry legacy cutoff is 70038. No worker FIFO, calibration, ROM, A2L, workbook or Findings/REC artifact was changed in this closeout.

**Integrator:** ChatGPT — WO70039 full mass-scan index coverage correction (2026-11-28)
**Purpose:** Extend the index to ingest the complete 14,666-row historical scan-results ledger (including 12,176 SCANNED source rows and 2,490 LOAD_REJECTED rows) and the 16,584-row original file inventory, rather than relying only on the 431 detailed-positive subset. Preserve source references and deduplicate decoded images by SHA-256. Synchronize runner, schema, tests, docs and workflow, then release to rerun the full build.
**Lock acquired:** 2026-11-28 — gate verified UNLOCKED at base commit `4d1c4f43d14055e25db051f3225270823d4b7267`; serialization for WO70039 coverage correction.
**State:** LOCKED
**Lock released (2026-11-28):** WO70039 full historical scan/inventory implementation merged at fad9822fc258d9a7957ca7ad678749d827df3319. The latest-state gate guard and full-ledger regression test are in place; scanner/workbench suite passed 43/43 on PR #47. Released specifically for the fresh full-corpus build and manifest readback. The repository-wide WO registry PR validator still reports pre-existing strict-v4 metadata omissions in legacy work orders; WO70039 itself has the required v4 metadata. Worker FIFOs, calibration XML, Findings, ROM images and workbooks remain outside this integration scope.
**Publication-control incident (2026-11-28):** Actions run 46096837710 published index commit 7de6bbfc2bd3ec1558eabbb3ccdf5ce509d95277 while this latest state was LOCKED. The workflow guard used grep across the entire append-only file and matched the older historical UNLOCKED state below this entry. The generated data is retained; this was a gate-check defect, not an index-build failure. WO70039 is correcting the guard to inspect only the first/current State line and is extending the build to the full 14,666-row scan ledger and 16,584-row file inventory. The gate remains LOCKED until the correction is merged and verified, then a fresh build is explicitly released.

039 Nissan master-ROM and structural-family index implementation (2026-11-28)
**Purpose:** The implementation is published and verified; release gate to trigger the fresh 177-entry ROM-folder scan, rebuild the ROM/RomRaider reference index, join the 3,691-code catalogue + 43-row ECU/FID inventory + 431-DAT detailed index + 434-layout base set, publish machine-readable family-index outputs, and read back results. Worker lanes, calibration XML, Findings, ROM binaries and existing workbooks remain unchanged.
**Lock acquired:** 2026-11-28 — gate verified UNLOCKED at base commit `20b0f3642577d62912506d5d1cd8a72b0b5ff8f1`; publication serialized for WO70039.
**Implementation published:** builder commit `1d3907cee56101cb53f77f4d13a86139a5cb46fa`; runner commit `aeb6b8ffa700e35c75c60307d1596216eb9c553b`; eight-test suite commit `b33b8b031a23520d7f960e4fef8fe705e880b109`; workbench command commit `ca5a8f1a00d28ac52ef799548211cbfeba5b6daf`; CI/test/docs commits `58822c43cb1621920da2b2ee5bcff3698e4a3fbc`, `52e8835ac119a4090cb8786d46ee6544ed60bea6`, `4be82d542b1a11de3975da6c399b453e5e5cf8ed`; report/register commits `978ea4d9fd8289eade786245d81678f413ae64e0` and `08ad54885f03bbc6f5b96767d95b5c1b523b12fc`.
**State:** UNLOCKED
**Lock released:** 2026-11-28 — WO70039 implementation synchronized on main; released to allow the dedicated Nissan ROM family-index workflow to run and publish generated data only after it verifies main has not advanced. If another commit arrives during the scan, the workflow retains its artefact but refuses to publish stale index outputs. Full-corpus results remain pending until the generated manifest and index files are read back.



**State:** UNLOCKED

**Integrator:** ChatGPT — user-confirmed V6 A2L/HEX pair and full declaration payload readback (2026-11-27)
**Purpose:** Published and verified the user-confirmed V6 A2L/HEX pairing, complete V6/Juke raw calibration payload extracts, shared-symbol byte comparison, and superseding project-control addenda. No target calibration or tool source was modified.
**Lock acquired:** 2026-11-27 — fresh main gate UNLOCKED; user-confirmed V6 pairing; work limited to donor readback and project reconciliation.
**Lock released:** 2026-11-27 — User-confirmed V6 A2L/HEX pair validated across all 4,614 A2L calibration declarations. Published and read back: V6 full raw payload TSV (4,614 rows; Git blob `b074f7c2b9023938f025d56cec29b4147c6febf8`; commit `018d2ae78b4dc5a9f1e438f1b6b5bc7629d5f246`); Juke full raw payload TSV (7,676 rows; Git blob `ccc441501b37ad112f188d8d0d0c6f75a6fe6c06`; commit `b57c7dc9a7da75cafa339e26200d4eee3c5d2ab8`); V6/Juke shared-symbol comparison (2,628 rows; Git blob `a0ddab3edc7d8adef5b23007e7bcf3fe2f47a443`; commit `0ca96d667a8acaf57b8aa424f33251cfac28f39b`). Corrected WO65212, WO70017, WO70006 and WO65324; register now reflects the superseded pairing caveat. Three-image exact mADVPIAT/EL19A 0x0DE6E axis match recorded. No EL19A calibration XML, target ROM, A2L, workbook, scope matrix, catalogue, Findings or worker FIFO changed. Worker 1 remains WO70031 READY; Worker 2/3 unchanged.

**Lock released:** 2026-11-27 — `EVIDENCE/JUKE_9APCTDEM06_A2L_SCALARS_AND_AXES_2026-11-27.tsv` (6,748 rows; blob `10a484c5dc946e22b81605bb29b94203cfdf7f8a`; commit `1defbfe75bb4273c5192acc83f4f0d53ff4898d2`) and `CONTROL/WO65324.md` (final blob `c3a88d478a791343916f42d3bc9e575a3287a9f5`; final correction commit `d3b52e2a8e1754d0af59c98bdb44f5bcb21c693c`) published and read back. Findings disposition NOT REQUIRED; no protected calibration or worker-lane files edited.

**Lock released:** 2026-11-27 — permanent structural-only RAW/PROVISIONAL threshold update published, read back and adopted by the active definition-completion WO. Created and registered Worker 1 WO70031 against the preserved EL19A 291-address / 377-call exports and 151-ROM donor bundle; no global scan was rerun and no protected calibration/evidence/tool files were changed.

**Published and verified:**
- `CONTROL/WORKER_PROTOCOL.md` — commit `e63f01ea9512957d0114ce3fe49ab94e125bcbec`; blob `14d80a66f0f3eca4c42308023c265ee83c842a6e`.
- `CONTROL/PROJECT_DIRECTION_2026-11-26.md` — commit `32a557c4c458dd1b784c7028a67c9c79bda7806d`; blob `ea5a45285a6041c1707adafb6d747c3f6a4130ce`.
- `CONTROL/WO65324.md` — commit `33b5ef99ca88a5d0606bd7ede09d72ee4989896f`; blob `ccced4061f639b09244fb9021446b417c0d054e4`.
- `CONTROL/WO70031.md` — commit `4895af1c7c02c40b5d555d49537d3b004ff6853a`; blob `dd96540863c16b56951d1d5a1ee08e592a2f8a42`.
- `CONTROL/active_work_orders.md` — commit `d971bd7d50ee26ca756f52b950820a3d0f28ace1`; blob `621c95ff3dca14e35500c78a45cdcabbf9557914`.

**Queue readback:** Worker 1 — WO70031 READY; Worker 2 — WO70018 → WO70022 → WO70028 unchanged; Worker 3 — WO70026 → WO70029 → WO70030 unchanged. Shared-main publication gate returned to UNLOCKED.


**Integrator:** ChatGPT — first-class V6 donor rescan, index merge and EL19A comparison (2026-11-27)
**Purpose:** Reuse and SHA-verify the prior 150-ROM reference-index artifact; rescan only `EVIDENCE/side project/64810223F121200000.hex` and EL19A with the current workbench; export full call/helper/table JSON and TSV plus lossless per-address catalogues and manifests; reconcile the V6 306-table historical baseline; add V6 ROM payload and candidate A2L symbol associations to the reference index with explicit `PROVISIONAL_UNVERIFIED` pairing status; rerun exact-payload and same-geometry-difference comparisons. Temporary Actions workflow only. No tool source/tests, ROM, S19, HEX, A2L, XML definition, workbook, calibration catalogue, scope matrix, Findings or worker queue edits.
**Lock acquired:** 2026-11-27 — latest `main` gate verified UNLOCKED; V6 first-class donor execution and artifact publication.

**Integrator:** ChatGPT — rerun RR ROM workbench batch after user added extracted BIN images (2026-11-27)
**Purpose:** Re-run the existing read-only workbench across the refreshed `EVIDENCE/rr roms` folder, now 177 entries, including the 16 new BIN images corresponding to the previously unsupported RAR/7z archive submissions; rebuild the corpus reference index and record comparison to prior batch. Use a temporary Actions runner and remove it after results are read back. No source/tool/calibration files may be changed except the temporary workflow and additive batch report.
**Lock acquired:** 2026-11-27 — prior state UNLOCKED; live folder inventory refreshed.

**Integrator:** ChatGPT — user-requested read-only workbench batch over EVIDENCE/rr roms (2026-11-27)
**Purpose:** Add a temporary GitHub Actions workflow to run the existing read-only Nissan SH705x workbench against supported ROM files in EVIDENCE/rr roms, inventory all folder entries, index the contained RomRaider XML definitions, capture hashes/logs/artifacts, then remove the temporary workflow and verify cleanup. No ROM, XML definition, A2L, calibration, workbook, catalogue, tool source, or existing test/workflow content is to be modified.
**Lock acquired:** 2026-11-27 — prior state UNLOCKED; folder inventory and workbench CLI read-only preflight complete.

**Integrator:** ChatGPT — user-requested three-donor V6/Juke/Tiida alignment validation WO70030 (2026-11-27)
**Purpose:** Publish one bounded Worker 3 work order and append it to that lane's existing FIFO. No technical evidence, Findings, ROM/LST/A2L, calibration XML, workbook, catalogue, scripts or tool source are changed in this allocation batch.
**Lock acquired:** 2026-11-27 — prior state UNLOCKED; live register and next unused WO ID freshly verified.

**Previous state:** UNLOCKED

**Lock released:** 2026-11-27 — WO70030 report and Worker 3 FIFO registration published and read back from remote main. Worker 3 queue is WO70026 → WO70029 → WO70030. No Findings IDs, ROM/A2L/LST, calibration XML, workbook, catalogue, scripts, tool source or tests changed.
**WO70030 report:** `CONTROL/WO70030.md` — blob `cd53ec8b934b49a22285c264f24b2de47dac30d9`; report commit `7224536791c89bbabefede9f20388a1c89daa58a`.
**Live register:** `CONTROL/active_work_orders.md` — blob `d5586e21c4279bd2e816331b0436090d2a45eaa2`; register commit `321099205384a4961b3b376e74492011ee871518`.

**Released lock:** ChatGPT — 2026-11-27 workbench census preservation and four-WO allocation. Evidence intake and WO70026–WO70029 published and remotely read back; active register updated and read back. No Findings IDs allocated because the intake is explicitly reported/unverified; calibration interpretation is deferred to WO70026. No ROM, XML, workbook, tool-source or existing Findings edits.

**Integrator:** ChatGPT — register WO70024 allocation and closeout-recovery QA (2026-11-26)
**Purpose:** Add one read-only Worker 1 audit task for the locally committed WO70018 deliverables. WO70018 remains open until its report and TSV are safely published and read back. No local Git history reconciliation, WO70018 lifecycle change, calibration or tool-source changes are authorized in this batch.
**Lock acquired:** 2026-11-26 — prior state UNLOCKED; serialize new WO/report and register allocation.

**Integrator:** ChatGPT — user-requested SH705x ROM tool plan and WO70020–WO70022 registration
**Purpose:** Publish the modular ROM-tool charter and three bounded architecture work orders. No implementation, ROM, LST, calibration XML, workbook, Findings or existing worker artifacts are authorized in this batch.
**Lock acquired:** 2026-11-26 — verified prior state UNLOCKED; serialize plan update for workbench integration priorities and source-level findings.

**Integrator:** ChatGPT — user-requested workbench Consult decoder/diff checkpoint (2026-11-26)
**Purpose:** Add auditable machine-readable per-call/per-table exports and regression coverage to the lookup scanner. No ROM, LST, XML, catalogue, scope matrix, workbook, Findings or worker-lane changes were made.
**Lock acquired:** 2026-11-26 — scanner tooling improvement; verified no concurrent integrator publication was in progress.
**Lock released:** 2026-11-26 — source, documentation, tests and workflow read back; GitHub Actions scanner test run 45900186172 passed (8 tests). No ROM binaries were available in this execution session, so no ROM census was run.
**Scanner source:** tools/sh7058_cross_rom_scanner.py — blob bf2b68b7b0cf88fd526ede20d1af180cf0b7a703; latest source commit 8b8f97868ea102f73011541002c3a8b4966aa177.
**Scanner documentation:** tools/sh7058_cross_rom_scanner.md — blob db619172ea73b4fbefeaf8dc02e8f3a9c13e7d3b.
**Regression tests:** tools/test_sh7058_cross_rom_scanner.py — blob bbef0833f70d8c608eaa8b85d186903f8e4a5571.
**CI workflow:** .github/workflows/sh7058-scanner-tests.yml — blob 731822940cdc3445e15050090899a4a2ecb72c06.

**Lock acquired:** 2026-11-26 — user-authorized transfer of unstarted WO70012 and WO70014 to Worker 2.
**Lock released:** 2026-11-26 — WO70014 and WO70012 reports and live register read back; Worker 1–3 READY queues empty; WO70006 remains BLOCKED at its complete raw-output input gate.
**Live register:** `CONTROL/active_work_orders.md` — blob `3e22ca9bbafb7b36a25883f6c21ffcb264402d58`; publication commit `e5cc635845181b760dca3bb3a7214643e0c1fd2a`.
**WO70012 report:** `CONTROL/WO70012.md` — blob `86a6cbde5f3566af9620809bb972dbc470cd3f24`; publication commit `e5cc635845181b760dca3bb3a7214643e0c1fd2a`.
**WO70014 report:** `CONTROL/WO70014.md` — blob `322ab166075363f91e2cce80e7fedb6718e3aa96`; publication commit `9b3d067170f1a73c2bf1fe3af6bb2741eda4877c`.
**WO70013 report:** `CONTROL/WO70013.md` — blob `aaf49a7082a4279ffe46bee37e112a022036071e`; report commit `1485da52689db055d1cfad14185c552bf7ce09db`.
**Finding:** `FINDINGS/records/FND-000026.md` — blob `6447a9360f62ac182b871636e6c043b252b009d3`; record commit `dbd00cac125c9296476689dc1b4f99a1a3038176`.
**Findings index:** `FINDINGS/INDEX.md` — blob `eb1f34429ba5397ff1c2a41470381778b0384510`; index commit `14229c4215cd64471710fd56b3e9437723f972f3`.
**Live register:** `CONTROL/active_work_orders.md` — blob `a2df26eacc5fd0412102f1929aa458905262ec4c`; register commit `de1c7103fedc6ff6b02617eb63485805195569cf`.
**Lock released:** 2026-11-26 — WO70013 report, FND-000026, index and Worker 2 lifecycle pointer read back; Worker 2 FIFO is exhausted; Worker 1 and Worker 3 heads unchanged.
**WO70010 report:** `CONTROL/WO70010.md` — blob `2284f00284e7bbe84e173c87338c072a387f3f19`; report commit `e9fa35ecc2e8c2b3d8d7499a1c83bdb5694ab921`.
**Live register:** `CONTROL/active_work_orders.md` — blob `7178415e3c31842b20cb773c44972e8fc5d3e978`; register commit `24dcafe1bf67d578f1cf4ee1cf38c3aefe709d73`.
**Lock released:** 2026-11-26 — WO70010 report and lifecycle pointer read back; Worker 2 FIFO advanced to WO70013; Worker 1 and Worker 3 heads left unchanged.
**WO70007 report:** `CONTROL/WO70007.md` — blob `801a42debc7fed7ebfc9b2af22d4968526ac71d7`; report commit `5c73a34dd7f51594bfef852302715e67b92eda4c`.
**Release 1 XML:** blob `4bab8bced09047c461520c6044415ca5357b0110`; **scope matrix:** blob `52fe30fdd760d3a13885007fe9391dead425ec21`; **catalogue:** blob `e8ee9f257e4cd114624cfc26dd08caecccdd59f7`; **manifest:** blob `657288a7e411dfd12ad2ecc0bea972c3165d7941`.
**Live register:** `CONTROL/active_work_orders.md` — blob `f504706813ff51abb74273d51e37dcfeb7ae1127`; register commit `f95944f9ed28383b1f33d3f5d10d684e8a629abb`.
**Lock released:** 2026-11-26 — WO70007 artifacts and lifecycle change read back; Worker 2 FIFO advanced to WO70010; Worker 1 and Worker 3 heads unchanged.
**WO70016 report:** `CONTROL/WO70016.md` — blob `f7c85eb0225ffb90eb5bb292ecd052b9c74c31f4`; report commit `d5c59bbf2779585e75fc877349df97d68d50e87a`.
**Live register:** `CONTROL/active_work_orders.md` — blob `a69d4caedc5c1e37ae31c71b5d064d608221106f`; register commit `7a74f2f3f2eeb79244c69597848d858bf8a92e05`.
**Lock commit:** `7e18f866d99f493c611590cd5ac614cb7c31455f`.

**Lock released:** 2026-11-26 — WO70016 report and lifecycle pointer read back; all three worker FIFO heads verified unchanged.
**WO70015:** `CONTROL/WO70015.md` — blob `dd4eed332f9b0e978de3c3dbcfdeab53cc81167d`, closeout commit `761c51bcfaa256018340a3f82b8c205ce6bf9441`.
**Live register:** `CONTROL/active_work_orders.md` — blob `48797f136b42dbfa4ca523102bb597e20a7621b3`, register commit `d58339ddc801973c92bb5c8c9e8e811731d16e6d`.

No worker WO, worker FIFO, Findings record/index, calibration XML, scope matrix, catalogue, workbook, ROM/LST/A2L, scanner/workbench source or protected evidence was changed in this batch.


**Integrator:** ChatGPT — follow-on work allocation for fingerprint join (2026-11-26)

**Purpose:** Publish WO70012–WO70014 for the three worker lanes and update the live FIFO register only.

**Integrator:** ChatGPT — EL19A target-side cross-ROM fingerprint join publication (2026-11-26)

**Purpose:** Publish `EVIDENCE/EL19A_22_FINGERPRINT_JOIN_2026-11-26.md`; no lifecycle, calibration definition, or Findings changes.

**Integrator:** ChatGPT — cross-ROM research record publication (2026-11-26)

**Purpose:** Publish the current project-direction record and outside-analyst prompt. No work-order lifecycle or calibration artifacts are being changed in this batch.

**Lock acquired:** 2026-11-26 — cross-ROM discovery research note
**Lock released:** 2026-11-26 — research note read back; current live queue read back and left unchanged

**Research note:** `EVIDENCE/CROSS_ROM_DISCOVERY_BATCH_2026-11-26.md` — blob `c7fb0346fed3bbd5ea21195d118d28fdb697b4a8`; commit `7e4ae9317a2c90dfa0f646e4c80ba45e939e2d67`.

No work-order lifecycle, lane ownership/FIFO, Findings, XML, scope matrix, catalogue, workbook, ROM/LST/A2L, or tool source was modified in this publication batch.
**Lock released:** 2026-11-26 — both documents and live-register pointer read back; existing lane assignments and FIFO verified unchanged

**Documentation batch commits:** gate lock `7a34fdf845803d7cb67044cabe30af27132c82ae`; project direction `4a81c8b2521e767526bce37b7eaa25d0902c8ea7`; outside analyst prompt `07a60cd179e4bc4d1d81b5bdb68f02e4428d0d7e`; register pointer `f722e2229019b0fc3630c1c54ce46cb8bbca95f3`.

No work-order lifecycle, assignment, priority, calibration XML, scope matrix, catalogue, workbook, ROM/LST/A2L, Findings or tool/source file was changed in this documentation batch.

**Lock acquired:** 2026-11-26 — WO70007–WO70011 allocation batch
**Lock released:** 2026-11-26 — five work-order reports and live register read back; lane assignments and FIFO order verified
**Lock released:** 2026-11-26 — WO70006 addendum read back and blocked lifecycle status verified  
**Lock released:** 2026-11-26 — all report, Findings, index and live-register readbacks verified

**WO allocation batch:** `WO70007`–`WO70011` created and read back on 2026-11-26.
- Report commits: `cbd724226c8ff1c40737a343384830f0563b188d` (70007); `2a61c5b756476f9c40049984dde7b963074d84d2` (70008); `c5ced00611cbf71364d0333a3c7e2e37cb757ecf` (70009); `d2375abd86b41e34f78456704b2d3d09ba332d76` (70010); `35b020bec13776b613eed2e63ccf42e10773bd72` (70011).
- Register commit: `ba29e52a24e4a9b846d934d76b5d1b22d4061d35`.
- Readback blobs: `WO70007 cd8e5a7feb6e6dd6b6df9b3a84ff59dec6a7a189`; `WO70008 7ef17695db82f21f84bef4c5adf2a5948e720e6c`; `WO70009 b2353b4596a20cf6b50e3f994b2b5ae891837f36`; `WO70010 046aa70855113b0e5cc8a5783293192b8a0dd86a`; `WO70011 742ab4e77f6966534133593162fa241f7c651364`; register `b49a259cbdafdd3538c0a289d6520b12da6ea3aa`.
- FIFO: Worker 1 `70008`; Worker 2 `70007 → 70010`; Worker 3 `70009 → 70011`.
- No Findings, XML, catalogue, workbook, ROM, LST, A2L, or script files changed in this allocation batch.

**Supplemental addendum commit:** `a000824d9f123eaf510a0e71be07fbb81cfda704` — WO70006 blob `8dcdc12eb5d4bcb48607e3dc4c1d89bd2d364a27`.

**Publication commits:**
- Findings batch: `28f812a95046cb27979be92704d89de91c665a52`
- WO index cross-reference finalization: `01dd5c5410b452cac898d9f50dbc0ad5716203c5`

**Final readback blobs:**
- `FINDINGS/records/FND-000021.md`: `4118d2dccacad31b9597ce6a7725dad52834cfbc`
- `FINDINGS/reconciliations/REC-000024.md`: `f1abfc23018dd1115bfe39bb57acaf2003e82488`
- `FINDINGS/records/FND-000022.md`: `0cb8fcfc8b0b10453ff5c00a6115c91e571d83d3`
- `FINDINGS/reconciliations/REC-000025.md`: `70082683df57ca64e3b080303abc1146f35aaabf`
- `FINDINGS/INDEX.md`: `a796e9e717d7144bc5d1d116ecb24ed4f830e575`
- `CONTROL/WO70006.md`: `011d6efeab6ec6e6c0983670921e7566e6efca55`
- `CONTROL/active_work_orders.md`: `c210e6497e390e000b4d1d4a9259162ea552496a`

**WO70006 status:** BLOCKED at the required complete raw-output gate. Its partial findings are published; the 293-table census, 115 reported XML omissions, 76 XML objects outside the reported scanner set, the `0x0A412` full-extent test, and all cross-ROM payload-count claims remain unverified pending per-call/per-table outputs. Worker 3 FIFO remains `WO70005` at the head; WO70006 is removed from READY and marked BLOCKED.

**Protected files unchanged:** XML, scope matrices, calibration catalogue, workbook, ROMs, LSTs, A2L files, scanner source and raw evidence outputs.

**Prior integration history:** 2026-11-26 linked-axis / provisional-visibility release (`REC-000021`); 2026-11-26 process-review interval update and protocol publication; 2026-11-25 Worker 3 WO publication. Historical artifact SHAs and detail remain in Git history.

This file is the publication gate. Workers must fetch/read its current state immediately before any shared-main publication. A missing or unreadable status file is fail-closed for publication. The gate does not stop technical investigation or local publication-pending preparation.


**Lock released:** 2026-11-26 — EL19A target-side 22-fingerprint join report published and read back; live work-order register read back unchanged.

**Research publication:** EVIDENCE/EL19A_22_FINGERPRINT_JOIN_2026-11-26.md — commit d3e16e515f404066a4c6dc869559936f00d34173; blob a95c3003f06d64d6e230dbc3a52b6d0329ef8b2e.

No work-order lifecycle, lane ownership/FIFO, Findings, XML, scope matrix, calibration catalogue, workbook, ROM/LST/A2L or tool source was changed in this publication batch.


**Lock released:** 2026-11-26 — WO70012–WO70014 and live FIFO register read back successfully.

**Follow-on work-order allocation:**
- WO70012 — Worker 1; report blob 607495ba95773f09d569be2abede9dded9c355c7.
- WO70013 — Worker 2; report blob bcba3dff669d71f092c648436ae0fb069246e9f7.
- WO70014 — Worker 3; report blob 8fb91bdc409d2161ef07d21b69985da0ac0e85a3.
- Live register commit: 99f4203acf21f0e84809ae7850dea6a19585c974; blob 5ca957a868851ad53119c1975e16bafc193b86d4.

**Verified FIFO:** Worker 1: WO70008 → WO70012. Worker 2: WO70007 → WO70010 → WO70013. Worker 3: WO70014. No existing assignment was changed or reordered. No Findings, XML, scope matrix, catalogue, workbook, ROM/LST/A2L or tool source was modified.


**Lock acquired:** 2026-11-26 — user-authorized transfer of WO70012 and WO70014 into Worker 2; technical execution and consolidated closeout.


**Lock released:** 2026-11-26 — user-authorized WO70014 → WO70012 Worker 2 sequence complete; both reports and active register verified on `main`; integration gate released UNLOCKED. WO70006 is the only remaining explicitly blocked scanner task; no READY lane work remains.


**Lock acquired:** 2026-11-26 — user-requested Nissan CONSULT .dat decoder / raw-diff checkpoint.
**Checkpoint report:** EVIDENCE/WORKBENCH_CONSULT_DAT_CHECKPOINT_2026-11-26.md — blob ad9b901c0279b27921ac5a01c8435b4cb5f5fd62; commit b85ff2d1846448139990bcefcec42efbf9fc5763.
**Lock released:** 2026-11-26 — checkpoint report read back; no work-order lifecycle, worker FIFO, Findings, calibration XML, scope matrix, catalogue, workbook, ROM/LST/A2L, or tool source/test files changed in this checkpoint batch.


**Lock acquired:** 2026-11-26 — user-requested one-shot execution of the existing Nissan CONSULT workbench against the ten newly added donor `.dat` files. Temporary GitHub Actions workflow only; no tool, calibration, ROM, Findings, workbook, scope-matrix or catalogue edits authorized. Do not publish other shared-main work until the run is complete and the temporary workflow has been removed.


**Lock released:** 2026-11-26 — one-shot CONSULT donor scan, decoder comparison and bounded MR16DDT format diagnostics completed. Temporary workflow `.github/workflows/el19a-dat-donor-batch.yml` removed and absence verified. Evidence report: `EVIDENCE/TEN_CONSULT_DAT_DONOR_SCREEN_2026-11-26.md` (blob `46ecf37a12fd2528c1f3499662368d284a0f663f`). Scan/diff run `45906082083` succeeded; final diagnostic run `45906621594` succeeded. No workbench/scanner source, regression tests, XML, catalogue, scope matrix, workbook, Findings, ROM/LST/A2L or worker queues were changed. Donor binaries already present in EVIDENCE were read-only inputs.


**Lock acquired:** 2026-11-26 — user-requested read-only workbench screening of eight newly added `.dat` files in EVIDENCE (EM61B/EM63B/EM65A/EM66A, 310364EM1C/310364EP1B, e1bc11b/e1bc12b). A temporary one-shot GitHub Actions workflow may be added and removed solely to execute existing loader/scanner commands and collect results. No tool source, tests, calibration XML, catalogue, scope matrix, workbook, Findings, ROM/LST/A2L or worker-lane files may be modified.


**Lock released:** 2026-11-26 — eight new EVIDENCE .dat files screened using the existing read-only workbench. Report `EVIDENCE/NEW_DAT_ADDITIONS_SCREEN_2026-11-26.md` (published and read back). Successful run `45907252456`; scan output artifact `el19a-new-dat-screen` SHA-256 `2309a63740ac69fe6c4dcfb79eb4b2a985737979382bb50b64176cffbfb18201`. Four EM revisions decode as SH705519N and have 274/274 helper-backed payloads identical to adjacent existing revisions; 310364 and E1BC pairs remain unsupported by current decoder. Temporary workflow `.github/workflows/el19a-new-dat-screen.yml` removed and absence verified. No tool source/tests, XML, catalogue, scope matrix, workbook, Findings, worker queue, ROM/LST/A2L files changed.


**Integrator:** ChatGPT — user-requested follow-on CONSULT donor comparison (2026-11-26)
**Purpose:** Read-only screening of newly added E1BR/D9 donors and bounded structural comparison against E1BR20E and the unclassified 310364 pair. Temporary one-shot GitHub Actions workflow only; no source, calibration, Findings, workbook, catalogue, scope matrix, ROM/LST/A2L or worker-queue changes.
**Lock acquired:** 2026-11-26 — follow-on donor screening; shared-main publication paused until temporary workflow removal and report readback.

**Lock released:** 2026-11-26 — follow-on CONSULT donor screen completed; temporary workflow `.github/workflows/el19a-followon-donor-screen.yml` removed and absence verified (GitHub contents API returned 404). Successful diagnostic run `45913585933`; artifact `15160523766` (SHA-256 `97e76d6bb6a68d530065d57051ab7f1dee7e0cc74672a9ecfd6bb95fa5d82c3a`). Report `EVIDENCE/FOLLOWON_DAT_DONOR_SCREEN_2026-11-26.md` published and read back (blob `c81d17ae65532bfafd48ed062a308bc7d46c9c11`). D9 0x8019/0x3482 frame variant reconstructed four 512 KiB images with passing frame checksums and contiguous 0x8000–0x70000 coverage, but no SH705x helper/CPU fingerprint; E1BR/E1BT/E1JD and 310364 remain unresolved by current loader. No Findings, XML, catalogue, scope matrix, workbook, ROM/LST/A2L, tool source/tests or worker queue changes.


**Integrator:** ChatGPT — user-requested definition-completion work-order allocation (2026-11-26)
**Purpose:** Publish WO70017–WO70020 and update only their own specifications plus the live FIFO/coordinator register. No technical evidence, Findings, XML, catalogue, scope matrix, workbook, ROM/LST/A2L, scripts or worker outputs are changed in this allocation.
**Lock acquired:** 2026-11-26 — verified prior state UNLOCKED; shared-main publication paused for this allocation batch.

**Lock released:** 2026-11-26 — WO70017–WO70019 and the live register were read back from main; three lane FIFO heads verified; no protected calibration artifacts changed.


**Lock released:** 2026-11-26 — SH705x ROM tool planning batch published and read back. Added `CONTROL/SH705X_ROM_TOOL_PLAN.md`, `CONTROL/WO70020.md`, `CONTROL/WO70021.md`, `CONTROL/WO70022.md`, and registered their FIFO positions in `CONTROL/active_work_orders.md`. Worker 1: WO70020; Worker 2: WO70018 → WO70022; Worker 3: WO70019 → WO70021. No source tools, tests, workflows, calibration XML, workbook, ROM/LST/A2L, catalogues or Findings were changed.


**Integrator:** ChatGPT — user-requested SH705x workbench integration-plan update (2026-11-26)
**Purpose:** Record existing scanner export capabilities, bounded static-index reuse, calibration-definition reconciliation, diagnostic/variant evidence adapters and regression-first integration order. No implementation/source-code, ROM, LST, A2L, XML, workbook, Findings or worker-queue changes are authorized.
**Lock acquired:** 2026-11-26 — verified prior state UNLOCKED; serialize plan/document publication.


**Lock released:** 2026-11-26 — Workbench integration-plan update published and read back. Updated `CONTROL/SH705X_ROM_TOOL_PLAN.md` to v0.2; added `CONTROL/SH705X_WORKBENCH_INTEGRATION_PLAN.md`; clarified `CONTROL/PROJECT_DIRECTION_2026-11-26.md` with the existing scanner-export capability and WO70006 boundary. Verified the new plan records scanner export reuse, static-index adapter constraints, definition-source conflicts, diagnostic/variant provider boundaries and regression-first sequence. Live work-order register and all worker FIFO assignments were unchanged. No source code, tests, workflow, ROM/LST/A2L, XML, workbook, Findings or catalogue artifacts were modified.


**Integrator:** ChatGPT — user-directed SH705x tool-first programme approval (2026-11-26)
**Purpose:** Update the SH705x charter, workbench integration plan and project direction to make the read-only modular ROM toolkit the primary deliverable and EL19A RomRaider definition completion its first generated validation output. Preserve all current worker assignments and queue order.
**Lock acquired:** 2026-11-26 — verified prior state UNLOCKED; user explicitly authorized moving from planning to implementation planning and bounded read-only tool creation after architecture reconciliation.

**Lock released:** 2026-11-26 — three tool-first programme documents read back and verified; live queue remained unchanged; no source code, tests, ROM/LST/A2L, XML, workbook, Findings or calibration inventory was changed in this batch.


**Integrator:** ChatGPT — align worker protocol with user-approved tool-first programme (2026-11-26)
**Purpose:** Replace the obsolete release-first objective with the SH705x toolkit as primary deliverable and EL19A RomRaider as a downstream generated byproduct. Preserve all live work-order assignments and remaining protocol sections.
**Lock acquired:** 2026-11-26 — prior state UNLOCKED; protocol and live register freshly read.

**Lock released:** 2026-11-26 — worker protocol read back; previous release-first objective replaced; queue unchanged; no code, tests or calibration/evidence artifacts changed.


**Integrator:** ChatGPT — assign high-priority scanner integration audit to idle Worker 1 (2026-11-26)
**Purpose:** Register WO70023 for a source-grounded, non-code specification of how existing per-call scanner evidence becomes per-address calibration catalogue records. Preserve Worker 2/3 FIFO and keep WO70021 canonical data-model authority.
**Lock acquired:** 2026-11-26 — fresh gate/register read; Worker 1 current assignment idle; WO70020 closed; WO70023 report path absent.

**Lock released:** 2026-11-26 — WO70023 report and Worker 1 queue/readback verified; Worker 2 and Worker 3 FIFO entries unchanged; no source code, tests or calibration/evidence artifacts modified.


**Lock released:** 2026-11-26 — WO70024 specification and Worker 1 READY assignment read back from remote main. WO70018 remains open in Worker 2 FIFO pending safe publication of its local report and TSV; no Worker 2 lifecycle change was made.

**Lock released:** 2026-11-26 — artifact-first reporting gate published and read back from remote `main`. `CONTROL/WORKER_PROTOCOL.md` blob `024414f88fad9a12b50842ffa75a121c8cef2ea8`; commit `9fc0e1d56e02e0de869f89c4940b2e6a1d3acdf7`. Shared-main publication gate returned to UNLOCKED. No work-order register or lane assignments changed.


**2026-11-27 batch readback:** Evidence intake EVIDENCE/WORKBENCH_CENSUS_2026-11-27.md (blob 9c20a7492626d2b24ed975891b1f74409d8d3c74); WO70026 (67c00714b0555a7840ade60b2ddbdfafbd2123bc); WO70027 (2f3260e37f984c823ea4a02cd7b7237b0b865f50); WO70028 (6ffe723f07beaf219f2fcef47d3f42aefa096a33); WO70029 (a0b7631e0f2e560b889fb48ddfa6488e0983759e); active register (35b93a9a78d09b931b5e2d5edfaabff419708aa7). All six paths read back from remote main. Queue depths: Worker 1 = 1; Worker 2 = 3; Worker 3 = 2. Findings index remains FND-000026 / REC-000027; no semantic promotion pending independent reproduction.


**Integrator:** ChatGPT — RR ROMs read-only workbench batch (2026-11-27)
**Purpose:** Scan the 161 entries in `EVIDENCE/rr roms`, inventory unsupported/duplicate inputs, and build a combined ROM/RomRaider XML reference index using the existing workbench. The temporary workflow was used only for execution and was removed after the run.
**Lock acquired:** 2026-11-27 — prior state UNLOCKED; no ROM, XML definition, A2L, calibration, workbook, catalogue, Findings or tool-source writes authorized.
**Run:** GitHub Actions `46022573374` — SUCCESS; commit `0590f0cf9cb4222474456db111c9fe2665f59a32`; Python 3.11.18. 134 unique ROM containers scanned successfully; 2 exact duplicate containers skipped; 25 unsupported-extension entries recorded; zero scan failures. 130 distinct decoded ROM SHA-256 groups; 126 CPU/FID-identified ROMs; 32,757 call sites / 29,540 resolved; 23,480 aggregate table instances. Reference index: 134 ROM records + 7 XML sources, 505 XML address keys, 3,425 exact payload hash/length keys, 123 code-region hash keys; exit code 0.
**Artifact:** `rr-roms-workbench-batch`, ID `15208363827`, size 24,496,815 bytes, SHA-256 `74eb21c751fdd55463ce4bde70d02e745c07f686c343f1cc2a391280a12e7544`; artifact retention through 2026-12-11.
**Durable report:** `EVIDENCE/RR_ROMS_WORKBENCH_BATCH_2026-11-27.md` — blob `a990e913e869c7cc12d4d1e3b1814412e02d6cf6`; commit `46b714665b28a2683433fc33b2f191c5ff97b564`.
**Temporary workflow cleanup:** `.github/workflows/rr-roms-workbench.yml` removed; absence verified by remote readback (404); deletion commit `b1d8266c3ea91b6f767d1370f96487c6a9ab6246`.
**Lock released:** 2026-11-27 — execution successful, artifact downloaded and hashed, durable report read back, temporary workflow removed. No ROM, S19, BIN, ZIP, XML definition, A2L, calibration, workbook, catalogue, scope matrix, Findings, tool source, test or existing workflow was modified.


**Integrator:** ChatGPT — refreshed RR ROM workbench batch after extracted BIN additions (2026-11-27)
**Run:** GitHub Actions `46023911353` — SUCCESS; commit `61a21947f81732bbaa71b361018a36281aa98c7c`; Python 3.11.18. 150 unique ROM containers scanned successfully from 177 folder entries; 2 exact container duplicates skipped; 25 remaining non-ROM/unsupported entries recorded; zero scan failures. The 16 newly added BINs were all successfully scanned and were unique decoded images against the prior corpus and each other. Totals: 146 decoded ROM hash groups; 142 CPU/FID-identified; 36,944 lookup calls / 33,220 resolved; 26,444 aggregate table instances. Reference index exit 0: 150 ROMs + 7 XML inputs, 505 XML address keys, 3,790 exact payload hash/length keys, 138 code-region hash keys.
**Artifact:** `rr-roms-workbench-refresh`, ID `15210278286`, 27,635,918 bytes, SHA-256 `951da219fb1a9e9aa6f26c4add239421a62ce5ed81af579bfcc3d1a58e015eed`; downloaded and hash-verified; retention through 2026-12-11.
**Durable report:** `EVIDENCE/RR_ROMS_WORKBENCH_REFRESH_2026-11-27.md` — blob `9dccb05bcf2785c5537c0c3da65c0a05468b76d6`; commit `ed4aef50ccf8f380b2e78e99af66fd3399155219`.
**Temporary workflow cleanup:** `.github/workflows/rr-roms-workbench-refresh.yml` deleted; cleanup commit `e254fea42494e37c5e7ded233c27603855224358`. Absence verified after deletion.
**Lock released:** 2026-11-27 — refreshed batch complete, artifact downloaded and hash verified, report read back, temporary workflow removed. ROMs and existing tool/definition/workbook/catalogue/Findings files were not modified.


**Lock released:** 2026-11-27 — V6 is now a first-class donor in the SH705x cross-ROM evidence set. The prior historical 306-candidate result was reproduced with its historical scanner revision; the current strict scanner emitted 302 candidates, all contained in the historical set, with four historical-only candidates retained and labelled. The expanded 151-ROM reference index and full current/historical per-call and per-address exports, reconciliation, EL19A exact-payload/same-geometry comparison and provisional cross-reference are committed under `EVIDENCE/V6_FIRST_CLASS_DONOR_2026-11-27/`. A2L pairing remains `PROVISIONAL_UNVERIFIED` pending independent pairing evidence under WO65212. `tools/nissan_sh705x_workbench.md` and the WO70019 V6 classification correction addendum were published and read back. All temporary V6 Actions workflows were removed and the remote tree was verified clear. No ROM, HEX, S19, A2L, XML calibration definition, workbook, calibration catalogue, scope matrix, Findings or worker queue was modified.
**V6 evidence bundle:** 20 files; merged raw index SHA-256 `3285f01771d4626cf4fcce287919efc4278ba20faa175a812f3fdde53a096a82`.
**Documentation commits:** workbench `74ee6b76b6a06f9af16b970a5ea522e9609264b0`; WO70019 `c4bd1b85293a15afeba3a64b8bfeb4e149f8695d`.


**Integrator:** ChatGPT — WO65324 V6/Juke exact non-constant payload reconciliation and coordinator-register synchronization (2026-11-27)
**Lock acquired:** 2026-11-27 — prior state UNLOCKED. This lock serializes the remaining coordinator-owned WO65324 report/register publication. Two preceding commits for the WO65324 evidence TSV/report were already published while the gate remained UNLOCKED; those commits changed only the new WO65324 evidence and report, not a worker lane, FIFO, Findings, XML, ROM/LST/A2L or tool source. No rollback or history rewrite will be attempted. Remaining register synchronization and gate release will be completed under this lock.

**Lock released:** 2026-11-27 — WO65324 exact V6/Juke/EL19A payload cross-reference published/read back (`EVIDENCE/WO65324_V6_JUKE_EL19A_EXACT_NAMED_NONCONSTANT_MATCHES_2026-11-27.tsv`, 15 rows; blob `6322806fb203fb2491d3115fbf1f653aeb79b4bd`); coordinator report updated/read back (`CONTROL/WO65324.md`, blob `008b08c25663e5961133cc89cf65d82c5c01aab1`; commit `3d6f14562dd822eccaa36dfa3b1a2b1a2be5aaf0`); only the WO65324 coordinator row updated/read back in `CONTROL/active_work_orders.md` (blob `6fd96fec5f6156bec9e074f890eba0e61d65802b`; commit `cd72a8ef0e31f9eb561f94a3c4e02ee4353a122e`). Exact result: 15 strict non-constant target placements across 13 shared donor symbols. No new Findings, XML, tool, ROM/LST/A2L, workbook, catalogue or scope-matrix changes. Worker 1–3 FIFOs and all other WO lifecycle states unchanged. Fresh EL19A scan/preview remains blocked on the pinned executable workspace and required inputs. The earlier evidence/report commits made before this lock were confined to WO65324 and are retained without rewriting history.


**Integrator:** ChatGPT — publish WO90265 callback-local CFG and extent-aware A/B continuation V2
**Purpose:** UNLOCKED — V2 callback ledger, indexed-writer audit, structural report and WO90265 checkpoint were committed to main and fetched back byte-for-byte. WO90265 and WO90258 remain IN_PROGRESS. The 158-axis denominator is unchanged. Computed data-store pointer provenance and remaining indirect targets are still open.
**Updated artifacts:** EVIDENCE/EL19A_WO90265_CALLBACK_122_POPULATION_V1.tsv; EVIDENCE/EL19A_WO90265_INDEXED_WRITER_AUDIT_V1.tsv; EVIDENCE/EL19A_WO90265_STRUCTURAL_UNBLOCK_V1.md; CONTROL/WO90265.md.
**Publication commits:** callback ledger e46364827e3f7f87791cc50b7fd6b48b31ce3e3e; indexed writer audit da9a698675820c231f029ae1633415554d3c63f3; report f0b6fd135f453fc26cfc65782ef2b5eb65ad8de3; parent checkpoint 67f98b7560c69ee9a720022a0da0c20934bbb49a.
**Readback:** All four updated artifacts were fetched from main and matched their committed content byte-for-byte. No XML, ROM, LST, A2L, reader-source, tooling, manifest, Findings, Population B, or closed source WO was modified.
**Lock released:** 2026-12-09 — V2 artifacts and parent checkpoint readbacks passed; remaining work is explicitly carried forward in WO90265.
**State:** UNLOCKED

**Integrator:** ChatGPT — targeted FFFF8603.bit6 producer/alias investigation (WO90266)
**Purpose:** LOCKED — create/claim and update one bounded RECORD_ONLY/RECONCILE work order. Authorized changed path: `CONTROL/INTEGRATION_STATUS.md`; subsequent report path: `CONTROL/WO90266.md` only. No ROM, LST, A2L, XML, calibration, workbook, index, generator, Findings, other work-order, or protected FIFO changes.
**Lock acquired:** 2026-12-10 — refreshed `main`; confirmed the prior gate state UNLOCKED and no `CONTROL/WO90266.md` exists. Existing closed FFFF8603 writer reports will be cited, not edited; active WO90265 remains untouched.
**State:** UNLOCKED


**Integrator:** ChatGPT — WO90265 callback slot 57 computed-store destination trace V5
**Purpose:** LOCKED — publish one bounded callback-local computed-store trace TSV, append the additive V5 technical checkpoint to the WO90265 report and work order, read back all outputs, then release the gate. Authorized paths: `CONTROL/INTEGRATION_STATUS.md`, `CONTROL/WO90265.md`, `EVIDENCE/EL19A_WO90265_STRUCTURAL_UNBLOCK_V1.md`, and new `EVIDENCE/EL19A_WO90265_CALLBACK_SLOT57_COMPUTED_STORE_TRACE_V1.tsv` only. No other callback/parent WO, ROM, LST, A2L, XML, tools, Findings, Population B denominator, or protected FIFO changes.
**Lock acquired:** 2026-12-10 — refreshed main and confirmed the publication gate UNLOCKED. WO90265 remains IN_PROGRESS; this pass is limited to one-based callback slot 57 (entry 0x2195C → 0x56B38 / sub_56AAA) plus classification of the four bounded ROM switch sites already included in the V4 CFG record.
**State:** LOCKED


**Integrator:** ChatGPT — WO90265 callback slot 57 computed-store trace V5
**Purpose:** UNLOCKED — V5 callback slot-57 computed-store trace TSV, structural report continuation and WO90265 checkpoint published and read back. Slot 57's recovered store path is bounded-complete; WO90265 remains IN_PROGRESS for computed-store coverage across the remaining callback roots and the absolute stack-alias boundary.
**Updated artifacts:** `EVIDENCE/EL19A_WO90265_CALLBACK_SLOT57_COMPUTED_STORE_TRACE_V1.tsv` (101 data rows; blob `4d6cbc70c86b15d59be2ca656c3b9c1612b548f1`); `EVIDENCE/EL19A_WO90265_STRUCTURAL_UNBLOCK_V1.md` (V5 continuation; blob `1e0281526845e541e2124d12bee07d3b776b4b5d`); `CONTROL/WO90265.md` (V5 checkpoint; blob `bcaef9c3d8894fa3b1dedbe2a379359b4bab257e`).
**Publication commits:** trace TSV `d04adc1c8975a78e9ecb03dd3da9b11427a24013`; report `eba254df5dd51bed81262a42c820525667a588fd`; work order `9c3420d5f19f912bd3ea7cec4e1a4a81233a13f2`.
**Readback:** Current-main fetch confirms V5 section and work-order checkpoint; the TSV has one header plus 101 store rows. WO90265 status remains IN_PROGRESS. The callback slot-57 disposition is limited to the recovered sub_56AAA path; no global computed-store exclusion or Population B closure is claimed.
**Lock released:** 2026-12-10 — V5 report, trace and checkpoint readbacks passed.
**State:** UNLOCKED


**Integrator:** ChatGPT — WO90265 slot-57 arithmetic-helper side-effect addendum V6
**Purpose:** LOCKED — add the two conditional fixed-address stores in callback-reachable helpers sub_21AC0/sub_21BE4 to the V5 trace ledger, report and WO checkpoint, then read back and release. Authorized paths: CONTROL/INTEGRATION_STATUS.md; CONTROL/WO90265.md; EVIDENCE/EL19A_WO90265_STRUCTURAL_UNBLOCK_V1.md; EVIDENCE/EL19A_WO90265_CALLBACK_SLOT57_COMPUTED_STORE_TRACE_V1.tsv only.
**Lock acquired:** 2026-12-10 — refreshed main and confirmed UNLOCKED. No concurrent V5 artifact changes omitted.
**State:** LOCKED


**Integrator:** ChatGPT — WO90265 slot-57 arithmetic-helper side-effect addendum V6
**Purpose:** UNLOCKED — V6 readback confirms both callback-reachable helper error stores are included in the 103-row slot-57 trace, report and WO checkpoint. WO90265 remains IN_PROGRESS for remaining callback roots and global computed-store coverage.
**Updated artifacts:** `EVIDENCE/EL19A_WO90265_CALLBACK_SLOT57_COMPUTED_STORE_TRACE_V1.tsv` (103 rows; blob `37ee2d1c390e79b2753b03a90fc556e10cfaf411`); `EVIDENCE/EL19A_WO90265_STRUCTURAL_UNBLOCK_V1.md` (V6 addendum; blob `b1542198d4370c399ddd3186c5b90a13ed5557b9`); `CONTROL/WO90265.md` (V6 checkpoint; blob `9c2a992530e34a8a7d966520e1ab6fc230f966ef`).
**Publication commits:** TSV `944b31a65bf2048be0a2bc862dfc63a9c2ce7731`; report `fed59a4af59a0e2765b8bf8b6be208dfce01fe24`; WO `798276f2bdedd04645487e6a1546946169867941`.
**Readback:** Both helper store PCs (0x21B78 and 0x21C72), report addendum and WO checkpoint fetched from main. TSV row count is 103. No unrelated files or denominator changes.
**Lock released:** 2026-12-10 — V6 artifacts read back successfully.
**State:** UNLOCKED


**Integrator:** ChatGPT — CID 0x1208 / FFFF8496 Mode 22 and shared-axis dependency reconciliation
**Purpose:** LOCKED — publish a bounded RECORD_ONLY source audit and append an additive correction to ChatGPT-owned IN_PROGRESS WO90232. Authorized paths: `CONTROL/INTEGRATION_STATUS.md`, `CONTROL/WO90232.md`, and new `EVIDENCE/EL19A_CID1208_FFFF8496_MODE22_AXIS_DEPENDENCY_AUDIT_V1.md` only. Do not edit CLOSED WO90257/WO90261, WO90258-owned files, Mode22 index, ROM/LST/A2L/XML, tools, Findings, or Population B denominator.
**Lock acquired:** 2026-12-10 — refreshed main and confirmed the publication gate UNLOCKED; WO90232 remains IN_PROGRESS and claimed by ChatGPT. Audit corrects the transient-map FFFF84A0 alias reading and the FFFF8496 writer function identity using the pinned listing.
**State:** LOCKED


**Integrator:** ChatGPT — CID 0x1208 / FFFF8496 Mode 22 and shared-axis dependency reconciliation
**Purpose:** UNLOCKED — new target-side audit and additive WO90232 correction published and read back. CID 0x1208 is confirmed as a two-byte pointer-backed response to U16[FFFF8496]; 10/11 listed objects use transformed U16[FFFF8494] queries; 0x10E6A remains independent. WO90232 remains IN_PROGRESS; no physical units/XML promoted.
**Updated artifacts:** `EVIDENCE/EL19A_CID1208_FFFF8496_MODE22_AXIS_DEPENDENCY_AUDIT_V1.md` (blob `9525bbacb4eecbbef87e320f3aa4c9a5d193255c`); `CONTROL/WO90232.md` (blob `c45f3db56057f5f43b1190175f05bf18b7f867c9`).
**Publication commits:** evidence `60c84fd631c407af7e1f6a8b74eeb42571164014`; WO90232 `08335039e166e653e95420f5c5d9e6c158b54946`.
**Readback:** Evidence audit and WO90232 addendum fetched from current main and verified. No CLOSED WO90257/WO90261, WO90258-owned file, Mode22 index, ROM/LST/A2L/XML/tool, Findings or Population B denominator changed.
**Lock released:** 2026-12-10 — both readbacks passed.
**State:** UNLOCKED

**Integrator:** ChatGPT — WO90232 V21 query-domain correction (FFFF85A4 RPM bucket; transient/A452 orientation)
**Purpose:** LOCKED — reconcile WO90232 matrices/report and publish additive V21 from validated V20. Authorized paths: `CONTROL/INTEGRATION_STATUS.md`, `CONTROL/WO90232.md`, `EVIDENCE/EL19A_WO90232_AXIS_QUERY_DEPENDENCY_V1.md`, `EVIDENCE/EL19A_WO90232_LOOKUP_CALLSITE_MATRIX_V1.tsv`, `EVIDENCE/EL19A_WO90232_AXIS_DOMAIN_MATRIX_V1.tsv`, `CALIBRATIONS/EL19A_SH7058_tunable_v21.xml`, `CALIBRATIONS/EL19A_SH7058_tunable_v21_reader_source.json`, `CALIBRATIONS/EL19A_SH7058_tunable_v21_manifest.md`, `CALIBRATIONS/EL19A_SH7058_tunable_v21_manifest.json`, `CALIBRATIONS/README.md`, and `.github/workflows/el19a-tunable-validation.yml`. V20/V19 and all earlier baselines remain immutable. Do not edit CLOSED/other-worker WOs, WO90247, WO90248, WO90258, WO90260, WO90263, ROM/LST/A2L, findings, or Population B denominator.
**Lock acquired:** 2026-12-10 — fetched current main; gate was UNLOCKED. WO90232 remains ChatGPT-owned IN_PROGRESS. Target/LST hashes pinned. Applying exact target instruction arithmetic plus PID 0x0C encoding to the V20 FFFF85A4 axis displays; no map-cell, geometry, storage-byte, or function-identity changes.
**State:** LOCKED
**Integrator:** ChatGPT — WO90232 V21 query-axis correction and validation
**Purpose:** UNLOCKED — V21 XML, reader-source, manifests, WO90232 matrices/report/checkpoint and active README/workflow pointer have been published and fetched back. Corrected XML V21 blob a1ca96459a5a917c4e37c00214011d9ffdba3e0f; reader-source blob d4d9000122e3f09b993952b9402d10a98ecb76af; manifest JSON blob fb99efb37d3bde783e3e88650cf2883924d3a4d3. Parent matrices: callsite 6fce56efe5dbdb79cf3bac35fe95cb94d03d5757; axis domain 07b234cfa3bb3e2e6035c903d5cb3dd20067d421; report e5c23d359b57ce4aaa12108e787f064b3c5e6826; WO90232 8480fdaf5458a54f7d49805acf9f16388a5ee9e4.
**Validation:** V21 workflow run 48651610957, head a086645c8f7475af80196bc43ba0a23c004b8543, conclusion SUCCESS. Pinned-ROM XML audit valid=True; errors=0; swapped=0; unresolved=0; duplicate_axis_name=0; 362 tables / 372 axes; 140 consistent / 222 unverified static-grid-no-storage; unavailable=0. Exporter regression 27/27 PASS; work-order registry PASS. Audit artifact el19a-v21-xml-audit ID 16457818871. Initial V21 parse error caused by unescaped shift token was corrected in final blob; only the corrected blob is validated.
**Readback:** All named outputs fetched from current main and compared with their published content. V20 and earlier calibration baselines unchanged. WO90232 remains IN_PROGRESS; no closure or global consumer/Population A/B completeness claim is made. Other-worker/CLOSED work orders, ROM/LST/A2L and Findings were untouched.
**Lock released:** 2026-12-10 — publication and readback complete; V21 CI validation passed.
**State:** UNLOCKED


**Integrator:** ChatGPT — WO90258 V20 bounded evidence checkpoint
**Purpose:** UNLOCKED — additive RECORD_ONLY publication of a 24-row Population-B direct-reader reclassification, static SH-2 producer/query map, and independently recomputed EL19A/EL13A/EM43A binary-diff audit. No ROM/LST/A2L/XML/reader-source/tool/manifest/Findings changes. WO90258 remains IN_PROGRESS; Population A remains partial; no calibration promotion.
**Updated artifacts:** CONTROL/WO90258.md; EVIDENCE/EL19A_WO90258_V20_DIRECT_READER_RECLASSIFICATION_V1.tsv; EVIDENCE/EL19A_WO90258_V20_DIRECT_READER_RECLASSIFICATION_V1.md; EVIDENCE/EL19A_STATIC_QUERY_REGISTER_PRODUCER_MAP_V1.md; EVIDENCE/EL19A_EL13A_EM43A_THREE_ROM_BINARY_DIFF_AUDIT_V1.md.
**Source readback before publication:** main head 70838c7501dfb5cd50475a46aa3b114282616f81; target and sibling ROMs, V21 XML, pinned listing, V19 Population-B census, A2L and integration gate fetched/read. Population-B denominator preserved at 158; V22 remains untouched.
**Lock:** Not required for this record-only documentation checkpoint; prior integration state UNLOCKED.
**State:** UNLOCKED


**Integrator:** ChatGPT — WO90258 V21 targeted SWEEP_ONLY query-register evidence
**Purpose:** UNLOCKED — additive RECORD_ONLY publication of a targeted query-origin extension for seven SWEEP_ONLY Pop-B tables / nine callsites, with static callsite/stack/GBR/query lineage. WO90258 stays IN_PROGRESS; Pop-B remains fixed at 158; Population A remains partial; no XML/reader-source/ROM/LST/A2L/tool/Findings changes.
**Updated artifacts:** CONTROL/WO90258.md; EVIDENCE/EL19A_WO90258_V21_SWEEP_QUERY_REGISTER_RESOLUTION_V1.tsv; EVIDENCE/EL19A_WO90258_V21_SWEEP_QUERY_REGISTER_RESOLUTION_V1.md; EVIDENCE/EL19A_STATIC_QUERY_REGISTER_PRODUCER_MAP_V2.md.
**Source readback before publication:** refreshed main at aec0112ec6aab5fc19fbf5c2a4207afd618bc772; verified integration gate UNLOCKED. Exact pinned target/LST and V19 Pop-B census retained.
**Lock:** Not required for this record-only documentation checkpoint.
**State:** UNLOCKED


## 2026-12-12 checkpoint — corpus residual disposition and scanner CFG work

**Integrator:** ChatGPT — WO90280 / WO90281  
**Gate:** UNLOCKED. This is an additive checkpoint; no other active work order has been modified.

**WO90280 — CLOSED, BOUNDED COMPLETE.** Reconciled all 21 `NO_SCANNER_COUNTERPART` rows from V2 (19 roots, 2 axes) against the pinned Stage-16 LST and target ROM. The immutable V2 TSV remains at blob `3d34f4e7824066d277b1fda89709eaad53bf3eea`; all 21 rows in the new residual disposition TSV retain `NO_SCANNER_COUNTERPART`. Report blob `e4dcc602c93e7677863ded5ca84bfad918698f23`; row-level TSV blob `db14333109e880f175edb9291eb5e77eb648e560`; WO blob `f35e0d9f8023568fdc55dece27f0e543548d0047`.

**Target-side findings:** The unmatched rows are not a homogeneous set of missing tables. Evidence separates repeated same-helper calls, branch alternatives at common call PCs, long-distance helper-pointer reuse, delay-slot/branch interaction, explicit-axis calls, direct-indexed parameters, packed byte-array subranges, and existing subsystem-owned traces. The six-byte overlap between direct-indexed vector `0x10BAE` and axis `0x10BB8` is recorded explicitly. `0x09392` is a branch-selected threshold/adjustment parameter block, and `0x0F316` is an eight-byte parent span comprising two four-byte indexed arrays.

**Scanner root causes:** `extract_helper_calls` follows a PC-relative helper pointer only to its first matching call; the configured target-follow limit is 20 instructions. `track_register_window` is linear and cannot preserve distinct path-local R4/R5/R6 states at a shared call PC. `sub_23170` is already in the 34-helper target profile, so its missed calls are event/path omissions rather than missing helper discovery. The existing 128-byte opt-in scan remains linear and does not solve CFG state alternatives.

**WO90281 — IN_PROGRESS.** New bounded engineering scope: opt-in SH-2 helper-call event enumeration with repeated-call support, bounded CFG traversal, path-specific argument alternatives, and correct JSR delay-slot state. Baseline extractor stays unchanged; no default switch until target acceptance and regression pass. The first regression cohort is the concrete callsite set listed in `CONTROL/WO90281.md`, especially AE928, 44268, 6F784, 6F936, 701BA, 6FC98 and 6AA5A.

**Preservation:** No ROM, LST, A2L, V22 or other calibration XML, Findings, workbook, or tune-value changes. WO90271–WO90278, WO90232, WO90258 and WO90265 remain untouched and retain subsystem/query ownership. The V2 corpus matches, donor evidence boundary and physical-unit policy remain unchanged. The focused manifest-backed scanner acceptance from workflow run `49000104956` passed; the known unrelated full-geometry SHA mismatch in the broader calibration-recognition step remains unwaived.

**Current state:** UNLOCKED.


## 2026-12-12 checkpoint — WO90282 direct-reader discovery acceptance

**Integrator:** ChatGPT — WO90282.  
**Gate:** UNLOCKED. Additive RECORD_ONLY scanner evidence; no calibration-definition edits.

**WO90282 — CLOSED, BOUNDED COMPLETE.** Implemented the separate path-aware direct-ROM-read discovery layer, pinned EL19A audit import, and unified address/evidence catalogue. Existing helper `candidates`, `observations` and `axes` outputs are preserved; direct candidates/observations remain a distinct class. Same-start links and overlaps are explicit and do not merge objects.

**Focused scanner acceptance:** workflow `49013526254`, step “Compile and run SH-2 helper, memory-access and direct-reader regressions” PASSED. The overall scanner workflow remains red at the separate calibration-recognition/evolution test step; the later MR20 comparison and artifact upload steps succeeded. This external failure is not treated as a WO90282 failure.

**Qashqai live pilot:** standalone MR20 comparison workflow `49013526204` SUCCESS. Decoded SHA-256 `6c8073482993f55cb9821b94be08b95cd8d2a53243db79c018ced6b61f8448d2`; FID `1TRKH1HN6`; CPU `SH705828N`. User-supplied calibration-object candidate window `[0x08200,0x19260)` was recorded separately from valid checksum `cal16` coverage `[0x08200,0x20000)`. All 1,776 seeded routines were scanned within budget; output includes 1,740 grouped direct-reader candidates, 8,221 resolved direct-read observations (722 indexed), 25,326 unresolved base/provenance events, 353 unresolved indices, 17,609 known non-ROM high-memory reads excluded from ROM candidates, 12 out-of-window ROM pointers, 245 unsupported CFG transitions and 4,578 unknown transitions. These counts are bounded evidence, not a whole-image completeness claim.

**Published and read back:**
- `EVIDENCE/SH7058_DIRECT_READER_QASHQAI_PILOT_V1.md` — blob `d13d56486a692f3810707dbac3f4aa535f5fd761`.
- `EVIDENCE/SH7058_DIRECT_READER_QASHQAI_PILOT_V1.json` — blob `631a79110d8de50e899324a0d8fce28ce666c38e`.
- Actions artifact `16633553377`, SHA-256 `27a0fd1577091d250a477d42b1bd771401783740c372bcd510d6e1e01c221074`; full direct-reader discovery and both unified catalogues fetched from the artifact and inspected.
- EL19A WO70090 audit pins: object TSV Git blob SHA-1 `1b14867232f4479c3318b7f923ed117eed1513de`; paths TSV Git blob SHA-1 `b1ccf6e2cb6b2f2fe0ac746bae00678474777cd8`; target and Stage-16 LST SHA-256s remain pinned. Twelve audited objects and eleven reader paths were imported; no fresh EL19A reader census was performed.

**Protection:** no ROM, LST, A2L, calibration XML/V22, Findings, workbook or tune values changed. WO90258, WO90270, WO90232, WO90262 and other active target-reader/consumer scopes were not modified. No physical semantics, scaling, axes or donor claims were promoted.

**Next:** Stage 3 is `CONTROL/WO90283.md` (OPEN) — per-ROM boundary evidence and normalized address maps. Stage 4 query/branch/consumer correlation remains the later successor.


## 2026-12-12 checkpoint — WO90283 per-ROM layout evidence accepted

**Integrator:** ChatGPT — WO90283.  
**Gate:** UNLOCKED. Additive RECORD_ONLY layout evidence; no calibration-definition edits.

**WO90283 — CLOSED, BOUNDED COMPLETE.** The standalone per-ROM layout provider and three-image audit passed tests and live acceptance in workflow `49015286288` (SUCCESS). Audited decoded images:
- EL19A: 1 MiB, SH705822N / 8CMCKRN5, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Qashqai: 2 MiB, SH705828N / 1TRKH1HN6, SHA-256 `6c8073482993f55cb9821b94be08b95cd8d2a53243db79c018ced6b61f8448d2`.
- 14ME6B reference: 1 MiB, SH705828N / 2XHK1Q4DP, SHA-256 `059508601a8c259535446df0e3cc6a0e76676576099ff72e898bab91d5e26354`.

All images report valid cal16 coverage `[0x08202,0x20000)` and main16 coverage from `0x20002` to the decoded end. The Qashqai supplied reference envelope `[0x08200,0x19260)` remains user-supplied/not independently re-derived; a byte-observed 0xFF run starts at `0x19260`; checksum coverage continues to `0x20000` and is not equated with calibration-object coverage. The legacy helper window `[0x04000,0x20000)` is recorded as heuristic only.

**Address mapping:** ZIP container-to-member offsets remain unresolved; selected member-to-decoded identity is hash/size proven; EL19A raw-file-to-decoded identity is hash/size proven; ROM-EA to decoded-offset relations are point references only. No single calibration boundary or global ROM-EA mapping was selected.

**Published/read back:**
- `EVIDENCE/SH7058_PER_ROM_LAYOUT_AUDIT_V1.md` — blob `f288b9f345221933a08c5d5fb089c1fc162a6209`.
- `EVIDENCE/SH7058_PER_ROM_LAYOUT_AUDIT_V1.json` — blob `a14ac44aaf715543209195ca7f53ce15a612aa00`.
- Artifact `16634381563`, SHA-256 `63afb94324e1f1db0e591d7669fbe76ac509be1e28adbe6c5d333daf3bdce5d3`; all five artifacts fetched and inspected. Evidence JSON SHA-256 `bf68ef4f0f0b1dac93ee3d76e204b94f3bb32b6907294110cd6fedd78cc42657`; regions TSV SHA-256 `4ae8697ab310fcde95a34ae5d76389846c751c6ddf23cfb459c5b66edf9c426d`; address maps TSV SHA-256 `efc469763ed60784354de12606c6eec4634417c14ef88b91ee6c9f83061fa083`.

**Protection:** no ROM, LST, A2L, calibration XML/V22, Findings, workbook or tune values changed. WO90232, WO90258, WO90262 and WO90270 were not edited. No physical semantics, scaling, axes or donor claims were promoted.

**Next:** Stage 4 is OPEN as `CONTROL/WO90284.md` — contextual query, selector/branch and downstream-consumer correlation, followed by A2L/cross-ROM corroboration. It must consume existing active-WO outputs read-only and not duplicate EL19A Population-A discovery.


## 2026-12-12 CHECKPOINT — WO90284 Stage 4 contextual graph (bounded local rebuild)

**WO90284 remains IN_PROGRESS.** A deterministic Stage-4 graph rebuild was validated locally: 102,560 nodes / 95,744 edges / zero validation errors; focused graph tests passed 13/13. EL19A now has seven exact helper-call context rows matched to its 1,074 CFG observations, fourteen query-source links, three branch/gate links and six first-consumer links. The remaining 1,067 EL19A helper events have no exact row in this supplied matrix only; no global absence is claimed.

The exact matrix inputs reuse the closed WO70079 map-consumer/query registers plus the existing WO90232 AEE4C target context. MCT-02 remains an unresolved downstream-consumer boundary, not a fabricated consumer edge. EL19A direct-reader population remains a reuse of the 12-object/11-path audit and four supplemental records; no new direct-reader census was run. Qashqai direct-reader observations retain 8,221 resolved / 25,326 unresolved; no Qashqai query/consumer context was supplied. 14ME6B direct-reader coverage remains NOT_REQUESTED.

Checkpoint report: `EVIDENCE/SH7058_CONTEXT_GRAPH_STAGE4_CHECKPOINT_V1.md`. Implementation/matrices/output bundle are available as a local review package but have not yet been integrated as repository files or main-workflow validated. V6 raw A2L parsing into this graph remains outstanding; the V6 A2L/HEX pairing is external to all three Stage-4 image targets. No calibration definitions, ROM/LST/A2L/XML, Findings or workbook were edited.

**Package correction:** the updated local review package SHA-256 is `73b7e14c6608097fb2080240b0d90a2ba38aabf524b7a6ed67923b69c3aea84c`. Focused graph tests pass 13/13 and the two matrix TSVs regenerate byte-for-byte. The graph source/outputs remain a local review bundle; no claim of main-branch workflow execution is made.


## 2026-12-12 ADDENDUM — WO90284 V6 A2L source-local subgraph CI

**WO90284 remains IN_PROGRESS.** The source-local V6 A2L adapter, focused tests and dedicated workflow are now committed to main. Workflow [49029726834](https://github.com/ihatealladvertising/EL19A-/actions/runs/49029726834) completed SUCCESS: Python compilation passed, focused tests passed **7/7**, pinned V6 A2L/HEX parsing passed, and the donor graph artifact uploaded/read back.

Evidence: `EVIDENCE/SH7058_CONTEXT_GRAPH_STAGE4_V6_A2L_SOURCE_LOCAL_V1.md`. Artifact ID `16639873848`; ZIP SHA-256 `84cd64d1509b6e6b211b05dc3fce2163ff722b9e2dfaefb0281e3db8f97f2133`.

The adapter reuses the canonical relational A2L parser, with source-local whitespace-tolerant handling for the A2L's `/end  RECORD_LAYOUT` variants. It emits **23,435 nodes / 55,062 edges**, preserving 21,635 symbols, 564 AXIS_DESCR, 849 COMPU_METHOD, all eight RECORD_LAYOUTs and 366 FUNCTION records. The V6 A2L/HEX pair is the user-confirmed WO65212 donor pair, with prior 4,614/4,614 extent validation recorded there. The V6 source remains explicitly **UNPAIRED** to EL19A, Qashqai and 14ME6B; every adapter node/edge is donor evidence with `is_target_proof=false`. Manifest explicitly states `stage4_graph_imported=false`.

This is a bounded partial integration only. At the time this entry was first written, the Stage 4 archive had not been found in the checked conversation/Library/repository snapshot; that retrieval finding is superseded by the archive-recovery addendum below. The 102,560-node / 95,744-edge Stage 4 graph remains the prior supplied local checkpoint; it has not been re-integrated or validated by this V6 A2L workflow. MCT-02 and the stated Qashqai/14ME6B context limits remain unchanged. No calibration, ROM, LST, Findings or workbook content was changed.


## 2026-12-12 ADDENDUM — WO90284 corrected Stage 4 review archive recovered

The earlier addendum saying the original Stage 4 bundle was unavailable in the repository is superseded. The user supplied the repository-root archive link; the exact file is now confirmed on `main`:

- `SH7058_Context_Graph_Stage4_Checkpoint_V1.zip`
- Upload commit `aef7e08c4aa1e11641e5d18cb40353ab18537e8e` (2026-12-12 22:41:59 UTC).
- Git blob SHA-1 `c958270cc26dcf335cb8cb9801d5d3da0a6368ba`; 20,371,897 bytes.
- Independently verified SHA-256 `73b7e14c6608097fb2080240b0d90a2ba38aabf524b7a6ed67923b69c3aea84c`, exactly matching the corrected ZIP hash pinned in WO90284.
- ZIP central directory valid with 17 members under `stage4_rebuild_context_v2/`, including graph/matrix builders, tests, matrices and generated graph outputs.

This is durable archive storage, not yet independent-file extraction, repository source integration, or a new end-to-end main-branch workflow run. The 102,560-node / 95,744-edge Stage 4 checkpoint and MCT-02 unresolved boundary remain as previously reported. WO90284 remains IN_PROGRESS; V6 A2L source-local partial integration is unchanged. No ROM/LST/A2L/calibration XML/Findings/workbook/tune values changed.

## 2026-12-13 — WO90271 bounded 2×2 payload-matrix reconciliation

**Integrator:** ChatGPT — WO90271 / existing four-image Twin Matrix evidence reconciliation.

**Purpose:** LOCKED — one bounded RECORD_ONLY increment using the already checked-in V22 raw-axis/Twin Matrix register and cross-ROM payload-contract table. The new CFG/direct-reader/query-sink exports named in the current task are not present at their specified paths on `main` or in the available Library, so this increment is limited to facts reproducible from existing checked-in evidence. No raw ROM disassembly.

**Authorized paths:** `CONTROL/INTEGRATION_STATUS.md` (lock/release record only), `CONTROL/WO90271.md`, and `EVIDENCE/EL19A_MR18_MR20_SIGNAL_PATH_ATLAS_V1.md`. No child-WO, register-TSV, ROM, LST, A2L, XML/V22, Findings, scanner/tool or calibration path is authorized in this increment.

**Lock acquired:** refreshed `main` at `92971371e0f133370be7f8ab99cbccfcd9617274`; prior publication state is UNLOCKED and no later LOCKED entry is present. Only the three paths above may be changed; both technical artifacts will be read back before release.

**State:** LOCKED

## 2026-12-13 — WO90271 bounded 2×2 payload-matrix reconciliation released

**Integrator:** ChatGPT — WO90271 / existing four-image Twin Matrix evidence reconciliation.

**Purpose:** UNLOCKED — the RECORD_ONLY payload-level matrix checkpoint is published and remotely read back. `CONTROL/WO90271.md` blob `44b3df01c7cf03515085b9be02e7c379630f0e0d` and `EVIDENCE/EL19A_MR18_MR20_SIGNAL_PATH_ATLAS_V1.md` blob `be2c2ad3c12c2ee57cba1d6fde498b7a4f297f21` both include the new checkpoint; WO90271 metadata/body remain IN_PROGRESS. The commit changed only those two technical paths. Child WOs and their signal-path ledgers were not modified.

**Readback:** main commit `6c57e23ee0f98d94b0fc297013cf8aaa07706013`; the new sections, the 84/99 and 45/99 counts, all 15 differing records and the 292-row class total were verified from the remote files. The gate is released; semantic matrix and per-image CFG/query/consumer joins remain open.

**Lock released:** 2026-12-13 — both authorized technical artifacts fetched back after publication; no unrelated path was changed by this increment.

**State:** UNLOCKED


## 2026-12-13 — WO90278 bounded DAD6 / selector-indexed ranking follow-up

**Integrator:** ChatGPT — WO90278, following Gemini's lead.

**Purpose:** LOCKED — one additive RECORD_ONLY increment reconciling the computed `FFFF1BD8` writer at `0x43376`, the `sub_4329A → sub_433B4 → sub_434C4` transform chain, selector/state branches in `sub_436F6`, and the DAD6 byte-selector extent boundary. Target ROM and pinned LST are read-only.

**Authorized paths:** `CONTROL/INTEGRATION_STATUS.md` (lock/release only), `CONTROL/WO90278.md`, and new `EVIDENCE/EL19A_WO90278_DAD6_SELECTOR_AND_1BD8_RANKING_FOLLOWUP_V1.md`. No ROM/LST/A2L/XML/workbook/Findings/tool/index/archive or other WO files are authorized.

**Lock acquired:** refreshed `main` at `28efbb6e165f2f7eaf7d729ddb18505e0c5b7fd9`; prior gate is UNLOCKED and no later LOCKED entry is present. Technical scope is one additive evidence note and a matching WO90278 checkpoint. Both technical artifacts must be fetched back before release.

**State:** LOCKED


## 2026-12-13 — WO90278 DAD6 selector / ranking follow-up released

**Integrator:** ChatGPT — WO90278, following Gemini's lead.

**Purpose:** UNLOCKED — the bounded RECORD_ONLY follow-up is committed and remotely read back. The technical integration commit `932fe588846bf045153a5d50a3f3e1532649c7f5` changed exactly two authorized paths: `CONTROL/WO90278.md` and `EVIDENCE/EL19A_WO90278_DAD6_SELECTOR_AND_1BD8_RANKING_FOLLOWUP_V1.md`. The report's selector branch-polarity correction was published in companion commit `6c49f72469c3348b3fbecaba3d43b6c19d43e85e`, which changed only the evidence report. WO90278 YAML/body remain **IN_PROGRESS**.

**Readback:** main `6c49f72469c3348b3fbecaba3d43b6c19d43e85e`; WO90278 blob `ed2171c6ea1428d76a2c8aa85b5ccb87523657d0`; follow-up report blob `18bc9e7be09114740d28ffe4bcc231e4ab20409b`. Verified the computed `0x43376` store, top-three ranking description, corrected `0x27562` selector gating, `0x21102 → FFFF85DE` correction, DAD6 hold and IN_PROGRESS lifecycle. No other technical paths changed.

**Lock released:** 2026-12-13 — both technical artifacts fetched back from current main; no ROM/LST/A2L/XML/workbook/Findings/tool files were changed.

**State:** UNLOCKED

## 2026-12-13 — WO90278 selector-writer / DAD6 bank continuation

**Integrator:** ChatGPT — WO90278, following Gemini's selector-producer lead.

**Purpose:** LOCKED — one additive RECORD_ONLY increment reconciling the exact-base FFFF85C4 writer set, the GBR-relative selector staging byte, and the target-side DAD6 row consumer. No ROM/LST/A2L/XML/workbook/Findings/tool changes are authorized or planned.

**Authorized paths:** `CONTROL/INTEGRATION_STATUS.md` (lock/release only), `CONTROL/WO90278.md`, and new `EVIDENCE/EL19A_WO90278_SELECTOR_WRITER_AND_DAD6_BANK_RECONCILIATION_V2.md`.

**Lock acquired:** refreshed `main` at `8c8f7ddab6b0ec942c0cce57d2f6fb9c3fd33054`; prior gate was UNLOCKED. Technical scope is one additive evidence note and a matching WO90278 checkpoint. The selector's first-use seed remains explicitly unresolved; no maximum-selector claim will be promoted without that join.

**State:** LOCKED

## 2026-12-13 — WO90278 selector-writer / DAD6 bank continuation released

**Integrator:** ChatGPT — WO90278, following Gemini's selector-producer lead.

**Purpose:** UNLOCKED — the additive RECORD_ONLY selector-writer and DAD6 consumer reconciliation is committed and remotely read back. Technical commit `11033ac98a352ceb7b2d5f058e200363def30755` changed exactly two authorized paths: `CONTROL/WO90278.md` and `EVIDENCE/EL19A_WO90278_SELECTOR_WRITER_AND_DAD6_BANK_RECONCILIATION_V2.md`.

**Readback:** WO90278 blob `87abf7cbd9cdc1024b46751ac5c04f3917c57a60`; V2 evidence blob `ffc214b0a1b476b16400322b755d949d49621e7e`. Verified the three exact-base FFFF85C4 writers, the `GBR=FFFF1054 → FFFF1146` staging-byte mapping, the bounded/feedback producer split, selector-zero row consumption at `0x0DAB6`, and the unresolved first-use seed. WO90278 remains IN_PROGRESS / RECORD_ONLY; no maximum selector or physical semantics were promoted.

**Concurrent main update preserved:** commit `ee50980d3eb8145652e99ed3a3a55d41fabb229d` (hash-pinned SH705x cross-ROM machine exports) arrived after lock acquisition. It did not overlap the two WO90278 technical paths and was preserved as the parent of the technical commit.

**Lock released:** 2026-12-13 — both technical artifacts fetched back from current main; no ROM/LST/A2L/XML/workbook/Findings/tool files were changed.

**State:** UNLOCKED

## 2026-12-13 — WO90278 selector-zero caller-gate / startup-order correction

**Integrator:** ChatGPT — WO90278, following Gemini's selector-state lead.

**Purpose:** LOCKED — additive RECORD_ONLY correction to V2's selector-zero consumer conclusion, plus bounded tracing of the ATU02 status counter and early ATU0 startup order. No ROM/LST/A2L/XML/workbook/Findings/tool source changes are authorized.

**Authorized paths:** `CONTROL/INTEGRATION_STATUS.md` (lock/release only), `CONTROL/WO90278.md`, and new `EVIDENCE/EL19A_WO90278_SELECTOR_ZERO_GATE_AND_STARTUP_ORDER_V3.md`.

**Lock acquired:** refreshed `main` at `db65061d7e308ecbcf072b9c7855ff1b5a94d42e`; prior gate was UNLOCKED. V3 will explicitly supersede the V2 claim that selector-zero row DAB6 is consumed by the DAD6 reader. First-use RAM state remains unresolved.

**State:** LOCKED

## 2026-12-13 — WO90278 selector-zero / startup-order correction released

**Integrator:** ChatGPT — WO90278, following Gemini's selector-state lead.

**Purpose:** UNLOCKED — V3 correction committed and remotely read back. Technical commit `380cf27729a4e942ea3cc768527603f72d488a23` changed exactly two authorized paths: `CONTROL/WO90278.md` and `EVIDENCE/EL19A_WO90278_SELECTOR_ZERO_GATE_AND_STARTUP_ORDER_V3.md`.

**Readback:** WO90278 blob `e5d3ae1490798616a31d2b79a316cc6e4ef152d9`; V3 evidence blob `7be96e68ee13795ec0ae3e3c07395dce014e571b`. V3 withdraws the V2 selector-zero-consumption claim, records the caller guard and four active DAD6 rows (selectors 1–4), traces the status-10/status-11 distinction, and records the early ATU0 setup before the later RAM fill. First-use RAM and selector maximum remain unresolved; no physical semantics promoted.

**Concurrent main update preserved:** commit `afeacc52e348bec685163350e41322b53b52e07e` added SH7058 cross-ROM scan exports after lock acquisition. It did not overlap WO90278 paths and was preserved as the technical commit's parent.

**Lock released:** 2026-12-13 — both technical artifacts fetched back from current main; no ROM/LST/A2L/XML/workbook/Findings/tool files changed.

**State:** UNLOCKED


## 2026-12-13 — WO90278 conditional F2 zero-fill / ROM-index boundary (V4)

**Integrator:** ChatGPT — WO90278, following Gemini's selector-state lead.

**Purpose:** LOCKED — one bounded RECORD_ONLY addition recording the conditional sub_2C634 RAM-clear path, correcting its branch polarity, and testing the unchecked 0x268CA ROM index against the pinned target bytes. No general startup/SCI diagnostic expansion is included.

**Authorized paths:** CONTROL/INTEGRATION_STATUS.md (lock/release only), CONTROL/WO90278.md, and new EVIDENCE/EL19A_WO90278_CONDITIONAL_F2_ZERO_FILL_AND_ROM_INDEX_BOUNDARY_V4.md. No ROM, LST, A2L, calibration XML, workbook, Findings, tool, archive, or other WO paths are authorized.

**Lock acquired:** refreshed main at 204010f53513e938eed4859077da6fcb31be5622; preceding gate was UNLOCKED. The technical result will be read back before release.

**State:** LOCKED

## 2026-12-13 — WO90278 conditional F2 zero-fill / ROM-index boundary released

**Purpose:** UNLOCKED — the additive V4 RECORD_ONLY note and matching WO90278 checkpoint are committed and remotely read back. Technical changes were limited to CONTROL/WO90278.md and EVIDENCE/EL19A_WO90278_CONDITIONAL_F2_ZERO_FILL_AND_ROM_INDEX_BOUNDARY_V4.md. WO90278 remains IN_PROGRESS / RECORD_ONLY; no global selector maximum is promoted.

**Readback:** Report and WO blobs were fetched from current main and checked for the command-gate polarity, exact zero-fill ranges, ROM index examples, and the retained V3 status-10/status-11 and selector-1–4 conclusions. No ROM/LST/A2L/XML/workbook/Findings/tool file changed.

**Lock released:** 2026-12-13 — both authorized technical artifacts fetched back from current main; no unrelated path was changed.

**State:** UNLOCKED


## 2026-12-13 — WO90278 ATU31 wait-bit address correction (V5)

**Integrator:** ChatGPT — WO90278, following Gemini's first-use selector/handshake discriminator.

**Purpose:** LOCKED — bounded RECORD_ONLY correction of the V3 wait-bit address using the pinned LST effective-address arithmetic and target-ROM opcode bytes. No expanded startup/SCI investigation is included.

**Authorized paths:** CONTROL/INTEGRATION_STATUS.md (lock/release only), CONTROL/WO90278.md, and new EVIDENCE/EL19A_WO90278_ATU31_HANDSHAKE_FLAG_ADDRESS_CORRECTION_V5.md. No other paths are authorized.

**Lock acquired:** refreshed main at cff038b2fbfdde682c1b11e82dabed300fd21bc2; preceding gate was UNLOCKED. Read back all technical artifacts before release.

**State:** LOCKED


## 2026-12-13 — WO90278 ATU31 wait-bit address correction released

**Purpose:** UNLOCKED — V5 additive correction committed and remotely read back. Technical changes were limited to CONTROL/WO90278.md and EVIDENCE/EL19A_WO90278_ATU31_HANDSHAKE_FLAG_ADDRESS_CORRECTION_V5.md. WO90278 remains IN_PROGRESS / RECORD_ONLY.

**Readback:** The report and WO were fetched from current main; verified the FFFF8634+0x0D = FFFF8641 address equation, the INT_ATU31 counter==10 conditional bit-0 set at 0x2048E, the INT_TRAPA62 bit-0 poll at 0x25098–0x2509C, and the retained first-event uncertainty. No ROM/LST/A2L/XML/workbook/Findings/tool path changed.

**Lock released:** 2026-12-13 — both authorized technical artifacts fetched from current main; no unrelated path changed.

**State:** UNLOCKED

## 2026-12-13 — WO90278 ATU31 counter first-use / startup-arm reconciliation (V6)

**Purpose:** LOCKED — bounded RECORD_ONLY continuation from V5. Trace only the exact INT_TRAPA62 → ATU-II setup → FFFF8641.bit0 wait and the FFFFB61C+0x0E counter's initialization coverage. This is directly blocking the outstanding first-use selector/handshake conclusion; no broad SCI/parser or unrelated reset sweep.

**Authorized paths:** CONTROL/INTEGRATION_STATUS.md (lock/release only), CONTROL/WO90278.md, and new EVIDENCE/EL19A_WO90278_ATU31_COUNTER_FIRST_USE_AND_STARTUP_ARM_V6.md.

**Lock acquired:** refreshed main at `891d6eab62b9edcd47a23b28d8b67d4f0cf80945`; prior gate was UNLOCKED. WO90278 remains IN_PROGRESS / RECORD_ONLY. No ROM/LST/A2L/XML/workbook/Findings/tool modifications.

**State:** LOCKED

## 2026-12-13 — WO90278 ATU31 counter first-use / startup-arm V6 released

**Purpose:** UNLOCKED — additive V6 RECORD_ONLY report and WO checkpoint committed and remotely read back. Technical commit `7648da35dc366abd1cd50704ef2c80911f54ab94` changed exactly two authorized paths: `CONTROL/WO90278.md` and `EVIDENCE/EL19A_WO90278_ATU31_COUNTER_FIRST_USE_AND_STARTUP_ARM_V6.md`.

**Readback:** WO blob `da396c6076758f32da9cdfc0aa1729eb16c47e3a`; V6 report blob `e78aa192115702421c89c612fa405115a6819f50`. Verified the ATU-II/ATU0 setup-before-wait chain, raw opcode checks, FFFFB62A equation, three corrected-xref accesses (one read/two handler writes), the distinct FFFFB618 adjacent-field writes, and the retained first-use uncertainty. WO90278 remains IN_PROGRESS / RECORD_ONLY; no selector maximum or physical semantics promoted.

**Concurrent main update preserved:** commit `ebf3934818faa5cb0fd7938a7b7948ce74878482` updated the SH7058 cross-ROM scan export manifest and reconciliation summaries after lock acquisition. It was preserved as the parent of the V6 technical commit; no overlapping WO90278 paths were changed.

**Lock released:** 2026-12-13 — both technical artifacts fetched from current main and checked before release. No ROM/LST/A2L/XML/workbook/Findings/tool path changed.

**State:** UNLOCKED

## 2026-12-13 — WO90278 reset-vector / dual-path startup correction (V7)

**Purpose:** LOCKED — bounded RECORD_ONLY correction to the alternate-reset address and the V6 assumption about TRAPA return versus the normal initialization branch. Scope is limited to IVT2/vector dispatch, `Poweron_Reset` branch conditions, `alt_Poweron_Reset`, and the existing timer/counter startup path.

**Authorized paths:** CONTROL/INTEGRATION_STATUS.md (lock/release only), CONTROL/WO90278.md, and new EVIDENCE/EL19A_WO90278_RESET_VECTOR_AND_DUAL_PATH_STARTUP_CORRECTION_V7.md.

**Lock acquired:** refreshed main at `0aad87366e299458743683b694bb73fddfdf96b5`; prior gate was UNLOCKED. WO90278 remains IN_PROGRESS / RECORD_ONLY. No ROM/LST/A2L/XML/workbook/Findings/tool changes.

**State:** LOCKED

## 2026-12-13 — WO90278 reset-vector / dual-path startup V7 released

**Purpose:** UNLOCKED — V7 additive RECORD_ONLY correction and matching WO checkpoint committed and remotely read back. Technical commit `87630eff39e34bfabae3e77ae4c799f5c5a2937d` changed exactly two authorized paths: `CONTROL/WO90278.md` and `EVIDENCE/EL19A_WO90278_RESET_VECTOR_AND_DUAL_PATH_STARTUP_CORRECTION_V7.md`.

**Readback:** WO blob `41c20864a60fe46859e5955cf8b60f6953c93ce1`; V7 report blob `4b9dff8ce95ce3942e83323f8ac8a7bfdd701f88`. Verified the corrected `0x21A9C` vector target, TRAPA #0x3E vector at `0x201FC`, alternate handler jump to `0x25004`, Poweron_Reset's conditional branch to `sub_2AA4`, and the distinction between Path A fill and Path B no-fill. V6's post-TRAPA-return assumption is explicitly withdrawn. WO90278 remains IN_PROGRESS / RECORD_ONLY.

**Concurrent main update preserved:** commit `e18b38519cd8d91ace1b75d2b157595691ac8fa6` updated the SH7058 cross-ROM scan export manifest and reconciliation summaries after lock acquisition. It was preserved as the parent of the V7 technical commit; no overlapping WO90278 paths were changed.

**Lock released:** 2026-12-13 — both technical artifacts fetched from current main and checked before release. No ROM/LST/A2L/XML/workbook/Findings/tool path changed.

**State:** UNLOCKED

## 2026-12-13 — WO90278 normal-path interrupt mask / F2 seed reconciliation (V8)

**Purpose:** LOCKED — bounded RECORD_ONLY continuation. Resolve Path A pre-fill interrupt delivery and the FFFF1101 → 13C1E → F2/C4 seed dependency, plus exact F2/selector consumer bounds. No broad startup, SCI, or parser expansion.

**Authorized paths:** CONTROL/INTEGRATION_STATUS.md (lock/release only), CONTROL/WO90278.md, and new EVIDENCE/EL19A_WO90278_NORMAL_PATH_MASK_AND_F2_SEED_CHAIN_V8.md.

**Lock acquired:** refreshed main at `c6088fd15e46d1ec998c7f9f06a31b7be4515df7`; prior gate was UNLOCKED. WO90278 remains IN_PROGRESS / RECORD_ONLY. No ROM/LST/A2L/XML/workbook/Findings/tool changes.

**State:** LOCKED

## 2026-12-13 — WO90278 normal-path mask / F2 seed V8 released

**Purpose:** UNLOCKED — V8 additive RECORD_ONLY report and WO checkpoint committed and remotely read back. Technical commit `dda165dafe6acb89df27c033572fdd00ceec6326` changed exactly two authorized paths: `CONTROL/WO90278.md` and `EVIDENCE/EL19A_WO90278_NORMAL_PATH_MASK_AND_F2_SEED_CHAIN_V8.md`.

**Readback:** WO blob `a7021d34de2a6f38f328add9735af993bdf7209a`; V8 report blob `e39a63d028fb4856f237ea3179a411c76149112c`. Verified Path A reset-mask ordering and post-fill RAM values; the first ATU02 reset of FFFF1132; FFFF1101's ten handler-only xref accesses; ATU12's bounded F2/C4 seed from `0x13C1E`; and the still-unresolved order between that seed and the ATU02 status-0B F2 consumer. No maximum selector or physical semantics promoted.

**Lock released:** 2026-12-13 — both technical artifacts fetched from current main and checked before release. No ROM/LST/A2L/XML/workbook/Findings/tool path changed.

**State:** UNLOCKED

## 2026-12-13 — WO90278 extended selector-map / populated-bank reconciliation (V9)

**Purpose:** LOCKED — bounded RECORD_ONLY continuation. Reconcile the full contiguous 13C1E/13C23 map span, every F2 writer/consumer, the selector-8 output, and the actual populated versus erased DAD6 row slots. No physical semantics or XML promotion.

**Authorized paths:** CONTROL/INTEGRATION_STATUS.md (lock/release only), CONTROL/WO90278.md, and new EVIDENCE/EL19A_WO90278_EXTENDED_SELECTOR_MAP_AND_DAD6_POPULATED_BANK_V9.md.

**Lock acquired:** refreshed main at `3a46086c18a2afcc944a8a59cea21053d6c18027`; prior gate was UNLOCKED. WO90278 remains IN_PROGRESS / RECORD_ONLY. No ROM/LST/A2L/XML/workbook/Findings/tool changes.

**State:** LOCKED

## 2026-12-13 — WO90278 extended selector map / 256-slot bank V9 released

**Purpose:** UNLOCKED — V9 additive RECORD_ONLY report and WO checkpoint committed and remotely read back. Technical commit `31044e39b946ddb6c951e231ee35c2ecc5659070` changed exactly two authorized paths: `CONTROL/WO90278.md` and `EVIDENCE/EL19A_WO90278_EXTENDED_SELECTOR_MAP_AND_DAD6_256_SLOT_BANK_V9.md`.

**Readback:** WO blob `faabd97893b2db165244c84ea606c5a9eba12009`; V9 report blob `0a12b3c4bb742c358b0dd54329401cd7bbf4c03a`. Verified the 256-slot / 8 KiB row bank, four 256-byte map windows and their 25-value output set (max 255), ROM row occupancy counts, and the Path A first-status-7 seed closure. Path B first-use state remains unresolved; no physical semantics promoted.

**Concurrent main updates preserved:** the SH7058 cross-ROM scan export updates present on current main were retained as the parent; no overlapping WO90278 technical paths were changed.

**Lock released:** 2026-12-13 — both technical artifacts fetched from current main and checked before release. No ROM/LST/A2L/XML/workbook/Findings/tool path changed.

**State:** UNLOCKED


## 2026-12-13 — WO90278 target reset-path / ATU31 IPRF dependency V10

**Purpose:** UNLOCKED — additive RECORD_ONLY V10 report and WO checkpoint published and remotely read back. Technical commits: report `2347d43c9c11de994556043b117afdbd3c2fd385`; WO update `e3ee2fead2540f9be8892fba649a74cfd7a161e3`.

**Readback:** V10 report blob `072f80c68a15c693f9f1c5e9a64350d9c3a387d0`; WO90278 blob `9e0ac16c9f4c73012d8fcb0c738de18036af6892`. The target signature bytes `01 FF FF FF 4E 48 55 F9` at `0xFFF80` select Path B under the V7 branch equations. V10 also records the ATU31/IMI3A IPRF[15:12] dependency: current target-side IPR setup evidence configures IPRC/IPRD but does not establish a nonzero IPRF assignment. Loader/boot-state handoff remains the next bounded discriminator.

No ROM/LST/A2L/XML/workbook/Findings/tool path changed. WO90278 remains IN_PROGRESS / RECORD_ONLY.

**State:** UNLOCKED


## 2026-12-13 — WO90278 V11 reset-path correction

**Purpose:** additive correction published and readback pending. V11 explicitly withdraws V10's claim that the static `0xFFF84` signature match alone selects Path B. `Poweron_Reset` tests a computed reset-state byte first; two earlier conditions branch directly to Path A. The stored signature and `0xFFF80` values do not establish the live computed byte or runtime path. Path A/Path B selection remains unresolved pending runtime state or branch evidence. The V10 ATU31/IPRF dependency is conditional on Path B being entered.

**Technical commit:** `0fa0489c1abe5dadf6176f2e5e2b9aa1def76d09`; WO checkpoint commit: `313c34a901f09cb91f65269c1431270a4568222a`.

No ROM/LST/A2L/XML/workbook/Findings/tool path changed. WO90278 remains IN_PROGRESS / RECORD_ONLY.

**State:** UNLOCKED


## 2026-12-13 — WO90278 V12 computed reset-state byte / Path B confirmed

**Purpose:** additive RECORD_ONLY V12 report and WO checkpoint published. V12 evaluates the reset-state byte from the pinned target ROM rather than treating it as an unknown live value: `U8[0x8080]=0xEE`, `U8[0x8000]=0xFF`, giving `(0xEE | 0xF0) & 0xFF = 0xFE`. The `0xFF` equality branch is false, the `0xF0` lower-bound branch is not taken, and the matching `0xFFF84` signature takes the TRAPA route. **Path B is confirmed for the pinned target ROM.** This supersedes V11's unresolved path disposition and restores V10's result with a complete derivation.

**Technical commit:** `29dfc9f4bd75944c4472f8c73e55a0a88002101d`; WO checkpoint commit: `0d00d8e7eefcadd5b9fc63fc476482344d3fd64f`.

**Readback:** V12 report and WO checkpoint have been fetched from current main and checked. No ROM/LST/A2L/XML/workbook/Findings/tool path changed. WO90278 remains IN_PROGRESS / RECORD_ONLY.

**State:** UNLOCKED


## 2026-12-13 — WO90278 V13 ATU31 IPRF priority correction

**Purpose:** additive RECORD_ONLY V13 report and WO checkpoint published. Full LST readback of `sub_259C4` shows IPRF at `FFFFED0A` is written with `0x6FFF` from ROM word `0x259FE`; ATU31/IMI3A priority is therefore 6. The setup runs before the Path B wait loop lowers SR IMASK, so ATU31 is eligible in the initial wait window. V10/V12's claim that initial IPRF setup was missing is withdrawn. Remaining first-use blocker is `FFFFB62A` (unknown initial UWORD; handshake at incremented value 10). `sub_31070` remains a separate later full-IPR clear path whose reachability/timing is open.

**Technical commit:** `549c9f2b6de87c53833698e0ddd7f650666af564`; WO checkpoint commit: `5cf20e0640f0d22032a1410331cd83f734a2dea7`.

No ROM/LST/A2L/XML/workbook/Findings/tool path changed. WO90278 remains IN_PROGRESS / RECORD_ONLY.

**State:** UNLOCKED


## 2026-12-13 — WO90278 V14 Path B first-use / post-handshake IPRF-clear reachability

**Purpose:** additive RECORD_ONLY V14 report and WO checkpoint published. V14 confirms the `TST #1` / `BT` wait loop branches while `FFFF8641.bit0` is clear and falls through when ATU31 sets it. The `FFFFB62A` first-use value remains unknown (only ISR read/increment/reset rows in corrected xref). The 122-entry `0x2187C` callback table has no direct pointer to `sub_31070` or its direct caller chain; a separate `0x13AD8` dispatch selects among `0x24BCC`, `0x24E50`, `0x24BD0`, with deeper indirect reachability still open.

**Technical commit:** `7f87f6af8c29425e7808ab6e39b319311b0579d9`; WO checkpoint commit: `4beb25869b5dcc664c1af5bd1f035dfbeec81744`.

No ROM/LST/A2L/XML/workbook/Findings/tool path changed. WO90278 remains IN_PROGRESS / RECORD_ONLY.

**State:** UNLOCKED


## 2026-12-13 — WO90278 V15 post-handshake callback audit

**Purpose:** additive RECORD_ONLY V15 report and WO checkpoint published. Slot 71 `0x31864 → loc_314E0` is closed at direct-call level: its inspected body contains no calls. Slots 35, 78 and 114 were also checked; none directly calls `sub_31070` or its direct caller chain. The separate `0x13AD8` targets `0x24BCC`, `0x24E50`, and `0x24BD0` contain no direct call to the IPRF-clear chain in their inspected entry blocks; deeper helper paths remain an indirect-alias boundary. `FFFFB62A` first-use remains unresolved.

**Technical commit:** `5affe22334f5424a4c69b00fc258bdb75bc7b993`; WO checkpoint commit: `1d5f9ee19ab8784f52c06119a45f3636e52584a0`.

No ROM/LST/A2L/XML/workbook/Findings/tool path changed. WO90278 remains IN_PROGRESS / RECORD_ONLY.

**State:** UNLOCKED


## 2026-12-13 — WO90278 V16 FFFFB62A literal-pointer census

**Purpose:** additive RECORD_ONLY V16 report and WO checkpoint published. Raw big-endian ROM scan found no `0xFFFFB62A` literal; the only `0xFFFFB61C` base literal is at `0x13B20`, consistent with the ISR's base+0x0E access. No literal `0xFFFF8641`, `0xFFFFED0A`, or `0xFFFFED00` occurrences. This supports but does not exceed V6's corrected-xref boundary; computed aliases, DMA/peripheral writes, loader setup and retained RAM remain unresolved. `FFFFB62A` first-use remains unknown.

**Technical commit:** `aea3e72943c1c90a71509a7be13c9ce4b00151af`; WO checkpoint commit: `ad97007f0c26af28a7276d3752bd0a65d1b17671`.

No ROM/LST/A2L/XML/workbook/Findings/tool path changed. WO90278 remains IN_PROGRESS / RECORD_ONLY.

**State:** UNLOCKED


## 2026-12-13 — WO90278 ATU02 status-0B phase / shared-latch provenance (V17)

**Integrator:** ChatGPT — WO90278, following the user-supplied state-byte discriminator.

**Purpose:** LOCKED — bounded RECORD_ONLY reconciliation of FFFF1132 phase progression, FFFF8684.bit7 direct writers, the ATU02 status-0B gate, and the independent F2 producer paths. This increment also corrects the older V3/V8 Path-A branch-polarity description using the pinned listing and SH-2 instruction semantics.

**Authorized paths:** CONTROL/INTEGRATION_STATUS.md (lock/release only), CONTROL/WO90278.md, and new EVIDENCE/EL19A_WO90278_ATU02_STATUS0B_PHASE_AND_SHARED_LATCH_PROVENANCE_V17.md. No other paths are authorized.

**Lock acquired:** refreshed main at 2fcea874cc3f89e06cdf08c975dffa035328599d; preceding gate was UNLOCKED. Technical artifacts will be read back before release.

**State:** LOCKED


## 2026-12-13 — WO90278 ATU02 status-0B phase / shared-latch provenance released

**Purpose:** UNLOCKED — the additive V17 RECORD_ONLY report and WO checkpoint are committed and remotely read back. Technical changes were limited to CONTROL/WO90278.md and EVIDENCE/EL19A_WO90278_ATU02_STATUS0B_PHASE_AND_SHARED_LATCH_PROVENANCE_V17.md. WO90278 remains IN_PROGRESS / RECORD_ONLY.

**Readback:** Verified the 0x25E0E TST/BT-S polarity correction, FFFF1132 phase writes, both direct FFFF8684.bit7 writers, the inverse status-7/status-0B latch gates, the three FFFF1146 writers, and the retained Path-B first-use uncertainty. No ROM/LST/A2L/XML/workbook/Findings/tool path changed.

**Lock released:** 2026-12-13 — both authorized technical artifacts were fetched from current main; no unrelated path was changed.

**State:** UNLOCKED


## 2026-12-13 — WO90278 FFFFB62A computed startup-copy audit V18

**Integrator:** ChatGPT — WO90278, following the bounded first-use writer discriminator.

**Purpose:** LOCKED — additive RECORD_ONLY correction tracing the sub_24EA8 ROM-to-RAM descriptor copy at INT_TRAPA62 callsite 0x25066, deriving the exact FFFFB62A seed from the hash-pinned target bytes, and reconciling its ordering against ATU31 arming/unmask. Also records the known DMAC destination boundary. No ROM/LST/A2L/XML/workbook/Findings/tool source changes are authorized.

**Authorized paths:** CONTROL/INTEGRATION_STATUS.md (lock/release only), CONTROL/WO90278.md, and new EVIDENCE/EL19A_WO90278_FFFFB62A_DESCRIPTOR_COPY_FIRST_USE_CORRECTION_V18.md plus its TSV ledger.

**Lock acquired:** refreshed default branch at 284103d2092b2d2c2d5ad191f5164986ba7d182e; preceding gate was UNLOCKED. The technical update will preserve all historical evidence and explicitly supersede only the older first-use-unknown statements. No protected ROM/calibration payload changes.

**State:** LOCKED


## 2026-12-13 — WO90278 V18 FFFFB62A startup-copy correction released

**Purpose:** UNLOCKED — additive RECORD_ONLY correction published and remotely read back. V18 resolves the pinned Path B first-use seed through `sub_24EA8` at `0x25066`: the descriptor copy maps ROM `0x16CDE..0x16CDF = 00 00` to `FFFFB62A`, before the later ATU31 priority setup and SR IMASK lowering. The resulting first handshake threshold is the tenth ATU31 handler invocation, conditional on no untraced intervening writer.

**Technical artifacts:** `EVIDENCE/EL19A_WO90278_FFFFB62A_DESCRIPTOR_COPY_FIRST_USE_CORRECTION_V18.md` (blob `803b0334bb8e6aa47b3539669d963639b0df5160`); matching TSV ledger (blob `1c856847674f3b4fabce29459b335d93ac4bf44a`); `CONTROL/WO90278.md` (blob `cf1c000101a719d1f66cbe9fc635b81492bc9d6f`).

**Readback:** all three technical artifacts were fetched from current main and checked for the ROM source word, destination offset, Path B call order, tenth-invocation condition, and retained DMA/alias limits. The earlier V6/V7/V13–V16 first-use-unknown disposition is superseded only for this startup-copy result. WO90278 remains IN_PROGRESS / P1 / RECORD_ONLY.

**Publication boundary:** the technical changes were limited to WO90278 and the new V18 Markdown/TSV evidence. No ROM, LST, A2L, calibration XML, workbook, Findings, or tool source was changed. The known DMAC2 destination remains outside the counter block; other computed/hardware aliases are not globally excluded.

**Lock released:** 2026-12-13 — evidence report, ledger, and WO checkpoint remotely read back; no unrelated path was changed.

**State:** UNLOCKED

---

## WO90278 V19 — Path-B descriptor-driven RAM zero-fill and initial ATU phases

**Purpose:** LOCKED — additive RECORD_ONLY continuation. Resolve the four sub_24EA8 descriptor fill/copy entries and determine the post-fill initial state of the ATU02/ATU12 selector-phase bytes; reconcile exact-address xref counts corrected in V19. No ROM/LST/A2L/XML/workbook/Findings/tool source changes are authorized.

**Authorized paths:** CONTROL/INTEGRATION_STATUS.md (lock/release only), CONTROL/WO90278.md, EVIDENCE/EL19A_WO90278_PATH_B_MULTI_SPAN_ZERO_FILL_AND_FIRST_ATU_PHASE_V19.md, and EVIDENCE/EL19A_WO90278_PATH_B_MULTI_SPAN_ZERO_FILL_AND_FIRST_ATU_PHASE_V19.tsv.

**Lock acquired:** refreshed default branch at fadece4bdc919e251765ff67d416750fb7f829d7; preceding gate was UNLOCKED. The update will record the ROM-descriptor fill ranges, startup order, initial ATU02/ATU12 phase transitions, and exact-address xref corrections. Historical V17/V18 reports will remain unchanged and be superseded only where stated.

**State:** LOCKED

---

## WO90278 V19 — Path-B zero-fill / first-phase evidence integrated

**Read-back:** default branch main at d442783e7f6734cd87cddefc78e6842de7392995. Remotely read back WO90278, V19 report, and V19 TSV ledger.

**Read-back blobs:**
- CONTROL/WO90278.md: 9ac3a9d88f6a08dc966e4afca11ec650e9a9732a
- EVIDENCE/EL19A_WO90278_PATH_B_MULTI_SPAN_ZERO_FILL_AND_FIRST_ATU_PHASE_V19.md: d939b43fef51fdf31f55994658ffb6b28f1deabc
- EVIDENCE/EL19A_WO90278_PATH_B_MULTI_SPAN_ZERO_FILL_AND_FIRST_ATU_PHASE_V19.tsv: 4d83e4f83f22b9325f001c30797841f43c0b4624

**Publication boundary:** only the authorized V19 evidence, WO90278 checkpoint, and this integration log were changed. No ROM, LST, A2L, calibration XML, workbook, Findings, or tool source was changed.

**Lock released:** 2026-12-13 — V19 report, TSV ledger, and WO checkpoint remotely read back.

**State:** UNLOCKED


## 2026-12-13 — WO90278 V20 bounded selector-domain closure

**Purpose:** LOCKED — final RECORD_ONLY reconciliation of the Path-B zero-fill state, the two FFFF8684.bit7 producers, and all three FFFF1146 writer classes. Determine whether exact first-writer chronology is necessary to close the bounded selector-domain result. No ROM/LST/A2L/XML/workbook/Findings/tool-source changes are authorized.

**Authorized paths:** CONTROL/INTEGRATION_STATUS.md (lock/release only), CONTROL/WO90278.md, and new EVIDENCE/EL19A_WO90278_PATH_B_SELECTOR_DOMAIN_CLOSURE_V20.md plus its TSV ledger.

**Lock acquired:** refreshed main after V19 readback at d442783e7f6734cd87cddefc78e6842de7392995; preceding gate was UNLOCKED. WO90278 remains IN_PROGRESS / RECORD_ONLY during this final bounded closure. No protected payload changes.

**State:** LOCKED


## 2026-12-13 — WO90278 V20 bounded selector-domain closure released

**Purpose:** UNLOCKED — V20 final bounded closure report and TSV ledger committed; WO90278 metadata/body updated to CLOSED / BOUNDED COMPLETE. The exact chronological first FFFF1146 writer and interrupt cadence remain explicitly unresolved, but Path-B zero initialization and all three writer equations close the observed selector domain at 0–4 without asserting a specific event order.

**Technical commits:** V20 report 903b6ff5dec1f0744733ffb64c548bc36569fe1c; V20 TSV 0f963b2e289229cfa24227cabf90fdb5f5e218a7; WO90278 closure 8485a77d269158a87b19f1e9ce29513fbdc45375.

**Readback:** fetched current-main copies of CONTROL/WO90278.md, V20 Markdown, V20 TSV and this integration record. Readback blobs: WO90278 e0f61867448cbe525b4f78aae45ee551011bd230; V20 report 295e9ce06fce7afd7f64b550660c2e5e8425c61c; V20 TSV 8dc63f4ae89e458a4c645235ace280b33668aa13. WO metadata status and visible lifecycle both read CLOSED / BOUNDED COMPLETE. No ROM/LST/A2L/XML/workbook/Findings/tool-source path changed.

**Lock released:** 2026-12-13 — all authorized technical artifacts remotely read back and checked. No unrelated path changed.

**State:** UNLOCKED


## 2026-12-14 — WO90284 MCT-02 consumer-chain evidence reuse correction

**Purpose:** additive RECORD_ONLY Stage-4 checkpoint correction. The prior MCT-02 unresolved-consumer boundary is superseded using existing target-side evidence from WO90228 V12 and closed WO90255 V1; no new EL19A reader/sink census or trace was run.

**Technical change:** `CONTROL/WO90284.md` now records the chain `0x0A272 → FFFF8567 → FFFF8507 → {FFFF1336, FFFF120A} → sub_44054 → FFFF1D3B`, including the distinct Branch A/Branch B producers, the additional `FFFF120A` writer at `0x625F6`, and the known downstream reads of `FFFF1D3B`. Its physical/control meaning remains unresolved. This is a graph-status correction only; no semantic or actuator claim is promoted.

**Publication boundary:** only `CONTROL/WO90284.md` and this integration record are changed. WO90284 remains IN_PROGRESS. No ROM/LST/A2L/XML/tool/Findings/workbook/tune-value files or other work orders were changed. The gate was UNLOCKED at the pre-publication read.

**State:** UNLOCKED


## 2026-12-14 — WO90284 Qashqai source-local anchors reconciled

**Purpose:** RECORD_ONLY reuse of existing Qashqai Stage-3 and cross-ROM evidence. The Qashqai image identity, direct-reader population, exact 32-byte NTC payload match, ADCR2_B reader PC, and OBD summary anchors are now recorded in WO90284 with source-specific hashes and explicit scope limits.

**Boundary:** this does not supply Qashqai query producers, branch predicates, or downstream consumer paths. In particular, the detailed Loop 1–4 code paths in the cited closure report are EL19A traces and were not transferred to Qashqai. The Stage-4 Qashqai query/gate/consumer matrices remain OPEN. No new scan or code trace was performed.

**Publication:** only `CONTROL/WO90284.md` and this integration record are changed. The gate was UNLOCKED at the pre-publication read (main head `1991aca92f33ea19c4ba253944729185d9021ff8`). WO90284 remains IN_PROGRESS. No ROM/LST/A2L/XML/tool/Findings/workbook/tune-value files or other work orders were changed.

**State:** UNLOCKED


**Post-publication tree audit correction:** the first commit was constructed from an older base tree and unintentionally reverted three unrelated generated cross-ROM manifest/summary files to their prior pinned-commit values. This was detected in the commit diff immediately after publication. The follow-up correction restores those three files exactly to the state on parent `1991aca92f33ea19c4ba253944729185d9021ff8`, while retaining only the two intended WO90284/integration-log updates. No generated payload or evidence interpretation is being changed.

## 2026-12-22 — WO90273 injector / MAF / K V2 checkpoint published

**Purpose:** additive evidence continuation under the existing WO90273 assignment; no work-order lifecycle transition.

**Technical update:** `EVIDENCE/EL19A_INJECTOR_MAF_K_BACKTRACE_V2.md` adds the fuel-path/timer-builder input reconciliation, retains `0x0A552` as a main fuel-compensation candidate rather than global K, and keeps the reported-MAF/ETC branch separate from normal fuel calculation. The exact register-transfer expression at `0x5433E..0x5436A`, physical injector timebase, MAF transfer and global airflow-to-load K remain unresolved.

**Publication:** added the V2 report and appended its checkpoint to `CONTROL/WO90273.md`; WO90273 remains IN_PROGRESS. No ROM/LST/A2L/XML/V22/V23/Findings changes. The pre-publication gate was UNLOCKED.

**State:** UNLOCKED


## 2026-12-23 — WO90273 TP initial-value / fuel-correction reconciliation

**Purpose:** additive RECORD_ONLY checkpoint using the pinned target LST and M4R A2L comparative evidence. No work-order lifecycle transition.

**Technical result:** the target-side equation is now explicit: the 0x10FEA AN27-indexed UWORD result is multiplied by the 0x0A552 UBYTE correction; the fixed-point result feeds FFFF84AC and the four-times/clamped FFFF8496 working word. M4R A2L identifies the corresponding strong structural/function candidate mTTPINT (“TP initial value table”) in the “Pulse width equivalent to cylinder air quantity / TP” function with COMP_0052 = 1/2048 ms. EL19A timer scale/prescaler remains to be independently proven. sub_5425C then combines FFFF8494 with distinct FFFF1C9A and dynamic FFFF1471 operands, generates FFFF1D66 per-channel base and FFFF119C signed delta, then sub_4A784/sub_543CC/sub_28794 feed ATUII DCNT8 scheduling.

**Publication:** added EVIDENCE/EL19A_TP_INITIAL_VALUE_FUEL_CORRECTION_RECONCILIATION_2026-12-23.md; appended checkpoints to CONTROL/WO90273.md and PROJECT_STATE.md. WO90273 remains IN_PROGRESS. The prior shorthand identifying FFFF1C9A as PID-0x44 “lambda” is explicitly qualified: its physical identity/scale are unresolved. 0x0A552 is now target-confirmed as a multiplicative TP correction, not BFS/global K. Physical MAF transfer and global airflow-to-load K remain NOT LOCATED.

**Boundary:** no ROM, LST, A2L, calibration XML, V22/V23, Findings, scanner/tool source or work-order lifecycle change. No new WO created.

**State:** UNLOCKED


---

# 2026-12-23 CHECKPOINT — WO90273 ATUII channel-8 clock and TP-state input boundary

**Execution:** additive target/LST plus Renesas SH7058 hardware-manual reconciliation (RECORD_ONLY). New report: EVIDENCE/EL19A_ATUII_CHANNEL8_CLOCK_AND_TP_STATE_INPUT_RECONCILIATION_2026-12-23.md.

- Target startup writes PSCR1=0x01 (FFFFF404) and TCR8=0x55 (FFFFF668). For channel 8A–H this selects Pφ/2 followed by /32, so f_DCNT=EXTAL/32 and T_tick=32/EXTAL seconds. Actual target EXTAL is not identified.
- The sub_28794 accepted-value branch multiplies the qualified FFFF1276 input by 0x0320, extracts >>8, and adds floor(value×25/8) counts to the current channel-8 down-counter. Conditional time contribution is 100/EXTAL seconds per accepted input unit. This is not a direct conversion of 0x10FEA or proof of final electrical injector-on-time.
- FFFF857A is generated from FFFF1860, FFFF855A, FFFF10BC, and two piecewise curve lookups (0x10AA4/0x10A84); it is the internal X query used by 0x0A552, not the raw ADC sample.
- Selector-4 ADC acquisition reads ADC0 ADDR4 and stores the scaled sample at FFFF17B6. A target dataflow edge from that sample to the FFFF857A producer inputs has not been established. MAF-to-TP remains OPEN / NOT PROVEN; do not label 0x0A552 as MAF transfer/global K.
- WO90273 remains IN_PROGRESS; integration state remains UNLOCKED. No ROM, LST, A2L, calibration XML, V22/V23, Findings, scanner/tool source or WO lifecycle was changed. No new WO created.


---

# 2026-12-23 ADDENDUM — FFFF993E feedback-state source reconciled

The current TP/timer report's section 7 reuses WO90232/WO65098/WO90355 evidence and joins it to the new timer/TP boundary:

- `loc_372CA` writes `FFFF993C/FFFF993E): UWORD `FFFF99AE×4` -> `sub_22FAC` using values `0x0F712), axis `0x10F8A` -> subtract `FFFFB48C` -> nonnegative UWORD clamp.
- `sub_3720E) can select this computed `FFFF993E` state or ROM `0x9362` into `FFFF1860`. The selected word is then one of the inputs to `sub_3723C)'s `FFFF857A) curve-shaped output.
- `FFFF855A) remains RPM-seeded; `FFFF10BC) and `FFFF99AE) physical domains/producers remain unresolved. No proven `FFFF17B6) selector-4 ADC edge into these query terms exists.
- **MAF-to-TP remains OPEN / NOT PROVEN.** Do not label `0x0A552), `0x0F712/0x10F8A), `FFFF993E), `FFFF99AE) or `FFFF10BC) as physical MAF/airflow without the missing upstream source.
- WO90273 remains IN_PROGRESS; gate remains UNLOCKED. No XML/ROM/LST/A2L/calibration change or lifecycle transition.


---

# 2026-12-23 CHECKPOINT — WO90273 unresolved TP-state input writer audit

Added section 8 to EVIDENCE/EL19A_ATUII_CHANNEL8_CLOCK_AND_TP_STATE_INPUT_RECONCILIATION_2026-12-23.md.

- FFFF99AE: one effective executable use, a UWORD read at 0x37378. No direct store to FFFF9916+0x98 found in pinned LST; dynamic +0x98 writes inspected resolve to other bases (including FFFF1054, FFFF34B3 and FFFF34C1).
- FFFF10BC: direct code references at 0x6891C, 0x68D18 and 0x76782 are all reads with GBR=FFFF1054. Other GBR+0x68 writers have different bases.
- sub_2245C call at 0x20F48 copies FFFF9916 -> FFFF9860. Identified sub_21FFC, copy_longwords_by_size, sub_22008 and ADC DMAC2 paths do not target either unresolved cell.
- No proven selector-4 ADC FFFF17B6 edge into FFFF99AE or FFFF10BC. Both remain unresolved runtime inputs; MAF-to-TP remains OPEN / NOT PROVEN. This is a bounded static/copy/DMAC negative, not a global exclusion of indirect writers.
- WO90273 remains IN_PROGRESS; integration state remains UNLOCKED. No ROM/LST/A2L/XML/V22/V23/Findings/tool edits or lifecycle transition; no new WO.


---

# 2026-12-23 CHECKPOINT — WO90273 TP-state input read/write census correction

Published evidence correction: `EVIDENCE/EL19A_ATUII_CHANNEL8_CLOCK_AND_TP_STATE_INPUT_RECONCILIATION_2026-12-23.md` V2 (main commit `20856bb9662533255c728923139ca5cc472f48e6`). This corrects the earlier incomplete read census without changing the work-order or integration state.

- `FFFF99AE`: two confirmed UWORD readers (`0x37378`, `0xBE1E6)); the second performs `abs(0x37 - value)) and compares with `0x0A`. All 35 indexed STORE forms with base `FFFF9916` resolve to other offsets; no static writer is identified by this bounded pass.
- `FFFF10BC`: four confirmed UWORD reads (`0x37272`, `0x6891C`, `0x68D18`, `0x76782`). No static writer at `FFFF1054+0x68` is identified, but 724 unresolved indexed STORE forms through base `FFFF1054` remain open.
- Selector-4 ADC sample `FFFF17B6` still has no proven edge into either input. MAF-to-TP remains OPEN / NOT PROVEN.
- No calibration XML, ROM/LST/A2L, V22/V23, tool source, Findings or WO lifecycle change. `WO90273` remains IN_PROGRESS.

**State:** UNLOCKED


---

# 2026-12-23 CHECKPOINT — WO90273 FFFF1054 indexed-store narrowing V3

V3 of EVIDENCE/EL19A_ATUII_CHANNEL8_CLOCK_AND_TP_STATE_INPUT_RECONCILIATION_2026-12-23.md narrows the FFFF10BC computed-index writer candidates:

- 615/724 indexed STORE forms using base FFFF1054 have locally resolved effective offsets; none is +0x68. 403 distinct offsets are present in that resolved subset.
- 109/724 effective indices remain unresolved; therefore the producer of FFFF10BC stays OPEN, without an absence-of-writer claim.
- FFFF99AE still has two confirmed readers and no resolved writer among the 35 FFFF9916-based indexed stores. FFFF10BC has four confirmed readers including 0x37272 in the TP-state builder.
- No selector-4 ADC FFFF17B6 edge to either unresolved field is proven. MAF-to-TP remains OPEN / NOT PROVEN.

No XML/ROM/LST/A2L/V22/V23/tool/Findings or work-order lifecycle changes. WO90273 remains IN_PROGRESS; integration state remains UNLOCKED.

**State:** UNLOCKED


---

# 2026-12-23 CHECKPOINT — WO90273 FFFF1054 indexed-store pool resolution V4

V4 of EVIDENCE/EL19A_ATUII_CHANNEL8_CLOCK_AND_TP_STATE_INPUT_RECONCILIATION_2026-12-23.md corrects the earlier V3 denominator and closes the exact unresolved indexed STORE pool:

- Of the 615 whole-listing straight-line hits, 527 overlap the WO65118 candidate pool of 724 indexed stores through base FFFF1054; 197 candidate rows remained. All 197 are now resolved (194 straight-line plus 3 branch/delay-slot reconstructions).
- Across all 724 candidates, no effective destination is FFFF1054+0x68 / FFFF10BC. The 3 branch reconstructions write FFFF127E, FFFF1443, and FFFF136B; PC 0x9EEE8 writes FFFF1628.
- FFFF10BC has four confirmed readers; no static writer is identified in this bounded listing census. FFFF99AE has two confirmed readers and no static writer identified in the bounded candidate audit.
- Runtime pointer-copy/parser ingress and external writes are not excluded. No selector-4 ADC FFFF17B6 edge into either field is proven; MAF-to-TP remains OPEN / NOT PROVEN.

No XML/ROM/LST/A2L/V22/V23/tool/Findings or work-order lifecycle change. WO90273 remains IN_PROGRESS; integration state remains UNLOCKED.

**State:** UNLOCKED


---

# 2026-12-23 CHECKPOINT — conditional MAF ADC4 reassessment and injector K separation

Published an additive RECORD_ONLY evidence update under the user's explicit instruction. The integration gate was refreshed from current main and read **UNLOCKED**.

- Updated EVIDENCE/EL19A_MAF_AND_K_MULTIPLIER_RECONNAISSANCE_2026-12-23.md with the conditional F11-45→AN4 assessment, corrected selector-4 acquisition attribution, 0x0FEE0 table mechanics and ETC consumer boundary, the still-unresolved physical output/grid, and the MAF-to-normal-fuel gap.
- Added FND-000086 / REC-000091: earlier categorical MAF rejection is now **OPEN / CONDITIONAL**, not a confirmed MAF promotion. Same-family 2007/2010 MR18DE service material identifies ECM F11-45 as MAF; target PCB continuity from F11-45 to MCU AN4 is still not proven. The ETC target-vs-actual-TPS consumer remains established.
- Corrected the detailed V2 report's current-reading pointer without deleting its historical analysis. The better-supported ADC acquisition is sub_2AA64(selector=4) → ADC0 ADDR4 at FFFFF808 → FFFF17B6 after >>6; the competing sub_253C0 / ADCR2_B attribution is not supported for this selector-4 path.
- Recorded FFFF1C9A as a runtime Q14 operand consumed by sub_5425C, FFFF1471 as the observed Q7-unity auxiliary factor, and 0x0A552 as the strongest main fuel-compensation surface. None is the missing global airflow-to-load K; injector-flow constant and global K remain NOT LOCATED.
- FFFF84A8 / PID 0x10 and the P0101 monitor remain separate from the proven normal-fuel input path. No 0x0FEE0 g/s conversion, physical voltage axis, XML promotion or ROM/calibration edit was made.
- WO90272 and WO90273 remain IN_PROGRESS; no WO was closed, created or reassigned. No protected input, LST, A2L, XML, V22/V23 baseline, workbook, tool or work-order lifecycle file was changed.



---

# 2026-12-23 CHECKPOINT — ADC4 diagnostic bridge, 0x0FEE0 query grid and PID-10 equation

Published an additive evidence / Findings reconciliation. The gate was re-read from current main and remained **UNLOCKED**.

- FND-000086 and REC-000091 now record the direct P0102/P0103 bridge: ADC4-derived U16 FFFF848E is copied into FFFF8484 by the 10-byte FFFF848A → FFFF8480 snapshot; P0102 sub_76448/sub_7652C and P0103 sub_7631A test that same UWORD on opposite low/high sides. Thresholds remain ROM-indirect.
- The 0x0FEE0 effective query grid is closed: q=FFFF184C<<4, table element=floor(FFFF184C/16), breakpoints 0,16,…,1008, terminal saturation at q>=0x3F00.
- The PID-10 calculation is recorded as Q=floor((FFFF1840+FFFF1CD4+FFFF1822)/2), with the observed conditional +1 case, UWORD saturation and zero floor from ROM[0x96A0]. Serializer multiplier byte at 0x8438 is 0x5C. Physical units and direct 0x0FEE0 g/s conversion remain unresolved.
- Corrected EVIDENCE/EL19A_DTC_SIGNAL_ACTUATOR_ENDPOINT_PATHS_V1.tsv so FFFF17B6 is attributed to sub_2AA64(selector 4) / ADC0 ADDR4, not sub_253C0/ADCR2_B. P0101 remains a separate monitor.
- The board bridge ECM F11-45 → PCB net → MCU AN4 remains open; FFFF1820 is only called the ETC feedback/comparison operand; no normal-fuel join or XML promotion is claimed.
- No ROM, LST, A2L, XML, V22/V23 baseline, workbook, scanner/tool or WO lifecycle changed. WO90273 remains IN_PROGRESS; no new WO was created or closed.

**State:** UNLOCKED

# 2026-12-23 CHECKPOINT — MAF 64-point donor-curve comparison (RECORD_ONLY)

Added an additive comparison to the existing FND-000086 / REC-000091 MAF finding:

- Pinned V6 and Juke A2Ls both define `mQTBL` as a 64-point UWORD intake-air-quantity conversion curve with a fixed 0.00–5.04 V axis in 0.08 V increments; ordinate conversion is identity, not g/s.
- Juke A2L↔S19 payload mapping at `0x13984` is verified. The Juke 1TV1B cross-index records Pearson `r=0.999932` against EL19A `0x0FEE0` (shape correlation, not exact payload identity; raw pair calculation is not reproduced). V6 A2L↔HEX pairing remains unverified.
- `0x0FEE0` is now the strongest current MAF-related 64-point conversion/conditioning candidate when combined with the ADC4/P0102/P0103 target path. Target voltage axis/AVref, g/s units, physical F11-45→AN4 bridge, complete source precedence and normal-fueling join remain open.
- Updated FND-000086, REC-000091, the MAF/K reconnaissance report, FINDINGS index and project state. No XML, ROM, LST, A2L, calibration inventory or work-order lifecycle change.
- Integration gate/state marker is not altered by this evidence-only update.



---

# 2026-12-23 CHECKPOINT — WO90228 V31 and 0x0F2DA working-label sync

**Purpose:** Publish the provisional target-side fuel-trim ceiling label and record the bounded hard-rev-cut / ETC separation result. Gate was refreshed from current `main` and read **UNLOCKED** before this ledger update.

- Updated `CALIBRATIONS/EL19A_release1_conservative_v4.xml` at `0x0F2DA`; final XML blob `6c77f34dd19251510ffc6e2cfcd8a44945646e93`; XML update commit `ecea552f59ac11111aafc4eb81d2a09a0ff1c60e`.
- Appended WO90228 Checkpoint V31; final WO blob `dc2e84aff6b33ac73b3ec929a0721a79ea2b442b`; WO update commit `610096e6d861b9c62c1e52c47e834a7ca59212f5`.
- **Readback:** both current-`main` paths fetched after publication. The v4 table retains 16x1 UBYTE/raw Z, query grid 0,16,...,240, and RPM display scaling x25. WO90228 remains `IN_PROGRESS`.
- **Technical boundary:** confirmed hard rev limiter is injector-cut at 6550/6250 RPM. No direct instruction-proven bridge into the separate ETC target-conditioning path was found in this bounded pass. This is not a global negative for a separate ETC overspeed supervisor; WO90228 remains open.

No ROM, LST, A2L, workbook, V22 baseline, tuning values, tools or work-order lifecycle/status were changed. The integration gate remains **UNLOCKED**.

**State:** UNLOCKED

---

# 2026-12-23 CHECKPOINT — cross-workstream evidence sync after WO90228 V31

**Purpose:** Reconcile the additive evidence already published on current `main` since the previous integration-ledger entry. This checkpoint indexes those results; it does not replace their source records or change any work-order lifecycle.

## Ignition correction input — WO90274 / FND-000087 / REC-000092

- The target `0x0A0F2` object is an 8×8 UBYTE lookup. Its query inputs are `U8[FFFF85D1]` and `min(2 × U8[FFFF84A4], 255)`; the returned cell is centered by subtracting `0x80` into signed `FFFF1088`.
- `sub_46E42` combines that signed term with `FFFFB374` and state/mode terms before writing `FFFF1992`. The `FFFFB374` addition is in the `bt/s` delay slot and therefore occurs on both branch outcomes. The optional `FFFF9B22` contribution is on the `FFFF9BC0.bit2=1` fall-through path, subject to its internal guards; bit2 clear branches around it. REC-000092 supersedes the inverted predicate in WO65293 / archived WO65099.
- `FFFF1992` is consumed by `sub_470CC`, staged as `FFFF85CB`, and proceeds through `sub_27720` into the ATU-II timer-scheduling path. This establishes a conditional, bounded timing-state contribution, **not** MBT identity, ignition degrees, dwell units, or a named physical trim strategy. `FFFFB374` has a proven `0x5C`-byte copy source at PC `0x21254` from `FFFFB4A8` (destination span `FFFFB374–FFFFB3CF`); older WO65173 writer/reader xref rows remain unverified pending opcode revalidation.
- Keep `0x0A0F2` provisional and raw. WO90274 remains **IN_PROGRESS**. No XML, ROM, LST, A2L, calibration-byte or tuning-value change was made by this reconciliation.

References: `CONTROL/WO90274.md`, `FINDINGS/records/FND-000087.md`, `FINDINGS/reconciliations/REC-000092.md` (commit `60ac5e58597f9cdba78bec5107f176bf7522f670`).

## V23 throttle / fuel-cut / VVT candidate reconciliation — WO90358

- The curated V23 fuel-cut pair retains the exact selected titles `mEXNFC` at `0x868D` and `mEXNRC` at `0x868E`. The 50 RPM/count display scale remains provisional because the target producer/physical scale for `FFFF85A4` is not closed.
- `0x0F3D6` / `0x0F3DE` remain target-supported RPM-indexed throttle-opening upper-limit schedules, not actuator motor-rate limits. `0x0EE08` / `0x0EE28` remain raw 16-point UBYTE D/N air-quantity candidates; donor `mTNQD1` / `mTNQN1` and NSET0 associations are hypotheses, with selector identity and L/min conversion unresolved.
- `0x0EEDE` remains a single-intake-cam VVT-context lead, not a confirmed cam table. Dual-cam CF48D/CF49A and M4R/EMS3110 behaviors are not transferable proof. No traction-control system is present; no physical ETC H-bridge/PWM/pin endpoint or confirmed APS-to-TVO map was established in this bounded pass.
- WO90358 remains **IN_PROGRESS** with its existing release/acceptance gates outstanding. V22 remains immutable; the V23 edits do not imply full release validation.

Reference: `CONTROL/WO90358.md` and `EVIDENCE/EL19A_THROTTLE_FUELCUT_VVT_INVESTIGATION_2026-12-23.md`.

## Additional evidence-only reconciliations

- **APC / Timer11:** the additive trace separates the `FFFF1146` selector, multiply-written `FFFF1154` Timer11 source, conditional `FFFF133A` mirror and `FFFF1151` one-hot PULS mask. It records the `FFFF8684.bit7` remapping modes, `FFFF8680.bit7` direct/mirror gate, Timer11B `1→4→8→2→1` transition check, and the Timer5 A/B pending-mask split at `FFFF8695.bit7`. Qualified Timer5 handlers schedule Timer11 GR11A/GR11B at the observed `TCNT11+2` offset. Cylinder mapping, chronological first-writer ordering, physical units, external wiring and exact byte/edge attribution remain unresolved. No existing WO was reopened or rewritten.
- **RAM bit-writer audit:** `FFFF9A0D.mask=0x02` has a resolved set predicate and primary conditional clear predicate, plus a separate `0x38276` code-island clear whose reachability is unknown. Its subsystem/name remains unknown. `FFFF35CB.mask=0x20` and `0x40` have identified writers (the latter is in CAN1 TXACK context); no writer for masks `0x02` or `0x04` is established in the resolved set. PC `0x84D9C` writes `FFFF35D3` at base+8, not `FFFF35CB`. Do not promote either byte into the calibration XML.
- **Nistune workshop cross-reference:** the SR20DET training material is recorded as conceptual pattern evidence for TP/K, TP bounds, crank enrichment, MAF transfer, injector latency and feedback/knock families. It is not an EL19A map/address/axis/scaling crosswalk; no donor units or names were imported. Global airflow-to-load K, EL19A MAF transfer units and injector latency remain unresolved.
- **Cross-ROM machine export:** the hash-pinned WO70006 machine-reconciliation export was refreshed to reference the V31 integration snapshot (`dabd57129345d838db00bdafb45480639b637b9f`); the export manifest and summary hashes were updated in commit `7e3252847e49244c5113646b3f907339bea97fc5`.

References: `EVIDENCE/EL19A_APC_PULS_SELECTOR_TIMER11_SEQUENCE_TRACE_2026-12-23.md`, `EVIDENCE/EL19A_RAM_BIT_WRITER_AUDIT_FFFF9A0D_FFFF35CB_2026-12-23.md`, `EVIDENCE/EL19A_NISTUNE_WORKSHOP_TUNING_NOTES_COMPARISON_2026-12-23.md` (Nistune note commit `32a5b208ef9b8c354d2aeea72e0cab785d2128c0`; RAM audit commits `5ff9ce24bbfab34686ad5bf2d21870f3f5953d0c` / `98f32b462dfb4d0e66592bf3e64745b0b9c596ec`).

## Project-control boundary

- WO90228, WO90274 and WO90358 remain **IN_PROGRESS**. No work order was created, closed, reopened or reassigned by this sync.
- No ROM bytes, source LST, A2L, V22 baseline, scanner/tool, workbook, or calibration tuning values were changed by this ledger entry. The previously recorded V23 edits remain within WO90358's stated bounded scope.
- The integration gate was read from current `main` before this update as **UNLOCKED**. This entry does not alter the gate.

**State:** UNLOCKED


## 2026-12-24 MBT-relative ignition interpretation — WO90274 / REC-000093

- Added an explicit MBT-relative Nissan interpretation framework: MBT is the optimum-torque spark reference; applicable ignition trims are signed angular deltas (positive advance, negative retard). This is a working strategy model, not proof that EL19A has a located MBT producer or that any specific target map stores degrees.
- Re-ranked 0x0A0F2 as the strongest current target-side timing-correction-path candidate: its −0x80-centered signed output enters sub_46E42, combines with FFFFB374 and conditional state terms, writes FFFF1992, and reaches sub_470CC / ATU-II Timer11 scheduling. Direct MBT-relative semantics and degrees-per-count remain unproven.
- FFFF85D1 is timer-capture/delta-derived with unresolved physical units; FFFF84A4 is load-derived. No donor x−64 conversion is imported. The 0x09B2E/0x09C2E/0x09DAE family remains internal staging/selector candidates; 0x0E708/0x0E700 remains separate likely dwell/pulse compensation.
- WO90274 remains **IN_PROGRESS**. No XML, ROM, LST, A2L, workbook, calibration values or lifecycle changes.

References: CONTROL/WO90274.md, FINDINGS/reconciliations/REC-000093.md, FINDINGS/INDEX.md.


## 2026-12-24 CHECKPOINT — WO90228 V33 bounded ETC target-index trace

- Continued the target-side trace through `loc_369D0` / `sub_36D80`: `U16[FFFF184C]` conditions the query into the raw 64-entry UWORD curve at `0x0FEE0`, whose result reaches `FFFF84A4+2` and the `FFFF1840` target write.
- `FFFF35C6.bit7` selects an initial seed path (copy `U16[FFFF848E]` to `FFFF184C` and set the bit) versus a subsequent correction path using prior `FFFF184C`, `0x9886`, `U32[FFFF2EDC]`, `U16[0x9880]`, and `sub_21BE4`. It is not demonstrated as an RPM threshold or independent rev-mode gate.
- No explicit RPM read, RPM comparison, or RPM-indexed curve was found in the inspected `sub_36A80` / `sub_36D80` bodies. The downstream `sub_36E02` mode/qualification checks affect conditioning after `FFFF1840`, around `FFFF1810`, rather than gating the target write.
- **Bounded conclusion:** no target-proven RPM-dependent ETC rev ceiling/mask affecting `FFFF1840` has been located in this route. `FFFF848E` and `FFFF2EDC` remain unresolved inputs; an indirect RPM dependency through them is not excluded. The 6550/6250 RPM injector cut remains separate and proven.
- WO90228 remains **IN_PROGRESS**. Evidence-only note; no XML, ROM, LST, A2L, calibration values, tools, or lifecycle changes. Integration gate/state is unchanged.

Reference: `CONTROL/WO90228.md`, Checkpoint V33.


### 2026-12-24 follow-through — FFFF2EDC producer localized

- V34 localizes the `U32[FFFF2EDC]` producer to `sub_36A80` (writes at `0x36CFE`, `0x36D62`, or `0x36D6E`). Its calculation depends on `U8[FFFF2F51]`, ROM threshold bytes at `0x82EA`, `FFFF35C6+1/+2` state, and `FFFF371E+0x164` status, plus fixed-point constants/data. No explicit RPM source/comparison is present in the inspected calculation.
- The remaining bounded input questions are the producer/meaning of `U16[FFFF848E]`, the producer/meaning of `U8[FFFF2F51]`, and the meaning of the `FFFF371E+0x164` qualification byte. No independent ETC rev intervention is proven.
- WO90228 remains **IN_PROGRESS**; evidence-only. No calibration or binary/tool changes; integration gate/state not modified.

Reference: `CONTROL/WO90228.md`, Checkpoint V34.


### 2026-12-24 correction — ADC4 provenance and next ETC RPM×TVO candidate

- Reconciled WO90228 V33/V34 with FND-000086 / REC-000091: `FFFF848E` is copied from selector-4 ADC0 ADDR4 sample `FFFF17B6`, normalized `>>6`; the snapshot copies it to `FFFF8484), which feeds P0102/P0103 MAF-circuit diagnostic tests. It is ADC4-derived, not an RPM query. Physical F11-45 -> PCB -> MCU AN4 continuity remains conditional.
- `0x0FEE0) is a 64-UWORD lookup queried by `floor(FFFF184C/16)`; existing target and donor evidence supports a MAF-related conversion/conditioning candidate. Its output still enters the software ETC target/feedback comparison path, but it is not itself an RPM-indexed limiter. `FFFF2EDC) is produced by `sub_36A80); `FFFF2F51) and `FFFF371E+0x164) remain unresolved state/input sources. No explicit RPM compare is present in the inspected `sub_36A80) / `sub_36D80) path.
- Corrected the semantic boundary: `FFFF1840) is the raw software target operand in the ETC-loop trace, not a physical actuator output; `FFFF1810) is filtered; `FFFF1820) remains an unresolved comparison/feedback operand.
- Next bounded candidate: `0x0AB72) / `0x0AB62) are RPM×TVO lookups at `0x6E6B8) / `0x6E6FE`, with query inputs `U8[FFFF85A4]) (RPM/400-derived) and a value derived from `U16[FFFF33EC]) (TVO state). Outputs enter state/lower-bound arbitration; their effect on `FFFF1840) or the final servo command remains unproven.
- WO90228 remains **IN_PROGRESS**. Evidence-only correction; no XML, ROM, LST, A2L, tuning values, tools, or lifecycle changes. Integration gate/state not modified.

Reference: `CONTROL/WO90228.md`, Checkpoint V35; `FINDINGS/records/FND-000086.md`; `FINDINGS/reconciliations/REC-000091.md`.


## 2026-12-25 ETC threshold-arbitration pivot — WO90228 V36

- Reconciled the adjacent 4×4 maps as **distinct query domains**: 0x0AB72 uses RPM-derived U8[FFFF85A4] × a TVO-derived stack query; 0x0AB62 uses U8[FFFF33EE] from the commanded-equivalence-ratio/lambda snapshot × that same TVO-derived query. The prior V35 shorthand calling both RPM×TVO is corrected. Both retain raw shared axes and identical payloads; no physical scale or threshold unit is promoted.
- Reconciled the older sub_6E83C dual-reader claim: the cited 0x6E820/0x6E828 locations are pointer-pool data entries, not the claimed executable MOV.L instructions; current call-graph evidence does not establish the claimed sub_22E10 reader route. Do not count it as a second confirmed table reader.
- The distinct result bytes FFFF2BF7 / FFFF2B4B still have no instruction-anchored first consequential consumer. Neighbouring FFFF2B48 / FFFF2B4A state accesses are not those results. No bridge to FFFF1840 / FFFF1810 or a final ETC actuator command was proven.
- 0x102E6 is eight UWORD 0xFFFF values; its lookup always returns the maximum and stages signed +32767 at FFFF2B8C, matching the firmware's maximum/no-limit-compatible initializer. It is query-inert on the traced path; its final consumer remains unresolved.
- **Pivot boundary:** pause this ETC threshold-arbitration avenue. The 6550/6250 RPM injector-cut limiter remains separate and unchanged. WO90228 remains **IN_PROGRESS**; no successor was assigned and no queue/lifecycle, XML, ROM, LST, A2L, calibration-value, tooling, or integration-gate change was made.

Reference: `CONTROL/WO90228.md`, Checkpoint V36; `CONTROL/WO90064.md`; `CONTROL/WO90232.md`; `CONTROL/WO90260.md`; `CONTROL/ARCHIVE/2026-12-13/WO65419.md`; `CONTROL/ARCHIVE/2026-12-13/WO65431.md`; `CONTROL/WO65733.md`; `FINDINGS/records/FND-000040.md`.


## 2026-12-25 MBT / GOV / dwell definition reconciliation

- Added `EVIDENCE/EL19A_IGNITION_DEFINITION_RECONCILIATION_2026-12-25.md` and synchronized the curated V23 XML.
- MBT strategy remains a working signed-trim framework; the target MBT reference producer and direct angular scaling are not located. `0x0A0F2` is documented as a conditional timing-state correction input, and its `FFFF85D1` Y query axis is now raw timer-capture/delta coordinates rather than mislabeled RPM. `0x09B2E/0x09C2E/0x09DAE` remain raw ignition trim candidates; x−64 and bit-7 physical semantics are not promoted.
- `0x0E828` is now explicitly a provisional GOV-family candidate only. Competing donor candidates and its unclosed downstream consumer remain visible; no GOV/GOV3 equivalence or bypass of the normal ignition path is claimed.
- `0x0E700/0x0E708` are now described as a provisional ignition APC pulse/charge-timing family. `0x0E700` has a stock-ROM query fixed at raw 8, not RPM. `0x0E708` is indexed by control-module voltage at 0.08 V/query count; its live result reaches Timer5 GR5A/GR5B interval calculation and Timer11/APC pulse-output control. Coil dwell specifically, physical milliseconds, cylinder mapping and external driver/harness remain unresolved.
- WO90274 remains **IN_PROGRESS**. No work-order lifecycle, ROM-byte, A2L or historical closed-WO changes were made.


## 2026-12-25 VVT / conditional air-quantity candidate classification

- Added `EVIDENCE/EL19A_VVT_DN_AIR_QUANTITY_CLASSIFICATION_2026-12-25.md` and indexed it in `EVIDENCE/README.md`.
- V23 now treats `0x0EEDE` as an unclassified live lookup with possible VTC context only; query domain and first consequential consumer remain unresolved. Flat VVT-looking vectors remain constant in the stock target; other apparent matches are classified as airflow/flow, generic computed-state, or unresolved objects rather than VVT maps.
- `0x0EE08/0x0EE28` are now conditional sibling air-quantity correction candidates A/B. The target selector is `FFFF85FF.bit6` (clear selects A, set selects B); its physical meaning is unproven, so Drive/Neutral and direct NSET0 semantics are not asserted. Donor `mTNQD1/mTNQN1` remain analogues only.
- Both air-quantity curves retain raw UBYTE cells and raw index grid. Donor L/min and ×4 conversion are not transferred. These are not classified as throttle motor movement-rate limits.
- `0x1109A` is now a raw computed-state lookup, not an adopted M4R torque-ratio table; `0x10266/0x10D42` remain computed-state vectors with no demonstrated VVT input/consumer.
- No ROM bytes, A2L, LST, donor assets, tool/scanner, or calibration values changed. No work order was created or transitioned. WO90375 remains OPEN; WO90358 remains IN_PROGRESS; integration gate/state is unchanged.

References: `EVIDENCE/EL19A_VVT_DN_AIR_QUANTITY_CLASSIFICATION_2026-12-25.md`, `EVIDENCE/EL19A_VVT_CANDIDATE_VALUE_PATTERN_REVIEW_2026-12-22.md`, `EVIDENCE/EL19A_THROTTLE_FUELCUT_VVT_INVESTIGATION_2026-12-23.md`, `CONTROL/WO90375.md`, `CONTROL/WO90358.md`.


## 2026-12-25 350Z intake-cam schedule pattern candidate — WO90375

- Added EVIDENCE/EL19A_350Z_INTAKE_CAM_MAP_CORRELATION_2026-12-25.md and indexed it in EVIDENCE/README.md.
- The 350Z screenshot nominates EL19A 0x0AF72 as the strongest 2D intake-cam schedule pattern candidate, with 0x0ADF2 as its all-0x80 neutral companion. Both are queried through sub_22C00 with common Y axis 0x0F4AE, distinct X axes, and shared query inputs.
- Target evidence proves the lookup calls and temperature-indexed pair interpolation into FFFF1CA5, but does not establish the physical meaning of FFFF85A4 / FFFF85CC, the high byte of FFFF8494, Z scaling in degrees, or a cam-solenoid / TCNT7A output connection. The possible (raw-128)×0.5 conversion is pattern-only and not applied.
- This is a new candidate, not a semantic promotion. 0x0EEDE remains a separate scalar VTC-context lead. V23 XML is unchanged because WO90375 §8 prohibits XML/calibration edits and target-side functional closure is incomplete.
- No ROM/LST/A2L/calibration values/tools changed. WO90375 remains OPEN; WO90358 remains IN_PROGRESS; no new work order or lifecycle transition.


## 2026-12-25 VVT candidate downgrade / Channel 7 BFR7B correction — WO90375

- Amended the 350Z screenshot review after resolving the target query coordinates: FFFF85A4 is RPM/400 on the traced producer path, so the 0x0F4AE axis 24–104 cannot be read as a conventional RPM grid; FFFF8494 is an A552-derived internal state, not proven load. 0x0ADF2/0x0AF72 remain raw paired state-dependent lookup candidates, not an identified intake-cam map.
- New EVIDENCE/EL19A_CHANNEL7_BFR7B_STATE_PATH_TRACE_2026-12-25.md traces callback 83 sub_AE670, indexed FFFF1D74/75 writer, post-sweep FFFF1D12→FFFF1CA8 snapshot, and selected FFFF1D0A→BFR7B branch.
- Corrected effective write: sub_AF538 writes UWORD FFFFF592 = ATUII_BFR7B_W, not TCNT7A at FFFFF580. Hardware manual says Channel 7 TIO7A-D are PWM outputs; no target PFC mux, board route or IVT/VVT use is confirmed.
- No operand-level link from the paired map results or 0x0EEDE to BFR7B. 0x0EEDE remains a separate VTC-context lead, still unconfirmed.
- WO90375 OPEN; WO90358 IN_PROGRESS. No XML/calibration changes (WO90375 §8), no ROM/LST/A2L/tool/scanner changes.


## 2026-12-25 stock-flat runtime-effect / alternate rev-limiter reconciliation — WO90358

- Added `EVIDENCE/EL19A_STATIC_FLAT_OBJECT_RUNTIME_DISPOSITIONS_2026-12-25.md` and indexed it in `EVIDENCE/README.md`; added `FND-000090` / `REC-000096` and linked them in `FINDINGS/INDEX.md`.
- Corrected the evidence interpretation for alternate hard rev-limiter thresholds `0x095DC` / `0x095E4`: `sub_48024` reads these fields when `FFFF1D7C.bit5` is set. Their stock `0xFFFE` payloads disable the alternate threshold intervention, but do not make the locations dead or prove the branch unreachable. A conditional state-update path for bit 5 is present; the selector's physical meaning and upstream input provenance remain unresolved.
- Recorded target-consumer examples where flat payloads still matter: `0x0A412` constant multiplier; `0x0F3EE` constant lookup result later read as part of the `FFFF2778` UWORD parameter; `0x0ADF2/0x0AF72` paired downstream interpolation; Q12 unity path `0x0C2D6/0x10D7A`; flat correction inputs `0x0D856`, `0x0BB56`, and `0x11744`. VVT-looking constants remain without target VVT identity, and `0x1063C` is described only as value-inert on its bounded path.
- The generic V23 builder's singleton-`0xFFFE` heuristic is recorded as too broad without a target-consumer exception. Future V23 work should retain raw sentinel display but represent the two threshold fields in the Rev Limiters functional group.
- **Publication boundary:** additive documentation/Findings only. No XML, builder/tool source, ROM, LST, A2L, reader-source, calibration-value, workbook, or worker-queue changes. WO90358 remains **IN_PROGRESS**; V22 and existing V23 staging outputs remain unchanged. Integration gate remains **UNLOCKED**.

References: `EVIDENCE/EL19A_STATIC_FLAT_OBJECT_RUNTIME_DISPOSITIONS_2026-12-25.md`, `FINDINGS/records/FND-000090.md`, `FINDINGS/reconciliations/REC-000096.md`.
## 2026-12-25 NATS / BCM authorization trace opened — WO90378

- Published `CONTROL/WO90378.md` and claimed it as **IN_PROGRESS**. Scope is a separate read-only diagnostic/immobilizer investigation, outside the V23 calibration release.
- Initial target-side checkpoint: the generic Nissan template profile supplies NATS/NATS-DTC leads only; no target NATS authorization routine or target NATS-address link is established.
- The donor-aligned `mTMATSCAR → 0x8D9C` candidate has a matching target byte value (100) and a real code reader/use path around `0x3D2DC–0x3D4D6`, copying the value into `FFFF1EBD+0x6E/+0x6F`. Its exact timing role and NATS/BCM relationship remain unproven. `mTMATTSKR → 0x8D9F` remains an unverified secret-key lead.
- Donor-aligned BCM CAN-ID destinations `0x948A/0x948C` are not accepted as target data addresses because the pinned EL19A listing decodes them as executable instructions. The actual target CAN receive/message-dispatch path remains to be found.
- **Publication boundary:** RECORD_ONLY. No ROM, LST, A2L, XDF, XML, calibration, workbook, tooling, scanner or Findings changes; no formal FND/REC. No live vehicle/ECU/CAN interaction or immobilizer modification.

References: `CONTROL/WO90378.md`, `EVIDENCE/EL19A_scalar_alignment_v2.tsv`, `EVIDENCE/NISSAN_TEMPLATE_LIBRARY_V0_1/output/nissan_table_family_profiles_v0_1.tsv`, pinned EL19A annotated listing SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.


## 2026-12-25 first-pass ROM logic/data cartography — WO90379

- Published a read-only top-down partition of the exact 1 MiB EL19A f501 target as a 31-region map, with a 31-row non-overlapping boundary TSV and compact machine-readable summary.
- Pinned Stage-16 listing: 334,938 in-ROM address rows; their declared extents cover [0x000000,0x100000) with no in-image overlaps/gaps. CODE/DATA/UNDEFINED labels total 613,376 / 435,118 / 82 bytes; raw ROM contains 314,385 0xFF bytes.
- Broad classes cover primary vectors, early startup/boot support, sparse/fill/identity islands, calibration/header/scalar and map-heavy data, DTC descriptor pointers/records, firmware metadata, Consult Mode $22 descriptors, protocol/diagnostic records, Mode $06 definitions, initialization-copy data, alternate vectors, executable application body and erased upper tail.
- Corrects generic 0x20000 code-start heuristic: 0x20000 begins an alternate vector table; [0x203A4,0x20404) contains 24 repeated 0x00021A9C words and is a probable default-vector continuation. Main executable instructions begin at 0x20404. The continuation remains an inference pending all vector-consumer checks.
- Consult Mode $22 span is [0x13E94,0x144B0): 259 mapped CID entries at four-byte stride span 391 possible slots. The 0x12E38 diagnostic-prefix conflict remains open.
- cal16 coverage [0x08202,0x20000) is distinct from populated data; [0x17118,0x20000) is 36,584 bytes of 0xFF fill inside that checksum span.
- Active but unclassified data remains visible, notably [0x119C4,0x12E38), [0x144B0,0x150A0), and [0x154E0,0x16678). No whole-firmware semantic completeness claim is made.
- No ROM, LST, A2L, XDF, XML, calibration values, scanner/tool source, workbook or Findings were modified. RECORD_ONLY; no formal FND/REC required.

References: `CONTROL/WO90379.md`, `EVIDENCE/EL19A_ROM_LOGIC_DATA_MAP_V1.md`, `EVIDENCE/EL19A_ROM_LOGIC_DATA_MAP_V1.tsv`, `EVIDENCE/EL19A_ROM_LOGIC_DATA_MAP_V1.json`, `CONTROL/WO90283.md`, archived `CONTROL/ARCHIVE/2026-12-13/WO65177.md`.


## 2026-12-25 main application functional-zone cartography — WO90380

- Published a first-pass subdivision of the WO90379 main code body [0x020404,0x0C2CC8) into 22 contiguous, non-overlapping evidence-led envelopes.
- Pinned Stage-16 listing: 334,938 in-ROM rows fully cover the 1 MiB image. Main application span is 665,796 bytes with 592,392 CODE bytes, 73,404 DATA bytes and 1,694 subroutine labels; zone intervals and CODE/DATA/function counts reconcile exactly.
- Anchored periodic callback infrastructure (sub_20DCE / 122-entry table 0x2187C), timer/interrupt capture, ignition scheduling, four-channel injector timer output, airflow/throttle-target conditioning, DTC response construction, Mode 01 and Mode $06 result reporting, and remaining mixed engine/monitor/control envelopes.
- Consolidated a target-proven HCAN1 cross-cut: startup configuration is outside the main app; alternate vectors 0x20398/0x2039C/0x203A0 target OVR1/RM1/SLE1 handlers; sub_AFE5A writes HCAN1_TXPR1/TXPR0; INT_HCAN1_RM1 reads RXPR1 and mailboxes 30/29/27; sub_B437E/sub_B5392 parse received 8-byte frames; sub_B5392 stages seven payload bytes through ROM field 0x163A8 -> RAM FFFF3DBC.
- HCAN1 transmit-request and receive handling are confirmed. This does not prove BCM peer identity, NATS semantics or a starter/engine authorization edge. WO90378 remains independent and unresolved.
- VTC/VVT candidates remain unconfirmed under WO90375; per-cylinder misfire/Mode $06 attribution remains under WO90377. Mixed regions remain low confidence where target boundaries do not justify a narrower class.
- RECORD_ONLY. No ROM/LST/A2L/XDF/XML/calibration/tool/workbook/Findings changes. No formal FND/REC required.

References: `CONTROL/WO90380.md`, `EVIDENCE/EL19A_MAIN_APP_FUNCTIONAL_ZONES_V1.md`, `EVIDENCE/EL19A_MAIN_APP_FUNCTIONAL_ZONES_V1.tsv`, `EVIDENCE/EL19A_MAIN_APP_FUNCTIONAL_ZONES_V1.json`, `EVIDENCE/EL19A_ROM_LOGIC_DATA_MAP_V1.md`, `CONTROL/WO90265.md`, `CONTROL/WO90375.md`, `CONTROL/WO90377.md`, `CONTROL/WO90378.md`.

**State:** UNLOCKED


## 2026-12-25 per-cylinder phase / physical ignition crosswalk — WO90377

- Added EVIDENCE/EL19A_PHASE_REFERENCE_IGNITION_OUTPUT_CROSSWALK_2026-12-25.md and indexed it in EVIDENCE/README.md.
- Added the phase-reference checkpoint to CONTROL/WO90377.md and the existing per-cylinder misfire attribution trace.
- Physical MR18DE reference: firing order 1–3–4–2; cylinder-to-ECM ignition outputs C1→17 (red), C2→18 (light green), C3→22 (sky blue), C4→21 (green); coil terminal 1 is trigger, 2 ground, 3 power. Firing-output sequence: 17→22→21→18.
- Target-side refinement: downstream selector branches 1→3→4→2, matching the MR18DE firing order. Best-fit working label for FFFF3382 is [P] PHASE_DERIVED_CYLINDER_NUMBER_SELECTOR, with MEDIUM confidence that values 1–4 correspond to physical cylinders 1–4. First-cylinder phase synchronization anchor and exact 0x13C0F selector source remain unresolved.
- TIER1A.bit4 at FFFFF462 is IME1E; no resolved target path sets it. INT_ATU12_IMI1AE is present but runtime activation is unproven / likely inactive. Do not treat its queue shift as proof of live history refresh.
- FFFF1133 is incremented in target code and is labelled [P] PHASE_EVENT_COUNTER, not “current capture sample”. FFFF1113–FFFF1116 remain provisional phase-input crank-counter snapshots, guided by a Renault SH7058RFCC donor A2L analogy only.
- Conditional Mode $06 crosswalk to A2–A5 current/EWMA slots is documented, but the result-producer bridge remains open. P0300–P0304 DTC status remains separate.
- RECORD_ONLY. No ROM, LST, A2L, XDF, XML, calibration, workbook, scanner/tool, live-ECU or Findings changes. WO90377 remains IN_PROGRESS. Integration gate UNLOCKED.

References: CONTROL/WO90377.md, EVIDENCE/EL19A_PER_CYLINDER_MISFIRE_ATTRIBUTION_TRACE_2026-12-25.md, EVIDENCE/EL19A_PHASE_REFERENCE_IGNITION_OUTPUT_CROSSWALK_2026-12-25.md, EVIDENCE/EL19A_OBD_MODE06_CROSSWALK_AND_RESULT_SOURCE_MAP_2026-12-25.md, [2008 Versa EC FSM](https://www.nicoclub.com/service-manual?fsm=Versa%2F2008%2Fec.pdf).

**State:** UNLOCKED


## 2026-12-26 — WO90377 phase-sync / selector / Mode $06 producer follow-up

- Added `EVIDENCE/EL19A_WO90377_PHASE_SYNC_SELECTOR_MODE06_FOLLOWUP_2026-12-26.md` and indexed it in `EVIDENCE/README.md`.
- Established Path-B startup zero-fill values for the relevant phase state; first ATU02 and ATU12 transitions do not set the shared latch. This still does not identify the physical cylinder-1 reference event.
- Reconciled the selector chain into `FFFF3382`: the byte at `FFFF85C4` participates in an indexed read at `0x262DA`, which supplies the index for ROM table `0x13C0F` at `0x262DE`; the table byte is stored to `FFFF3382` at `0x262E4`. Destination is `FFFF3370+0x12`. Correct bytes `0x13C0F–0x13C13` are `00 04 03 02 01`. The prior `00 00 00 3D` assertion is withdrawn as a base64 offset-decoding error.
- The dynamic query input/domain, alternate selector writers, and first-cylinder synchronization remain open; the 1→3→4→2 vs MR18DE firing order supports the existing MEDIUM-confidence selector/cylinder hypothesis only.
- The corrected 22,333-row fixed-EA xref returns no resolved rows for the eight A2–A5 Mode $06 result endpoints. This is bounded, not a global no-writer claim. Descriptor parser/formatter functions do not establish the actual per-cylinder result writers or current-to-EWMA fold.
- Updated `CONTROL/WO90377.md`, the per-cylinder misfire trace, the physical ignition crosswalk, and `PROJECT_STATE.md`. WO90377 remains IN_PROGRESS; integration gate remains UNLOCKED.
- RECORD_ONLY. No ROM, LST, A2L, XDF, XML, calibration, workbook, scanner/tool, or live-ECU changes; no formal FND/REC created.

References: `CONTROL/WO90377.md`, `EVIDENCE/EL19A_WO90377_PHASE_SYNC_SELECTOR_MODE06_FOLLOWUP_2026-12-26.md`, `EVIDENCE/EL19A_PER_CYLINDER_MISFIRE_ATTRIBUTION_TRACE_2026-12-25.md`, `EVIDENCE/EL19A_PHASE_REFERENCE_IGNITION_OUTPUT_CROSSWALK_2026-12-25.md`.

**State:** UNLOCKED


## 2026-12-26 — WO90381 Gemini-path residual and V23-gap adjudication

- Published target-side report `EVIDENCE/EL19A_GEMINI_PATH_RESIDUAL_AND_V23_GAP_ADJUDICATION_2026-12-26.md` and address-level TSV `EVIDENCE/EL19A_GEMINI_PATH_ROM_OBJECT_ADJUDICATION_2026-12-26.tsv`.
- Added `FND-000091` (`0x09ADE` threshold-binned constant 8×8 UBYTE lookup), `FND-000092` (branch-selected 4×4 UBYTE family at `0x0AFC2/0x0AFD2/0x0AFE2`), and `REC-000097` (DAD6 selector-zero / D8D6–DAB6 nested extent and physical-label correction).
- Reused FND-000037 for the 84-byte static DTC group/subcode SupMask; runtime/request status mask remains unlocated. Reused FND-000081/REC-000083 for the raw internal qualification lookup at 0x0F426. No repeated or duplicate findings for settled work.
- Large residuals `0x0CF56`, `0x0C456`, `0x0BD56` and `0x11DC4` remain unpromoted: no EL19A target reader/axis proof. No direct pointer hit is not treated as global no-use evidence.
- Current V23 source remains `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml`, SHA-256 `b4651b7787f11d70450c632a15416846feb16ac56e4659befa4a55c847dce3cf`, 472 roots / 462 axes. V23/XDF and all build scripts, workflow pins and tests are unchanged. The builder/workflow/test baselines are incompatible with the current V23 hash/count and require a separate V24 release-integration pass before regeneration.
- RECORD_ONLY. No ROM, LST, A2L, XML/XDF, calibration values, scanner/tool source, scripts, CI workflow or tests changed. Publication gate remains UNLOCKED.


**State:** UNLOCKED


## 2026-12-26 — WO90381 closeout / evidence package readback

- WO90381 is **CLOSED / RECORD_ONLY**. The residual-ROM report, address adjudication TSV, FND-000091, FND-000092, REC-000097, Findings index, Evidence README and Project State were read back from main.
- Readback confirms current V23 XML is unchanged at SHA-256 `b4651b7787f11d70450c632a15416846feb16ac56e4659befa4a55c847dce3cf` (472 roots / 462 axes) and current XDF blob remains `4103d35aef965d8826dbf76a8fc548e30e5b23b8`.
- No ROM/LST/A2L, XML/XDF, calibration, build script, scanner/tool, test or workflow changes. The incompatible historical V23 builder/workflow/test pins remain a separate V24 release-integration task; no XDF regeneration or full release gate was claimed.
- Gate remains UNLOCKED.

**State:** UNLOCKED


## 2026-12-28 — ignition three-map floor-input refinement

- Added the `sub_471D4` instruction-direction correction to WO65062 and the detailed three-map timing-path evidence report. The routine copies `FFFF1CCF` to `FFFF85CD`; it does not calculate a slew step using ROM `0x84C3`.
- Documented the filtered IAT-dependent producer chain into `FFFF85A5`, including the earlier/later snapshot ordering and unresolved elapsed-age boundary.
- Compared stock and installed map payload ranges: all three common ignition surfaces are 46–70 stock and 46–98 installed (low seven bits). The traced IAT correction path is below 20 raw counts, so the first zero floor cannot clip that known producer path; the one-for-one first-floor delta remains conditional on equal floor snapshot and no alternate writer.
- No calibration, ROM, A2L, XML/XDF, axes/scalings, build scripts or tests changed. WO90274 remains IN_PROGRESS. Integration gate remains **UNLOCKED**.
