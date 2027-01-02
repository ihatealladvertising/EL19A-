# EL19A R6 indirect-call reconciliation — batch 08

**Date:** 2027-01-02  
**Workstream:** WO90394 / Master Function Atlas  
**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**ROM MD5:** `46991697c502052752a2cabcb84c9e27`  
**Pinned listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549` (**27,045,080 bytes**)

## Disposition

This bounded pass resolves **11 of the 43 R6 observations remaining after batch 07**. All 11 are fixed-helper calls proved by the exact stack-slot producer/reload sequence in the pinned listing:

- Six calls in `sub_65EBA` target `sub_228F0` (`0x228F0`).
- Five calls in `sub_5293C` target `sub_224EC` (`0x224EC`).

No new table alternatives or dynamic callback targets are introduced. The call instructions remain subject to their surrounding status/branch conditions; this adjudication establishes target identity, not runtime execution or reachability.

## 1. `sub_65EBA` — six stack-restored calls to `sub_228F0`

The pinned listing loads the literal-annotated `sub_228F0` address into R6 and calls it at `0x65F8E`. Its delay-slot instruction at `0x65F90` stores R6 to the current stack slot with `mov.l r6,@r15`. The later calls each explicitly reload that same `[SP]` slot into R6 immediately before `JSR @R6`.

| Indirect call PC | Reload PC | Stack-slot producer PC | Exact target |
|---:|---:|---:|---|
| `0x65FA2` | `0x65FA0` | `0x65F90` | `sub_228F0` |
| `0x65FAE` | `0x65FAA` | `0x65F90` | `sub_228F0` |
| `0x65FBA` | `0x65FB6` | `0x65F90` | `sub_228F0` |
| `0x65FC6` | `0x65FC2` | `0x65F90` | `sub_228F0` |
| `0x65FD2` | `0x65FCE` | `0x65F90` | `sub_228F0` |
| `0x65FDE` | `0x65FDA` | `0x65F90` | `sub_228F0` |

The existing resolved site `0x65F98` is not used as a substitute for proving these six calls. Each new PC has its own reload immediately ahead of the call. The inspection window shows no intervening write to `[SP]` between the producer at `0x65F90` and these reload/call pairs. The selector values staged in R3/R4 for later calls do not alter the saved R6 pointer.

## 2. `sub_5293C` — five stack-restored calls to `sub_224EC`

Three literal-annotated helper calls seed the same current stack slot in distinct guarded paths:

- `0x52A1A` calls `sub_224EC`; its delay slot `0x52A1C` saves R6 to `[SP]`.
- `0x52A36` calls `sub_224EC`; its delay slot `0x52A38` saves R6 to `[SP]`.
- `0x52ADE` calls `sub_224EC`; its delay slot `0x52AE0` saves R6 to `[SP]`.
- `0x52AFC` calls `sub_224EC`; its delay slot `0x52AFE` saves R6 to `[SP]`. This producer supplies the final three calls below.

| Indirect call PC | Reload PC | Stack-slot producer PC | Exact target |
|---:|---:|---:|---|
| `0x52A40` | `0x52A3E` | `0x52A38` | `sub_224EC` |
| `0x52AEA` | `0x52AE8` | `0x52AE0` | `sub_224EC` |
| `0x52B06` | `0x52B04` | `0x52AFE` | `sub_224EC` |
| `0x52B16` | `0x52B14` | `0x52AFE` | `sub_224EC` |
| `0x52B26` | `0x52B24` | `0x52AFE` | `sub_224EC` |

Each listed indirect call reloads R6 from `[SP]` directly before the JSR. The source windows show no intervening overwrite of that stack slot along the corresponding straight-line paths. The `tst`/conditional-branch instructions determine whether each call is reached; they do not change the statically established destination.

## 3. Ledger and master-atlas reconciliation

- Added **11** `jsr_reg_stack` target rows to `EVIDENCE/WO65120_call_graph.tsv`.
- Removed exactly **11** corresponding `jsr_target_not_provable` observations from `EVIDENCE/WO65120_call_graph_unresolved.tsv`.
- Recomputed the call summary from the complete resolved graph. The summary remains **2,068 rows**; outgoing/incoming edge counts are synchronized.
- Updated existing function-index counts only: `sub_65EBA` outgoing **21 → 27**; `sub_5293C` outgoing **5 → 10**; `sub_228F0` incoming **302 → 308**; `sub_224EC` incoming **632 → 637**. Existing function-index labels, candidate extents, and source metadata are unchanged.
- Retained the 11 original callsite nodes and reclassified them as target-proven resolved register callsites. Removed the 11 unknown-target placeholder nodes. No function-entry node or extent was added.
- Replaced 11 unresolved typed relationships with 11 `FUNCTION_CALL_REGISTER_INDIRECT_STACK_PROVEN` relationships. No unrelated node, edge, dispatch row, ROM/RAM access row, or calibration structure is changed.

| Product | Before | After |
|---|---:|---:|
| Resolved call-target edges | 6,401 | **6,412** |
| Unresolved call observations | 151 | **140** |
| Remaining unresolved R6 observations | 43 | **32** |
| Non-R6 unresolved observations | 108 | **108** |
| Function-call summary rows | 2,068 | **2,068** |
| Master function index rows | 1,878 | **1,878** |
| Master node-index rows | 7,875 | **7,864** |
| Master typed relationship rows | 10,711 | **10,711** |

## 4. Limits and remaining work

This is static call-target proof only. It does **not** establish that any guarded call executes in a particular operating condition, that the helper's semantic role is known, or that either caller's indexed extent is a final listing-adjudicated boundary. No function is promoted and no runtime behavior is inferred.

There are **32 unresolved R6** observations and **108 unresolved non-R6** observations still in the whole-image ledger. The whole-ROM function census, Z17 child-to-DTC/slot mapping, and pointer-map ownership questions remain separate and open.

No ROM/BIN, calibration, A2L, XML/XDF, annotated listing, ECU state, hardware, scanner, or generator was modified. Only evidence reports and derived call/function-atlas indexes are updated.
