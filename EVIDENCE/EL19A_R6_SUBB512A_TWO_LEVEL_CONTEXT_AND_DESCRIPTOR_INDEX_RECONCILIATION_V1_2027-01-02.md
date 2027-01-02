# EL19A R6 sub_B512A two-level context and descriptor-index reconciliation V1

**Date:** 2027-01-02  
**Workstream:** WO90394 / Master Function Atlas / R6 indirect-call reconciliation  
**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**ROM MD5:** `46991697c502052752a2cabcb84c9e27`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Supporting crosswalks:** `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv`; `EVIDENCE/WO65118_ram_byte_bit_xref_unresolved.tsv`  
**Disposition:** PARTIALLY RECONCILED / RECORD_ONLY. The `0xB5280` R6 call remains unresolved globally; no graph products or counters are modified.

## Result

The `0xB5280` indirect target is selected through **two levels**, which must not be conflated:

1. Caller-supplied `R4` selects a four-byte context record in the RAM block based at `FFFF3DA8`.
2. The byte at context-record offset `+1` is the descriptor-table index used to load `U32[0x163C4 + 24*index]`.

The first level is `R14 = extu.b(R4)`; the second level is an independently read UBYTE. The historical index samples 38 and 42 refer to the **second-level descriptor index**, not necessarily to the first-level context selector.

For second-level descriptor IDs 38 and 42, the +0x14 field is `0x00050000` at both addresses `0x16754` and `0x167B4`. Address `0x50000` is a CODE row in the pinned listing. This confirms those two sampled table entries; it does not establish that they exhaust the possible second-level IDs or prove which runtime context selects them.

## Callsite mechanics

At `0xB512A`, the routine:

- sets GBR to `FFFF3DA8` at `0xB5136`;
- computes `R14 = extu.b(R4)` at `0xB513A` and `R13 = 4*R14` at `0xB5140–0xB5144`;
- checks status byte `U8[FFFF3DA8 + 4*R14]` at `0xB5148`. If the required bit 2 is not set, it takes the early `sub_B52CE` path and does not reach `0xB5280`;
- reads the descriptor index byte from `U8[FFFF3DA9 + 4*R14]` at `0xB5248) (the load is from context-record offset +1);
- scales that byte by the 24-byte record stride and loads R6 from the descriptor field at effective base `0x163C4` (`0xB526E));
- tests R6 and branches around the call when it is zero (`0xB5270–0xB5272));
- executes `JSR @R6` at `0xB5280) only for a nonzero loaded dword. The delay slot at `0xB5282` stores the `0x1F9` status value at `FFFF3DCA`.

Thus the callsite has a local null guard. A zero pointer is suppressed; it is not a call to address zero.

## Exact sampled descriptor entries

The second-level index arithmetic is:

`field_address = 0x163C4 + 24*descriptor_id`.

| Descriptor ID | Record base | +0x14 field address | Field value | Listing target |
|---:|---:|---:|---:|---|
| 38 | `0x16740` | `0x16754` | `0x00050000` | CODE at `0x50000` |
| 42 | `0x167A0` | `0x167B4` | `0x00050000` | CODE at `0x50000` |

The listing at `0x50000` begins with:

- `0x50000`: `add #1,r2`
- `0x50002`: `cmp/hi r6,r2`
- `0x50004`: conditional branch

This proves a code-address value in both sampled descriptor entries. It does not establish the full descriptor-table allocation or semantic function boundary for the destination.

## Ordinary two-channel parser path

The ordinary `sub_B49D0` route enters `sub_B512A` with `R4=R12`. Its two direct callers pass R4=1 (`0xB4D86`) or R4=0 (`0xB4DB8`), so this route selects context 1 or 0.

For these two contexts, the descriptor-index bytes are:

- context 0: `U8[FFFF3DA9]`;
- context 1: `U8[FFFF3DAD]`.

`sub_B49D0` stores the accepted command-map ID into the selected +1 field at `0xB4AF6`. The 128-byte map at `0x165F0..0x1666F` emits only `{0} ∪ [2,23]`; its `0xFF` result is rejected before this store and routes to the fallback path. Initialization by `sub_B4B86` seeds the two selector bytes to `0xFF`. Consequently, for an initialized channel selector that has been overwritten by a successful parse, the second-level index is in `{0} ∪ [2,23]`; the +0x14 dwords in those records are zero and the `0xB5272` null guard skips `0xB5280`.

This is a path-specific result. It cannot be transferred to every call of `sub_B512A`.

## Enumerated callsites and first-level context domain

The pinned listing contains **27 machine call instructions** targeting `sub_B512A` (48 textual references including the function label and literal pointers). Their first-level R4 provenance is now reconciled as follows:

- **25 callsites** source R4 from the channel byte `U8[FFFF3BA0]` (some load through R6/R7; two read `@(0,GBR)` after the caller explicitly sets GBR to `FFFF3BA0`):
  `0xB547A, 0xB5562, 0xB58E8, 0xB5CFC, 0xB6168, 0xB68B6, 0xB6A90, 0xB6B96, 0xB6DCA, 0xB756A, 0xB7866, 0xB7988, 0xB7A34, 0xB7A5E, 0xB7AA2, 0xB7DCE, 0xB80BA, 0xB9E30, 0xBAA7C, 0xBAB74, 0xBABDE, 0xBB342, 0xBB484, 0xBBF08, 0xBCA00`.
- **One callsite**, `0xB4B4E` inside `sub_B49D0`, passes R12 directly. The two direct callers of `sub_B49D0` pass R4=1 (`0xB4D86/0xB4D88`) or R4=0 (`0xB4DB8/0xB4DBA`), so this path supplies context 1 or 0.
- **One callsite**, `0xBB662` inside `sub_BAE96`, reads R4 from `U8[GBR+0]`. Its parent sets GBR to ROM address `0x16750`; the hash-verified ROM byte at `0x16750` is `0x01`. This call therefore supplies context 1, not an arbitrary event-code byte.

The `FFFF3BA0` byte has two direct writers in the corrected RAM crosswalk: `sub_B49D0` stores its incoming R12, and `sub_B4B86` resets it to `0xFF`. Combined with the two direct callers above, the enumerated callsite set has first-level context candidates **`{0,1,0xFF}`**.

### Correction: sub_B66AC does not pass the FFFF3DA4 event code

The earlier interpretation that `sub_B66AC` passes `U8[FFFF3DA4]` as R4 was incorrect. At its callsite `0xB68B6`, the delay slot at `0xB68B8` is `mov.b @r6,r4`, and R6 was loaded from `off_B68D4=FFFF3BA0` at `0xB68B0`. The separate event-code byte at `FFFF3DA4` is inspected and updated by the callback logic, but is not the `sub_B512A` first-level context argument. The other apparent nonstandard `@(0,GBR)` callers are also channel-based: `sub_B6AC8` sets GBR=`FFFF3BA0`, `sub_B7890` sets GBR=`FFFF3BA0`, and `sub_B5524` sets GBR=`FFFF3BA0`.

## Second-level selector provenance

For first-level context 0 or 1, `sub_B512A` reads the second-level descriptor ID from `FFFF3DA9` or `FFFF3DAD`. The normal parser writer is `sub_B49D0` at `0xB4AF6`: after a non-`0xFF` translation result, it stores the selected map ID into the +1 byte of the selected four-byte context record. The complete 128-byte ROM translation `0x165F0..0x1666F` emits only `{0} ∪ [2,23]`; it never emits ID 1. `sub_B4B86` initializes both channel selector bytes to `0xFF` at `0xB4BCE` and `0xB4BFA`. A rejected map result leaves the prior selector unchanged.

For each selector in the mapped set `{0} ∪ [2,23]`, the raw table dword `U32[0x163C4+24*ID]` is exactly zero. Thus the known successful-parser path reaches the local `tst R6` at `0xB5270` with R6=0, and `bt/s` at `0xB5272` skips the `JSR @R6` at `0xB5280`.

The reset selector `0xFF` is different: after the standard context's status bit 2 has been set by the relevant helper/lifecycle path, it indexes `0x163C4+24*0xFF = 0x17BAC`, where the hash-verified ROM contains `0xFFFFFFFF`. This is nonzero, so the local null guard does not suppress the call; the JSR operand becomes the invalid/out-of-table value `0xFFFFFFFF`, not a valid descriptor target. If status bit 2 is still clear, `sub_B512A` diverts through `sub_B52CE` and returns without executing the R6 JSR on that invocation.

### Remaining selector-writer qualification

The main identified writer is the dynamic `sub_B49D0` store at `0xB4AF6`, and reset initializes the standard channel selectors to FF. Several other apparent byte stores at offset +1 have been traced to unrelated objects rather than the selector bytes:

