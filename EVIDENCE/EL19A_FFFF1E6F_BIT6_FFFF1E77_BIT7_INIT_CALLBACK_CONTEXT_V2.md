# EL19A — FFFF1E6F.bit6 / FFFF1E77.bit7 initialization and callback context (V2)

Date: 2026-12-26  
Target: VERSA f501.bin / FID 8CMCKRN5 / SH7058 / SH705822N  
ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
Pinned annotated LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
Supersedes no V1 conclusions; this is an additive lifecycle/context record.

## 1. Result

The two flags have a proven **conditional reinitialization value of zero** and a proven **indirect callback execution path**:

- A command-dispatch branch can zero-fill `FFFF1000..FFFF3B85`, which includes both target bytes. In that branch, `FFFF1E6F.bit6=0` and `FFFF1E77.bit7=0`.
- The pair's adjacent evaluator is entered by callback-table slot **113 of 122**: the big-endian pointer at ROM `0x21A3C` contains `0x000671A2`, targeting `loc_671A2` inside the `sub_67110` parent range.
- That callback is reached through `INT_TRAPA62 → sub_20DCE → callback table`. `INT_TRAPA62` waits for `FFFF8641.bit0` to become set before each pass. This is an event-gated software-TRAPA service, not a demonstrated fixed-rate scheduler.

**Not established:** cold-power-on values of either flag, the first actual release of the service gate, the relationship/order between the command-path zero-fill and the first callback pass, or the flags' live values in ordinary vehicle operation.

## 2. Conditional zero-fill path

Existing target-side command-path trace establishes this chain:

1. `sub_2C220` reads the command selector at `FFFF8003`. Selector `0x80`, followed by subcommand `0x08` at `FFFF8004`, reaches `loc_2C634` at `0x2C634`.
2. At `0x2C63E–0x2C642`, the handler tests `FFFF860D.bit5`.
3. If bit5 is clear, it takes the short path through `sub_2C6DA` with `R4=0x80` and returns. The large zero-fill is skipped.
4. If bit5 is set, it zero-fills two ranges with U32 zero:
   - `FFFF8478..FFFFB613` (end-exclusive `FFFFB614`);
   - `FFFF1000..FFFF3B85` (end-exclusive `FFFF3B86`).

The second fill includes both queried bytes:
- `FFFF1E6F` lies within the cleared interval, so bit6 becomes zero.
- `FFFF1E77` lies within the cleared interval, so bit7 becomes zero.

This is a real initializer/reinitializer for both flags, but its trigger is the conditional command path above. It is not evidence that the normal cold-boot startup routine unconditionally clears either byte. The related V24 correction for `FFFF8003=0x71` also establishes that this buffer-fill sequence belongs to command handling, not a proven cold-start initializer.

## 3. Exact callback-table entry

The 122-entry table used by `sub_20DCE` begins at ROM `0x2187C`. Its loop at `0x2120C–0x21218` sets the iteration count to `0x7A`, loads a big-endian longword pointer, invokes it indirectly, advances the table pointer by four, decrements the count and repeats.

The callback-population ledger records:

| Field | Value |
|---|---|
| Table entry address | `0x21A3C` |
| Stored target | `0x000671A2` |
| Target label | `loc_671A2` |
| Zero-based index | `(0x21A3C - 0x2187C) / 4 = 112` |
| One-based slot | **113 of 122** |
| Enclosing parent | `sub_67110` |

This is an indirect table entry to an internal label, not a direct BSR/JSR to the nominal `sub_67110` entry. That explains why the ordinary direct-call summary lists only its internal/self calls and does not show the dispatcher as a conventional direct caller.

The callback begins at `loc_671A2`, re-establishes GBR as `FFFF1E6E`, checks the two independent prerequisite groups, and either calls the P2138-associated `sub_670A4` / P2135-associated `sub_67110` paths or clears the corresponding flag. Its combined reject path at `0x6727E–0x67290` clears both queried bits. Thus callback slot 113 is the paired revalidation point, not merely a consumer of the two bytes.

Slot 113 is called as part of the sequential table sweep, after slot 112 and before slot 114. The table's pointer walk itself does not add a per-slot selector for this entry; the evaluator's own RAM/ROM prerequisite branches still determine whether each producer runs or clears its flag.

