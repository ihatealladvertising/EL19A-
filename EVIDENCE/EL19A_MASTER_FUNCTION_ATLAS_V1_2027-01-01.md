# EL19A Master Function Atlas V1 — ROM, runtime and Nissan correlation navigation

**Target:** Nissan VERSA f501.bin / FID `8CMCKRN5` / SH7058-SH705822N  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Target MD5:** `46991697c502052752a2cabcb84c9e27`  
**Annotated listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549` (27,045,080 bytes)  
**Work order:** [WO90394](../CONTROL/WO90394.md), currently IN_PROGRESS.

## 1. Atlas purpose

The master atlas connects three target navigation dimensions—physical ROM regions R01–R31, functional code zones Z01–Z22, and the function/call/dataflow graph—with a separate, evidence-preserving Nissan correlation overlay.

The intended navigation is bidirectional:

`target ROM object → reader/consumer function(s) → runtime RAM fields and handoffs → Nissan A2L symbol/function/calculation cluster → relevant patent calculation/strategy stage`

and

`Nissan A2L/patent functional pattern → target chain fingerprint → EL19A functions and call edges → exact target ROM objects and R/Z locations`.

The Nissan overlay is not a name-lookup supplement. A candidate is evaluated across target code-chain shape, arithmetic, A2L symbol/function/signal relationships and patent-disclosed stages before it is attached to exact target atlas nodes. Each evidence family retains its own status, source and counter-evidence. No composite score replaces the separate assessments.

## 2. Structural graph package

| Artifact | Content | Data rows |
|---|---|---:|
| `EL19A_MASTER_FUNCTION_INDEX_V1_2027-01-01.tsv` | WO65116 function/GBR entry candidates; candidate extents, GBR, caller/callee summary join and R/Z overlaps | 1,877 |
| `EL19A_MASTER_FUNCTION_NODE_INDEX_V1_2027-01-01.tsv` | Stable function, address, RAM, region, zone, vector, dispatch and unresolved node IDs | 7,879 |
| `EL19A_MASTER_FUNCTION_RELATIONSHIPS_V1_2027-01-01.tsv` | Static call, unresolved call, region/zone, ISR/vector and dispatch links | 10,374 |
| `EL19A_MASTER_FUNCTION_ROM_ACCESS_RELATIONSHIPS_V1_2027-01-01.tsv` | Function-to-ROM effective-address observations | 1,053 |
| `EL19A_MASTER_FUNCTION_RAM_ACCESS_RELATIONSHIPS_V1_PART1..PART6_2027-01-01.tsv` | Merged function-to-RAM access observations with source-row provenance | 22,577 |

The six RAM access files are parts of one logical relationship set. Their row counts are 4,500 + 4,500 + 4,500 + 4,500 + 4,500 + 77. The base graph and the access relations are intentionally separate files; join them by stable node IDs.

### Structural counts and interpretation

- 1,877 WO65116 function/GBR entry candidates; 1,862 WO65120 call-summary rows.
- 24 function entries do not obtain an exact same-label call-summary join. This is an index reconciliation count, not proof those functions have no callers.
- 6,118 resolved static call edges and 233 unresolved indirect/unhandled call observations.
- 342 ISR/vector edges and 17 dispatch-table target rows.
- 3,664 region/zone membership edges (candidate interval overlaps).
- 7,879 graph nodes; 10,374 base relationships; 1,053 ROM-access relationships; 22,577 RAM-access relationships.
- Base graph validation recorded zero dangling endpoint references and zero duplicate edge IDs. Access-edge node references were checked against the published node index before publication; each access file was subsequently read back.

**Function-boundary restriction:** WO65116 start/end pairs remain `INDEX_DERIVED_CANDIDATE_UNADJUDICATED`. R/Z membership edges are based on interval overlap using those candidate extents. They are not a universal instruction-level function census. Aliases, alternate entries, interior labels, continuation blocks, embedded literal pools, padding, post-RTS bytes and unresolved boundaries remain candidates for later pinned-LST adjudication. An unresolved indirect call is retained as an unresolved observation, not a missing call or guessed target.

## 3. Prior calibration/runtime and metrology overlay

The master function atlas reuses rather than rebuilds the prior cross-reference subgraph:

- `EL19A_MASTER_FUNCTION_XREF_METROLOGY_NODES_V1_2027-01-01.tsv` — 305 source-scoped nodes.
- `EL19A_MASTER_FUNCTION_XREF_METROLOGY_RELATIONSHIPS_V1_2027-01-01.tsv` — 344 directed relationships.
- `EL19A_CALIBRATION_TO_RUNTIME_EDGE_LEDGER_V1.tsv` — 45 WO90390 runtime paths.

This prior overlay remains a separate calibration/metrology layer. It does not stand in for the full function inventory or static call graph.

## 4. Integrated Nissan chain / calculation / A2L / patent overlay

The primary object-level crosswalk is:

`EL19A_MASTER_FUNCTION_CHAIN_CALC_FUNCTION_ROM_CORRELATION_V1_2027-01-01.tsv` (27 integrated target-object/control-chain rows).

Its supporting registers are:

- `EL19A_MASTER_FUNCTION_NISSAN_SYMBOL_CORRELATIONS_V1_2027-01-01.tsv` — 23 symbol/function/candidate rows, including rejected and target-only candidates.
- `EL19A_MASTER_FUNCTION_CHAIN_PATTERN_COMPARISONS_V1_2027-01-01.tsv` — 9 subsystem/diagnostic chain comparisons.
- `EL19A_MASTER_FUNCTION_SYMBOL_CHAIN_COMPARISON_V1_2027-01-01.md` — detailed multi-source interpretation and next discriminators.
- `EL19A_MASTER_FUNCTION_ATLAS_MANIFEST_V1_2027-01-01.json` — exact source hashes, donor identities, output hashes and coverage counts.

### The three integrated exemplars

**VTC feed-forward chain.** Target `0x0A452` is a strong calculation/function-family match to V6 `mMKPVTC/mMKPVTCL` P-gain in `KF7-393.1C[8]`: the target lookup multiplies a centered request delta and divides by 100. Target `0x0F48E` is a very strong neutral/base-duty calculation match to `mTVTBASE/mTVTBASEL` in the same donor function group: eight coolant points, near-identical compare quantization and battery-voltage normalization. US6637391B2/US6729280B2 provide feedback/feed-forward and phase/reference-learning stage comparisons. The target feed-forward BFR7B software route is established; actual PHASE receive, closed-loop phase feedback and board/solenoid endpoint remain open.

**APS/TPS degraded-mode correlation.** Target `0x0F0B2` and `0x09828` correlate with V6 `mTSENNRPM` and `mTPSLMT` in native A2L function `KF7-450.50[10]`, “Software limp home”, alongside APS/TPS fault symbols. US6209518B1 and US6276331B1 provide specific staged single-sensor fail-safe, deceleration/default-position and remaining-sensor limiting stages. Target mismatch producers and gates are traced, but physical channel identities and exact speed-threshold purpose remain provisional. The target `0x0F0B2` branch is a below-threshold contribution, not a proven conventional high-side limiter.

**QH0/TVO/ETC chain.** Reciprocal QH0 and TVO target table families correlate with V6/Juke symbol/axis declarations and V6 native multi-function memberships. The target `sub_36A26` weighted average, `(new×26 + old×230)>>8`, is a direct calculation-pattern match to US6276333B1 Equation 3. The patent's surrounding gate/direction sequence differs, and physical tQH0 variable identities/units remain open. The target `0x0FEE0` lookup is explicitly not assigned donor `mTATVO` (rejected false friend).

### Donor/patent boundaries

- V6 `64811000p2_m.a2l` is paired to its V6 image and is a Nissan SH7058RFCC reference, not the EL19A firmware/application itself.
- Juke RFCC A2L provides symbol/axis/payload corroboration but has no native FUNCTION/FUNCTION_LIST; no donor function group is synthesized.
- M4R-712/M4R-746 are related cross-architecture variants and are counted as one correlated functional-reference pair, not two independent confirmations.
- Patent passages are used as specific equation/sequence comparators; no patent proves EL19A implementation or assigns a target ROM address.
- Donor values, COMPU_METHOD units, axis conversions and physical meanings are not transferred automatically into target facts.



## 6. Ignition and fuel/A-F overlay extension

The object-level Nissan correlation ledger has been extended beyond the initial VTC, APS/TPS and QH0/TVO examples. It now records ignition retard families and the target-proven fuel/A-F controller paths using the previously completed target reports.

### Ignition families

- **Three-map coolant/operating retard:** `0x0E424/0x0E434/0x0E43C` in `FN_0449C2`, correlated at family level with V6 `mTA5N/mTA5TP/mTA5TW`. RPM and coolant query domains are target-proven; the third query remains raw.
- **Paired coolant corrections:** `0x0E46C/0x0E47C` in `FN_044C60`, correlated with V6 `mTADVC1/mTADVC2`. Target implicit axes step 400 RPM and 10°C. No donor cells or scale are transferred.
- **Cranking/start retard:** `0x0E590` in `FN_044FDA`, candidate V6 symbol `mTCRADV`. Nissan US20020026925A1 supplies a partial strategy comparison for ignition-count/time and coolant/restart-qualified cranking retard; target equivalence of those states is not proven.
- **Two-stage initial retard:** `0x0EA0C` then `0x0EA14` in `FN_045AB6` (K2Y then K1), with V6 `mTKADVA/mTKADVR) family candidates.
- **Five-window initial retard:** `0x0F312/0x0F316/0x0F31A/0x0F31E/0x0F322` in `FN_045AB6` (`sub_45AB6`), correlated with the V6 `mTTRADV1/2/22/3/4` family. Source report §15 offers a provisional ordinal suffix map; it is not a proven target semantic mapping.
- **High/regular torque-down retard:** `0x0EAB8/0x0EAC8`, selected by `FFFF1D7D.bit7`, correlated with `mTKMRTRQH/mTKMRTRQR).
- **Cold-start candidate:** `0x1064C` plus `0x1063C) remains provisional against `mTFNCRADV`; target query `U16[FFFF84F8]<<8) is raw and no donor RPM axis is transferred.

All these are intermediate retard contributions, not final spark advance. Target selector, query and calculation evidence outrank any donor function/suffix interpretation. Exact per-symbol V6 FUNCTION_LIST rows were not all rejoined in the normalized anchor subset; where so, the atlas says source-report correlation rather than claiming a directly verified membership edge.

### Fuel and A/F control

- `0x0A552) retains **Main Fuel Trim** as the target label. The existing target trace records `loc_379B0) → `FFFF18DC) writer and `sub_37424) reader; the neighboring MAF/model route includes `0x094EE), `FFFF183C) and `FFFF84AC). Physical airflow units and an injector-duration edge remain unproven.
- `0x0AB22` remains separate from `0x0A552`, but its stock path is target-traced: RPM/load-like 8×8 lookup → 129/130 hysteresis → `FFFF1C9C` → `FFFF1C9A` → `sub_5425C` per-channel fuel calculation. It is not a continuous AFR command; physical units and injector-on-time remain open.
- `sub_56B3C) creates the signed A/F controller inputs at `FFFF1054+0x420/+0x422); `loc_55264) writes Bank-1 STFT to `FFFF1C6C); `sub_50888(0)) writes Bank-1 LTFT to `FFFF1C82). The LTFT writer hunt is already closed and not repeated.
- No direct Nissan A2L FUNCTION_LIST or patent match is claimed for the A/F PI/trim chain in this extension. It is retained as a target-proven chain with the donor relationship still open. `FFFF1C6E) remains alignment only and `FFFF1C84) inactive.

