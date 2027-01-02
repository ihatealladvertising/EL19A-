# Type-3 caller, flash-helper boundaries, and wrapper-entry reconciliation — V1 (2027-01-02)

## Scope

A bounded static follow-up was performed against the pinned stock f501 ROM and Stage-16 annotated listing to trace the high-level path into the code around ROM 0x4B34, reconcile the call-graph attribution, and determine whether the wrapper entries at 0x4C62 and 0x4C96 have statically identified callers.

**Result:** the service path into 0x4A32 is now identified, but it is not a path into the flash helper. The current function atlas incorrectly groups several separate routines into one unadjudicated 0x4A32–0x4D3E candidate interval. Instruction-level control flow separates the type-3 sender, an RTE-terminated handler, the 0x4B34 helper, and two wrappers. No statically resolved inbound caller for 0x4B34, 0x4C62, or 0x4C96 was found. This is a bounded negative, not proof that indirect or runtime entry is impossible.

Static work only. No ECU, J2534, bus, pin, RAM/SFR, boot-mode, erase, or programming operation was performed.

## 1. High-level caller chain into the type-3 sender

The current WO65120 call summary records:

- timer1a_interrupt_handler (entry 0x0E08) calls sub_F66 at 0x0E70;
- sub_F66 calls sub_1082 at 0x106E;
- sub_1082 calls sci_send_message_type3 at 0x12D8;
- sci_send_message_type3 begins at 0x4A32.

The timer handler increments its counter at 0x0E38–0x0E44 and proceeds through sub_4894 and sub_F66 when the counter reaches or exceeds 5; otherwise it branches around that work. In sub_F66, the path to sub_1082 requires the state dword at FFFF721C to equal 5. The state-2, state-4, and state-1 branches are separate.

Inside sub_1082, the selector byte is read from FFFF7003. For selector 0x34, bytes FFFF7005..FFFF7008 form a 32-bit destination address, FFFF7009 is a byte count, and the payload starts at FFFF700A. The routine copies the requested bytes to that destination and compares the destination bytes against the received payload. If all compared bytes match, it sends a type-1 response using tag 0x74. If the comparison fails, it reaches 0x11DA, loads 0x4A32 and sets R4=0x40 in the branch delay slot, then calls the type-3 sender at 0x12D8.

The type-3 sender itself is only the short routine 0x4A32–0x4A68. Its body initializes the response message header in the FFFF710A buffer, copies the caller's R4 value into the response field at FFFF710D, calculates the message checksum at 0x4A58, transmits the buffer at 0x4A60, restores GBR/PR, and returns at 0x4A68.

Thus the selector-0x34 path's type-3 call with R4=0x40 is the response path after a failed copy/readback comparison. This is not evidence that the type-3 sender invokes the ROM flash helper.

**Namespace distinction:** this FFFF7000/FFFF7003 message path is separate from the Path-B SCI1 state-5 dispatcher using FFFF8000/FFFF8003 and sub_2C574. The numeric selector 0x34 is shared, but the buffers, callers, descriptor handling, and dispatch paths are distinct. Do not merge the two traces.

## 2. Instruction-level code boundaries in 0x4A32–0x4D3E

The master function index currently contains a candidate row for sci_send_message_type3 spanning 0x4A32–0x4D3E, marked INDEX_DERIVED_CANDIDATE_UNADJUDICATED. That interval crosses multiple control-flow boundaries and must not be treated as an adjudicated single-function extent.

The pinned listing shows these distinct blocks:

| ROM range | Control-flow evidence | Bounded interpretation |
|---|---|---|
| 0x4A32–0x4A68 | Prologue; checksum and transmit calls; RTS at 0x4A68, followed by NOP | Actual type-3 message sender |
| 0x4A7C–0x4B32 | Separate register-saving entry; terminates with RTE at 0x4B30 and NOP at 0x4B32 | Interrupt-returned handler; not a fall-through path into 0x4B34 |
| 0x4B34–0x4C60 | New prologue at 0x4B34; two flash-mode RAM calls; RTS at 0x4C5E; pop-R10 delay slot at 0x4C60 | Separate flash helper entry |
| 0x4C62–0x4C94 | New prologue at 0x4C62; calls FFFF1810; RTS at 0x4C92 | Separate FFFF1810 wrapper |
| 0x4C96–0x4D3E | New prologue at 0x4C96; calls FFFF1010; RTS at 0x4D3A; pop-R10 delay slot at 0x4D3C | Separate FFFF1010 wrapper |

The entry correction at 0x4C94 is important. The instruction at 0x4C94 is mov.l @r15+,r14 in the delay slot of the prior routine's RTS at 0x4C92, completing the 0x4C62 wrapper epilogue. The next wrapper begins at 0x4C96. Therefore 0x4C94 is not a function entry.

