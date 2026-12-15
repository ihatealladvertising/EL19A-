# EL19A WO90278 — ATU02 status-0B phase and shared-latch provenance (V17)

**Status:** ADDITIVE RECORD_ONLY continuation; WO90278 remains IN_PROGRESS.  
**Target:** VERSA f501.bin · 1 MiB · SH705822N · FID 8CMCKRN5  
**Target ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Target ROM Git blob:** 3c0b1a261a13801ecd703ba05f8f4e88d8bb4267  
**Pinned LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Corrected RAM xref:** WO65803_ram_byte_bit_xref_corrected.tsv · 22,308 rows · blob 2e7771338842e6700874ca00bfafea5fe8f1ceee  
**Execution:** RECORD_ONLY. ROM and LST were read-only. No A2L, calibration XML, workbook, Findings, or tool source changed.

## 1. Questions and controlling evidence

This increment tests:
1. What drives ATU02 into status 0x0B, and what does that establish about the F2 staging byte?
2. Does FFFF8684.bit7 prove that ATU12's bounded F2 write at 0x27560 occurred first?

V3 remains controlling for the status-0A/status-0B dispatch distinction and the selector-zero DAD6 caller guard. V4 remains controlling for the conditional sub_2C634 clear path. V8/V9 remain controlling for the bounded and full-byte F2 maps. V12 establishes Path B for the pinned ROM; Path A's sub_2AA4 → sub_275C fill is not part of the selected target path. V16 leaves FFFFB62A first-use unresolved.

## 2. Status 0B is an internal ATU02 phase value

INT_ATU02_ICI0A sets GBR=FFFF1054 at 0x25D7E–0x25D80. Thus GBR+0xDE resolves to FFFF1132.

After sub_5028A returns:
- 0x26708 reads U8[FFFF1132].
- The dispatch selects separate paths for values 5, 7, 0x0A, 0x0B, and 0x0E/0x0F.
- Value 0x0A branches to 0x2692E and calls sub_43B6C.
- Value 0x0B branches to 0x2689A and enters the gated F2-to-C4 lookup.

Therefore 0x0B is an internal phase/status value from the ATU02 handler's shared state byte, not an independent selector input, physical channel, or DAD6 row number.

## 3. Correct branch polarity at 0x25E0E

The pinned instruction sequence tests FFFF866D.bit7 and then executes BT/S loc_25EBA at 0x25E0E. The SH-2 instruction semantics are decisive:
- TST sets T=1 when the masked result is zero.
- BT/S branches when T=1, after executing its delay slot.

Consequently:
- **FFFF866D.bit7 clear:** T=1, so BT/S branches to loc_25EBA. This is the increment path: FFFF1132 is incremented (with UBYTE saturation) and written at 0x25EEE.
- **FFFF866D.bit7 set:** T=0, so the branch is not taken. The alternate phase-reset path writes zero to FFFF1132 at 0x25EA6, sets FFFF8684.bit7 at 0x25EAE, and clears FFFF866D.bit7 at 0x25EB4.

This reverses the older V3/V8 description assigning the reset-and-latch path to the clear-bit case. The corresponding Path-A first-event claim that a zero-filled FFFF866D necessarily resets FFFF1132 and sets FFFF8684 is withdrawn. V12's selected Path-B result is unchanged.

The tail logic around 0x25FB0–0x25FD6 can re-arm FFFF866D.bit7 under additional state predicates and comparisons involving FFFF1132 and ROM threshold bytes at 0x8E41/0x8E42 (0x0A/0x0E). This is not established as an unconditional free-running counter transition.

Instruction references:
- Renesas, SH-2E Software Manual, TST operation, printed p.163: https://www.renesas.com/en/document/mas/sh-2e-software-manual
- Renesas, SH-1/SH-2/SH-DSP Software Manual, BT/S operation, printed p.151: https://www.renesas.com/en/document/mas/sh-1sh-2sh-dsp-software-manual

## 4. Corrected-xref access populations

Filtering the 22,308-row corrected RAM xref gives:

| RAM byte | Access rows | Direct writes | Relevant sites |
|---|---:|---:|---|
| FFFF1132 | 16 | 2 | reset 0x25EA6; increment 0x25EEE |
| FFFF866D | 5 | 2 | clear 0x25EB4; conditional set 0x25FD6 |
| FFFF8684 base byte | 25 | 2 | ATU02 0x25EAE; ATU12 0x27226 |
| FFFF866F | 3 | 1 | ATU12 bit-6 arm at 0x276B2 |
| FFFF1146 | 10 | 3 | ATU02 0x26A9E/0x26C9E; ATU12 0x27560 |
| FFFF1101 | 10 | 4 | ATU02 zero writes; ATU12 increment/clear sequence |

