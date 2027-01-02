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

## Nonstandard context supplied by sub_B66AC

A separate target in the `sub_B49D0` callback map is `sub_B66AC` (descriptor ID 6). Its path is relevant because it calls `sub_B512A` at `0xB6B96` and passes `R4=U8[GBR+0]` in the delay slot (`0xB6B98)); the inherited GBR is `FFFF3DA4` on this callback path. Therefore its first-level context selector is the current byte at `FFFF3DA4`, not the parser's fixed 0/1 caller argument.

The writer/reset evidence for `FFFF3DA4` is:

- reset: `sub_B4B86` calls `sub_B4226` and stores returned R0 to `FFFF3DA4` in the delay slot at `0xB4C0C`;
- `sub_B4226` sets R0 to zero at `0xB4258`, copies it to R1 at `0xB425C`, then restores R0 from R1 at `0xB4268` before returning at `0xB4274). The reset store therefore writes zero;
- the direct byte writer at `0xB5466` stores one of the explicitly matched input bytes `0x81, 0xC0, 0x85, 0xFA, 0xFB` when `sub_B5428` sees R5=1 and the incoming first byte equals one of those five constants.

For the traced reset/handler path, this gives first-level context candidates `0x00` or one of `{0x81,0x85,0xC0,0xFA,0xFB}`. The second-level selector is then read from `FFFF3DA9 + 4*context`. For nonzero event codes, these are separate RAM locations outside the ordinary context-0/context-1 parser selector bytes. Their complete upstream producers and legal byte domains have not been established in the current crosswalk. Do not substitute the ordinary 0..23 map domain for those locations.

## Other callers and remaining caller-domain gap

The pinned listing contains 48 textual references to `sub_B512A`, including the function label, literal pointers and machine callsites. Several callsites pass `U8[FFFF3BA0]`; the corrected RAM crosswalk shows `sub_B49D0` writes R12 there and `sub_B4B86` resets it to `0xFF`. Other callsites pass a byte from their current GBR context or a stack/register-derived value. Those must be adjudicated per caller; neither the R4 context selector nor the +1 descriptor index can be assumed to be 0/1 across the entire routine's call graph.

This pass does not promote every caller to a shared context domain, and it does not prove that the second-level index is globally limited to 0..23, 38, or 42. The UBYTE read allows a static arithmetic range of 0..255; the legal memory/table domain and safe record extent are not proven by the instruction alone.

## Disposition

- `0xB5280`: **remain unresolved globally**. The local null guard is confirmed. Descriptor entries 38 and 42 both contain the exact code pointer `0x50000`. The complete first-level caller context domain and second-level index producer/domain are not fully bounded.
- Standard parser contexts 0/1 after a successful `sub_B49D0` translation yield IDs `{0} ∪ [2,23]`, whose +0x14 fields are zero, so those specific calls are skipped by the null guard.
- The `sub_B66AC` inherited-GBR route can supply a distinct first-level context from `FFFF3DA4); its second-level selector byte remains unbounded for nonzero context values.

No target edge is promoted from the 38/42 samples alone. No generated graph, node, function index, unresolved register, summary or typed-relationship product is modified.

## Reconciliation boundary

The latest published call graph remains Batch 14: 6,443 resolved edges; 119 unresolved observations (11 R6 + 108 non-R6); 2,068 summary rows; 1,878 function-index rows; 7,851 nodes; 10,722 typed relationships.

No ROM, calibration, XML/XDF/A2L, annotated listing, ECU state, hardware, or tooling was changed.