Similarly, the 0x4B34 helper begins after the RTE at 0x4B30 and its delay-slot NOP at 0x4B32. Sequential execution of the 0x4A7C handler does not fall through into 0x4B34.

## 3. Correct ownership of the RAM-entrypoint call sites

The address/argument trace remains:

- 0x4BB0: the 0x4B34 helper calls FFFF1820 with R4=0x0FA0 and R5=IVECT1.
- 0x4C28: the same helper calls FFFF1020 with R4=0x0FA0 and R5=IVECT1.
- 0x4C74: the 0x4C62 wrapper calls FFFF1810 with R4=FFFF8328 and R5 copied from its incoming R4.
- 0x4CBC: the 0x4C96 wrapper calls FFFF1010 with R4=7.
- 0x4CD4: the 0x4C96 wrapper calls FFFF1010 with R4=8.
- 0x4CFC: the 0x4C96 wrapper calls FFFF1010 in a loop with R4 values 8 through 15. The listing loads FFFF1010 into R12 at 0x4CF0 and moves R12 to R5 at 0x4CF8 before jsr @r5 at 0x4CFC. The existing call-graph unresolved row at 0x4CFC reflects register-propagation failure; the instruction sequence itself establishes the target.

These call sites are not outgoing calls of the 0x4A32 type-3 sender. The current function atlas / call-graph aggregation attributes them to the broad unadjudicated FN_004A32 interval; this is an ownership artifact of the candidate interval, not proof that the type-3 sender calls the flash helper or wrappers. The first two actual outgoing calls of the type-3 sender are only message_buffer_checksum1 at 0x4A58 and sci_transmit_buffer at 0x4A60.

## 4. Bounded inbound-reference check

The current WO65120 call graph has one statically resolved caller to the actual 0x4A32 type-3 sender: sub_1082 at 0x12D8. This is consistent with the high-level trace above.

No statically resolved inbound call edge to the separate 0x4B34, 0x4C62, or 0x4C96 entries was found in the current call graph. No matching target appears in the 25-row fixed dispatch-table target register. A raw stock-ROM scan also found no aligned big-endian 16-bit ROM word or 32-bit absolute ROM pointer literal for 0x4B34, 0x4C62, or 0x4C96. By comparison, the 0x4A32 sender is referenced by 16-bit address words at 0x1268 and 0x12F0, and the separate 0x4A7C handler is referenced by the 32-bit pointer at 0x2A08.

This establishes only that no direct call or fixed ROM pointer-table invocation was reconstructed in the audited artifacts. Computed targets, an unresolved indirect register call, a RAM-resident dispatch source, or a different execution context remain possible. Therefore the three entries are not proven unreachable, but their runtime invocation and prerequisites remain unestablished.

## 5. Consequences for the flash-chain assessment

1. The high-level state-5 timer path can reach sub_1082 and the type-3 response builder. In the selector-0x34 branch, the R4=0x40 type-3 response is selected after a destination-copy readback mismatch.
2. The actual 0x4A32 sender performs checksum/transmit work only. It does not call 0x4B34, 0x4C62, or 0x4C96.
3. The 0x4B34 flash helper and its two adjacent wrappers are separate code entries. Their RAM-entrypoint calls are confirmed, but no static inbound caller is known.
4. The previous 0x4C94 wrapper-entry attribution is corrected to 0x4C96; 0x4C94 is the preceding wrapper's return-delay-slot pop.
5. The current atlas should retain its broad interval as an unadjudicated candidate until a source-backed function-boundary reattribution is completed. Its current per-function outgoing-call attribution must not be used to claim that sci_send_message_type3 calls the flash RAM functions.

**Disposition remains NO-GO for the full flash chain.** No valid flash micro-ROM, code extent, accepted staging transaction, vector installation, invocation of the 0x4B34 helper, or flash operation is established. WO90391 remains OPEN/P1.

## Source anchors

- Stock target: VERSA f501.bin, SHA-256 bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.
- Stage-16 listing: SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.
- High-level caller path: 0x0E08, 0x0E70, 0x0F66, 0x106E, 0x1082, 0x11DA–0x11DE, 0x12D8.
- Type-3 sender: 0x4A32–0x4A68.
- Separate RTE-terminated handler: 0x4A7C–0x4B32.
- Flash helper: 0x4B34–0x4C60.
- FFFF1810 wrapper: 0x4C62–0x4C94.
- FFFF1010 wrapper: 0x4C96–0x4D3E.
- RAM-entrypoint call sites: 0x4BB0, 0x4C28, 0x4C74, 0x4CBC, 0x4CD4, 0x4CFC.
- Current WO65120 call graph, function-call summary, dispatch-table register, and master function relationship/index artifacts in repository main.