These counts are the corrected-xref population and do not exclude arbitrary computed-pointer, DMA, loader, or retained-RAM effects outside the stated census.

## 5. FFFF8684.bit7 is a shared latch, not an ATU12-completion token

The two direct base-byte stores in the corrected xref both set bit 7:
- **ATU02, 0x25EAE:** OR 0x80 into FFFF8684 from the phase-reset branch, which is selected when FFFF866D.bit7 is set.
- **ATU12, 0x27226:** OR 0x80 into FFFF8684 on the ATU12 branch selected when FFFF866F.bit6 is already set.

These are distinct producers. The ATU02 branch can set the latch without an ATU12 event. Therefore, the status-0B gate cannot prove ATU12 executed first.

The ATU12 path is itself two-stage:
- If FFFF866F.bit6 is clear, ATU12 takes loc_276AC, sets bit 6, and initializes/advances FFFF1101. That arm path does not itself set FFFF8684.bit7 or execute the bounded F2 writer at 0x27560.
- If bit 6 is already set, ATU12 takes the other branch, which contains the FFFF8684.bit7 set at 0x27226. Its later FFFF1101-to-F2 path at 0x27546–0x27560 applies the <5 guard and maps through 0x13C1E.

An ATU12 arm event and a later bounded F2/C4-producing event must not be collapsed into one event without a proven path join.

## 6. The status-0B and status-7 latch gates have opposite polarity

At 0x2689A–0x268A0, the status-0B path reads FFFF8684, tests bit 7, and branches to loc_268E4 when the bit is clear. Thus the F2 lookup executes only when the shared latch is set:
- 0x268BC reads U8[FFFF1146].
- 0x268C2 uses that byte as an unsigned index into ROM[0x13C23 + index], without a local clamp.
- 0x268CA writes the result to FFFF85C4 in the BT/S delay slot.

At the status-7 path beginning 0x26938, the same latch is tested in the opposite branch sense. When bit 7 is set, the path exits; when clear, it can enter the separate ATU02 F2 update path and reach the bounded writer at 0x26C9E under its local conditions.

Therefore ATU02 itself has a possible bounded F2 seed/update route while the latch is clear. Once the latch is set, status 7 is suppressed while status 0B is permitted. This is consistent with a staged internal state machine, but it does not establish actual event order for Path B's unknown entry state.

## 7. F2 producer bounds and first-use dependency

The three FFFF1146 writers are not equivalent:
- **0x26C9E (ATU02):** local finite-state/helper selection is bounded to 0–4.
- **0x27560 (ATU12):** FFFF1101 is compared with five; only indexes 0–4 reach the 0x13C1E table and values >=5 substitute zero. This writer is bounded to 0–4.
- **0x26A9E (ATU02):** feedback/mode path. One branch indexes 0x13C1E with the previous F2 byte without a five-entry clamp. It preserves an already valid domain but is not an independent first-use bound.

The status-0B consumer at 0x268BC has no local index clamp. V9 establishes that 0x13C23 is a 256-byte mapping window with a broader output set, not a five-byte-only object. This makes a pre-seed F2 value materially relevant; it is not made safe merely by the first five bytes being 0–4.

V4's sub_2C634 command path can clear FFFF1146 and FFFF85C4 only under its command/subcommand/bit5 conditions. No published evidence establishes that this command path executes before the first Path-B ATU02 event.

## 8. First-use disposition

V12 remains controlling: the pinned target follows Path B and does not execute sub_2AA4 → sub_275C. The Path-A RAM fill cannot establish Path-B first-use values for FFFF1132, FFFF866D, FFFF866F, FFFF8684, FFFF1101, or FFFF1146.

A conditional ATU02-only path exists in the static control flow: if Path-B entry state has FFFF866D.bit7 set, ATU02 can reset FFFF1132, set FFFF8684.bit7 itself, and clear FFFF866D.bit7. Subsequent ATU02 phase increments can then reach the status-0B dispatch while the shared latch remains set, without requiring the ATU12 writer to have set it. This is a feasible instruction path, not a claim that this is the observed runtime history.

**Result for the two questions:**
1. FFFF1146 has three direct ATU-handler writers with distinct bounded/feedback behavior; no unconditional pre-first-event target initializer is established by the current evidence.
2. FFFF8684.bit7 does not prove ATU12-before-ATU02 ordering because ATU02 itself can set the bit.

**Still unresolved:** Path-B first-use values, actual first-event order, whether the conditional sub_2C634 route or loader/retained RAM seeds F2 before the first status-0B read, and the runtime selector subset. FFFFB62A remains separately unresolved under V16.

No global runtime selector subset, physical units, sensor/actuator identity, or calibration semantics are promoted. WO90278 remains IN_PROGRESS / RECORD_ONLY.
