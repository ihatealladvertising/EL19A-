# EL19A R6 Indirect-Call Reconciliation — Batch 11 (2027-01-02)

**Target:** Nissan VERSA `f501.bin` / FID `8CMCKRN5` / SH7058-SH705822N  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**ROM MD5:** `46991697c502052752a2cabcb84c9e27`  
**Pinned listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Listing bytes:** `27,045,080`

## Scope and disposition

This batch resolves four R6-indirect call observations in two existing indexed owner intervals. Every target is seeded by a literal helper pointer, saved in the delay slot of the direct helper call, then reloaded immediately before the indirect call.

| Callsite | Owner label (index candidate) | Proven target | Producer/save | Reload |
|---|---|---|---|---|
| `0xA6F04` | `sub_A6E1C` | `sub_227E4` / `0x227E4` | `0xA6EF2` loads `off_A70F8 = 0x227E4`; direct call `0xA6EF4`; delay-slot save `0xA6EF6` to frame slot `[SP+0x10+var_C]` | `0xA6F02` |
| `0xA7048` | `sub_A6E1C` | `sub_227E4` / `0x227E4` | `0xA703A` loads the same literal; direct call `0xA703C`; delay-slot save `0xA703E` to the same frame slot | `0xA7046` |
| `0xA7052` | `sub_A6E1C` | `sub_227E4` / `0x227E4` | Same saved slot from `0xA703E`; no intervening write to that slot between the preceding reload/call and this site | `0xA7050` |
| `0x51310` | `sub_51274` | `sub_224EC` / `0x224EC` | `0x51300` loads `off_513A4 = 0x224EC`; direct call `0x51306`; delay-slot save `0x51308` to `[SP]` | `0x5130E` |

The `sub_A6E1C` sequence uses the same stack-frame slot for all three indirect calls. The first instance is established by the literal load and immediate save at `0xA6EF6`; the later sequence reseeds that slot at `0xA703E`, then both later sites reload it individually. The conditional tests and branches still govern reachability.

The `sub_51274` instance reloads the exact R6 pointer stored in the direct call's delay slot; the conditional branch at `0x5130C` means the indirect call at `0x51310` is only on the fall-through path.

## Ownership and limits

The current graph/index owner labels `sub_A6E1C` and `sub_51274` are retained for source attribution and call-counter reconciliation only. Both corresponding index rows remain `INDEX_DERIVED_CANDIDATE_UNADJUDICATED`; this batch does not adjudicate either function boundary.

Static target identity is established. Runtime reachability, actual invocation, helper semantics, and any physical meaning are not established.

## Reconciliation

- Added four target-proven R6 call edges: three `sub_A6E1C → sub_227E4` and one `sub_51274 → sub_224EC`.
- Removed the four matching unresolved observations and their unknown-target placeholders; retyped the four callsite nodes as resolved register callsites.
- Updated only call counters for `sub_A6E1C`, `sub_51274`, `sub_227E4`, and `sub_224EC`. No function extents, access rows, aliases, or other structural ownership fields changed.
- WO65120 now contains **6,426 resolved call-target edges** and **126 unresolved observations** (**18 R6 + 108 non-R6**). The call summary remains **2,068 rows**.
- Master products now contain **1,878 function-index rows**, **7,850 nodes**, and **10,711 typed relationships**.

**Validation requirements:** zero call-summary incoming/outgoing mismatches; zero function-index counter mismatches; zero dangling relationship endpoints; zero duplicate node IDs; zero duplicate relationship IDs.

**Method limits:** target identity only. Function extents remain index-derived candidates. Branch feasibility and runtime invocation are not newly established. No ROM, calibration, A2L, XML/XDF, annotated listing, ECU state, or hardware was changed.
