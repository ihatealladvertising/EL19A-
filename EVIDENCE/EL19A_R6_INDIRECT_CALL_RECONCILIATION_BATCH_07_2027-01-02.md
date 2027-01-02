# EL19A R6 indirect-call reconciliation — batch 07

**Date:** 2027-01-02  
**Workstream:** WO90394 / Master Function Atlas  
**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**ROM MD5:** `46991697c502052752a2cabcb84c9e27`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## Disposition

The published WO65120 unresolved register contained 84 `JSR @R6` observations within 192 unresolved observations. This batch resolves **41 call instructions** from exact target evidence:

- 36 stack/literal-preserved fixed-helper calls;
- 3 event-dispatch calls to `sub_71F74`;
- 2 sequential table-dispatch calls, with 9 and 8 alternatives respectively.

The resulting call graph gains **56 possible-target edges** (39 fixed targets + 17 table alternatives). The unresolved register falls from **192 to 151**; **43 R6 sites remain**. The 108 non-R6 observations are untouched.

This is a target-resolution pass only. It does not prove runtime reachability, branch feasibility, function extents for unindexed table targets, callback invocation order beyond the recorded table loops, or semantic/physical meaning.

## 1. Stack/literal-proven and event-dispatch R6 calls

| Call PC | Source owner | Exact target | Evidence | Target proof |
|---:|---|---|---|---|
| `0x04B78A` | `sub_4B5B0` | `sub_224EC` | CONTROL/WO65035.md | R6 stack slot SP+0x34 is loaded from a literal sub_224EC pointer and reloaded before JSR. |
| `0x05129E` | `sub_51274` | `sub_224EC` | CONTROL/WO65035.md | R6 saved at [SP] after literal sub_224EC; reloaded before JSR. |
| `0x052A24` | `sub_5293C` | `sub_224EC` | CONTROL/WO65035.md | R6 saved at [SP] after literal sub_224EC; reloaded before JSR. |
| `0x056F86` | `sub_56AAA` | `sub_21BE4` | EVIDENCE/EL19A_WO90265_STRUCTURAL_UNBLOCK_V1.md | [SP+0x08] is seeded with literal sub_21BE4 at 0x56CDC or 0x56D2A; this call uses that fixed pointer. |
| `0x056FAE` | `sub_56AAA` | `sub_21BE4` | EVIDENCE/EL19A_WO90265_STRUCTURAL_UNBLOCK_V1.md | [SP+0x08] is seeded with literal sub_21BE4 at 0x56CDC or 0x56D2A; this call uses that fixed pointer. |
| `0x06216C` | `sub_5FA70` | `sub_21AC0` | tools/reader_trace_static_flow_adapter.py | R6 reloads var_84; both producer alternatives assign the exact sub_21AC0 literal. |
| `0x0622AA` | `sub_5FA70` | `sub_21BE4` | tools/reader_trace_static_flow_adapter.py | R6 reloads var_80; both producer alternatives assign the exact sub_21BE4 literal. |
| `0x06241E` | `sub_5FA70` | `sub_21AC0` | tools/reader_trace_static_flow_adapter.py | R6 reloads var_84; both producer alternatives assign the exact sub_21AC0 literal. |
| `0x0625DC` | `sub_5FA70` | `sub_21BE4` | tools/reader_trace_static_flow_adapter.py | R6 reloads var_80; both producer alternatives assign the exact sub_21BE4 literal. |
| `0x0625FA` | `sub_5FA70` | `sub_21BE4` | tools/reader_trace_static_flow_adapter.py | R6 reloads var_80; both producer alternatives assign the exact sub_21BE4 literal. |
| `0x062622` | `sub_5FA70` | `sub_21BE4` | tools/reader_trace_static_flow_adapter.py | R6 reloads var_80; both producer alternatives assign the exact sub_21BE4 literal. |
| `0x062778` | `sub_5FA70` | `sub_21BE4` | tools/reader_trace_static_flow_adapter.py | R6 reloads var_80; both producer alternatives assign the exact sub_21BE4 literal. |
| `0x062822` | `sub_5FA70` | `sub_21BE4` | tools/reader_trace_static_flow_adapter.py | R6 reloads var_80; both producer alternatives assign the exact sub_21BE4 literal. |
| `0x062A0E` | `sub_5FA70` | `sub_21AC0` | tools/reader_trace_static_flow_adapter.py | R6 reloads var_74; both producer alternatives assign the exact sub_21AC0 literal. |
| `0x062DA0` | `sub_5FA70` | `sub_21AC0` | tools/reader_trace_static_flow_adapter.py | R6 reloads var_74; both producer alternatives assign the exact sub_21AC0 literal. |
| `0x062E54` | `sub_5FA70` | `sub_21AC0` | tools/reader_trace_static_flow_adapter.py | R6 reloads var_74; both producer alternatives assign the exact sub_21AC0 literal. |
| `0x062E6A` | `sub_5FA70` | `sub_21AC0` | tools/reader_trace_static_flow_adapter.py | R6 reloads var_74; both producer alternatives assign the exact sub_21AC0 literal. |
| `0x065F98` | `sub_65EBA` | `sub_228F0` | CONTROL/WO65035.md | R6 saved at [SP] after literal sub_228F0; reloaded before JSR. |
| `0x06C6C4` | `sub_6C4DC` | `sub_21AC0` | CONTROL/WO65027.md; CONTROL/WO65064.md | Literal off_6C7DC=0x21AC0 is stored in the local frame and reloaded for this call. |
| `0x06C702` | `sub_6C4DC` | `sub_21AC0` | CONTROL/WO65027.md; CONTROL/WO65064.md | Literal off_6C7DC=0x21AC0 is stored in the local frame and reloaded for this call. |
| `0x081782` | `sub_816FE` | `sub_71F74` | EVIDENCE/EL19A_WO90234_TRUSTFUL_57C_EVENT_THRESHOLD_FOLLOWTHROUGH_V5.md | Event 0xAF is explicitly dispatched through sub_71F74. |
| `0x0817F6` | `sub_816FE` | `sub_71F74` | EVIDENCE/EL19A_WO90234_TRUSTFUL_57C_EVENT_THRESHOLD_FOLLOWTHROUGH_V5.md | Event 0xAE is explicitly dispatched through sub_71F74. |
| `0x081826` | `sub_816FE` | `sub_71F74` | EVIDENCE/EL19A_WO90234_TRUSTFUL_57C_EVENT_THRESHOLD_FOLLOWTHROUGH_V5.md | Event 0xAD is explicitly dispatched through sub_71F74. |
| `0x089F60` | `sub_89EA8` | `sub_224EC` | CONTROL/WO65033.md | The grouped 0x89F60/0x89F84 calls preserve/reload the literal sub_224EC pointer. |
| `0x089F84` | `sub_89EA8` | `sub_224EC` | CONTROL/WO65033.md | The grouped 0x89F60/0x89F84 calls preserve/reload the literal sub_224EC pointer. |
| `0x0A750C` | `sub_A74D6` | `sub_224EC` | CONTROL/WO65033.md | The 0xA750C–0xA75B4 call chain preserves/reloads the literal sub_224EC pointer. |
| `0x0A7516` | `sub_A74D6` | `sub_224EC` | CONTROL/WO65033.md | The 0xA750C–0xA75B4 call chain preserves/reloads the literal sub_224EC pointer. |
| `0x0A7522` | `sub_A74D6` | `sub_224EC` | CONTROL/WO65033.md | The 0xA750C–0xA75B4 call chain preserves/reloads the literal sub_224EC pointer. |
| `0x0A752C` | `sub_A74D6` | `sub_224EC` | CONTROL/WO65033.md | The 0xA750C–0xA75B4 call chain preserves/reloads the literal sub_224EC pointer. |
| `0x0A7536` | `sub_A74D6` | `sub_224EC` | CONTROL/WO65033.md | The 0xA750C–0xA75B4 call chain preserves/reloads the literal sub_224EC pointer. |
| `0x0BCF7A` | `sub_BCDEE` | `sub_220C0` | CONTROL/WO65033.md | The call is among the eight fixed sub_220C0 pointer-preservation/reload sites. |
| `0x0BD1E8` | `sub_BCDEE` | `sub_220C0` | CONTROL/WO65033.md | The call is among the eight fixed sub_220C0 pointer-preservation/reload sites. |
| `0x0BD9AE` | `sub_BD918` | `sub_228F0` | CONTROL/WO65033.md | The call is in the 14-site 0xBD944–0xBD9F4 sub_228F0 literal-pointer group. |
| `0x0BD9B8` | `sub_BD918` | `sub_228F0` | CONTROL/WO65033.md | The call is in the 14-site 0xBD944–0xBD9F4 sub_228F0 literal-pointer group. |
| `0x0BD9C4` | `sub_BD918` | `sub_228F0` | CONTROL/WO65033.md | The call is in the 14-site 0xBD944–0xBD9F4 sub_228F0 literal-pointer group. |
| `0x0BD9D0` | `sub_BD918` | `sub_228F0` | CONTROL/WO65033.md | The call is in the 14-site 0xBD944–0xBD9F4 sub_228F0 literal-pointer group. |
| `0x0BD9DC` | `sub_BD918` | `sub_228F0` | CONTROL/WO65033.md | The call is in the 14-site 0xBD944–0xBD9F4 sub_228F0 literal-pointer group. |
| `0x0BD9E8` | `sub_BD918` | `sub_228F0` | CONTROL/WO65033.md | The call is in the 14-site 0xBD944–0xBD9F4 sub_228F0 literal-pointer group. |
| `0x0BD9F4` | `sub_BD918` | `sub_228F0` | CONTROL/WO65033.md | The call is in the 14-site 0xBD944–0xBD9F4 sub_228F0 literal-pointer group. |

