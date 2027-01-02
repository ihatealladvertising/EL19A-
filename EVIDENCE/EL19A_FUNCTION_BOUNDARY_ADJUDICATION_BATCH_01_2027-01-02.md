# EL19A function-boundary adjudication — batch 01

**Date:** 2027-01-02  
**Work order:** [WO90394](../CONTROL/WO90394.md)  
**Disposition:** Bounded, evidence-only adjudication. This is not completion of the function census and does not rewrite the generated graph or candidate index.

## 1. Source identity and scope

The audit uses the exact target/listing identity pinned by the atlas:

- Target: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`, MD5 `46991697c502052752a2cabcb84c9e27`.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`, 27,045,080 bytes.
- Candidate index: `WO65116_function_gbr_map.tsv` blob `907a27e201884b7df7477aeacc1beb604e8cdcf3`; 1,877 entries, explicitly candidate-derived.
- Call graph: `WO65120_call_graph.tsv` blob `9753731619af9c5b7c14fdb23b1b898f4a89186e`.
- Function call summary: `WO65120_function_call_summary.tsv` blob `1bd318b15fa540ed5b629723c7f4618517db302f`.
- Dispatch register: `WO65120_dispatch_tables.tsv` blob `d04e206ba998d4671924c43b2f475607737fa92c`.

The supplied repository reference was `a8d1c5be07ecc5dab35c2c04fea0363d13e58e90`. Before publication, `main` had advanced five commits to `c95cc0f89157299d34f7809ead68d48992ac49a7`. The atlas, manifest, function index, WO65120 call graph/summary/dispatch inputs and WO90394 control file retained their referenced blob identities at that head. The intervening commits contain other project changes, including calibration and flash-tooling artifacts; this audit did not edit or revert them.

## 2. Architecture rule correction — SH-2 RTS

WO90394 previously stated: “SH-2 RTS has no delay slot.” That statement is incorrect.

