# EL19A R6 Indirect-Call Reconciliation — Batch 12 (2027-01-02)

**Target:** Nissan VERSA `f501.bin` / FID `8CMCKRN5` / SH7058-SH705822N  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**ROM MD5:** `46991697c502052752a2cabcb84c9e27`  
**Pinned listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Listing bytes:** `27,045,080`

## Scope and disposition

This batch resolves one R6-indirect call observation at `0x20BE4` inside `sub_209A6`. The instruction is `jsr @r6`; the pointer is read from the 24-byte table at `0x21858`, index `0`. The loop is bounded to indices 0..5, so the same static table supplies six possible dispatch targets. All six code entries are established; no separate execution or branch feasibility is claimed.

| Index | Code target | Table word (big-endian) | Entry evidence |
|---|---|---|---|
| `0` | `loc_253A2` / `0x253A2` | `00 02 53 A2` | `sts.l pr,@-r15` at `0x253A2` |
| `1` | `loc_3470C` / `0x3470C` | `00 03 47 0C` | `mov.l r12,@-r15` at `0x3470C` |
| `2` | `loc_347C4` / `0x347C4` | `00 03 47 C4` | `mov.l r13,@-r15` at `0x347C4` |
| `3` | `locret_43C40` / `0x43C40` | `00 04 3C 40` | `rts` / `locret_43C40` at `0x43C40` |
| `4` | `loc_5337E` / `0x5337E` | `00 05 33 7E` | function entry at `0x5337E` |
| `5` | `loc_70C4C` / `0x70C4C` | `00 07 0C 4C` | `sts.l pr,@-r15` at `0x70C4C` |

The 24-byte table is:

```text
00021858: 00 02 53 A2 00 03 47 0C 00 03 47 C4 00 04 3C 40
00021868: 00 05 33 7E 00 07 0C 4C
```

`sub_209A6` is the index-derived candidate extent `[0x209A6,0x20DB0)` with return `0x20DAC`; `r12=0` at `0x20BD8`, `r14=6`, table base `0x21858` loaded at `0x20BDA`, pointer read at `0x20BE2`, call at `0x20BE4`, and loop increment at `0x20BE6`. `0x43C40` is an RTS/locret return target, not a separately promoted function entry.

## Ownership and limits

The graph/index owner label `sub_209A6` is retained for source attribution and call-counter reconciliation only. The corresponding index row remains `INDEX_DERIVED_CANDIDATE_UNADJUDICATED`; this batch does not adjudicate either function boundary.

Static target identity is established. Runtime reachability, actual invocation, helper semantics, and any physical meaning are not established. Branch feasibility at `0x20BD8` and the loop condition remain unproven.

## Reconciliation

- Added six target-proven R6 possible-target edges from `00020BE4` to `000253A2`, `0003470C`, `000347C4`, `00043C40`, `0005337E`, and `00070C4C`.
- Removed the one matching unresolved observation at `00020BE4`; the call graph now has **6,432 resolved call-target edges** and the unresolved register has **125 observations** (**17 R6 + 108 non-R6**).
- Updated `sub_209A6` call counters from `80` to `86` in both the call summary and the master function index, and added the six target labels to its alias list.
- Appended six typed relationships, `R6JSR041` through `R6JSR046`, using type `FUNCTION_CALL_REGISTER_INDIRECT_TABLE_SEQUENTIAL`. The master relationship graph now has **10,717 typed relationships**.
- Master products remain **1,878 function-index rows** and **7,850 nodes**; the six targets are existing relationship-node labels and no target index rows were added.
- WO65120 remains a **2,068-row** call summary with zero incoming/outgoing mismatches.

**Validation requirements:** zero call-summary incoming/outgoing mismatches; zero function-index counter mismatches; zero dangling relationship endpoints; zero duplicate node IDs; zero duplicate edge IDs.

## Method limits

Target identity only. Function extents remain index-derived candidates. Branch feasibility and runtime invocation are not established. No ROM, calibration, A2L, XML/XDF, annotated listing, ECU state, or hardware was changed.
