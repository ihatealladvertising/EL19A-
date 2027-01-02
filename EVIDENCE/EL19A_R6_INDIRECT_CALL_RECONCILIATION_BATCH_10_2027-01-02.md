# EL19A R6 Indirect-Call Reconciliation — Batch 10 (2027-01-02)

**Target:** Nissan VERSA `f501.bin` / FID `8CMCKRN5` / SH7058-SH705822N  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**ROM MD5:** `46991697c502052752a2cabcb84c9e27`  
**Pinned listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Listing bytes:** `27,045,080`

## Scope and disposition

This is a bounded target-proven reconciliation of two R6-indirect call observations in the current unresolved register. Both targets are the fixed ROM helper `sub_71F74` / `0x71F74`. The proof is local and explicit: a literal helper address is loaded into R6, the direct helper call's delay slot saves R6 to a stack slot, and the same slot is reloaded immediately before the unresolved `JSR @R6`.

| Indirect call PC | Target | Local literal producer / save | Reload |
|---|---|---|---|
| `0x80D34` | `sub_71F74` / `0x71F74` | `0x80D2A` loads `off_80DF4 = 0x71F74`; `0x80D30` saves R6 to `[SP+0x14]` in the delay slot of the direct call at `0x80D2E` | `0x80D32` |
| `0x80D64` | `sub_71F74` / `0x71F74` | `0x80D5A` loads the same `off_80DF4 = 0x71F74`; `0x80D60` saves R6 to `[SP+0x14]` in the delay slot of the direct call at `0x80D5E` | `0x80D62` |

The pinned listing shows the first producer/call/save/reload/indirect-call sequence at lines 270824–270836 and the repeated sequence at lines 270850–270862. Each indirect call therefore receives the exact same helper address that was loaded for and used by the immediately preceding direct helper call. No inferred neighbor target or broad register-liveness assumption is required.

## Ownership and limits

The existing WO65120 attribution places both PCs under indexed owner label `sub_808BC`; the Master Function Index still marks that interval as `INDEX_DERIVED_CANDIDATE_UNADJUDICATED`. This batch retains that current graph ownership for counter reconciliation only. It does **not** adjudicate a new function boundary or establish that the full indexed interval is one function.

The branch/test conditions determine whether either sequence executes. This static proof establishes target identity, not runtime invocation, helper semantics, live conditions, or physical endpoint meaning.

The neighboring unresolved R6 sites `0x575F8`, `0x577BE`, and `0x577E4` are not promoted here: they load the indirect target from caller-provided `[SP+0x20]`; the inspected local sequence does not establish the slot's upstream producer. They remain unresolved. No target is inferred from their shared stack offset or surrounding arithmetic.

## Reconciliation

- Resolved two unresolved R6 observations and replaced their unknown-target placeholders with stack-proven edges to the existing `FN_071F74` node.
- Added call graph rows `sub_808BC / 0x80D34 → sub_71F74` and `sub_808BC / 0x80D64 → sub_71F74`.
- Retyped both callsite nodes as `RESOLVED_REGISTER_CALLSITE`; removed only the two corresponding unknown-target nodes.
- Updated only call counters for indexed owner `sub_808BC` and target `sub_71F74`; no function extents, access rows, aliases, or other structural ownership fields changed.
- WO65120 now contains **6,422 resolved call-target edges** and **130 unresolved observations** (**22 R6 + 108 non-R6**). The call summary remains **2,068 rows**.
- Master products now contain **1,878 function-index rows**, **7,852 nodes**, and **10,711 typed relationships**.

**Validation requirements:** zero call-summary incoming/outgoing mismatches; zero function-index counter mismatches; zero dangling relationship endpoints; zero duplicate node IDs; zero duplicate relationship IDs.

**Method limits:** target identity only. The current indexed function owner remains a candidate; execution and semantics are not established. No ROM, calibration, A2L, XML/XDF, annotated listing, ECU state, or hardware was changed.
