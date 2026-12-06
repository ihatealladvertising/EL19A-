# EL19A correction: FFFF8003 0x71 is a command-path reinitialization value — V24

Date: 2026-12-05
Target: VERSA f501.bin, FID 8CMCKRN5, SH7058
Pinned annotated listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

## 1. Correction to V21 wording

V21 called FFFF8003=0x71 a "startup seed". That wording was too strong and is corrected here. The fill is reached through a command-dispatch path, not proven as a cold-power-on startup action.

## 2. Dispatch entry to loc_2C634

sub_2C220 reads FFFF8003:
- selector 0x80 branches to loc_2C27A at 0x2C27A;
- loc_2C27A reads the next byte at FFFF8004;
- subcommand 0x08 branches to loc_2C634 at 0x2C29A.

Thus loc_2C634 is the handler reached for the 0x80 / 0x08 command combination.

## 3. Conditional RAM and peripheral setup

At loc_2C634:
- loads FFFF860D and tests bit 0x20 at PCs 0x2C63E–0x2C642;
- if bit 0x20 is clear, calls sub_2C6DA with R4=0x80 and returns through loc_2C6D0;
- if bit 0x20 is set, enters the extended path:
  - zero-fills FFFF8478..FFFFB613 with U32 zero;
  - zero-fills FFFF1000..FFFF3B85 with U32 zero;
  - calls sub_5CF44 with R4=0x1FFF and R5=0x55;
  - performs SCI1 SCR setup at FFFFF00A;
  - calls sub_2C74E.

Inside sub_2C74E, the later fill loop writes U32 FFFF8471 at FFFF8000, FFFF8004, ... FFFF8470 (285 longword stores), then overwrites only FFFF8000 with ROM byte 0x13AB4. Consequently FFFF8003 becomes 0x71 in this command-path reinitialization branch.

The 0x71 value is therefore conditional on selector 0x80/subcommand 0x08 reaching loc_2C634 and on FFFF860D.bit5 being set. Its value at cold boot, and its value on other branches, are not established by this path.

## 4. Relation to command 0x34

sub_2C74E is then the polling/validation routine that reads FFFF8003 and dispatches selector 0x34 to sub_2C574. V23 establishes that sub_2C574 uses a message-supplied U32 destination pointer, a count byte at FFFF8009 and payload bytes from FFFF800A, then performs a destination readback comparison.

This sequence is a command-dispatch/message-buffer processing path. The producer of the message bytes and the transport into FFFF8000..FFFF8473 remain unknown. Do not infer SCI1 RDR1, SCI2 RDR2, CAN or DMAC as the source.

## 5. Incoming R4 remains caller-dependent

sub_2B4A4 calls sub_2C220 when its state variable reaches 5. On that path, R4 is not explicitly assigned before the call; it is inherited from the caller. sub_2C574 passes its incoming R4 into sub_2BD74 as the offset used to assemble the four-byte destination pointer from FFFF8005+R4. The exact value and origin of R4 therefore remain caller-context dependent; no fixed destination-field offset is claimed.

## 6. Open items

1. Trace the producer/transport of FFFF8003 and FFFF8005..FFFF800A, including indexed/indirect stores and interrupt handlers.
2. Trace all callers and entry contexts of sub_2B4A4 and sub_2C74E; resolve incoming R4 and the command mode.
3. Establish authorization and destination bounds for command 0x34 before sub_2BDA6 copies payload bytes.
4. Resolve the FFFF8478 indirect JSR and how its target contents become executable after the zero-fill.
5. Continue the destination-aware generic-copy/fill audit for FFFF1E54..FFFF1E6F; retain the distinction between FFFF1E55 and FFFF1E64.bit0.

## 7. Guardrails

No RPM, Hz, elapsed-time or physical signal interpretation. No XML, ROM, LST, A2L, scanner or production-definition changes. Preserve all six successor-only axis corrections and leave 0x0ADF2 unchanged. WO90091 remains independent.