Updated comparison detail: `EL19A_MASTER_FUNCTION_SYMBOL_CHAIN_COMPARISON_V1_2027-01-01.md`; updated integrated object ledger: `EL19A_MASTER_FUNCTION_CHAIN_CALC_FUNCTION_ROM_CORRELATION_V1_2027-01-01.tsv`.

## 7. Remaining work under WO90394

1. Continue bounded pinned-LST function entry/extent adjudication, prioritizing the unresolved and cross-boundary functions touched by high-value calibration chains.
2. Reconcile aliases, continuations, literal pools, post-RTS bytes and the 24 candidate/summary unmatched cases; preserve unresolved call and computed-dispatch observations.
3. Extend the same chain × calculation × A2L relationship × patent-stage overlay to already-traced fuel/ignition and monitor/qualification clusters without repeating closed target-side traces.
4. Verify all graph shards and coverage denominators, then complete WO acceptance. WO90394 remains IN_PROGRESS; no semantic exhaustiveness claim is made.

**Change control:** read-only target and donor evidence integration. No ROM/LST/A2L/XML/XDF/calibration values, tooling, tests, workflows, workbook, ECU state or hardware were changed.


## 7. Diagnostic / monitor extension and current correlation counts

The machine-readable overlay now contains **23 Nissan-symbol rows, 9 chain-pattern comparisons and 27 integrated object/control-chain rows**. The additional diagnostic work preserves two distinct dispositions:

- **Misfire negative control:** `sub_795AE` compares a byte threshold against four UWORD operands and sets an aggregate at two-or-more matches. The prior assignment of `0x894D/0x894E` to `mMFNID/mMFPID` is withdrawn: those symbols align to target `0x894A/0x894B`; `0x894D/0x894E` align to `mMFSPC/mMFSPE`, whose descriptions do not match the target threshold role. No exact donor calculation is accepted. US5920008A is broad pattern context only; US8136390B2 is a different algorithm family.
- **Z17 monitor architecture:** `sub_A6B30` dispatches ordered, gated monitor children; `sub_ABD58` independently evaluates mask/snapshot/runtime qualification; `sub_71F74` persists shared diagnostic records. Do not infer direct child-to-slot mappings. No Nissan A2L symbol/function or generic monitor patent analogue was accepted.

The fuel overlay also corrects the former open-candidate wording for `0x0AB22`: its reader, axes, hysteresis, stock writer arbitration and downstream per-channel fuel-correction dependency are traced, while physical AFR/load units and electrical injector-on-time remain open. `0x0A552` Main Fuel Trim and the Bank-1 A/F P/I → STFT/LTFT chain remain separate.


## 8. First instruction-level function-boundary audit — 2027-01-02

[EL19A function-boundary adjudication batch 01](EL19A_FUNCTION_BOUNDARY_ADJUDICATION_BATCH_01_2027-01-02.md) records the first pinned-listing review of the VTC-associated parent/worker chain and the adjacent dispatch callback.