Renesas classifies `RTS` as a delayed branch. Its instruction immediately following `RTS` executes before the PC transfers to the saved return address. The Renesas SH-1/SH-2/SH-DSP Software Manual demonstrates an instruction immediately after `RTS` executing before return (Rev. 5.00, §6.1.26 example and delayed-branch note; see the [official Renesas manual](https://www.renesas.com/en/document/mas/sh-1sh-2sh-dsp-software-manual?language=en#page=162)). The SH-2E manual likewise explicitly classifies RTS as a delayed branch ([Renesas SH-2E Software Manual, §7.2.49](https://www.renesas.com/en/document/mas/sh-2e-software-manual#page=154)).

**Audit rule:** execute and account for the instruction at `RTS PC + 2` as the return delay slot. When it restores a saved register or performs another side effect, it belongs to the executed return path. The function's exclusive end is after that slot unless separate reachability/entry evidence establishes a different ownership. Do not automatically absorb the following literal pool, padding or unrelated code.

This correction is directly visible in the target listing: `sub_AE5C4` has `RTS` at `0xAE63A` followed by `LDC.L @R15+,GBR` at `0xAE63C`; the GBR restore executes before the return completes.

## 3. Adjudication A — split `sub_AE5C4` from `loc_AE670`

### Candidate versus listing

The candidate index currently assigns `sub_AE5C4` the interval `[0xAE5C4, 0xAE6D6)` (274 bytes), one caller (`sub_28C36`) and 14 callees. The call summary likewise attributes all 14 call sites, from `0xAE674` through `0xAE6CC`, to `sub_AE5C4`.

The pinned listing contradicts that ownership:

1. `sub_AE5C4` begins at `0xAE5C4` and executes a self-contained setup sequence. It returns at `0xAE63A`; `0xAE63C` is the executed GBR-restore delay slot. Its supported exclusive end is therefore `0xAE63E`.
2. `[0xAE63E, 0xAE670)` is a literal pool: nine word/longword objects used by the preceding setup sequence. It is not executable fall-through.
3. `loc_AE670` begins at `0xAE670` with a separate entry-like prologue: save R14, save PR, then call helpers. It has its own return at `0xAE6D2`, followed by the R14-restore delay slot at `0xAE6D4`; the next named function starts at `0xAE6D6`.
4. The pointer list beginning at `0x219C0` contains a longword at `0x219C4` targeting `loc_AE670`. This independently supports `loc_AE670` as a callable/address-table entry. The selector and table owner are not yet proven, and WO65120's 17-row dispatch register does not contain a matching row; do not invent a dispatcher identity.

### Disposition

| Item | Adjudication | Confidence |
|---|---|---|
| `sub_AE5C4` | Accept supported extent `[0xAE5C4, 0xAE63E)`, 122 bytes. Its direct caller is `sub_28C36` at `0x290E2`; its body contains no direct calls before returning. | High |
| `[0xAE63E, 0xAE670)` | Literal/data pool; not part of the executable setup function. | High |
| `loc_AE670` | Separate address-table-referenced entry candidate `[0xAE670, 0xAE6D6)`, 102 bytes. Treat as a code-entry candidate, not a newly named `sub_*` function until table selection/ownership is resolved. | High entry evidence; owner unresolved |
| Call sites `0xAE674`–`0xAE6CC` | Reassign source ownership from `sub_AE5C4` to the `loc_AE670` entry candidate. Preserve their exact direct BSR targets and call types. | High |

The 14 direct calls currently assigned to `sub_AE5C4` are at:

`0xAE674, 0xAE678, 0xAE67C, 0xAE680, 0xAE68E, 0xAE692, 0xAE696, 0xAE6B4, 0xAE6B8, 0xAE6BC, 0xAE6C0, 0xAE6C4, 0xAE6C8, 0xAE6CC`.

This changes the interpretation of the high-value VTC-related call chain: the helper sequence is launched from `loc_AE670`, not from the setup function `sub_AE5C4`. The table selector/dispatcher remains open.

## 4. Adjudication B — `sub_AF410`, dispatch entry `loc_AF47A`, and `sub_AF484`

### `sub_AF410` boundary and misplaced call

The candidate extent `[0xAF410, 0xAF47A)` is supported. It returns at `0xAF476`; `0xAF478` restores GBR in the return delay slot. The next instruction address, `0xAF47A`, is a separate code entry.

The dispatch register identifies `loc_AF47A` as entry 3 in table `dword_216EC`, with the table-dispatch observation at `0x20A12` and an eight-entry selector/count context. The callback entry at `0xAF47A` saves PR, executes `BSR sub_AF484` at `0xAF47C`, then branches to `loc_AF538` at `0xAF480` while restoring PR in the branch delay slot at `0xAF482`.

Therefore the graph edge at `0xAF47C` is owned by `loc_AF47A`, not `sub_AF410`. The current function summary/index incorrectly attributes this call to `sub_AF410` even though the call PC is exactly at that candidate's exclusive end.

### `sub_AF484` extent and callback continuation

`sub_AF484` begins at `0xAF484`, with its own R13/GBR prologue. Its return is at `0xAF534`; the R13 restore at `0xAF536` is the delay-slot instruction. Its supported exclusive end is `0xAF538`, giving 180 bytes.

The block at `loc_AF538` is not part of `sub_AF484`. It is reached by the branch from the dispatch entry `loc_AF47A` after `sub_AF484` returns. It saves PR and MACL, allocates stack space, calls `sub_21AC0` at `0xAF584`, then returns at `0xAF590` with its output store at `0xAF592` in the RTS delay slot. The only explicit incoming reference to `loc_AF538` found in the pinned listing is the branch at `0xAF480`; treat it as a continuation block owned by the `loc_AF47A` callback, not as a new function entry.

After that continuation, `[0xAF594,0xAF5B0)` is its literal pool. The `RTS/NOP` pair at `[0xAF5B0,0xAF5B4)` has no label or static incoming reference recovered in this batch; keep it as unresolved/orphan code rather than assigning it to `sub_AF484` or the callback. `sub_AF5B4` begins at `0xAF5B4`.

### Disposition

| Item | Adjudication | Confidence |
|---|---|---|
| `sub_AF410` | Retain `[0xAF410,0xAF47A)`, 106 bytes. | High |
| `loc_AF47A` | Confirm dispatch-table entry 3; own BSR call at `0xAF47C` and branch to continuation `loc_AF538`. | High |
| `sub_AF484` | Shorten candidate from `[0xAF484,0xAF5B4)` (304 bytes) to `[0xAF484,0xAF538)` (180 bytes). | High |
| `loc_AF538` | Callback continuation `[0xAF538,0xAF594)`, owned by dispatch entry `loc_AF47A`; the `sub_21AC0` call at `0xAF584` belongs here. | High |
| `[0xAF594,0xAF5B0)` | Literal pool for the continuation. | High |
| `[0xAF5B0,0xAF5B4)` | Unresolved isolated `RTS/NOP`; do not attach to either adjacent routine. | Unresolved |

The existing call graph contains two owner errors in this cluster:
- `sub_AF410 0xAF47C → sub_AF484` should be `loc_AF47A 0xAF47C → sub_AF484`.
- `sub_AF484 0xAF584 → sub_21AC0` should be owned by the `loc_AF538` continuation of dispatch callback `loc_AF47A`.

## 5. Additional boundaries corroborated in this batch

These candidate intervals align with a prologue, a complete epilogue, an executed RTS delay-slot instruction, and the next distinct entry. They are corroborated for this local batch but remain subject to the full alias/alternate-entry review:

| Entry | Supported interval | Return + delay slot |
|---|---|---|
| `sub_AE8CE` | `[0xAE8CE,0xAE942)` | `RTS 0xAE93E`; slot `0xAE940` |
| `sub_AEE10` | `[0xAEE10,0xAF014)` | `RTS 0xAF010`; slot `0xAF012` |
| `sub_AF014` | `[0xAF014,0xAF17A)` | `RTS 0xAF176`; slot `0xAF178` |
| `sub_AF17A` | `[0xAF17A,0xAF246)` | `RTS 0xAF242`; slot `0xAF244` |

Literal pools inside these candidate intervals remain data, not independent function entries. In particular, the data embedded between code segments in `sub_AEE10` and `sub_AF014` must not be reclassified as executable merely because the code resumes after it.

## 6. Graph and index handling

This tranche is adjudication evidence only. It does **not** rewrite `WO65116_function_gbr_map.tsv`, `WO65120_call_graph.tsv`, `WO65120_function_call_summary.tsv`, the graph shards, node index or atlas relationship files. Those generated products should be recomputed/reconciled only after the wider instruction-level boundary and dispatch-ownership pass establishes a stable owner model.

Required deltas for the eventual graph/index reconciliation:

1. End `sub_AE5C4` at `0xAE63E`; model `loc_AE670` as a separate entry candidate with unresolved table owner; transfer the 14 BSR source PCs listed above to that entry.
2. Preserve `sub_AF410` end at `0xAF47A`; reassign the BSR at `0xAF47C` to dispatch entry `loc_AF47A`.
3. End `sub_AF484` at `0xAF538`; assign the `0xAF584` register-indirect call to `loc_AF538` continuation under callback `loc_AF47A`.
4. Keep the `0xAF5B0` RTS/NOP pair unresolved pending a static or computed incoming-edge determination.
5. Correct the global architecture rule for SH-2 RTS delay slots before any wider boundary adjudication.

## 7. Remaining limitations

This batch does not resolve:
- the selector/caller that consumes the pointer list containing the `0x219C4 → loc_AE670` entry;
- whether `loc_AE670` should receive a stable function ID or remain a callback/block node;
- the unresolved `0xAF5B0` RTS/NOP pair;
- the other candidate function boundaries, 24 exact-label call-summary mismatches, 233 unresolved indirect/unhandled observations, graph-shard/denominator reconciliation, or Z17 child-to-DTC mapping.

The overall function census remains unproven. No semantic name is assigned to `loc_AE670` or `loc_AF538` beyond their supported entry/continuation roles.

## 8. Change-control record

Only this evidence report and its navigation/work-order references are added by this tranche. No ROM, calibration, XML/XDF, LST, A2L, tool, test, workflow, workbook, ECU state or hardware bytes were changed by this audit. The separately advanced repository commits described in §1 are not this audit's changes.
