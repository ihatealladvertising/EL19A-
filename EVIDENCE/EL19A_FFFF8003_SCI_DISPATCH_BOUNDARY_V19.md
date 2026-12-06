# EL19A FFFF8003 command-buffer and SCI-side boundary — V19

Date: 2026-12-05
Target: VERSA f501.bin, FID 8CMCKRN5, SH7058
Pinned annotated listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

V19 extends the V18 command-0x34 investigation by inspecting the receive/dispatch-side routine around 0x2C760, the FFFF8003 command selector, and the adjacent message construction helpers. This is a bounded call-path refinement, not a complete transport-producer or runtime-coexistence proof.

## 1. FFFF8003 is a message/command selector in multiple dispatch paths

- sub_2C220 loads the address FFFF8003 (word_2C2B6) and reads one byte at 0x2C226. It dispatches 0x34 to sub_2C574 at 0x2C242–0x2C246, alongside other byte-valued message selectors (0x80, 0x81, 0x1A, 0x35, 0x36, 0x3E, 0xA0, 0xA1).
- sub_2C760 establishes GBR=FFFF82E0, loads FFFF8003 into r14, increments it to FFFF8004, and saves that pointer at 0x2C772. After its polling/validation path, it reads FFFF8003 at 0x2C828 and compares against 0x80; if that test fails, the branch at 0x2C90A compares the byte against 0x34 and dispatches sub_2C574 at 0x2C90E–0x2C910.
- sub_30B2C reads FFFF8004 (the byte immediately following the selector) at 0x30B3E when evaluating a related command/state branch. This is consistent with a multi-byte message/control block, but does not by itself define the packet format.
- sub_31070 independently reads FFFF8003 at 0x310C8 and compares it with 0x34 at 0x310CA.

These references support treating FFFF8003 as a shared message/command selector byte, not a calibration variable or a proven hardware register.

## 2. SCI-side evidence and limit

The routine beginning at 0x2C75E uses the peripheral base symbol SCI_SMR1_B at FFFFF008 (loaded into r8 at 0x2C76E). It accesses byte offset +2 (FFFFF00A) at 0x2C79E–0x2C7A2 and again at 0x2C862–0x2C86C. It also uses ATUII_ICR0DH_W base FFFFF420, reading longword at +0x10 (FFFFF430, TCNT0) for elapsed-counter polling/timeout decisions. The loop includes status tests in the FFFF82E0 state block and a checksum/validation call to sub_2BD18.

This is direct evidence that the FFFF8003 dispatch is reached from code that also manipulates an SCI-associated register block and polls the channel-0 timer. It supports an SCI-side message-processing interpretation, but does not yet prove that the byte at FFFF8003 is directly copied from SCI_RDR1, which ISR or transport routine supplies it, or whether there are multiple producers. The register map names SCI_RDR1_B at FFFFF00D; the inspected path does not directly reference that named address.

## 3. Message-construction helpers do not close the FFFF8003 producer

- sub_2B734 calls message_finalize_fields with GBR context set by its caller, then message_buffer_checksum and message_update_state. The helper's inspected body writes FFFF810A/FFFF810B/FFFF810C (or equivalent GBR-relative fields), not FFFF8003.
- sub_2CEDA similarly sets GBR=FFFF810A, calls message_finalize_fields, reads FFFF8003 for a conditional field choice, then writes message fields at GBR+1..+4 and updates state. It reads FFFF8003; it is not a demonstrated writer of it.
- Therefore these helpers show adjacent message-building/validation infrastructure but do not identify the producer of the selector byte.

## 4. TRAPA62 coexistence remains unresolved

INT_TRAPA62 at 0x25004 enters a service loop whose tail at 0x250C8 branches back to 0x2508E after invoking sub_20DCE and an indirect callback. The command-0x34 path is reached through the separate message/state dispatch routines described above. The current static evidence does not establish whether those routines are called from an interrupt that can run during the service loop, from a foreground task that is suspended by it, or from a mode that is mutually exclusive. No claim of simultaneous execution or mutual exclusion is made.

## 5. FFFF1E64 / DMAC scope unchanged

V19 does not close computed-pointer, table-driven, generic-copy, fill, or DMA write possibilities for FFFF1E64. V18's bounded negative for literal DMAC register references remains unchanged. No runtime initial value or transition for FFFF1E64.bit0 is established.

## 6. Next exact work

1. Trace the complete producer of FFFF8003, including indexed/indirect stores and the actual transport receive/data path. In particular, follow the state/ISR paths associated with SCI base FFFFF008 and any reads of FFFFF00D, rather than inferring from the register label alone.
2. Map callers and invocation context for sub_2B6DA/sub_2B6F0, sub_2C760, sub_2C220 and sub_2C546; identify the scheduler/interrupt boundary.
3. Determine whether the command-processing path can execute during INT_TRAPA62's service loop or only after it yields/returns.
4. Continue destination-aware generic-copy/fill caller census and computed/GBR alias audit for FFFF1E54–FFFF1E6F.
5. Keep first eligible FFFF1E64.bit0 value unresolved until an effective writer and startup ordering are proven.

## 7. Guardrails

No RPM, Hz, elapsed-time or physical signal interpretation. No XML, ROM, LST, A2L, scanner or production-definition changes. Preserve all six successor-only axis corrections and leave 0x0ADF2 unchanged. WO90091 remains independent.