## 4. Service entry and first-pass boundary

The ROM vector longword at `0x200FC` points to `INT_TRAPA62` at `0x25004`. Within that handler:

- `0x25098–0x2509C` polls `FFFF8641.bit0` and waits while it is clear.
- Once bit0 is set, the handler calls `sub_20DCE` at approximately `0x250A8`.
- After the service and post-processing, control returns to the wait loop.

The confirmed ROM-vector route includes the conditional `Poweron_Reset` path at `0x26BC`, which sets VBR to `0x20004` before executing `TRAPA #0x3E`. The separate `alt_Poweron_Reset` trampoline at `0x21A9C–0x21AB2` also sets that VBR and directly jumps to `INT_TRAPA62`.

This does **not** establish a repeating normal-driving timer cadence. The other three syntactic `TRAPA #0x3E` sites do not prove entry to this ROM handler: one has inherited VBR, one uses a RAM VBR, and one uses an alternate VBR with an erased/sentinel vector. The producer of `FFFF8641.bit0` remains unresolved. Consequently, the static callback route is proven, but the time and circumstances of the first post-reset callback pass are not.

## 5. Integrated lifecycle interpretation

The strongest model supported by the target is:

```text
Conditional command 0x80/0x08 + FFFF860D.bit5
    └─ zero-fill FFFF1000..FFFF3B85
         ├─ FFFF1E6F.bit6 := 0
         └─ FFFF1E77.bit7 := 0

Confirmed INT_TRAPA62 service entry
    └─ wait until FFFF8641.bit0 == 1
         └─ sub_20DCE callback sweep
              └─ table slot 113 (0x21A3C → 0x671A2)
                   └─ paired prerequisite / P2138-P2135-associated evaluator
                        ├─ update / clear FFFF1E6F.bit6
                        └─ update / clear FFFF1E77.bit7
```

The two paths are separately proven. Their ordering relative to each other is not. Do not infer that every ECU reset invokes the command zero-fill, that the zero-fill necessarily precedes the first callback, or that the callback executes periodically during normal operation.

## 6. What this changes—and what it does not

**Resolved in this increment**
- Both queried bits are zeroed together by one explicitly gated RAM fill.
- The paired evaluator's actual callback-table entry is located and numbered.
- Its surrounding service is tied to the `INT_TRAPA62` wait/release path rather than assumed to be a hardware periodic interrupt.

**Still open**
- Cold-power-on/startup values before any conditional command fill or callback.
- The producer and normal-runtime behavior of `FFFF8641.bit0`.
- Actual first callback-pass timing and whether/when a second pass occurs in normal operation.
- Relative ordering between command reinitialization and callback execution.
- Physical APP track attribution and inverse-DTC-helper return semantics, as recorded in V1.
- Any writers through computed pointers, DMA or external command payloads beyond the inspected direct paths.

No ROM, LST, XML, XDF, calibration bytes, scanner, or definitions were modified. This increment is evidence-only.

## 7. Evidence sources

- `EVIDENCE/EL19A_FFFF1E6F_BIT6_FFFF1E77_BIT7_PRODUCER_TRACE_V1.md` — direct writers, P2138/P2135 association, joint reject path and consumer.
- `EVIDENCE/EL19A_WO90265_CALLBACK_122_POPULATION_V1.tsv` — exact callback row 113: `0x21A3C → 0x671A2`. This older ledger's CFG aggregate columns are historical; only its table-slot/target mapping is reused here.
- `EVIDENCE/EL19A_FFFF8003_COMMAND_PATH_REINITIALIZATION_V24.md` — command selector/subcommand and conditional zero-fill provenance.
- `EVIDENCE/EL19A_FFFF8003_STARTUP_SEED_AND_RAM_INIT_V21.md` — memory fill mechanics; V24 corrects the earlier overstatement that the command-path fill proved cold startup.
- `CONTROL/WO65092.md` — `INT_TRAPA62` wait loop and `sub_20DCE` service call.
- `CONTROL/WO65019.md` — ROM-vector route and classification of the TRAPA call sites.
- `CONTROL/WO65104.md` — event-gated software-TRAPA behavior; no fixed wall-clock period.
- `CONTROL/WO65094.md` — 122-entry callback-table walk.
