# EL19A f501 ROM cartography — R22 second SCI2 helper trace (V8)

Disposition: RECORD_ONLY / focused continuation of V5–V7, 2026-12-26. This pass enters sub_5D2AC, the second helper reached by the direct-index reader at 0x99A00. It confirms a distinct two-pass SCI2 transmit/receive routine and records how the selected ROM byte affects the request sequence. It does not identify the external peer or standardized protocol.

Target: VERSA f501.bin, 1,048,576 bytes, FID 8CMCKRN5, SH7058 / SH705822N.
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.
ROM MD5: 46991697c502052752a2cabcb84c9e27.
Pinned listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst.
Listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## 1. Result

The direct-index reader's selected byte is passed as r4 to sub_5D2AC at 0x99A00. This helper is a distinct SCI2 transaction routine from sub_5CD8C:

- sub_5CD8C is reached by the guarded shared reader and calls sci_write_control_06_and_poll.
- sub_5D2AC is reached by the direct-index reader and manually sequences SCI2 transmit and receive operations after calling sub_5D79E.

Both helpers establish SCI2-related use of the lookup payload. They are not interchangeable helpers and the two call paths must remain separate in cartography.

## 2. Table-byte to request-sequence relationship

At sub_5D2AC entry:
- r4 is zero-extended and shifted left once, producing 2 × U8[r4].
- This doubled value is saved as a local word at stack offset +4.
- r5 is saved as a caller-provided pointer at the local stack base.
- A separate word-sized value is read from the incoming stack argument at offset +8 into r11.

The transaction loop uses r12 as a two-pass counter, initially zero:
- On pass 0, r11 is loaded from the saved doubled table-byte value (2 × table byte).
- On pass 1, r11 is incremented by one, producing 2 × table byte + 1.

Within each pass the helper presents the selected 16-bit r11 value as two byte transmissions:
- High byte is extracted and written to SCI2 transmit data register at FFFFF013 (instruction window 0x5D354–0x5D362).
- Low byte is written to the same transmit register at 0x5D38C–0x5D396.
- SCI2 status is repeatedly polled through FFFFF014, and status/control bits are cleared between transfers.

The helper then reads a response byte from the SCI2 receive data register at FFFFF015:
- On the first pass, the byte is shifted into the high byte of a local word.
- On the second pass, the next received byte is combined into the low byte; the resulting word is written through the pointer saved from r5.
- The loop increments r12 and exits once it reaches two passes.

This establishes that the ROM lookup byte controls a pair of consecutive 16-bit request values (2x and 2x+1) in a two-pass SCI2 request/response sequence. It does not establish the meaning of those values, the request framing beyond the observed byte writes, the response unit, the external peripheral, or the final consumer of the returned word at this R22 callsite.

## 3. SCI2 setup and cleanup

Each pass calls sub_5D79E to establish the SCI2 hardware context and later calls sub_5D828 for cleanup/restoration. The helper uses the SCI2 base at FFFFF010:
- offset +3, FFFFF013: transmit data register writes;
- offset +4, FFFFF014: transmit/status polling and status-bit handling;
- offset +5, FFFFF015: receive data register reads.

The helper uses PCIOR_W at FFFFF73A and SR interrupt-mask manipulation during the operation. These are local peripheral setup and transaction effects; no physical connector/pin or attached-device identity is assigned here.

## 4. Relationship to the R22 direct reader

The direct reader in sub_9908A:
- computes its table index from C=U8[FFFF3851] and U8[FFFF9F15];
- selects base 0x154E0 or 0x15529 using U8[FFFF9F17];
- reads one byte and passes it in r4 to sub_5D2AC at 0x99A00 (delay-slot move at 0x99A04).

The table byte is therefore not merely a copy of the byte later sent by sub_5CD8C. It is the input to a different SCI2 helper that derives two sequential 16-bit request values and collects a two-byte response. This reinforces the classification of both ROM areas as operational byte lookup data associated with serial communication, not calibration maps or DTC masks.

The direct reader's bounds and invalid-state caveats remain exactly as V7:
- Normal phase windows: A [0x154E0,0x15529), 73 bytes; B [0x15529,0x1558C), 99 bytes.
- Valid zero-based counter progression is bounded by the phase maxima.
- The direct read occurs before the maximum compare.
- C=FFFF3851 is not initialized at sub_9908A entry; stale/external counter state can reach the residual tail.
- Residual [0x1558C,0x155C4) remains unresolved as an object, and global table extents remain open.

## 5. Arguments and stop boundary

The direct callsite proves the selected ROM byte reaches r4. Within sub_5D2AC, r5 is retained as an output pointer and an additional word-sized stack argument is loaded into r11 before the first pass replaces r11 with 2×table-byte.

The actual incoming r5 value and the stack word argument at the 0x99A00 callsite have not been proven to identify a specific RAM buffer/value in this pass. The resulting response word's destination and all later consumers are therefore still open.

## 6. Cartography disposition

- R22 remains MIXED_STRUCTURED_DATA / DATA over unchanged [0x154E0,0x16678).
- L26/L27 remain the normal phase-A/phase-B lookup windows with the V7 global-extent caveat.
- Both table families feed two distinct SCI2 helper routes: guarded sub_5CD8C and direct sub_5D2AC.
- Confidence is HIGH for the byte-to-helper relation, two-pass arithmetic, SCI2 register operations and caller-pointer write mechanism; LOW / UNASSIGNED for external protocol, peer, device, response semantics and physical function.
- No calibration, DTC SupMask, physical sensor/actuator or standardized protocol label is introduced.
- No physical region or functional-zone boundary changes.

## 7. Evidence and stop boundary

Primary pinned-listing windows:
- 0x99CA–0x99A04 — direct reader selection, selected byte in r14 and helper call with r4 delay-slot argument.
- 0x5D2AC–0x5D304 — helper prologue, doubled table byte, saved pointer and SCI2 setup.
- 0x5D306–0x5D412 — two-pass transmit/receive sequence and response-word assembly.
- 0x5D412–0x5D45C — SCI2 cleanup and two-pass loop termination.
- 0x5D79E–0x5D828 — SCI2 setup/restore helpers.
- 0x5F116–0x5F1C2 — separate control-06 helper used by sub_5CD8C.

Prior evidence reused:
- EVIDENCE/EL19A_ROM_CARTOGRAPHY_V5_R22_SCI2_SEQUENCE_TRACE_2026-12-26.md.
- EVIDENCE/EL19A_ROM_CARTOGRAPHY_V6_R22_PHASE_LIMIT_STATE_TRACE_2026-12-26.md.
- EVIDENCE/EL19A_ROM_CARTOGRAPHY_V7_R22_DIRECT_INDEX_LIMIT_TRACE_2026-12-26.md.

Stop boundary:
- Entered sub_5D2AC and followed the selected table byte through two transmit passes and response-word assembly.
- Distinguished this helper from sub_5CD8C.
- Did not recover the concrete r5 pointer or stack-word argument at the R22 callsite, the response-word consumer, the remote peer, or the protocol.
- Retained V7 invalid-entry and residual-tail caveats unchanged.

Disposition: RECORD_ONLY. No ROM, LST, A2L, XML/XDF, calibration scaling, workbook, scanner/tool source or work-order lifecycle changed.
