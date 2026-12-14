# EL19A WO90278 — Path-B multi-span zero-fill and first ATU phases (V19)

**Status:** ADDITIVE CORRECTION / RECORD_ONLY. WO90278 remains **IN_PROGRESS / P1**.  
**Target:** VERSA f501.bin · SH705822N · FID 8CMCKRN5  
**ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**ROM Git blob:** 3c0b1a261a13801ecd703ba05f8f4e88d8bb4267  
**Pinned LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Corrected xref Git blob:** 2e7771338842e6700874ca00bfafea5fe8f1ceee  
**Execution:** RECORD_ONLY. Target ROM, LST, and xref were read-only. No calibration, XML, workbook, Findings, or tool source changed.

## 1. Result

The selected Path-B startup calls sub_24EA8 from INT_TRAPA62 at 0x25066. The routine does more than the FFFFB61C descriptor copy recorded in V18: it first executes two non-empty zero-fill loops that cover all six ATU02/ATU12 phase and selector bytes at issue.

The ROM descriptor block at 0x13B00 contains:

| Descriptor | ROM value | Effect |
|---|---:|---|
| 0x13B00 | FFFF8478 | First zero-fill start |
| 0x13B04 | FFFF9840 | First zero-fill end-exclusive |
| 0x13B08 | FFFF1000 | Second zero-fill start |
| 0x13B0C | FFFF2118 | Second zero-fill end-exclusive |
| 0x13B10 / 0x13B14 | FFFFA074 / FFFFA323 | Not consumed by these four fill loops |
| 0x13B18 | FFFFA324 | Separate conditional fill start |
| 0x13B1C | FFFFB614 | Separate conditional fill end-exclusive |
| 0x13B20 | FFFFB61C | Descriptor-copy destination start |
| 0x13B24 | FFFFBA64 | Descriptor-copy destination end-exclusive |
| 0x13B28 | 00016CD0 | Descriptor-copy ROM source |
| 0x13B2C / 0x13B30 | FFFFBA64 / FFFFBA64 | Empty fill span |
| 0x13B34 / 0x13B38 | FFFFBA64 / FFFFBA64 | Empty fill span |

At 0x24EBA, 0x24ED0, 0x24EE6, and 0x24EFC the routine executes MOV #IVECT1,R6. Each instruction is encoded E6 00, so R6 receives immediate zero. The two non-empty loops store R6 as longwords with MOV.L R6,@R2, increment R2 by four, and continue until the end-exclusive descriptor is reached. Both start/end comparisons are start < end; both loops execute.

Therefore the routine writes zero to:

- [FFFF8478, FFFF9840), length 0x11C8 bytes.
- [FFFF1000, FFFF2118), length 0x1118 bytes.

The third and fourth fill spans are empty because both their start and end descriptors equal FFFFBA64. After these fills, the routine performs the separate longword copy [FFFFB61C, FFFFBA64) from ROM 0x16CD0, as previously traced in V18.

## 2. Exact initial state supplied by the two zero-fill spans

| RAM byte | Offset from fill start | Post-fill value | Role in the current trace |
|---|---:|---:|---|
| FFFF866D | +0x1F5 from FFFF8478 | 00 | ATU02 phase branch bit 7 |
| FFFF866F | +0x1F7 from FFFF8478 | 00 | ATU12 arm/phase bit 6 |
| FFFF8684 | +0x20C from FFFF8478 | 00 | Shared latch byte; bit 7 initially clear |
| FFFF1101 | +0x101 from FFFF1000 | 00 | ATU02/ATU12 count/selector state |
| FFFF1132 | +0x132 from FFFF1000 | 00 | ATU02 status/phase byte |
| FFFF1146 | +0x146 from FFFF1000 | 00 | F2 byte consumed by status-0B mapping |
| FFFF85C4 | +0x14C from FFFF8478 | 00 | Selector byte; additionally confirms the zero fill reaches the existing selector root |

These are explicit target-ROM startup writes, not assumptions about power-on RAM contents, retained RAM, or an external loader. The state values are established at completion of the corresponding fill loops in the pinned Path-B execution.

## 3. Path-B startup ordering

V12 establishes that the pinned target selects the TRAPA #0x3E / Path-B route. In INT_TRAPA62:

1. At 0x2503A, the handler sets the SR interrupt mask to 0xF0 (IMASK 15).
2. It calls sub_24EA8 at 0x25066. The two non-empty zero-fill loops and the FFFFB61C descriptor copy execute within this call.
3. It then calls sub_24E42 at 0x2506A and sub_24F42 at 0x2506E.
4. It calls sub_24D98 at 0x2508A for the later peripheral/setup chain.
5. The outer handler's explicit SR IMASK lowering occurs at 0x2508E–0x25094, before its FFFF8641.bit0 wait poll.

The zero-fill therefore precedes the outer handler's explicit interrupt-mask lowering and the later sub_24D98 setup call. This record does not claim that every nested helper in the full startup closure has been exhaustively proven incapable of a temporary SR mask change or computed-pointer write. The corrected direct-EA xref contains no additional fixed-address stores to the six target bytes outside the known ATU handlers; computed aliases remain a bounded caveat.

