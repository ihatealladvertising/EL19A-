# EL19A function-boundary adjudication — batch 02 (ETC/QH0/TVO conditioning)

**Date:** 2027-01-02  
**Work order:** [WO90394](../CONTROL/WO90394.md)  
**Disposition:** Bounded, pinned-listing adjudication. Evidence only; generated function/call/dispatch indexes are not rewritten.

## 1. Source identity

Audit-start repository head: `ae0fb4c254cb0456d70b682f5753d50fc928b6b7`.

Target/listing identities remain:
- `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`, MD5 `46991697c502052752a2cabcb84c9e27`.
- `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`, 27,045,080 bytes.

Reused source blobs at audit start:
- `EL19A_MASTER_FUNCTION_INDEX_V1_2027-01-01.tsv`: `a06a9b078a7d3458ddb74825d53a9f5d73616c18`.
- `WO65120_call_graph.tsv`: `9753731619af9c5b7c14fdb23b1b898f4a89186e`.
- `WO65120_function_call_summary.tsv`: `1bd318b15fa540ed5b629723c7f4618517db302f`.
- `WO65120_call_graph_unresolved.tsv`: `7e42529410fa8026b9e9440e7073369148af7060`.
- `WO65120_dispatch_tables.tsv`: `d04e206ba998d4671924c43b2f475607737fa92c`.

This batch reuses the established target ETC chain: `0x0FEE0` reader at `0x369EA`, clamping helper, weighted-lag routine `sub_36A26`, and downstream comparison/target stage. It does not repeat or upgrade the donor `mTATVO` relationship; that false-friend rejection and the physical-unit limitations remain unchanged.

## 2. Boundary correction A — split the over-wide `sub_366A4` candidate

### Existing candidate

The master function index currently assigns `sub_366A4` the interval `[0x366A4,0x369A6)` (770 bytes), two callers and ten callees. The call summary assigns all ten outgoing calls to `sub_366A4`, spanning from `0x36838` to `0x36A00`.

The pinned listing contains three distinct code islands in that candidate interval:

1. `sub_366A4` starts at `0x366A4`, has a complete register-save prologue, and returns at `0x36756`. Its delay-slot instruction at `0x36758` restores R12. The next two bytes at `0x3675A` are alignment data. The supported exclusive end is `0x3675A`, not `0x369A6`.
2. `0x3675C` begins another function-shaped code island: it saves R12/R13/R14, executes its own logic and returns at `0x3680E`, with R12 restored in the delay slot at `0x36810`. Alignment follows at `0x36812`. No direct call or pointer-table reference to `0x3675C` was found in the pinned listing search. Do **not** promote it to a function entry yet; retain it as an unreferenced code island pending indirect-entry reconciliation.
3. `loc_36814` begins at `0x36814` with its own PR/GBR prologue. A ROM longword at `0x217F4` points to `0x36814`. It returns at `0x369A2`, with `nop` at `0x369A4` in the delay slot; the following `word_369A6` is data. Its supported extent is `[0x36814,0x369A6)` (402 bytes). Its two call sites at `0x36838` and `0x368DE` belong to this entry, not to `sub_366A4`. The selector/table owner for the pointer at `0x217F4` remains unresolved.

### Disposition

| Entry / region | Adjudication | Confidence |
|---|---|---|
| `sub_366A4` | Accept local extent `[0x366A4,0x3675A)`, 182 bytes. Its ten currently attributed callouts are outside this extent. | High |
| `[0x3675A,0x3675C)` | Alignment bytes. | High |
| `[0x3675C,0x36812)` | Separate function-shaped code island with a valid RTS delay slot but no static incoming reference found. Keep entry ownership unresolved. | Medium |
| `[0x36812,0x36814)` | Alignment bytes. | High |
| `loc_36814` | Separate table-referenced entry candidate `[0x36814,0x369A6)`, 402 bytes. Pointer at `0x217F4`; selector/owner unresolved. | High entry/boundary evidence |

