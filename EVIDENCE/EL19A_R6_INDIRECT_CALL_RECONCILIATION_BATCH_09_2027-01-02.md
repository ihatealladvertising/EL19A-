# EL19A R6 indirect-call reconciliation — batch 09

**Date:** 2027-01-02  
**Workstream:** WO90394 / Master Function Atlas  
**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**ROM MD5:** `46991697c502052752a2cabcb84c9e27`  
**Pinned listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## Disposition

This bounded pass resolves **8 of the 32 R6 observations remaining after batch 08**. Both groups are fixed-helper calls proved independently from the literal pointer producer, its delay-slot stack store, and each individual R6 reload:

- Four calls in `sub_6664A` target `sub_220C0` (`0x220C0`).
- Four calls in `sub_543CC` target `sub_224EC` (`0x224EC`).

No table alternatives or dynamic callback targets are introduced. This establishes target identity only; it does not assert a guarded call executes at runtime.

## 1. `sub_6664A` — four stack-restored calls to `sub_220C0`

The four calls use the stack-frame slot denoted in the listing as `0x5C+var_50`. Each producer independently loads `off_6689C` or `off_66B50`, annotated by the pinned listing as `0x220C0`, calls that helper directly, and saves R6 to the slot in the JSR delay slot. The later indirect call reloads the same stack-frame slot into R6 immediately before `JSR @R6`.

| Indirect call PC | Reload PC | Pointer save PC | Literal helper call PC | Exact target |
|---:|---:|---:|---:|---|
| `0x666C6` | `0x666C2` | `0x666BC` | `0x666BA` | `sub_220C0` |
| `0x6675E` | `0x6675C` | `0x66756` | `0x66754` | `sub_220C0` |
| `0x66834` | `0x66830` | `0x6682A` | `0x66828` | `sub_220C0` |
| `0x669E8` | `0x669E4` | `0x669DA` | `0x669D8` | `sub_220C0` |

All four entries show the full producer → delay-slot save → reload → indirect-call sequence. The other local branches and arithmetic do not constitute an alternate R6 target source for these specific instructions. The helper pointer is separately established at each site; no extrapolation from neighboring `sub_220C0` calls is used.

## 2. `sub_543CC` — four stack-restored calls to `sub_224EC`

The literal helper pointer is loaded into R6 at `0x54CCC` from `off_54D60`, annotated as `0x224EC`. The direct helper call at `0x54CD0` is followed by delay-slot save `0x54CD2`, which stores R6 at `[SP+0x10]`. All four unresolved indirect calls explicitly reload that same slot before `JSR @R6`.

| Indirect call PC | Reload PC | Pointer save PC | Literal helper call PC | Exact target |
|---:|---:|---:|---:|---|
| `0x54CDA` | `0x54CD8` | `0x54CD2` | `0x54CD0` | `sub_224EC` |
| `0x54CE4` | `0x54CE2` | `0x54CD2` | `0x54CD0` | `sub_224EC` |
| `0x54CEE` | `0x54CEC` | `0x54CD2` | `0x54CD0` | `sub_224EC` |
| `0x54CF8` | `0x54CF6` | `0x54CD2` | `0x54CD0` | `sub_224EC` |

The inspected sequence contains no intervening write to `[SP+0x10]` between the save at `0x54CD2` and the four reloads. The conditional branches after the helper results control whether later calls are reached; they do not alter the saved target pointer.

## 3. Ledger and master-atlas reconciliation

- Added **8** `jsr_reg_stack` rows to `EVIDENCE/WO65120_call_graph.tsv`.
- Removed exactly **8** corresponding unresolved observations from `EVIDENCE/WO65120_call_graph_unresolved.tsv`.
- Recomputed the call summary from the resolved call graph. The summary remains **2,068 rows**.
- Updated existing function-index counts only: `sub_6664A` outgoing **10 → 14**; `sub_543CC` outgoing **58 → 62**; `sub_220C0` incoming **63 → 67**; `sub_224EC` incoming **637 → 641**.
- Retained the eight existing callsite nodes and reclassified them as target-proven resolved register callsites. Removed the eight unknown-target placeholder nodes. No function-entry node, extent, or semantic label was created.
- Replaced eight unresolved typed relationships with eight `FUNCTION_CALL_REGISTER_INDIRECT_STACK_PROVEN` relationships. No dispatch-table population, ROM/RAM access record, or calibration item was changed.

| Product | Before | After |
|---|---:|---:|
| Resolved call-target edges | 6,412 | **6,420** |
| Unresolved call observations | 140 | **132** |
| Remaining unresolved R6 observations | 32 | **24** |
| Non-R6 unresolved observations | 108 | **108** |
| Function-call summary rows | 2,068 | **2,068** |
| Master function index rows | 1,878 | **1,878** |
| Master node-index rows | 7,864 | **7,856** |
| Master typed relationship rows | 10,711 | **10,711** |

## 4. Limits and remaining work

The caller and helper function extents remain index-derived candidates. This report does not prove runtime branch feasibility, execution frequency, helper semantics, or hardware endpoints. It establishes only that the listed static indirect-call instructions use the named fixed helper addresses along the traced code paths.

There are **24 unresolved R6** observations and **108 unresolved non-R6** observations remaining in the whole-image ledger. The whole-ROM function census, Z17 child-to-DTC/slot mapping, and pointer-map ownership questions remain separate and open.

No ROM/BIN, calibration, A2L, XML/XDF, annotated listing, ECU state, hardware, scanner, or generator was modified. Only evidence reports and derived call/function-atlas indexes are updated.
