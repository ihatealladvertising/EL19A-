# Sequential callback-table and function-boundary adjudication — batch 05

Date: 2027-01-02

## Target and pinned evidence

- ROM: `VERSA f501.bin`, FID `8CMCKRN5`, MD5 `46991697c502052752a2cabcb84c9e27`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- CPU: SH7058 / SH705822N.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`, 27,045,080 bytes.
- Scope: exact LST control-flow and pointer-table decoding around `0x20DCE–0x21406`, the callback pointer table at `0x2187C`, and reattribution of previously misowned index/access/call-graph rows. No ROM bytes or calibration values were changed.

## Finding 1 — off_2187C is a sequential 122-entry callback sweep

The table occupies `[0x2187C,0x21A64)`: 488 bytes, exactly 122 big-endian longwords. Every slot was decoded from the pinned listing bytes. All 122 target values are unique, and each target corresponds to a CODE entry in the listing.

The dispatch loop in `sub_20DCE` is:

| PC | Instruction | Role |
|---|---|---|
| `0x2120C` | `mov #0x7A,r13` | Count = 122 |
| `0x2120E` | `mov.l off_212D0,r14` | R14 = table base `0x2187C` |
| `0x21210` | `mov.l @r14,r2` | Read current callback pointer |
| `0x21212` | `jsr @r2` | Invoke that callback |
| `0x21214` | `add #4,r14` | JSR delay slot; advance pointer |
| `0x21216` | `dt r13` | Decrement loop count |
| `0x21218` | `bf loc_21210` | Continue until all 122 slots have run |

This is a **sequential full-table sweep**, not a selector whose 122 rows are mutually exclusive alternatives. Each iteration reads one table entry, calls it, advances to the next entry in the JSR delay slot, and repeats. The call-graph and dispatch registers therefore record 122 target edges at one static JSR PC, with notes identifying the loop semantics.

Boundary slots independently cross-check the decode:
- Slot 119: table word at `0x21A58` → `0x2131C` (`loc_2131C`).
- Slot 120: `0x21A5C` → `0x09A786` (`update_14A2_counter_and_track_max`).
- Slot 121: `0x21A60` → `0x24910` (`evaluate_status_and_store_8630`).

The two latter entries were already present in the index-only candidate list; this pointer-table evidence confirms that they are actually invoked by the sweep. Pointer membership proves execution as a callback target, not necessarily a complete independent function boundary for every target. Targets without a verified function-entry node remain represented as code-target nodes, not promoted functions.

## Finding 2 — split the false sub_20FEA extent

The old candidate index incorrectly split the routine at the interior listing label `sub_20FEA` and extended it through a later callback. The pinned listing supports the following local boundaries:

| Entry | Supported extent | Return | RTS delay-slot instruction |
|---|---|---|---|
| `sub_20DCE` | `[0x20DCE,0x212C0)` | `0x212BC` | `0x212BE: mov.l @r15+,r8` |
| `loc_2131C` | `[0x2131C,0x21406)` | `0x21402` | `0x21404: mov.l @r15+,r9` |

`sub_20DCE` has one saved-register/PR/GBR prologue at `0x20DCE` and the enclosing return at `0x212BC`. Its return delay-slot instruction at `0x212BE` is part of the function extent. There is no independent prologue or independent return at the interior label `0x20FEA`; that label is retained as an interior/basic-block label, not as a second function.

The bytes `[0x212C0,0x2131C)` are the intervening data/literal area. At `0x2131C`, the separate callback begins with `sts.l pr,@-r15`; it has its own saved-register/GBR frame and returns at `0x21402`, with the R9 restore in the RTS delay slot at `0x21404`. The body establishes GBR = `0xFFFF2150` at `0x21378` and restores GBR before return. The table's slot 119 points directly to this entry.

The nine direct calls previously attributed to the overwide `sub_20FEA` candidate (PCs `0x21350`, `0x21354`, `0x21358`, `0x213D4`, `0x213D8`, `0x213DC`, `0x213E0`, `0x213E4`, `0x213E8`) are reassigned to `loc_2131C`.

## Finding 3 — access ownership correction

Source-PC ownership was corrected without regenerating or dropping access observations:
- 61 ROM/RAM access rows in `[0x20FEA,0x212C0)` move from the false `FN_020FEA` owner to `FN_020DCE`.
- 4 access rows in `[0x2131C,0x21406)` move from `FN_020FEA` to the new `FN_02131C` owner.
- Total: **65 source-PC reattributions** across the ROM access register and six RAM-access shards.

All original access rows and shard sizes are preserved. No rows in the intervening data gap are attributed to either function.

## Graph integration and validation criteria

The revised products encode the 122 distinct callback targets as sequential table-call edges at `0x21212`, remove only the now-resolved unresolved observation at `0x21212`, and retain the separate indirect calls at `0x21234`, `0x2123C`, `0x21244`, `0x2124C`, `0x21254`, `0x21270`, and `0x21284` as unresolved. The target table is also entered in the dispatch-table register, and missing target nodes are represented without asserting unproven function extents.

Validation requires:
1. Exactly 122 table entries and 122 unique target addresses.
2. The call graph gains 122 resolved target edges; only the `0x21212` unresolved row is removed.
3. The call-summary counts are regenerated from the revised graph with zero incoming/outgoing mismatches.
4. The `sub_20DCE` and `loc_2131C` ranges, return PCs, and delay slots agree with the pinned LST.
5. The nine callsite owners and all 65 access source-PC owners agree with their new extents.
6. ROM/RAM access row totals and six shard row counts remain unchanged.
7. Every typed relationship endpoint resolves to an existing node, with no duplicate IDs or required blank fields.

## Scope limits

This is a locally pinned-LST boundary ruling, not completion of the whole-ROM function census. The other index-only candidates that are vector entries or callback table targets retain their candidate-grade function extents unless independently adjudicated. The switch-default block at `0x421AC`, the `0x21F98` pointer-table/data label, the `0xB00E0` interior callback block, the short `sub_ABADA` leaf plus overwide old extent, and other code/data ownership questions remain separate follow-up items. Other unresolved JSRs in `sub_20DCE` remain deliberately unresolved. WO90394 remains IN_PROGRESS. No ROM, calibration, A2L, XML/XDF, scanner, ECU state or hardware was changed.