Key corrections:
- `sub_AE5C4` ends at `0xAE63E`; the following literal pool is data. The VTC-associated 14-call worker begins at the separately address-table-referenced `loc_AE670`. Its pointer-table selector/owner remains unresolved.
- `sub_AF410` retains `[0xAF410,0xAF47A)`; the BSR at `0xAF47C` belongs to dispatch entry `loc_AF47A`.
- `sub_AF484` ends at `0xAF538`; the `loc_AF538` continuation and its `sub_21AC0` call belong to the `loc_AF47A` callback. The isolated `0xAF5B0` RTS/NOP pair remains unresolved.
- The global SH-2 rule is corrected: `RTS` has a delay slot, and the instruction immediately following it executes before the return completes.

The batch does not rewrite the 1,877-row candidate index, call graph, function-summary register or relationship shards. The entire function census and remaining acceptance issues remain open; these findings are a bounded local adjudication, not an exhaustiveness claim.


## 9. Second instruction-level function-boundary audit — 2027-01-02 (ETC/QH0/TVO)

[EL19A function-boundary adjudication batch 02](EL19A_FUNCTION_BOUNDARY_ADJUDICATION_BATCH_02_2027-01-02.md) reviews the ETC internal-conditioning, clamp/filter and weighted-lag chain.