The six target groups comprise 8 calls to `sub_21AC0`, 8 to `sub_21BE4`, 10 to `sub_224EC`, 8 to `sub_228F0`, 3 to `sub_71F74`, and 2 to `sub_220C0`. The `sub_71F74` calls at `0x81782`, `0x817F6`, and `0x81826` correspond to event selectors 0xAF, 0xAE, and 0xAD respectively; they are common event-manager dispatches, not proof of direct DTC-child ownership.

## 2. Bounded sequential dispatch-table callsites

### `0x020990` — `dword_21A64`

The call at 0x020990 uses the sequential table rooted at 0x21A64, base loaded at 0x20986, loop indices 0–8. The current dispatch register has 9 unique, ROM-resident, code-start-concordant targets:

| Index | Target PC | Target disposition |
|---:|---:|---|
| 0 | `0x34464` | `UNNAMED_CODE_ENTRY_034464` |
| 1 | `0x4D02C` | `UNNAMED_CODE_ENTRY_04D02C` |
| 2 | `0x3C45E` | `UNNAMED_CODE_ENTRY_03C45E` |
| 3 | `0x59CAE` | `UNNAMED_CODE_ENTRY_059CAE` |
| 4 | `0x47276` | `UNNAMED_CODE_ENTRY_047276` |
| 5 | `0x5F81E` | `UNNAMED_CODE_ENTRY_05F81E` |
| 6 | `0x500EC` | `UNNAMED_CODE_ENTRY_0500EC` |
| 7 | `0x951E0` | `UNNAMED_CODE_ENTRY_0951E0` |
| 8 | `0xC29A2` | `UNNAMED_CODE_ENTRY_0C29A2` |

