# EL19A function-boundary adjudication — batch 03 (Z17 monitor / qualification / persistence)

**Date:** 2027-01-02  
**Work order:** [WO90394](../CONTROL/WO90394.md)  
**Disposition:** Bounded, pinned-listing adjudication. These three candidate extents are locally corroborated; the overall function census remains incomplete. The generated graph/index files are not rewritten in this batch.

## 1. Source identity

Audit-start repository head: `b8487599fc2e17c1bf51181b8ef09d4b34c1deef`.

Target/listing identity:
- Target: Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`, MD5 `46991697c502052752a2cabcb84c9e27`.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`, 27,045,080 bytes.

Reused source blobs at audit start:
- `EL19A_MASTER_FUNCTION_INDEX_V1_2027-01-01.tsv`: `a06a9b078a7d3458ddb74825d53a9f5d73616c18`.
- `WO65120_call_graph.tsv`: `9753731619af9c5b7c14fdb23b1b898f4a89186e`.
- `WO65120_function_call_summary.tsv`: `1bd318b15fa540ed5b629723c7f4618517db302f`.
- `WO65120_call_graph_unresolved.tsv`: `7e42529410fa8026b9e9440e7073369148af7060`.
- `WO65120_dispatch_tables.tsv`: `d04e206ba998d4671924c43b2f475607737fa92c`.

## 2. Z17 monitor runner — `sub_A6B30`

### Entry, parent call and body

The listing begins `sub_A6B30` at `0xA6B30` with a complete frame setup: save R12/R13/R14, PR and GBR; load the explicit GBR base `FFFF34B0`; then allocate its local frame. The parent `sub_9D390` loads the literal target at `0x9D598` and calls `sub_A6B30` at `0x9D59A` (JSR delay slot at `0x9D59C`). The current graph and call-summary both record one static caller, `sub_9D390`.

The body is a state-gated, ordered runner, not an unconditional flat list. Its entry flag test can bypass the main child sequence; further feature/state checks conditionally select later children. The runner makes 28 resolved call instructions to 26 unique child/helper targets. Three of the call sites target `sub_A5090`; the remaining targets each occur once:

- `sub_9FE60`, `sub_A04FE`, `sub_A05A4`, `sub_A0946`, `sub_A0CBA`, `sub_A1090`, `sub_A14F0`, `sub_A1A88`, `sub_A1D9E`, `sub_A1DBE`, `sub_A1F70`, `sub_A250A`, `sub_A2594`, `sub_A2BB0`, `sub_A2E84`, `sub_A31CC`, `sub_A333A`, `sub_A3942`, `sub_A3A88`, `sub_A3B98`, `sub_A4664`, `sub_A58AE`, `sub_A659E`, `sub_A6650`, `sub_A6A44), plus `sub_A5090` (three calls).

The sequence of child calls begins at `0xA6B58`; the large ordered section spans `0xA6C2C–0xA6D00`. The conditional branch at `0xA6C5A) controls entry into a later child segment, and the final cleanup/state-update block runs through `sub_A6A44` at `0xA6DC0`.

### Boundary disposition

The candidate extent `[0xA6B30,0xA6DD2)` (674 bytes) is supported:

- Entry prologue begins at `0xA6B30`.
- The final helper call is `BSR sub_A6A44` at `0xA6DC0`.
- Stack space and GBR/PR/R14/R13 restores follow.
- `RTS` is at `0xA6DCE`; its executed delay-slot instruction at `0xA6DD0` restores R12.
- `word_A6DD2` begins immediately after the return slot.

Inline literal objects such as the data block at `0xA6C68–0xA6C9F` and the words near `0xA6D26` are embedded data/pools within the function's supported address extent, not independent entries. No second entry or orphan code island is indicated in this interval by this batch.

**Disposition:** retain `sub_A6B30` as one function with extent `[0xA6B30,0xA6DD2)`. Its 28 outgoing resolved edges and one known caller align with the pinned listing. Confidence: **high local boundary; high static call ownership**.

## 3. Qualification junction — `sub_ABD58`

### Entry and incoming call

`sub_ABD58` begins at `0xABD58`, saving R14, PR and GBR. It loads the snapshot base `FFFF9860` from `word_ABE32`, establishes it as GBR and loads the static flag/mask block at `0x12844). Its only resolved static caller in the current graph is `sub_70620), at `0x70858`; the listing shows the literal target loaded at `0x70856`, `JSR @R2` at `0x70858`, and NOP delay slot at `0x7085A`.

