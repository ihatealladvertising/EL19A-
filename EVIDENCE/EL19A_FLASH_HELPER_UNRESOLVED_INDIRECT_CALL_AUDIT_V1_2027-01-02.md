# Flash-helper unresolved indirect-call audit — V1 (2027-01-02)

## Scope and disposition

This is a bounded continuation of the caller trace for ROM entries 0x4B34, 0x4C62, and 0x4C96. It inspects the unresolved-call register and the actual Stage-16 instructions in the surrounding 0x4A32..0x4D3E cluster, then checks for direct branch targets and aligned ROM address literals.

**Result:** the only unresolved-register call site inside this code cluster is 0x4CFC. Its target is statically recoverable as FFFF1010; it is an outbound call made by the 0x4C96 wrapper, not an inbound caller of the wrapper or the flash helper. No direct BSR/BRA/BT/BF branch from the pinned listing targets any of the three ROM entries. No aligned big-endian 16-bit or 32-bit ROM address literal for those entries is present in stock f501. The remaining unresolved indirect calls elsewhere in the image remain unresolved and are not promoted to evidence of a caller.

Static-only. No ECU, J2534, bus, RAM/SFR, pin, boot-mode, erase, or programming operation was performed.

## 1. Reconcile the unresolved-call register with the code cluster

The current EVIDENCE/WO65120_call_graph_unresolved.tsv contains 228 unresolved observations. Only one has a PC in the 0x4A32..0x4D3E cluster:

| PC | Generated unresolved row | Listing instruction | Adjudication |
|---|---|---|---|
| 0x4CFC | jsr_target_not_provable, jsr @r5 | jsr @r5 after explicit R12→R5 copy | Target is FFFF1010; remove from semantic unresolved set at next controlled graph regeneration. |

There are no unresolved register-call rows at 0x4BB0, 0x4C28, 0x4C74, 0x4CBC, or 0x4CD4; those call sites already have literal/register provenance in the pinned listing and current call graph.

## 2. 0x4CFC register-provenance trace

The 0x4C96 wrapper establishes this loop:

- At 0x4CEE, R14 is initialized to 8.
- At 0x4CF0, mov.l off_4D6C,r12 loads the literal FFFF1010.
- At 0x4CF2, the loop-state byte pointer FFFF8271 is loaded into R10.
- At 0x4CF4, the current R14 value is written to [FFFF8271].
- At 0x4CF6, the low byte of R14 is extended into R13.
- At 0x4CF8, R12 is copied to R5.
- At 0x4CFA, R13 is copied to R4.
- At 0x4CFC, jsr @r5 therefore calls FFFF1010, with R4 carrying the loop parameter.
- A zero return from the RAM routine advances R14; the cmp/ge #0x10 at 0x4D22 ends the loop when the value reaches 16. Thus the call arguments are 8 through 15.

This closes the only generated unresolved indirect-call observation in the local flash-helper/wrapper code cluster. It does not supply a ROM caller for 0x4C96, and it does not identify the body or extent of the RAM code at FFFF1010.

## 3. Full-cluster control-transfer inventory

The pinned listing's control transfers in 0x4A32..0x4D3E are:

- Type-3 sender 0x4A32..0x4A68: BSRs at 0x4A58 and 0x4A60, followed by RTS at 0x4A68.
- The separate HCAN1 interrupt handler 0x4A7C..0x4B32: conditional branches to its local exit and RTE at 0x4B30.
- Flash helper 0x4B34..0x4C60: RAM calls at 0x4BB0 and 0x4C28, local conditional/direct branches, then RTS at 0x4C5E.
- FFFF1810 wrapper 0x4C62..0x4C94: RAM call at 0x4C74, then RTS at 0x4C92; 0x4C94 is the delay-slot register pop.
- FFFF1010 wrapper 0x4C96..0x4D3E: RAM calls at 0x4CBC, 0x4CD4, and 0x4CFC, local branches, then RTS at 0x4D3A.

The explicit SH-2 relative BSR/BRA/BT/BF encodings in the pinned listing were decoded across the image. No direct branch or call target equals 0x4B34, 0x4C62, or 0x4C96. Within the local cluster, the RTE at 0x4B30 and RTS at 0x4A68 also prevent sequential fall-through into the flash helper.

## 4. Stock-ROM pointer-literal check

The exact stock binary was rechecked at its pinned SHA-256:

bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a

For the three ROM entries, the byte search returned no aligned big-endian 16-bit occurrences and no big-endian 32-bit absolute pointer occurrences:

| Candidate ROM entry | Unaligned 16-bit byte matches | Even-aligned 16-bit matches | 32-bit pointer matches |
|---|---:|---:|---:|
| 0x4B34 | 1 | 0 | 0 |
| 0x4C62 | 161 | 0 | 0 |
| 0x4C96 | 15 | 0 | 0 |

The odd-offset byte matches for 0x4C62 and 0x4C96 are not aligned SH-2 word references and are not evidence of ROM address-table entries. The one odd-offset 0x4B34 match is likewise unaligned and does not establish a pointer.

The fixed 25-row dispatch-target register also contains no target at any of the three ROM addresses. This does not rule out a computed register target, runtime-populated RAM dispatch, DMA/external update, or a dispatch structure outside the bounded fixed-table inventory.

## 5. What this resolves—and what it does not

Resolved in this pass:

1. The only unresolved-call row inside the local flash-helper/wrapper code cluster, 0x4CFC, calls FFFF1010 with loop arguments 8..15.
2. No BSR/BRA/BT/BF instruction in the pinned listing directly enters 0x4B34, 0x4C62, or 0x4C96.
3. No aligned ROM pointer literal or fixed dispatch-table target identifies any of those entries.
4. The 0x4A32 type-3 sender and the 0x4A7C RTE handler are separate control-flow entries; neither falls through to the flash helper.

Still open:

- The 227 other unresolved call observations are outside this narrow local cluster and remain unadjudicated as a set. No one is assigned to the flash helper without source evidence.
- A computed or RAM-resident call target, vector state modified after startup, or another runtime execution context has not been excluded.
- No inbound caller or state/session prerequisite is established for the entries at 0x4B34, 0x4C62, or 0x4C96.
- RAM code bodies and extents at FFFF1820, FFFF1020, FFFF1810, and FFFF1010 remain unknown.

**Disposition remains NO-GO for the full flash chain.** The generated WO65120 call graph is not rewritten in this pass; the 0x4CFC manual resolution is recorded here for a later controlled regeneration to preserve graph/summary/index consistency. WO90391 remains OPEN/P1.

## Source anchors

- Target: stock VERSA f501.bin, 1 MiB, SHA-256 above.
- Listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.
- Unresolved register: EVIDENCE/WO65120_call_graph_unresolved.tsv, blob SHA 5cdcd9a8cb9dabd924b0932d4cfa60c04c2d8fa2.
- Current call graph and fixed dispatch register: EVIDENCE/WO65120_call_graph.tsv and EVIDENCE/WO65120_dispatch_tables.tsv.
- Instructions: 0x4CEE..0x4D24 (loop provenance), 0x4A32..0x4D3E (cluster control transfers), 0x2A08 (separate vector entry for the HCAN1 handler at 0x4A7C).
