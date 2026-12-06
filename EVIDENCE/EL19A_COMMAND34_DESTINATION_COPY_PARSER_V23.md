# EL19A command 0x34 buffer parser and destination-copy semantics — V23

Date: 2026-12-05
Target: VERSA f501.bin, FID 8CMCKRN5, SH7058
Pinned annotated listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

## 1. Selector dispatch

sub_2C220 reads the byte at FFFF8003 and dispatches value 0x34 to sub_2C574. The polling/validation path in sub_2C74E also reads FFFF8003 and dispatches 0x34 to the same handler. Other selector values route to distinct handlers. The byte is therefore a command selector for a structured message/buffer subsystem.

## 2. sub_2C574 performs a destination-addressed buffer copy

At entry, sub_2C574 calls sub_2BD74 at 0x2C57C. sub_2BD74 uses incoming R4 as a byte offset into the buffer beginning at FFFF8005 and assembles four consecutive bytes into a U32 return value. sub_2C574 preserves this returned value in R14 and then uses it as R4, the destination pointer for the next operation.

The handler then:
- loads FFFF8005 as the message-buffer base;
- sets R5=5;
- reads the byte at FFFF8009 (buffer base + 4) and zero-extends it into R6;
- calls sub_2BDA6 with R4=the U32 destination pointer, R5=5 and R6=the byte count.

sub_2BDA6 copies R6 bytes from FFFF8005 + R5 + 5 = FFFF800A onward into the destination pointer in R4. This establishes the following handler-level field roles:
- FFFF8003: command selector (0x34 for this handler)
- FFFF8005 + incoming R4: four-byte destination pointer field
- FFFF8009: byte count
- FFFF800A onward: copied payload bytes

The pointer-field offset is inherited in R4 from the caller; this report does not assume it is always zero or claim a single fixed packet layout across all selectors.

## 3. Readback/verification branch

After the copy, sub_2C574 calls sub_2BDEA with R4 still holding the destination pointer, R5=5 and R6=the same byte count. sub_2BDEA compares bytes at the destination against corresponding bytes in the source buffer at FFFF8005+R5 onward and returns a boolean result. sub_2C574 branches on that result:
- nonzero result: calls sub_2CE70 and uses response/status byte 0x74 ('t');
- zero result: calls sub_2CEDA and uses response/status byte 0x40 ('@').

This is consistent with a write-then-verify operation. The exact protocol-level meaning of the response bytes and the permitted destination address/range are not established.

## 4. What this does not prove

- It does not identify who populates FFFF8003, the destination pointer field, count byte, or payload.
- It does not prove the data arrives via SCI1 RDR1, SCI2 RDR2, CAN, DMAC, or any specific physical transport.
- It does not establish that every selector shares this packet layout.
- It does not prove the destination pointer is unrestricted; caller-side validation, mode gating, and other guards need tracing.
- V21's startup fill still establishes FFFF8003=0x71 as an initialization seed only.

## 5. Next exact work

1. Trace all callers of sub_2C220 and sub_2C74E with register provenance for incoming R4, and determine whether command 0x34 uses a fixed destination-field offset.
2. Trace all writers to FFFF8003, FFFF8005..FFFF800A and the payload range, including computed/indirect stores and interrupt handlers.
3. Establish the allowed destination address/range and any command-level authorization or validation before sub_2BDA6 performs the copy.
4. Continue the FFFF8478 indirect-call and zero-fill interaction analysis; do not infer a loader.
5. Continue the separate FFFF1E54..FFFF1E6F copy/fill destination census.

## 6. Guardrails

No RPM, Hz, elapsed-time or physical signal interpretation. No XML, ROM, LST, A2L, scanner or production-definition changes. Preserve all six successor-only axis corrections and leave 0x0ADF2 unchanged. WO90091 remains independent.