The parent `sub_70620` returns at `0x70B5E`, with its R13 restore at `0x70B60` in the RTS delay slot; the next entry is `sub_70B62`. Thus the `0x70858` call site lies inside the parent's candidate interval and before its complete return path. The parent itself remains part of the wider census and is not newly promoted to globally accepted status by this batch.

### Qualification and shared writer calls

The body is a separate qualification junction. It evaluates the static mask bytes at `0x1284E/0x1284F), the snapshot/status fields based at `FFFF9860), and additional runtime condition bytes before deciding whether to proceed. It then performs repeated gated calls to the shared routine `sub_71F74`. The current call graph contains 55 such call instructions, all within `[0xABD58,0xAC41A)`; the first is at `0xABE62` and the last at `0xAC40E`.

The `JSR @R2` delay-slot instructions commonly set R4 immediately after the call instruction, supplying a small per-call value. These values are preserved as call arguments/identifiers only. They do **not** establish a direct child-to-DTC mapping, DTC slot number, or a one-to-one relation to the `sub_A6B30` children. The qualification junction has no resolved direct call edges to the individual monitor children listed in §2; its resolved outgoing target is the shared writer `sub_71F74`.

### Boundary disposition

The candidate extent `[0xABD58,0xAC41A)` (1,730 bytes) is supported:

- Entry prologue at `0xABD58`; explicit GBR base `FFFF9860).
- Mask/snapshot qualification and the repeated writer calls continue through `0xAC40E).
- Final cleanup restores GBR at `0xAC412` and PR at `0xAC414).
- `RTS` is at `0xAC416`; its executed delay-slot instruction at `0xAC418` restores R14.
- Literal words begin at `word_AC41A`, immediately after the return slot.

Embedded words such as `word_ABE32`, `word_ABF90`, `word_ABFD0/2` and `word_AC0F4` remain data pools inside the function interval. The branch network converges on the shared cleanup/return; no second function entry is demonstrated inside the candidate extent in this batch.

**Disposition:** retain `sub_ABD58` as one qualification function with extent `[0xABD58,0xAC41A)`. Its one caller and 55 calls to the shared writer align with the listing. Confidence: **high local boundary; high static call ownership**. The semantic child-to-slot/DTC relation remains **unresolved**.

## 4. Shared diagnostic persistence — `sub_71F74`

### Entry, GBR and incoming ownership

`sub_71F74` begins at `0x71F74), saving R14, PR and GBR, then loading `FFFFA074` from `word_720A0` and establishing it as GBR. It is a heavily shared routine: the current resolved graph has **236 incoming static call edges** from many subsystems, including `sub_ABD58`. It should not be treated as a Z17-exclusive child or DTC handler.

The `sub_ABD58` contribution is exactly the 55 in-range calls listed in §3. Other callers include SCI receive/initialization, monitor/diagnostic services and unrelated runtime paths. This many-to-one shared ownership is a reason not to flatten the path into a direct monitor-child-to-DTC sequence.

### Resolved and unresolved outgoing calls

The current resolved call graph has 14 outgoing call edges to eight named helper targets:
`sub_802BE`, `sub_722FE`, `sub_227E4`, `sub_2272E`, `sub_72884`, `sub_72A2A`, `sub_72676` and `sub_72480`.

Four additional JSR instructions inside this function are explicitly retained in the unresolved-call register as `jsr_target_not_provable`:

| PC | Instruction | Evidence/disposition |
|---:|---|---|
| `0x72044` | `JSR @R6` | R6 is restored from a saved callback value after the `sub_227E4` resolver path; target unresolved. |
| `0x7207A` | `JSR @R6` | R6 is restored from a saved callback value after the `sub_2272E` resolver path; target unresolved. |
| `0x7218E` | `JSR @R6` | R6 is restored from the callback value saved after `sub_227E4`; target unresolved. |
| `0x721E4` | `JSR @R6` | R6 is restored from the callback value saved after `sub_2272E`; target unresolved. |

The four call sites are owned by `sub_71F74`; only their computed targets remain unknown. They are not missing functions inferred from proximity, and they are not proven to be the Z17 child functions.

### Boundary disposition

The candidate extent `[0x71F74,0x722F4)` (896 bytes) is supported:

- Entry prologue and GBR setup begin at `0x71F74).
- The body includes a number of inline data words used by its comparisons/indexing; those do not form separate entries.
- All resolved and unresolved call PCs listed above lie within the function body.
- Common cleanup begins at `0x722EA`, restores GBR at `0x722EC) and PR at `0x722EE).
- `RTS` is at `0x722F0`; the executed delay-slot instruction at `0x722F2` restores R14.
- `word_722F4` follows immediately after the return slot.

**Disposition:** retain `sub_71F74` as one shared function with extent `[0x71F74,0x722F4)`. Its 236 incoming resolved edges, 14 resolved outgoing edges and four unresolved indirect call observations are consistent with the pinned listing. Confidence: **high local boundary; high resolved call ownership; callback targets unresolved**.

## 5. Z17 architecture interpretation after boundary audit

The three functions remain three distinct responsibilities:

1. `sub_A6B30`: ordered/state-gated monitor child runner.
2. `sub_ABD58`: separate mask/snapshot/runtime qualification junction.
3. `sub_71F74`: widely shared diagnostic-record/persistence and callback-dispatch layer.

This batch strengthens their entry/extent/call ownership but does not prove an end-to-end one-to-one chain. In particular:
- No direct child-to-qualifier call sequence has been established.
- The 55 writer calls from `sub_ABD58` do not identify the relevant DTC slot by themselves.
- The four computed callback targets inside `sub_71F74` are unresolved.
- The Z17 child-to-DTC mapping remains incomplete.

## 6. Graph/index reconciliation (not applied)

No generated product was edited. The current candidate intervals are locally supported and can be retained when the later controlled regeneration occurs:

| Function | Candidate interval | Boundary ruling |
|---|---|---|
| `sub_A6B30` | `[0xA6B30,0xA6DD2)` | Retain |
| `sub_ABD58` | `[0xABD58,0xAC41A)` | Retain |
| `sub_71F74` | `[0x71F74,0x722F4)` | Retain |

Do not delete or collapse the four unresolved JSRs at `0x72044`, `0x7207A`, `0x7218E` or `0x721E4`. Do not convert the 55 `sub_ABD58 → sub_71F74` edges into child-to-DTC mappings.

## 7. Change control and remaining limits

This batch adds only evidence/navigation/work-order records. It does not rewrite the 1,877-row candidate index, call graph, summary, unresolved register, dispatch register, node index or relation shards. The global function census, remaining summary mismatches and indirect/unhandled observations, access-shard/denominator reconciliation and Z17 child-to-DTC mapping remain open.

No target/source ROM, calibration, XML/XDF, LST, A2L, tool, test, workbook, ECU state or hardware bytes were changed.


## 8. Superseding call-target resolution — four apparent indirects in `sub_71F74`

A further register/stack-provenance pass resolves the four `JSR @R6` observations described as unresolved in the initial version of §4. The saved R6 values are literal function addresses established immediately before the first call and preserved in the JSR delay slot; the later stack reloads restore those exact addresses:

| Call site being resolved | Pointer provenance | Resolved target |
|---:|---|---|
| `0x72044` | `0x72038` loads `sub_227E4` into R6; delay slot `0x7203A` saves R6 to stack; `0x72042` reloads R6. | `sub_227E4` |
| `0x7207A` | `0x72056` loads `sub_2272E` into R6; delay slot `0x72058` saves R6 to the local stack slot; `0x72076` reloads it. | `sub_2272E` |
| `0x7218E` | `0x72182` loads/calls `sub_227E4`; delay slot `0x72184` saves R6; `0x7218C` reloads R6. | `sub_227E4` |
| `0x721E4` | `0x721A0` loads/calls `sub_2272E`; delay slot `0x721A2` saves R6 in `var_10`; `0x721E2` reloads it. | `sub_2272E` |

Therefore these are **resolved register-indirect JSR edges**, not unresolved callbacks. Their source owner remains `sub_71F74`; the corrected target set is two additional calls to `sub_227E4` and two additional calls to `sub_2272E`. The function has 18 adjudicated outgoing call instructions in total: the 14 already-resolved edges in WO65120 plus these four now resolved by stack-spill provenance.

**Supersedes:** the four rows in §4's original unresolved-call table and the initial wording that described them as computed callback targets. The published WO65120 graph and 233-row unresolved register remain unchanged in this evidence-only tranche; those four records should be removed from the unresolved register and added as resolved `jsr_reg_ann` edges during the next controlled graph regeneration. Together with the separately adjudicated `0x20B7E` from batch 02, five currently published unresolved observations now have exact static target evidence, but no published denominator or unresolved-row count is changed here.