The two call sites owned by `loc_36814` are:
- `0x36838`: register-indirect JSR to `sub_22DF8`.
- `0x368DE`: register-indirect JSR to `sub_228F0`.

## 3. Boundary and call-ownership correction B — scheduler callback `loc_369D0`

The listing proves that `loc_369D0` is a real callback entry and not an interior continuation of `sub_366A4`:

- `off_21744` is the fixed eight-longword target array read by the scheduler loop at `0x20B78`.
- The scheduler loads its base at `0x20B76`, initializes the table index in R12 at `0x20B70), sets R14 to 7 at `0x20B74`, loads the selected longword at `0x20B7C`, and executes `jsr @r2` at `0x20B7E`. The delay-slot increment at `0x20B80` and `dt/bf` loop execute the eight entries in sequence.
- Table entry 2 (zero-based), at `0x2174C`, is `0x000369D0`, so `loc_369D0` is selected by this static callback-table loop.
- `loc_369D0` has its own PR-save entry at `0x369D0). It invokes eight helpers and then tail-branches to `loc_3709C) at `0x36A04), restoring its saved PR in the branch delay slot at `0x36A06). Its supported local extent is `[0x369D0,0x36A08)`, 56 bytes.

The eight call sites currently misattributed to `sub_366A4` belong to `loc_369D0`:

| PC | Target | Edge form |
|---:|---|---|
| `0x369D2` | `sub_36A80` | BSR direct |
| `0x369D6` | `sub_36D80` | BSR direct |
| `0x369EA` | `sub_22E98` | Register-indirect JSR, exact annotated target |
| `0x369F0` | `sub_3717E` | BSR direct |
| `0x369F4` | `sub_36A08` | BSR direct |
| `0x369F8` | `sub_36A26` | BSR direct |
| `0x369FC` | `sub_36E02` | BSR direct |
| `0x36A00` | `sub_37074` | BSR direct |

Consequently, the old summary's ten outgoing calls from `sub_366A4` divide into two calls owned by `loc_36814` and eight calls owned by `loc_369D0`. The true `sub_366A4` interval contains no call instruction among those ten.

### The unresolved call observation that can now be resolved

WO65120 currently records `0x20B7E jsr @r2` as `jsr_target_not_provable`. The exact pointer-base, index, loop bound and ROM table above resolve this instruction to eight static targets:

0. `0x9A4F0`
1. `0x252CA`
2. `0x369D0`
3. `0x37424`
4. `0x70BCC`
5. `0xC2A16`
6. `0x9A51A`
7. `0x215A4`

This resolves one previously unresolved indirect-call observation at instruction/table level. The published 233-row unresolved register is intentionally unchanged until a controlled graph regeneration reconciles all entries and edge denominators. Do not count this as a published 232-row register yet.

## 4. Boundary correction C — split `sub_37074` from tail-entry `loc_3709C`

The candidate index currently assigns `sub_37074` the interval `[0x37074,0x3717E)` (266 bytes) and attributes three calls at `0x37108`, `0x3711E) and `0x37124` to it.

The pinned listing shows two independent function entries:

1. `sub_37074` begins at `0x37074`, saves GBR, and returns at `0x37098`. Its delay slot at `0x3709A` restores GBR. Its supported extent is `[0x37074,0x3709C)`, 40 bytes.
2. `loc_3709C` begins at `0x3709C` with a new prologue saving R11–R14, PR, MACL and GBR. It is the target of the tail branch at `0x36A04`; that branch's delay slot at `0x36A06` restores the prior callback's PR before transfer. The new entry returns at `0x3717A), restoring R11 at `0x3717C` in the RTS delay slot. Its supported extent is `[0x3709C,0x3717E)`, 226 bytes. `sub_3717E` begins immediately after its return slot.

The three call sites now belong to `loc_3709C`, not `sub_37074`:

- `0x37108`: `sub_220C0).
- `0x3711E`: `sub_220C0).
- `0x37124`: `sub_21BE4).