### `0x020A1C` — `dword_216EC`

The call at 0x020A1C uses the sequential table rooted at 0x216EC, base loaded at 0x20A12, loop indices 0–7. The current dispatch register has 8 unique, ROM-resident, code-start-concordant targets:

| Index | Target PC | Target disposition |
|---:|---:|---|
| 0 | `0x25220` | `loc_25220` |
| 1 | `0x2525C` | `loc_2525C` |
| 2 | `0x2BC78` | `message_timer_tick` |
| 3 | `0xAF47A` | `loc_AF47A` |
| 4 | `0x534A8` | `loc_534A8` |
| 5 | `0xBC59A` | `loc_BC59A` |
| 6 | `0xB4C44` | `loc_B4C44` |
| 7 | `0xB85C2` | `loc_B85C2` |


The table records already establish the complete populations (nine and eight entries) and code-start concordance. The previously unresolved callsites can therefore be represented as 17 possible-target edges. For 15 destination addresses not currently represented as function-index entries, the master node index adds **code-entry candidate nodes only**. No function boundary, prologue/epilogue, semantic label, or function extent is inferred from table membership. The two existing destination functions `message_timer_tick` and `loc_AF47A` reuse their existing function nodes.

## 3. Remaining 43 R6 observations

These remain unresolved in the call graph and master relationship graph:

