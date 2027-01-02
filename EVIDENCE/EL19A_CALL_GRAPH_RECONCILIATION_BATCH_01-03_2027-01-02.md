# EL19A controlled call-graph reconciliation — boundary batches 01–03

**Date:** 2027-01-02  
**Disposition:** Partial, controlled reconciliation of WO65120 call graph products against pinned-LST boundary adjudications. The master function/access atlas was intentionally not regenerated in isolation.

## 1. Source identity and preconditions

- Repository head before reconciliation: `26698d9761811b27ab46c25a8f928f94ea125421`; repository main advanced during the preparation window to `11cd0271aa7f2796eceb84f4d4038d618c9cd40f` before the WO65120 files were updated.
- Target ROM: `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`, MD5 `46991697c502052752a2cabcb84c9e27`.
- Pinned annotated listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`, 27,045,080 bytes.
- Baseline WO65120 graph blob: `9753731619af9c5b7c14fdb23b1b898f4a89186e`.
- Baseline WO65120 function call summary blob: `1bd318b15fa540ed5b629723c7f4618517db302f`.
- Baseline unresolved call register blob: `7e42529410fa8026b9e9440e7073369148af7060`.
- Baseline dispatch table register blob: `d04e206ba998d4671924c43b2f475607737fa92c`.
- Applied evidence: function-boundary adjudication batches 01, 02 and 03; all pinned to the target/listing identities above.

## 2. Applied call-source ownership corrections

A total of **29 existing call edges** were reassigned to the code entry/continuation that owns the actual call instruction:

| Address group | Old source owner | Correct source owner | Edges |
|---|---|---|---:|
| `0xAE674–0xAE6CC` (14 listed call PCs) | `sub_AE5C4` | `loc_AE670` | 14 |
| `0xAF47C` | `sub_AF410` | `loc_AF47A` | 1 |
| `0xAF584` | `sub_AF484` | `loc_AF538` | 1 |
| `0x36838`, `0x368DE` | `sub_366A4` | `loc_36814` | 2 |
| `0x369D2`, `0x369D6`, `0x369EA`, `0x369F0`, `0x369F4`, `0x369F8`, `0x369FC`, `0x36A00` | `sub_366A4` | `loc_369D0` | 8 |
| `0x37108`, `0x3711E`, `0x37124` | `sub_37074` | `loc_3709C` | 3 |

The former owners now have no outgoing edges at those moved PCs. No call target was changed by these ownership moves.

### Boundary records retained for subsequent master-index reconciliation

| Entry / owner label | Pinned-LST interval | Notes |
|---|---|---|
| `sub_AE5C4` | `[0xAE5C4,0xAE63E)` | RTS `0xAE63A`; GBR restore in delay slot `0xAE63C`. |
| `loc_AE670` | `[0xAE670,0xAE6D6)` | Separate pointer-referenced entry; table selector/owner still unknown. |
| `sub_AF410` | `[0xAF410,0xAF47A)` | RTS `0xAF476`; GBR restore delay slot `0xAF478`. |
| `loc_AF47A` | `[0xAF47A,0xAF484)` | Dispatch callback entry; calls `sub_AF484`, then branches to continuation. |
| `sub_AF484` | `[0xAF484,0xAF538)` | RTS `0xAF534`; R13 restore delay slot `0xAF536`. |
| `loc_AF538` | `[0xAF538,0xAF594)` | Callback continuation with its own frame/return; owns `0xAF584`. |
| `sub_366A4` | `[0x366A4,0x3675A)` | RTS `0x36756`; R12 restore delay slot `0x36758`. |
| `loc_36814` | `[0x36814,0x369A6)` | Separate pointer-referenced entry; selector/owner unresolved. |
| `loc_369D0` | `[0x369D0,0x36A08)` | Entry 2 of `off_21744`; calls eight helpers then tail-branches. |
| `sub_37074` | `[0x37074,0x3709C)` | RTS `0x37098`; GBR restore delay slot `0x3709A`. |
| `loc_3709C` | `[0x3709C,0x3717E)` | Tail continuation with its own prologue and return; owns three calls. |
| `sub_A6B30` | `[0xA6B30,0xA6DD2)` | Locally confirmed; no graph-owner delta. |
| `sub_ABD58` | `[0xABD58,0xAC41A)` | Locally confirmed; 55 writer calls remain owned here. |
| `sub_71F74` | `[0x71F74,0x722F4)` | Locally confirmed; four stack-proven call targets now reconciled below. |

The unreferenced code island `[0x3675C,0x36812)` is still not promoted to a function. The isolated `[0xAF5B0,0xAF5B4)` RTS/NOP pair remains unresolved.

## 3. Newly resolved indirect call targets

### Scheduler callback table

The annotated listing identifies `off_21744` as the eight-longword table loaded by `sub_209A6` at `0x20B76`. The bounded loop uses R12 as its zero-based index, R14 initialized to 7, loads `off_21744[index]`, and performs `JSR @R2` at `0x20B7E`. The table symbol is `off_21744` (not `dword_21744`).

Eight possible target edges were added at the same indirect call PC:

| Index | Table slot | Static target |
|---:|---:|---|
| 0 | `0x21744` | `loc_9A4F0` (`0x9A4F0`) |
| 1 | `0x21748` | `loc_252CA` (`0x252CA`) |
| 2 | `0x2174C` | `loc_369D0` (`0x369D0`) |
| 3 | `0x21750` | `loc_37424` (`0x37424`) |
| 4 | `0x21754` | `locret_70BCC` (`0x70BCC`) |
| 5 | `0x21758` | `loc_C2A16` (`0xC2A16`) |
| 6 | `0x2175C` | `loc_9A51A` (`0x9A51A`) |
| 7 | `0x21760` | `loc_215A4` (`0x215A4`) |

The eighth entry is included even though its target is a return stub (`locret_70BCC`). The graph records these as eight **possible target edges for one indirect call instruction**, not eight distinct runtime call instructions. The dispatch register now contains all eight slots under `off_21744`.

### Stack-spill-proven callbacks in shared persistence

Four calls previously unresolved in `sub_71F74` were added as resolved stack-proven register-indirect edges:

| PC | Target | Proof |
|---:|---|---|
| `0x72044` | `sub_227E4` | R6 saved in delay slot `0x7203A`; restored at `0x72042`. |
| `0x7207A` | `sub_2272E` | R6 saved in delay slot `0x72058`; restored at `0x72076`. |
| `0x7218E` | `sub_227E4` | R6 saved in delay slot `0x72184`; restored at `0x7218C`. |
| `0x721E4` | `sub_2272E` | R6 saved in delay slot `0x721A2`; restored at `0x721E2`. |

The source owner of all four is `sub_71F74`. Its resolved outgoing call-edge count is now 18; it retains 236 incoming resolved edges in this snapshot.

## 4. Regenerated WO65120 products and validation

The graph, call summary, unresolved register and dispatch register were regenerated as one related set. Generator metadata now identifies version `WO65120-CALLGRAPH-1.2.0-ADJUDICATED` and run date `2027-01-02`.

| Product | Before | After | Final blob SHA |
|---|---:|---:|---|
| Resolved call graph edges | 6,118 | **6,130** | `edcca5e4c932ccee7f626940021838475fd47665` |
| Function summary rows | 1,862 | **1,875** | `9ba8a0cb69162d0fe472296a2fe0dee6f0a36f2c` |
| Unresolved observations | 233 | **228** | `5cdcd9a8cb9dabd924b0932d4cfa60c04c2d8fa2` |
| Dispatch-table entries | 17 | **25** | `31495e1cebcae9cbb181c8bce37210313999f2e1` |

The summary was recomputed from the regenerated call graph, preserving prior node start PCs and adding rows for the newly explicit callback/continuation labels. **All 1,875 summary rows exactly match** the graph-derived incoming/outgoing edge sets, unique caller/callee lists, edge counts, and first/last call PCs (**zero mismatches**).

Additional invariants verified:
- All 29 moved call PCs are absent under their former owner and present under the adjudicated owner.
- Eight `jsr_reg_table` edges exist at `0x20B7E`, one for each of the eight entries in `off_21744`.
- Four `jsr_reg_stack` edges exist at the four proven `sub_71F74` PCs.
- The five resolved observations `0x20B7E`, `0x72044`, `0x7207A`, `0x7218E` and `0x721E4` are absent from the unresolved register.
- The dispatch register contains exactly eight `off_21744` rows, indices 0–7.
- No additional unresolved observations were deleted by this operation.

The 8-way pointer-table expansion means graph edge count increases by eight for one call instruction. `calls_out` in the summary counts possible target edges, not distinct machine call PCs; the graph's same-PC multi-target semantics are recorded in its header.

## 5. Why the master function/access atlas was not regenerated

The following master-atlas products remain at their pre-reconciliation blob identities:

- Master function index: `a06a9b078a7d3458ddb74825d53a9f5d73616c18` (1,877 candidate rows).
- Function node index: `6562aeb2dda9b8c008d9f505eeed04d927ae7f39`.
- Function relationship register: `a2ea925a3a59b5abc143205811251bca70dd967e`.
- ROM access relationships: `df99f7f4f33b99d459419fc7ec0f0bcb15eb95f6`.
- RAM access relationship shards remain unchanged (all six parts).

This is intentional. The boundary corrections split code out of earlier candidate intervals and assign call sites to callback/continuation labels that are not in the current 1,877-entry master index. Those function nodes are also the source IDs for ROM/RAM access relationships. Updating only the function extents and call columns would leave memory-access rows attributed to obsolete owners, or require inventing access rows for newly explicit callback labels. The next atlas-index pass must reassign ROM/RAM observations by source PC across all affected code ranges, add the appropriate callback/continuation nodes, reconcile relationship edges and validate all shard row counts in the same controlled operation.

Accordingly:
- The updated WO65120 call graph and function summary are the current reconciled call-ownership record.
- The master function index, node index, call-relationship atlas and ROM/RAM access shards remain the earlier candidate-derived snapshot; they are **not claimed to be synchronized** with this WO65120 update.
- No ROM/RAM access shard denominator or function-node count is claimed to have been reconciled.

## 6. Remaining acceptance limits

This partial graph reconciliation does not close the overall work order:
- Full 1,877-candidate function census and instruction-level boundary audit remain incomplete.
- The orphan code island at `0x3675C), the table selector/owner for the pointer to `loc_36814` at `0x217F4`, and the isolated `0xAF5B0` RTS/NOP remain unresolved.
- Z17 child-to-DTC/slot mapping remains incomplete; the 55 `sub_ABD58 → sub_71F74` calls still do not prove child-to-DTC mapping.
- Remaining indirect/unhandled observations, remaining call-summary exact-label comparisons, and master atlas access-shard/denominator reconciliation remain open.

**Change control:** Static analysis and evidence tables only. No ROM, calibration, XML/XDF, A2L, ECU state, programming tool, test, or hardware bytes were changed.