## 4. First ATU02 and ATU12 phase transitions

### First ATU02 invocation

With FFFF866D.bit7 initially clear, the instruction sequence at 0x25E08–0x25E10 performs TST #0x80 followed by BT/S loc_25EBA. Under SH-2 TST/BT/S semantics, a clear tested bit sets T and takes the branch after executing the delay-slot read of FFFF1132.

The first input value is therefore zero. The increment path at 0x25EBA–0x25EEE writes FFFF1132 = 1. It does not take the alternate phase-reset route at 0x25E9C–0x25EAE, so it does not set FFFF8684.bit7 at 0x25EAE. The subsequent 0x0A/threshold re-arm comparison sees the incremented value 1 against ROM[0x8E41] = 0x0A; the threshold condition for the FFFF866D.bit7 re-arm is not met on this first event.

### First ATU12 invocation

With FFFF866F.bit6 initially clear, the test at 0x27212–0x27218 branches to loc_276AC. That path:

- Sets FFFF866F.bit6 at 0x276B2.
- Writes zero to FFFF1101 at 0x276B6.
- Increments the byte and writes FFFF1101 = 1 at 0x276D2.
- Returns from the handler at 0x276F8.

This initial arm path does not execute the shared-latch write at 0x27226 and does not execute the F2/C4 writer at 0x27560.

### Combined first-event disposition

Assuming no intervening computed alias overwrites a filled byte, the first ATU02 event follows the counter-increment branch and the first ATU12 event follows the bit-6 arm branch. Neither of those initial branches sets FFFF8684.bit7. This narrows the starting conditions but does not establish which interrupt arrives first, the first later event that sets the shared latch, or the first qualifying F2 write.

The status-0B consumer at 0x2689A remains gated by FFFF8684.bit7. Since the latch begins clear and neither initial branch sets it, that consumer is initially blocked. This is not proof that ATU12 must have run before the latch becomes set: the existing two direct writers remain ATU02 at 0x25EAE and ATU12 at 0x27226.

## 5. Exact-address corrected-xref reconciliation

V17's broad FFFF8684 access count and FFFF1101 write count are corrected here. The xref rows are counted by exact effective byte address; adjacent addresses are not merged into the base byte.

| Exact RAM byte | Access rows | Direct writes | Direct write PCs |
|---|---:|---:|---|
| FFFF1132 | 16 | 2 | 0x25EA6, 0x25EEE |
| FFFF866D | 5 | 2 | 0x25EB4, 0x25FD6 |
| FFFF866F | 3 | 1 | 0x276B2 |
| FFFF8684 | 8 | 2 | 0x25EAE, 0x27226 |
| FFFF1101 | 10 | 5 | 0x26AA2, 0x26BD6, 0x27022, 0x276B6, 0x276D2 |
| FFFF1146 | 10 | 3 | 0x26A9E, 0x26C9E, 0x27560 |

Corrections:
- FFFF8684 is eight exact-byte access rows, not 25. The larger earlier figure inadvertently included adjacent bytes such as FFFF8687, FFFF868B, FFFF868D, FFFF868E, and FFFF8693.
- FFFF1101 has five direct writes, not four. The two ATU02 writes at 0x26AA2 and 0x26BD6 were omitted from the earlier summary.
- FFFF1146 retains three direct writers: ATU02 feedback at 0x26A9E, bounded ATU02 update at 0x26C9E, and bounded ATU12 update at 0x27560.

The exact-address census is based on corrected-xref blob 2e7771338842e6700874ca00bfafea5fe8f1ceee, pinned to the ROM/LST identity above. The census is for statically resolved byte EAs; it does not exclude all dynamic register aliases, table-driven pointers, or hardware-assisted writes.

## 6. Retained boundaries and next discriminator

- V18 remains valid for the separate FFFFB62A word seed: the later descriptor copy writes zero from ROM[0x16CDE..0x16CDF] to FFFFB62A before the outer interrupt-mask lowering. V19 extends the same sub_24EA8 trace to its earlier two non-empty zero-fill spans.
- The old first-use-unknown dispositions for FFFF866D, FFFF866F, FFFF8684, FFFF1101, FFFF1132, and FFFF1146 are superseded for the post-fill state of the selected Path-B startup sequence.
- The first ATU02/ATU12 branch outcomes are now statically determined from those zero-filled inputs, conditional only on no untraced overwrite between fill completion and the relevant handler read.
- The global interrupt arrival order, the later shared-latch set event, and the first F2 producer remain unresolved. In particular, do not conflate ATU12's first bit-6-clear arm event with its later bit-6-set path and the conditional loc_27546 → 0x27560 write.
- Next narrow discriminator: trace the first later ATU02/ATU12 branch that can set FFFF8684.bit7 and the conditions reaching the first FFFF1146 writer, while preserving the distinction between the ATU02 0x26C9E and ATU12 0x27560 bounded writers and the separate 0x26A9E feedback write.

WO90278 remains **IN_PROGRESS / P1 / RECORD_ONLY**. No physical sensor, actuator, channel, engineering-unit, or calibration meaning is inferred.