| Source owner | Remaining R6 call PCs | Evidence boundary |
|---|---|---|
| `sub_3458` | 0x035C4, 0x035F8 | Indexed ROM callback-record fields in the shared 0x4D84 / 24-byte-stride structure; full table extent and legal index domain remain open. |
| `sub_36A6` | 0x03718, 0x0384C | Same indexed 24-byte callback-record family; only sampled +16/+20 target entries are proven. |
| `sub_3B90` | 0x03CCA | Stack-staged pointer from the same +20 field; legal index domain is not closed. |
| `sub_209A6` | 0x020BE4, 0x020C7E, 0x020CA4, 0x020CB0 | 0x20C7E/0x20CA4/0x20CB0 reload an R6 pointer passed in the SP+0x30 argument slot; caller origin remains unresolved. 0x20BE4 remains a separate unresolved transfer. |
| `sub_51274` | 0x051310 | Only 0x5129E was directly sampled and proven sub_224EC; do not extend that conclusion to this adjacent call. |
| `sub_5293C` | 0x052A40, 0x052AEA, 0x052B06, 0x052B16, 0x052B26 | Only 0x52A24 is proven sub_224EC; these five sites still require individual reaching-definition evidence. |
| `sub_543CC` | 0x054CDA, 0x054CE4, 0x054CEE, 0x054CF8 | Stack-sourced R6 calls; WO65032 bounded audit did not identify their stack-slot producers or caller source. |
| `sub_56AAA` | 0x0575F8, 0x0577BE, 0x0577E4 | Separate callsites from the resolved 0x56F86/0x56FAE sub_21BE4 pair; retain unresolved. |
| `sub_65EBA` | 0x065FA2, 0x065FAE, 0x065FBA, 0x065FC6, 0x065FD2, 0x065FDE | Only 0x65F98 is proven sub_228F0; six subsequent indirect calls remain individually unresolved. |
| `sub_6664A` | 0x0666C6, 0x06675E, 0x066834, 0x0669E8 | No exact register producer/target evidence promoted in this batch. |
| `sub_808BC` | 0x080D34, 0x080D64 | Target provenance remains unresolved; not inferred from neighboring event dispatch logic. |
| `sub_A6E1C` | 0x0A6F04, 0x0A7048, 0x0A7052 | Target provenance remains unresolved; caller entry identity does not establish R6 callee identity. |
| `sub_B2300` | 0x0B25D6 | Stack/local R6 source remains unresolved; this matches the unresolved-stack class in WO65033. |
| `sub_B49D0` | 0x0B4B3C, 0x0B4B70 | Dynamic RAM callback records selected from the type-indexed RAM base table; exact target domain and record bounds remain open. |
| `sub_B4B86` | 0x0B4CB6, 0x0B4DE2 | ROM descriptor record field +0x10/+0x14; sampled targets exist, but full legal index domain is not established. 0xB4DE2 has no local null-check. |
| `sub_B512A` | 0x0B5280 | ROM descriptor +0x14 field with sampled indices 38 and 42; extent/index bounds remain open. |

Specific caution: the fixed-helper result for one callsite does not propagate by adjacency to neighboring JSRs. This is why `0x51310`, the five additional `sub_5293C` calls, six calls after `0x65F98`, and three later `sub_56AAA` calls remain open.

## 4. Product reconciliation

| Product | Before | After batch 07 |
|---|---:|---:|
| Resolved WO65120 call-graph edges | 6,345 | **6,401** |
| Unresolved call observations | 192 | **151** |
| WO65120 function-call summary rows | 2,053 | **2,068** |
| Master function index rows | 1,878 | **1,878** |
| Master function node-index rows | 7,916 | **7,875** |
| Master typed relationship rows | 10,696 | **10,711** |

The 39 fixed/event callsites and the two table-dispatch callsites are removed from the unresolved register. Their callsite nodes are retained and reclassified as resolved register-callsite observations; the 41 unknown-target placeholder nodes are removed. Fifteen pre-existing unindexed code-target nodes are reclassified as target-proven code-entry candidates, preserving the open function-census boundary.

The call summary is recomputed from all 6,401 resolved edges. The master function index call fields are synchronized for affected existing rows. The master relationship graph replaces 41 unresolved-call edges with 56 resolved call edges and retains the original per-callsite source PCs. No ROM/RAM access rows or dispatch-table population records are altered.

## 5. Remaining work and change control

- The whole-ROM instruction-level function census remains incomplete.
- Z17 child-to-DTC/slot mapping remains unresolved.
- Remaining R6 calls, the 108 non-R6 unresolved observations, and pointer-map ownership questions remain open.
- The 15 unindexed table targets are code-start candidates, not promoted functions.
- No ROM/BIN, calibration, XML/XDF, A2L, annotated listing, ECU state, hardware, scanner, generator, or test artifact was changed. This batch updates only evidence and derived call/function-atlas indexes.