Key findings:
- `sub_366A4` ends at `0x3675A`, after its RTS delay slot. The previous 770-byte candidate merged it with a function-shaped unreferenced code island at `0x3675C` and the separate table-referenced `loc_36814` entry.
- The `loc_36814` entry owns the calls at `0x36838` and `0x368DE`; the code island at `0x3675C` remains unresolved because no static incoming call/pointer was found.
- `loc_369D0` is confirmed as zero-based slot 2 of the eight-entry pointer array at `0x21744`, invoked by the scheduler's `JSR @R2` loop at `0x20B78–0x20B84`. Its eight outgoing call PCs were previously assigned to `sub_366A4`.
- This table resolves the target set for the previously unresolved indirect call instruction at `0x20B7E` to eight exact table entries. WO65120's generated unresolved register is not edited yet.
- `sub_37074` ends at `0x3709C`; `loc_3709C` is a separate tail-entry reached from `loc_369D0` and owns the three calls at `0x37108`, `0x3711E` and `0x37124`.
- The neighboring `sub_36A08`, `sub_36A26`, `sub_36A80`, `sub_36D80`, `sub_36E02) and `sub_3717E` candidate boundaries were locally corroborated with their delay-slot instructions included.

No generated index, graph, summary, unresolved/dispatch register or access shard was rewritten. The full census and WO90394 acceptance gates remain open.


## 10. Third instruction-level function-boundary audit — 2027-01-02 (Z17 monitor/qualification/persistence)

[EL19A function-boundary adjudication batch 03](EL19A_FUNCTION_BOUNDARY_ADJUDICATION_BATCH_03_2027-01-02.md) reviews the Z17 monitor runner, separate qualification junction and shared persistence layer.

- `sub_A6B30`: retain `[0xA6B30,0xA6DD2)`; 28 resolved call instructions to 26 unique child/helper targets, with conditional gates/order preserved; RTS delay slot restores R12.
- `sub_ABD58`: retain `[0xABD58,0xAC41A)`; one caller at `0x70858`, 55 calls to shared `sub_71F74`, and an RTS delay slot restoring R14.
- `sub_71F74`: retain `[0x71F74,0x722F4)`; 236 resolved incoming calls, 14 call edges already represented in WO65120, plus four more JSRs resolved by stack-spill provenance: `0x72044`/`0x7218E → sub_227E4`; `0x7207A`/`0x721E4 → sub_2272E`. This gives 18 adjudicated outgoing call instructions to eight unique helper targets. The published graph/unresolved register remains unchanged pending controlled regeneration.
- These remain three separate architecture roles: ordered child runner, mask/snapshot qualification junction and shared persistence/callback layer. The 55 writer calls do not establish child-to-DTC slots or a direct one-to-one chain.

The generated candidate index, call graph, summary, unresolved/dispatch registers and relationship shards were not rewritten. The overall function census and Z17 child-to-DTC mapping remain open.


## 11. Z17 shared-writer call-target correction — 2027-01-02

Boundary batch 03 now includes a stack-spill provenance correction: `sub_71F74` call sites `0x72044` and `0x7218E` target `sub_227E4`; `0x7207A` and `0x721E4` target `sub_2272E`. Each R6 value was stored in the previous JSR delay slot and reloaded before the second call. These are resolved register-indirect calls, not unresolved callbacks.

At the time batch 03 was first published, the four edges were not yet reflected in WO65120's generated graph. This is now superseded by the controlled reconciliation in section 12: all four stack-proven edges and the eight `off_21744` table alternatives are present in the regenerated graph, and five observations have been removed from the unresolved register.


## 12. Controlled WO65120 call-graph reconciliation — 2027-01-02

[Controlled call-graph reconciliation after boundary batches 01–03](EL19A_CALL_GRAPH_RECONCILIATION_BATCH_01-03_2027-01-02.md) applies the pinned-LST ownership and target decisions to the WO65120 products.

- Reassigned 29 call edges to `loc_AE670`, `loc_AF47A`, `loc_AF538`, `loc_36814`, `loc_369D0` and `loc_3709C`, rather than their former over-wide candidate owners.
- Expanded the single indirect scheduler call at `0x20B7E` into eight possible target edges from the bounded `off_21744` pointer table; the target set includes `loc_369D0` as entry 2.
- Resolved the four stack-spill-proven `sub_71F74` calls at `0x72044`, `0x7207A`, `0x7218E` and `0x721E4`.
- Final WO65120 products: 6,130 graph edges, 1,875 matching summary rows, 228 unresolved observations and 25 dispatch entries. The summary was recomputed from the graph with zero mismatches.
- The master function index, node index, function-call relationship atlas and ROM/RAM access shards remain pinned to their earlier candidate snapshot. They are not claimed to be synchronized until code-PC access ownership can be reattributed across the newly separated callback/continuation blocks and shard counts validated atomically.

WO90394 remains IN_PROGRESS. Full function census, master atlas/access reconciliation and Z17 child-to-DTC mapping remain open.


## 13. Bounded function-index and access-shard reattribution — 2027-01-02

This update applies the locally supported entry/extent findings from pinned-LST boundary batches 01–03 to the master function index and address-access relationships. It is an additive, bounded atlas correction, not a whole-image function census.

### 13.1 Function index corrections

The master function index now contains **1,882 rows**: the original 1,877 candidates plus five separately adjudicated entry candidates:

| Entry | Supported interval | Role |
|---|---|---|
| `loc_AE670` | `[0xAE670,0xAE6D6)` | Address-table-referenced callback/worker entry; selector/owner unresolved. |
| `loc_AF47A` | `[0xAF47A,0xAF484)` | Dispatch-table entry 3; owns call at `0xAF47C` and continuation branch. |
| `loc_36814` | `[0x36814,0x369A6)` | ROM-pointer-referenced entry; selector/owner unresolved. |
| `loc_369D0` | `[0x369D0,0x36A08)` | Eight-entry scheduler callback from `off_21744`; tail-branches to `loc_3709C`. |
| `loc_3709C` | `[0x3709C,0x3717E)` | Separate tail-entry with its own prologue and return/delay slot. |

The index now applies the local boundary corrections to `sub_AE5C4`, `sub_AF484`, `sub_366A4` and `sub_37074`. The supported `sub_AE5C4` extent ends at the Z17/Z18 boundary, so its previous Z18 membership is removed. Existing caller/callee/count fields are refreshed from the reconciled 1,875-row WO65120 summary wherever an exact label join exists.

The updated label comparison yields **1,858 exact shared labels**, 24 index-only labels and 17 summary-only labels. The 17 unpromoted summary-only labels remain explicit rather than being silently folded into adjacent functions.

Two non-function nodes are retained separately: `BLOCK_0AF538` is the continuation block owned by `loc_AF47A`; `ISLAND_03675C` is the unresolved function-shaped code island, not a promoted function. The isolated `0xAF5B0` RTS/NOP remains unresolved.

### 13.2 Access ownership by exact source PC

The ROM/RAM access relations retain their original evidence rows and denominators (**1,053 ROM + 22,577 RAM = 23,630 total**). Source-node ownership was reassigned only where a source PC falls inside a locally adjudicated split:

| Source block | Access rows | New source node |
|---|---:|---|
| `[0x36814,0x369A6)` | 27 | `FN_036814` |
| `[0x369D0,0x36A08)` | 1 | `FN_0369D0` |
| `[0x3709C,0x3717E)` | 8 | `FN_03709C` |
| `[0xAE670,0xAE6D6)` | 2 | `FN_0AE670` |
| `[0xAF538,0xAF594)` | 4 | `BLOCK_0AF538` |

Thus **42** access rows change source-node owner. A further 13 rows lie inside the corrected `sub_AF484` and `sub_37074` bodies and correctly remain attached to those shortened function nodes. No access row falls inside `[0x3675C,0x36812)`; no access owner is fabricated for the orphan code island. The six RAM shard denominators remain unchanged (4,500 + 4,500 + 4,500 + 4,500 + 4,500 + 77).

### 13.3 Rebuilt typed base relationship graph

The master relationship file is now rebuilt with populated source/destination node IDs, relationship types, directions and evidence provenance. It contains **10,405 rows**:

| Relation family | Rows |
|---|---:|
| Function → physical region memberships | 1,902 |
| Function → functional zone memberships | 1,771 |
| Resolved call / possible-target edges | 6,130 |
| Explicit unresolved indirect-call edges | 228 |
| Vector → ISR-handler edges | 342 |
| Dispatch-table → target edges | 25 |
| Tail/continuation control transfers | 2 |
| ROM pointer-literal → code-entry references | 2 |
| Original-label alias edges | 3 |

Validation: **10,405** unique edge IDs; every edge has populated source/destination IDs, relationship type, direction, evidence artifact, evidence hash and status; zero dangling node references; zero duplicate IDs. The **7,889-row** node index includes the five new function entries, continuation and orphan-island nodes, the `off_21744` dispatch table, and two typed ROM pointer-literal nodes. All 23,630 ROM/RAM access rows reference existing nodes.

The current WO65120 summary remains exact against the current call graph (1,875 rows; zero incoming/outgoing count mismatches). This does not close the 24 index-only / 17 summary-only label boundary.

### 13.4 Current limits and disposition

The index still contains candidate-derived extents for unreviewed functions. No complete instruction-level function census is claimed. The following remain open: remaining indirect/unhandled observations; code island `0x3675C`; isolated `0xAF5B0`; full Z17 child-to-DTC mapping; and broader semantic coverage across the image. The separate `0x219C4 → loc_AE670` owner is now resolved to entry 83 of the 122-entry `sub_20DCE` callback table; see the 2027-01-02 callback-table reconciliation.

WO90394 remains **IN_PROGRESS**. No ROM, calibration, A2L, XML/XDF, tooling, ECU state or hardware was changed.


## 14. Target-ROM boundary and BSR data-record correction — 2027-01-02

[Function-boundary and BSR-decode adjudication batch 04](EL19A_FUNCTION_BOUNDARY_AND_BSR_DECODE_ADJUDICATION_BATCH_04_2027-01-02.md) adds a bounded local correction from direct target-ROM byte inspection.

### 14.1 `sub_5C34` extent

The prior 68,020-byte WO65116 candidate interval `[0x5C34,0x165E8)` is not supported by the target bytes at its local return. `RTS` is at `0x5C78`, and the executed return-delay-slot instruction is at `0x5C7A`. The corrected local extent is **`[0x5C34,0x5C7C)`, 72 bytes**, wholly inside R02. This correction removes the former R03–R22 memberships from the function node. No ROM/RAM access row was assigned to the old `FN_005C34` node, so access shard denominators are unchanged. This is a bounded boundary ruling, not a complete instruction-level census.

### 14.2 BSR-shaped words rejected as executable calls

Four BSR words in data-record regions were decoded arithmetically and checked against target-ROM source/target bytes:

| Source PC | Word | Arithmetic target | Data disposition |
|---:|---:|---:|---|
| `0x1659E` | `B36C` | `0x16C7A` | R22 record word → R23 Mode-06 record data. |
| `0x165B6` | `B4CC` | `0x16F52` | R22 record word → R24 active record data. |
| `0x165CE` | `B69C` | `0x1730A` | R22 record word → R25 all-`FF` erased fill. |
| `0x16C7A` | `B474` | `0x17566` | R23 Mode-06 record word → R25 all-`FF` erased fill. |

The first two had been counted as resolved direct BSR call edges; the latter two were in the unresolved-BSR register. All four are now represented as typed non-code BSR-word observations, and the target labels `loc_16C7A`/`loc_16F52` are data-address labels, not function entries.

The superficially similar `0x20404` BSR word still remains unresolved: it is at the start of R28 LOGIC immediately before `INT_ATU31_IMI3A`; this bounded pass does not prove its source code/data ownership. It has not been removed from the unresolved register.

### 14.3 Recomputed source products

| Product | Previous | Current |
|---|---:|---:|
| WO65120 resolved call-target edges | 6,130 | **6,128** |
| WO65120 unresolved observations | 228 | **226** |
| WO65120 function-summary rows | 1,875 | **1,873** |
| Master function-index rows | 1,882 | **1,882** |
| Master node rows | 7,889 | **7,891** |
| Master typed relationship rows | 10,405 | **10,385** |

The rebuilt summary exactly matches the retained call graph: **6,128 outgoing and 6,128 incoming target edges**, with zero count mismatches. Exact label joins are now 1,858 shared, 24 index-only and 15 summary-only. The master relationship graph now contains 1,882 R memberships, 1,771 Z memberships, 6,128 call/possible-target edges, 226 unresolved-call edges, 342 vector/ISR edges, 25 dispatch-target edges, two tail/continuation edges, two ROM-pointer edges, three alias edges and four explicit non-code BSR-decode edges.

Validation: 10,385 unique relationship IDs; every edge has populated source/destination IDs, relationship type, direction and evidence provenance; zero dangling references, duplicate IDs or blank required fields. All 23,630 ROM/RAM access rows remain unchanged and continue to reference existing nodes.

WO90394 remains **IN_PROGRESS**. Remaining indirect JSRs, the ambiguous `0x20404` BSR, other code/data and function-boundary cases, pointer-selector ownership, orphan code blocks, whole-image function census and Z17 child-to-DTC mapping remain open. No ROM, calibration, A2L, XML/XDF, scanner, parser, generator, ECU state or hardware was changed.


## 15. Callback-table ownership reconciliation — 2027-01-02

The earlier open owner for `0x219C4 → loc_AE670` is closed by the target-pinned callback/snapshot traces and the completed WO65030 table reconciliation.

- `sub_20DCE`, entered by `INT_TRAPA62`, iterates the 122-entry big-endian callback table beginning at `0x2187C` (loop `0x2120C–0x21218`).
- `0x219C4 - 0x2187C = 0x148 = 82×4`; it is zero-based slot 82 / one-based entry 83.
- The pointer word at `0x219C4` is `0x000AE670`, targeting the locally boundary-adjudicated `FN_0AE670` interval `[0xAE670,0xAE6D6)`.
- `0x219C0` is only the suffix start at slot 81 of this same table; it is not an independent 41-entry dispatcher. The table's last pointer begins at `0x21A60`.
- Added typed graph node `CALLBACK_TABLE_02187C` and three edges for scheduler iteration, entry-word membership and target resolution. The index/node/relationship products retain evidence provenance and explicit status.

The old `VECTOR_02187C` / `I277` row is now reclassified as a legacy static code-pointer scan observation: the generator's broad `.data.l` scan did not validate a CPU vector slot, and this address is proven callback-table slot 0. Its provenance remains preserved; it is not accepted as a separate CPU-vector execution route. The separate `0x217F4 → loc_36814` owner is now resolved to entry 38 of the 62-entry ATU31 callback table; see Section 16. This correction establishes callback reachability for `loc_AE670`; it does not assign VVT/VTC physical meaning, a board pin, hardware output or callback wall-clock cadence.

Evidence: `EL19A_MASTER_FUNCTION_CALLBACK_TABLE_OWNER_RECONCILIATION_2027-01-02.md`; earlier sources `CONTROL/WO65030.md`, `EL19A_CHANNEL7_BFR7B_STATE_PATH_TRACE_2026-12-25.md` and `EL19A_350Z_INTAKE_CAM_MAP_CORRELATION_2026-12-25.md`.


## 16. ATU31 callback-table ownership reconciliation — 2027-01-02

The earlier open owner for `0x217F4 → loc_36814` is closed by the independently established ATU31 grouped-dispatch architecture and target pointer value.

- `sub_209A6`, called by `INT_ATU31_IMI3A`, dispatches the 62-entry big-endian callback table at `0x21760` under `FFFF8641` status gates. The callback loop is at `0x20C4C–0x20C64`.
- `0x217F4 - 0x21760 = 0x94 = 37×4`: the pointer is zero-based slot 37 / one-based entry 38.
- The word at `0x217F4` is `0x00036814`, targeting the locally boundary-adjudicated `FN_036814` interval `[0x36814,0x369A6)`.
- Added typed graph node `CALLBACK_TABLE_021760` and three proven edges for dispatcher ownership, entry-word membership and entry-target resolution.
- This is a separate table from the 122-entry `sub_20DCE` callback table at `0x2187C`. Do not merge their scheduling gates, callback indexes or timing.

The older `VECTOR_0217F4` / `I243` row is now reclassified as a legacy static code-pointer scan observation: this address is proven ATU31 callback-table slot 37, not a separately established CPU-vector slot. The callback-table evidence does not prove a separate CPU-vector execution path. Entry 38 is eligible only when the relevant ATU31 group is selected; it is not established to run on every serviced interrupt. No sensor, actuator, VVT/VTC function, board pin, physical output or real-world period is assigned.

Evidence: `EL19A_MASTER_FUNCTION_ATU31_CALLBACK_TABLE_OWNER_RECONCILIATION_2027-01-02.md`; sources include `CONTROL/WO65021.md`, the ATU31 first-slot-41 audit, the January 2 ATU31 static lane, the WO65120 map and function-boundary batch 02.


## 17. WO65120 ISR-map pointer-classification correction — 2027-01-02

Inspection of the committed `WO65120_call_graph_generator.py` established that the generated “ISR vector map” scans all 4-byte `.data.l` declarations in `[0x20000,0x21A64)` whose values match code labels. It does not verify CPU vector-slot ownership. The 342 map rows are therefore static code-pointer candidates unless independently validated; the generator and original TSV remain unchanged.

Two map hits now have exact callback-table classifications:

- `0x217F4 → 0x00036814`: slot 37 / entry 38 of the 62-entry `sub_209A6` ATU31 group at `0x21760`.
- `0x2187C → 0x000836EC`: slot 0 / entry 1 of the 122-entry `sub_20DCE` TRAPA62 callback table.

The graph retypes legacy node IDs `VECTOR_0217F4` and `VECTOR_02187C` as `STATIC_CODE_POINTER_CANDIDATE`, reclassifies edges `I243` and `I277` as legacy pointer-map observations, adds pointer node `ROMPTR_02187C`, and adds edges `CBT4–CBT5` to represent the first TRAPA62 callback entry explicitly. No other rows in the 342-row population are blanket-reclassified; their CPU-vector or callback role remains unadjudicated pending independent evidence.

This resolves the two known source-role conflicts without claiming the full CPU vector table boundary or reclassifying all generated rows. Evidence: `EL19A_WO65120_VECTOR_MAP_POINTER_CLASSIFICATION_AUDIT_2027-01-02.md`.


## 18. Sequential 122-entry TRAPA62 callback sweep and sub_20DCE boundary — 2027-01-02

The pinned EL19A listing establishes that `off_2187C` is a 122-longword callback table traversed sequentially by `sub_20DCE`. It is not a status-gated selector with one mutually exclusive target per invocation.

- The table occupies `[0x2187C,0x21A64)`: 488 bytes, 122 big-endian U32 pointers. Every slot was decoded from the pinned LST, all 122 targets are distinct, and each target is a code entry.
- At `0x2120C`, `mov #0x7A,r13` establishes the 122-iteration count. At `0x2120E`, R14 is loaded with the table base; `0x21210` reads the current pointer; `0x21212` executes `jsr @r2`; and `0x21214` advances the table pointer in the JSR delay slot. `dt r13` and the branch at `0x21216–0x21218` repeat the sequence for all slots.
- The first and 83rd entries retain their more detailed pointer-word chains: slot 0 at `0x2187C → 0x000836EC` and slot 82 at `0x219C4 → 0x000AE670`. The latter remains `loc_AE670` / entry 83. Slot 119 points to `loc_2131C`; slots 120 and 121 point to `update_14A2_counter_and_track_max` at `0x09A786` and `evaluate_status_and_store_8630` at `0x024910).
- Master typed relationships now include 122 sequential table-call edges from `FN_020DCE` at `0x21212` and 122 slot-to-target edges from `CALLBACK_TABLE_02187C`. Each records the zero-based slot, one-based entry, pointer-word address, resolved target and sequential-sweep semantics. The dispatch register contains 122 corresponding rows.
- The earlier overlapping candidate extents are superseded. `sub_20DCE` is `[0x20DCE,0x212C0)`, with RTS at `0x212BC` and executed R8-restore delay slot at `0x212BE`. The old `sub_20FEA` symbol is an interior label/basic block, not a separate function entry. `[0x212C0,0x2131C)` is the intervening data/literal area. `loc_2131C` is a separate callback entry with extent `[0x2131C,0x21406)`, RTS at `0x21402` and executed R9-restore delay slot at `0x21404`; GBR `FFFF2150` is established at `0x21378`.
- The nine direct call edges at `0x21350`, `0x21354`, `0x21358`, `0x213D4`, `0x213D8`, `0x213DC`, `0x213E0`, `0x213E4`, and `0x213E8` now belong to `loc_2131C`. Their previous source owner `FN_020FEA` has been removed from the function index and retained as `BLOCK_020FEA`.
- Memory access rows were reattributed by exact source PC: 61 to the corrected `FN_020DCE` extent and four to `FN_02131C`. All 23,630 access rows remain present (1,053 ROM and 22,577 RAM); none remains assigned to `FN_020FEA`.
- Current integrated counts: 1,882 function-index rows; 7,946 nodes; 10,636 typed relationships; 6,250 resolved call-target edges; 225 unresolved indirect/unhandled observations; 1,993 call-summary rows; and 147 dispatch rows. The summary recomputes exactly from the graph (zero incoming/outgoing mismatches); every relationship endpoint resolves and all relationship IDs are unique.
- The `0x21212` sequential table call is resolved. The seven further register-indirect JSRs at `0x21234`, `0x2123C`, `0x21244`, `0x2124C`, `0x21254`, `0x21270`, and `0x21284`, plus three earlier sites at `0x21000`, `0x210D0`, and `0x210E8`, are now resolved as fixed-helper calls in Section 19. The full 340-row remainder of the broad pointer-map scan is still unadjudicated for CPU-vector ownership; no complete CPU vector-table boundary is claimed.

Evidence: [Sequential callback-table and function-boundary adjudication batch 05](EL19A_SEQUENTIAL_CALLBACK_TABLE_AND_FUNCTION_BOUNDARY_ADJUDICATION_BATCH_05_2027-01-02.md), the current WO65120 call graph/summary/unresolved/dispatch registers, and the pinned annotated listing. This is local boundary and callback-table adjudication, not completion of the whole-ROM function census or proof of physical actuator/sensor semantics.


## 19. sub_20DCE fixed-helper register callsite resolution — 2027-01-02

The ten formerly unresolved register-indirect calls in `sub_20DCE` have fixed helper targets from the pinned listing and WO65031 residual-transfer audit.

- `R11` is loaded with `0x0002245C` by `mov.l off_20E78,r11` at `0x20E18`. Eight calls at `0x21000`, `0x210D0`, `0x210E8`, `0x21234`, `0x2123C`, `0x21244`, `0x21270` and `0x21284` target `sub_2245C`.
- `R9` is loaded with `0x00021F3C` by `mov.l off_20EA0,r9` at `0x20E32`. Two calls at `0x2124C` and `0x21254` target `copy_longwords_by_size`.
- The two helper entries are already in the function index and their argument contracts remain unchanged. These are fixed helper calls, not callback-table dispatches or runtime-selected targets.
- Added ten resolved register-call edges and retyped the ten original callsite nodes. Removed exactly the ten matching unknown-target placeholders and unresolved edges. No ROM/RAM access record or function extent changed.

The graph now has 7,936 nodes and remains at 10,636 typed relationships; resolved call edges rise to 6,260 and unresolved observations fall to 215. The 1,993-row function summary recomputes against the call graph with zero mismatches. The Master Function Index remains at 1,882 function rows; the relevant outgoing/incoming counters are updated for `sub_20DCE`, `sub_2245C` and `copy_longwords_by_size`.

Evidence: [sub_20DCE fixed-helper register callsite resolution](EL19A_SUB_20DCE_FIXED_HELPER_REGISTER_CALLSITE_RESOLUTION_2027-01-02.md), `CONTROL/WO65031.md`, `CONTROL/WO65103.md`, and the pinned current annotated listing. The full function census and other unresolved indirect observations remain open; no physical semantics are inferred.


## 20. Index-only candidate and ATU31 callback reconciliation — batch 06 (2027-01-02) — snapshot superseded by §21

The review of the remaining 20 function-index entries without exact call-summary label matches is complete for this bounded batch. Thirteen remain as legitimate reset/exception or interrupt-returning roots; these naturally lack ordinary function-call callers. The other seven boundary corrections comprise three false function entries from the index-only set and four related split/ownership corrections across the surrounding callback/copy code.

- Rejected `glb_21F98` at `0x21F98` as a function: it is the 16-word code-pointer table embedded in `copy_longwords_by_size`. The owning function is now `[0x21F3C,0x21FFC)`.
- Rejected `def_42112` at `0x421AC` as a function: it is the switch default arm inside `sub_41F60`; the parent extent is now `[0x41F60,0x422BA)`.
- Rejected `callback_update_9A66_entries` at `0xB00E0` as a function: it is an internal branch block in `loc_B0060). The newly represented table callback entry is `[0xB0060,0xB010C)`.
- Rejected the summary-matched interior candidates `call_sub_B0850` (`0xB0220`) and `cleanup_finalize_sub_B3FB8` (`0xB0590`) as separate function entries; both are now part of `callback_process_records_dispatch_30`, whose full extent is `[0xB01F4,0xB05A8)`.
- Retained the remaining real roots: the reset hand-off `alt_Poweron_Reset`; helper `sub_22008`; WDT, NMI, ATU51, ATU11, ATU31, SCI and HCAN handlers with their target-verified `RTE` instructions and delay slots; the six-byte `sub_ABADA` BSRF helper; and callbacks `callback_clear_30_entry_flags` / `callback_process_records_dispatch_30`.
- Shortened `INT_SCI0_RXI0` to `[0xAD094,0xAD11C)` and `INT_HCAN1_OVR1` to `[0xAFB1A,0xAFB7A)`; the HCAN handler's return is its `RTE 0xAFB76` plus NOP delay slot, not the later RTS stubs.
- Reattributed 17 ROM/RAM access records by exact source PC: eight from the switch-default pseudo-node to `FN_041F60`, two from `sub_AFE5A` to `loc_B0060`, six from `call_sub_B0850` to `callback_process_records_dispatch_30`, and one at `0xABCE0` from `sub_ABADA` to independent block `loc_ABCDA`. All 23,630 access rows remain present and all six RAM shard counts are unchanged.