- `0xB4A9C` copies byte +1 between RAM receive buffers `FFFF3BA4` and `FFFF3DBC`.
- `0xB5218` writes byte +1 into the selected receive buffer used by the current `sub_B512A` transaction; it does not write the selector byte.
- `0xB774A` is in `sub_B75A4`, which sets R14 from incoming R4 (the receive-buffer pointer passed by the callback at `0xB4B70)); this is a payload-buffer write.
- `0xB7D2C` / `0xB7DB8` in `sub_B7B88`, `0xB7F9E` / `0xB7FE4` / `0xB8082` in `sub_B7E24`, and `0xBC960` / `0xBC97E` in `sub_BC638` similarly write into callback input buffers whose base is passed in R4, not the four-byte context records.
- `0xB360A) and `0xB3258) use GBR=`FFFF2F00` and write unrelated protocol state; they are not channel-selector writes.

The broader unresolved RAM xref contains many generic stores of the form `mov.b reg,@(1,Rn)`; those instructions are not selector writers unless the base register is proven to equal the selected context-record base. The relevant parser/callback candidates examined in this pass resolve as follows:

- `0xB4AF6` is the actual selector-map store to the selected context record's +1 byte.
- `0xB4A9C` copies +1 between receive buffers `FFFF3BA4` and `FFFF3DBC`; `0xB5218` writes +1 into the currently selected receive buffer.
- `0xB5ED0` is in the callback parser whose R13 is copied from incoming R4; the callback receives the receive-buffer pointer at `0xB4B70), not the context-record base.
- `0xB774A` and the `0xB7D2C/0xB7DB8/0xB7F9E/0xB7FE4/0xB8082` group are inside receive-buffer callback paths whose R14 is initialized from incoming R4 (payload pointer).
- `0xBC960/0xBC97E` are in a helper called with a stack-local payload buffer pointer.
- `0xB870C` writes a byte into an address derived from the ATU-II timer-register pointer, not the parser context array.
- `0xBEE1A` writes to `FFFFA071); `0xC1AA2` writes through `FFFF2F9B); `0xC1AA8` writes through `FFFF9988`. These are separate objects.

This disposes of those specific candidate stores, not the entire 202-instruction generic indexed-store census. The remaining global pointer-alias/writer set is not exhaustively closed. Therefore do not elevate `{0} ∪ [2,23]` to an unconditional global selector invariant for every possible state. The 38/42 entries are confirmed ROM table contents but are **not** emitted by the normal 128-byte parser map; no dynamic source for those values has been established in this pass.

## Context-FF case

For first-level context `R14=0xFF`, the context record is not either standard channel record: the status byte is `FFFF3DA8+4*FF = FFFF41A4`, and the second-level selector byte is `FFFF41A5`. The corrected RAM crosswalk has no entries for those addresses, so their initialization, writer set, status-gate reachability and selector value are unknown. Do not infer that context FF uses `FFFF3DA9` or `FFFF3DAD`, nor that its selector is in the normal map domain.

### Status-gate lifecycle nuance

At reset, `sub_B4B86` writes selector FF to the two standard channel bytes `FFFF3DA9/FFFF3DAD` and clears status bit 2 in the two standard status bytes `FFFF3DA8/FFFF3DAC` (the mask `AND #0xFB` occurs at `0xB4BC2` and `0xB4BEE`). At `sub_B512A` entry, a clear status bit 2 takes the `0xB52BA` path to `sub_B52CE` and returns without reaching `0xB5280`. That helper may set bit 2 at the selected context status byte (`0xB52F6–0xB52FA)) when its local conditions are met, but it does not write the context's +1 selector byte. Therefore a later call can pass the status gate while the selector remains its prior value. For context `0xFF`, neither the status byte at `FFFF41A4` nor selector byte at `FFFF41A5` has an identified initializer/writer in the current evidence set; do not assume the helper establishes a valid selector.

## Disposition

- `0xB5280`: **remain unresolved globally**. The local null guard is confirmed. Descriptor entries 38 and 42 both contain `0x00050000`, but the normal parser map does not emit those IDs. For mapped channel IDs 0 and 2..23 the +0x14 field is zero and the call is skipped; selector FF loads `0xFFFFFFFF` from `0x17BAC` and is not suppressed by the null guard.
- The enumerated first-level R4 sources are `{0,1,0xFF}`; the previous FFFF3DA4/event-code interpretation for the sub_B66AC caller is superseded.
- Context FF uses a separate unverified context record at `FFFF41A4/FFFF41A5`; its selector is not bounded by the evidence currently available.
- The selector writer inventory is not fully closed against every unresolved indexed/pointer-alias store, so no global selector-domain promotion is made.

No target edge is promoted from the 38/42 samples alone. No generated graph, node, function index, unresolved register, summary or typed-relationship product is modified.

## Reconciliation boundary

The latest published call graph is **Batch 15**: 6,446 resolved edges; 116 unresolved observations (8 R6 + 108 non-R6); 2,068 summary rows; 1,878 function-index rows; 7,848 nodes; 10,722 typed relationships. The eight current R6 observations are `0x3718`, `0x384C`, `0x3CCA`, `0xB4B3C`, `0xB4B70`, `0xB4CB6`, `0xB4DE2`, and `0xB5280`.

No ROM, calibration, XML/XDF/A2L, annotated listing, ECU state, hardware, or tooling was changed.