The call at `0x36A00` to `sub_37074` belongs to `loc_369D0`, not `sub_366A4`.

## 5. Corroborated neighboring ETC function boundaries

The following candidate extents align with complete entries, epilogues and RTS delay slots in the same chain:

| Entry | Supported interval | Return and delay slot |
|---|---|---|
| `sub_36A08` | `[0x36A08,0x36A26)`, 30 bytes | RTS `0x36A22`; slot `0x36A24` stores the result |
| `sub_36A26` | `[0x36A26,0x36A80)`, 90 bytes | RTS `0x36A7C`; slot `0x36A7E` restores MACL |
| `sub_36A80` | `[0x36A80,0x36D7E)`, 766 bytes | RTS `0x36D7A`; slot `0x36D7C` restores R11 |
| `sub_36D80` | `[0x36D80,0x36E02)`, 130 bytes | RTS `0x36DFE`; slot `0x36E00` is NOP |
| `sub_36E02` | `[0x36E02,0x37074)`, 626 bytes | RTS `0x37070`; slot `0x37072` is NOP |
| `sub_37074` | `[0x37074,0x3709C)`, 40 bytes | RTS `0x37098`; slot `0x3709A` restores GBR |
| `loc_3709C` | `[0x3709C,0x3717E)`, 226 bytes | RTS `0x3717A`; slot `0x3717C` restores R11 |
| `sub_3717E` | `[0x3717E,0x37186)`, 8 bytes | RTS `0x37182`; slot `0x37184` stores the result |

These checks support the current candidate boundaries of the weighted-lag routine `sub_36A26` and the surrounding clamp/compare stages. They do not prove physical QH0/TVO units, `FFFF1820` producer identity or actuator endpoint.

## 6. Required graph/index reconciliation (not applied)

When the full boundary pass is ready for regenerated indexes:

1. Shorten `sub_366A4` from `[0x366A4,0x369A6)` to `[0x366A4,0x3675A)`.
2. Retain `[0x3675C,0x36812)` as an unreferenced code island pending indirect-entry review; do not assign a new function ID yet.
3. Add `loc_36814` as a separate table-referenced entry candidate and transfer its two call sites (`0x36838`, `0x368DE`) from `sub_366A4`.
4. Add `loc_369D0` as the eight-entry scheduler callback target at `off_21744); transfer the eight call sites listed in §3 from `sub_366A4`.
5. Resolve `0x20B7E) into the eight fixed pointer-table targets listed in §3, retaining the original indirect-JSR instruction and dispatch provenance.
6. Shorten `sub_37074` to `[0x37074,0x3709C)`; represent `loc_3709C` as a separate tail-entry/callee candidate; transfer its three JSR sites from `sub_37074`.
7. Reassign the `sub_37074` caller at `0x36A00) from `sub_366A4` to `loc_369D0`, and similarly update the callers of `sub_36A08`, `sub_36A26`, `sub_36A80`, `sub_36D80`, `sub_36E02) and `sub_3717E` from the old `sub_366A4` owner to `loc_369D0`.

## 7. Remaining limitations

- The pointer-table selector/owner for `0x217F4 → loc_36814` was not resolved in this batch.
- The code-shaped island at `0x3675C` has no direct/ROM-pointer static incoming reference found; computed or external entry remains possible.
- The global 1,877-entry census, all remaining call/summary mismatches, other indirect/unhandled observations, graph-shard/denominator reconciliation and Z17 child-to-DTC mapping remain open.
- The graph, candidate index, call summary, unresolved register, dispatch register and node/relationship shards have not been rewritten. In particular, the source register still reports 233 unresolved observations until all changes are regenerated and validated.

## 8. Change control

This report records a bounded instruction-level adjudication and the exact deltas required for later index regeneration. No target/source ROM, calibration, XML/XDF, LST, A2L, tool, test, workbook, ECU state or hardware bytes were changed.