### ATU31 callback table integration

The 62-entry `off_21760` table, owned by `sub_209A6` from `INT_ATU31_IMI3A`, is now fully represented in the target call graph, dispatch register, node index and typed relationship graph. It spans `[0x21760,0x21858)), consists of 62 unique big-endian U32 targets, and is iterated sequentially under the `FFFF8641` status gates. The table pointer is loaded at `0x20C56), read at `0x20C5C), called by `JSR @R2` at `0x20C5E`, and incremented in the delay slot at `0x20C60`.

The important entries are slot 3 / entry 4 `0x2176C → loc_B0060`, slot 4 / entry 5 `0x21770 → callback_clear_30_entry_flags`, slot 6 / entry 7 `0x21778 → callback_process_records_dispatch_30`, and slot 37 / entry 38 `0x217F4 → loc_36814`. This is a separate table from the 122-entry TRAPA62 `off_2187C` table; neither is being treated as the CPU vector table.

The 61 remaining broad-scan `VECTOR_TO_ISR_HANDLER` rows in the `0x21760–0x21858` table-word range were removed and replaced by callback-entry-word/slot-target relationships. The older `0x217F4` pointer-word reclassification is retained. The other 279 broad pointer-map rows still require independent source-role review; no full CPU-vector boundary is claimed.

### Reconciled current master counts

| Product | Current |
|---|---:|
| Function index rows | **1,878** |
| Node index rows | **7,937** |
| Typed relationships | **10,696** |
| Resolved call-target edges | **6,324** |
| Unresolved call observations | **213** |
| Function-call summary rows | **2,053** |
| Dispatch rows | **209** |
| ROM/RAM access rows | **23,630** (1,053 ROM + 22,577 RAM) |

The two callback tables now contribute **184 sequential invocation edges** and **184 slot-to-target relationships** in total (122 for `off_2187C`, 62 for `off_21760`). The graph has zero dangling endpoints, zero duplicate edge IDs, and no missing required relationship/provenance fields. The call summary recomputes exactly from the graph with zero incoming/outgoing mismatches; function-index call counters match the summary. The unresolved register and unresolved master-graph edges both contain 213 observations, with the newly resolved `0x20C5E` and `0x20F5A` removed from both.

WO90394 remains **IN_PROGRESS**. Thirteen unmatched index-only rows remain as reset/interrupt roots; the whole-ROM function census is not complete. The other 279 broad pointer-map rows, remaining whole-image indirect calls, the `0x3675C` orphan code island, the `0xAF5B0` RTS/NOP island, Z17 child-to-DTC/slot mapping, and physical endpoint/units where not target-proven remain open. No ROM, calibration, A2L, XML/XDF, tooling, ECU state or hardware was changed.


## 21. sub_86D9C R5 fixed-helper callsite resolution and graph integrity repair — 2027-01-02

The pinned listing resolves the 21 remaining `JSR @R5` observations in the indexed `sub_86D9C` interval to the fixed helper `sub_224EC` at `0x000224EC`. At `0x873A8` and `0x873D4`, the same literal `off_8755C` loads `0x224EC` into R5; the delay slots at `0x873B0` and `0x873DA` preserve that pointer in the same stack slot `@(-h'FF1C+arg_FF58,r15)`. Each of the 21 callsites reloads that slot immediately before `JSR @R5`. The two literal-backed direct calls at `0x873AE` and `0x873D8` independently anchor the value to `sub_224EC`. A bounded pinned-listing search found the two stores, 21 reloads and one unrelated stack-slot use at a different offset; no other writer to this exact slot was found in the search.

The 21 resolved PCs are: `0x873B8`, `0x873C2`, `0x873E6`, `0x873F4`, `0x87412`, `0x87422`, `0x87442`, `0x8744E`, `0x8746C`, `0x8747A`, `0x8748A`, `0x87498`, `0x874A6`, `0x874B4`, `0x874C2`, `0x874D0`, `0x874E0`, `0x87580`, `0x8759E`, `0x875AE`, `0x875BE`. The original callsite node IDs are retained as `RESOLVED_REGISTER_CALLSITE` observations; their 21 unknown-target placeholder nodes and 21 unresolved edges are removed. Twenty-one fixed-helper edges (`FIXEDJSR002–FIXEDJSR022`) now connect `FN_086D9C` to `FN_0224EC`. `sub_86D9C` changes from 24 to 45 outgoing calls; `sub_224EC` changes from 601 to 622 incoming calls. The call summary and function-index counters match the revised call graph. Both function extents remain index-derived candidates; this is a call-target-only adjudication.

A graph-integrity check found two duplicate relationship IDs on batch-06 `loc_B0060` membership rows. Only those identifiers were re-keyed: the second `R1` became `R1904`, and the second `Z1` became `Z1773`; the endpoint, relationship type, direction, source PC, span, details and provenance fields are unchanged. See `EL19A_MASTER_FUNCTION_RELATIONSHIP_EDGE_ID_COLLISION_REPAIR_2027-01-02.md`.

### Reconciled master counts after §21

| Product | Current |
|---|---:|
| Function index rows | **1,878** |
| Node index rows | **7,916** |
| Typed relationships | **10,696** |
| Resolved call-target edges | **6,345** |
| Unresolved call observations | **192** |
| Function-call summary rows | **2,053** |
| Dispatch rows | **209** |
| ROM/RAM access rows | **23,630** (1,053 ROM + 22,577 RAM) |

The typed graph has zero dangling endpoints, zero duplicate node IDs and zero duplicate relationship IDs. The call graph and summary have zero incoming/outgoing mismatches; function-index call counters match the summary. All 23,630 memory-access rows and the six RAM-shard denominators are unchanged. The whole-ROM function census remains incomplete; Z17 child-to-DTC/slot mapping and the other previously listed atlas gaps remain open. No ROM, calibration, A2L, XML/XDF, ECU state or hardware was changed.

## 22. R6 indirect-call reconciliation — batch 07 (2027-01-02)

The largest unresolved register group, R6, has been reconciled against documented stack/literal provenance, event-dispatch traces, and two complete sequential dispatcher tables.

- **41 R6 call instructions** are resolved: 36 fixed-helper calls, three event-dispatch calls to `sub_71F74`, and two table-dispatch calls with 17 total alternative targets.
- The table calls are `0x20990` / `dword_21A64` (nine entries) and `0x20A1C` / `dword_216EC` (eight entries). Fifteen existing, previously unindexed code-target nodes are reclassified as code-entry candidates only; no function boundaries or semantics are inferred.
- WO65120 now contains **6,401 resolved call-target edges**, **151 unresolved observations** (43 R6 plus 108 non-R6), and a recomputed **2,068-row** call summary.
- The master function index remains **1,878 rows**, with affected existing call fields synchronized. The node index is **7,875 rows** and the typed relationship graph is **10,711 rows**; all relationship endpoints are validated.

The 43 remaining R6 calls are itemized in `EL19A_R6_INDIRECT_CALL_RECONCILIATION_BATCH_07_2027-01-02.md`. The whole-ROM function census, Z17 child-to-DTC/slot mapping, remaining non-R6 observations and pointer-map ownership questions stay open. No ROM, calibration, XML/XDF, A2L, LST, ECU state or hardware was changed.

## 23. R6 indirect-call reconciliation — batch 08 (2027-01-02)

- Added `EVIDENCE/EL19A_R6_INDIRECT_CALL_RECONCILIATION_BATCH_08_2027-01-02.md`, using the exact pinned NEXT6_16 listing.
- Resolved six previously open `sub_65EBA` R6 calls (`0x65FA2, 0x65FAE, 0x65FBA, 0x65FC6, 0x65FD2, 0x65FDE`) to `sub_228F0`. Each reloads `[SP]`, seeded by the literal-target call at `0x65F8E` and saved in its delay slot at `0x65F90`.
- Resolved five previously open `sub_5293C` R6 calls (`0x52A40, 0x52AEA, 0x52B06, 0x52B16, 0x52B26`) to `sub_224EC`. Their stack-slot producers are the literal-annotated calls at `0x52A1A, 0x52A36, 0x52ADE, 0x52AFC` with R6 saves in the corresponding delay slots.
- Replaced 11 unresolved call observations/typed edges with 11 stack-proven resolved edges. WO65120 now has **6,412 resolved edges**, **140 unresolved observations** (32 R6 and 108 non-R6), and the **2,068-row** call summary. The master function index remains **1,878** rows; node index becomes **7,864** after removing 11 unknown target placeholders; typed relationships remain **10,711** rows.
- Updated only call-count fields for `sub_65EBA`, `sub_5293C`, `sub_228F0`, and `sub_224EC`. Function extents remain index-derived candidates; no function entry or semantic identity is promoted.
- Whole-ROM function census, Z17 child-to-DTC/slot mapping, remaining 32 R6 calls, 108 non-R6 observations, and pointer-map ownership questions remain open. No ROM, calibration, A2L, XML/XDF, annotated listing, ECU state or hardware was changed.

## 24. R6 indirect-call reconciliation — batch 09 (2027-01-02)

- Added `EVIDENCE/EL19A_R6_INDIRECT_CALL_RECONCILIATION_BATCH_09_2027-01-02.md`, pinned to the exact NEXT6_16 annotated listing.
- Resolved four formerly unresolved `sub_6664A` R6 calls (`0x666C6, 0x6675E, 0x66834, 0x669E8`) to `sub_220C0`. Each target is independently seeded by a literal `sub_220C0` call, stored to frame slot `0x5C+var_50` in the JSR delay slot, then reloaded before the indirect call.
- Resolved four formerly unresolved `sub_543CC` R6 calls (`0x54CDA, 0x54CE4, 0x54CEE, 0x54CF8`) to `sub_224EC`. The literal helper call at `0x54CD0` saves R6 to `[SP+0x10]` in its delay slot at `0x54CD2`; each indirect site reloads that exact slot immediately before JSR.
- Replaced eight unresolved call observations/typed edges with eight stack-proven resolved edges. WO65120 now has **6,420 resolved edges**, **132 unresolved observations** (24 R6 and 108 non-R6), and the **2,068-row** call summary. The master function index remains **1,878** rows; node index becomes **7,856** after removing eight unknown-target placeholders; typed relationships remain **10,711** rows.
- Updated only call-count fields for `sub_6664A`, `sub_543CC`, `sub_220C0`, and `sub_224EC`. Existing function extents remain index-derived candidates; no function entry or semantic identity is promoted.
- Whole-ROM function census, Z17 child-to-DTC/slot mapping, remaining 24 R6 calls, 108 non-R6 observations, and pointer-map ownership questions remain open. No ROM, calibration, A2L, XML/XDF, annotated listing, ECU state or hardware was changed.


## 25. R6 indirect-call reconciliation — batch 10 (2027-01-02)

- Added [batch 10 evidence report](EL19A_R6_INDIRECT_CALL_RECONCILIATION_BATCH_10_2027-01-02.md), pinned to the exact NEXT6_16 annotated listing.
- Resolved two R6-indirect calls in the indexed `sub_808BC` owner interval: `0x80D34` and `0x80D64` both target `sub_71F74`. Each site reloads `[SP+0x14]`, seeded by the literal `off_80DF4 = 0x71F74` load and saved in the delay slot of the preceding direct `JSR @R6` call to that same helper.
- Replaced two unresolved call observations/typed edges with two stack-proven call relationships. The function index remains **1,878 rows**; the node index becomes **7,854 nodes** after removing two unknown-target placeholders; typed relationships remain **10,711 rows**.
- WO65120 now contains **6,422 resolved call-target edges**, **130 unresolved observations** (**22 R6 + 108 non-R6**), and the **2,068-row** call summary. Only call counters for indexed owner `sub_808BC` and target `sub_71F74` were incremented.
- The current `sub_808BC` extent remains an index-derived candidate; this pass does not adjudicate that boundary. Branch feasibility, runtime invocation and helper semantics remain unproven. The three neighboring sites that only reload caller-supplied `[SP+0x20]` remain unresolved. No ROM/calibration/A2L/XML/XDF/annotated-listing/ECU/hardware changes.


## 26. R6 indirect-call reconciliation — batch 11 (2027-01-02)

- Added [batch 11 evidence report](EL19A_R6_INDIRECT_CALL_RECONCILIATION_BATCH_11_2027-01-02.md), pinned to the exact NEXT6_16 annotated listing.
- Resolved three R6-indirect calls in indexed owner `sub_A6E1C` (`0xA6F04, 0xA7048, 0xA7052`) to `sub_227E4`. The literal pointer `off_A70F8` is loaded before direct helper calls and stored in frame slot `[SP+0x10+var_C]` in their JSR delay slots; each indirect site reloads that same slot.
- Resolved `0x51310` in indexed owner `sub_51274` to `sub_224EC`. Literal `off_513A4 = 0x224EC` is loaded at `0x51300`, saved to `[SP]` in direct-call delay slot `0x51308`, and reloaded at `0x5130E` before `JSR @R6`.
- Replaced four unresolved call observations/typed edges with four stack-proven call relationships. Function index remains **1,878 rows**; node index becomes **7,850 nodes**; typed relationships remain **10,711 rows**.
- WO65120 now has **6,426 resolved call-target edges**, **126 unresolved observations** (**18 R6 + 108 non-R6**), and **2,068 summary rows**. Only call counters for `sub_A6E1C`, `sub_51274`, `sub_227E4`, and `sub_224EC` were updated.
- Existing function extents remain index-derived candidates; branch feasibility, runtime invocation and helper semantics are not established. No ROM/calibration/A2L/XML/XDF/annotated-listing/ECU/hardware changes.

## 27. R6 indirect-call reconciliation — batch 12 (2027-01-02)

- Resolved `0x20BE4` in `sub_209A6` through the bounded six-entry table `dword_21858` (loop indices `0..5`). Static destinations: `0x253A2`, `0x3470C`, `0x347C4`, `0x43C40`, `0x5337E`, and `0x70C4C`; `0x43C40` is a return/locret label.
- Batch 12 state: **6,432 resolved edges**, **125 unresolved ledger records** (**17 R6 + 108 non-R6**), **2,068 summary rows**, **1,878 function-index rows**, **7,850 nodes**, **10,717 relationships**.

## 28. R6 indirect-call reconciliation — batch 13 (2027-01-02)

- Resolved `0x20C7E`, `0x20CA4`, and `0x20CB0` in `sub_209A6` to `sub_2245C` from the literal `off_20E78 = 0x2245C` spill/reload chain through `[SP+0x30]`.
- Resolved `0x0B25D6` in `sub_B2300` to `sub_21AC0`; both incoming branches seed `[SP]` with `0x21AC0` before the common reload.
- Batch 13 state: **6,436 resolved edges**, **121 unresolved ledger records** (**13 R6 + 108 non-R6**), **2,068 summary rows**, **1,878 function-index rows**, **7,846 nodes**, **10,717 relationships**.
- Target identity only; function boundaries, runtime reachability, and helper semantics remain open.

## 29. R6 indirect-call reconciliation — batch 14 (2027-01-02)

- Resolved `0x35F8` in `sub_3458` to seven static alternatives via the `+12` field of the bounded 24-byte record table at `0x4D84`; the `FFFF821D` selector map at `0x4E2C` bounds the index to `0..6`.
- Classified `0x35C4` as statically suppressed because the `+8` field is zero for every valid record and the null guard bypasses the JSR.
- Batch 14: **6,443 resolved edges**, **119 unresolved records** (**11 R6 + 108 non-R6**), **2,068 summary rows**, **1,878 function-index rows**, **7,851 nodes**, **10,722 relationships**. Seven destinations remain labels, not function promotions.

## 30. R6 indirect-call reconciliation — batch 15 (2027-01-02)

- Added [stack-pointer provenance report](EL19A_R6_56AAA_CALLBACK_STACK_POINTER_PROVENANCE_V1_2027-01-02.md).
- Resolved `0x575F8`, `0x577BE`, and `0x577E4` in `sub_56AAA` to `sub_21AC0`. All three reload R6 from `[SP+0x20]` in the active callback frame. Both reaching branches store the exact ROM literal `off_573C0 = 0x21AC0` into that slot (`0x571B6` or `0x571EA`), and no intervening replacement occurs before the three callsites.
- Batch 15 state: **6,446 resolved edges**, **116 unresolved records** (**8 R6 + 108 non-R6**), **2,068 summary rows**, **1,878 function-index rows**, **7,848 nodes**, **10,722 typed relationships**.
- Three unresolved observations/untyped edges were replaced by three stack-proven edges. Function extents remain index-derived candidates; branch feasibility, runtime invocation, and helper semantics remain unproven. No ROM, calibration, A2L, XML/XDF, annotated listing, ECU state, or hardware was changed.
