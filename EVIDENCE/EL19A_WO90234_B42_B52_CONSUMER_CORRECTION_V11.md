# WO90234 — +0xB42 / +0xB52 Consumer Discovery and V10 Negative Correction V11

**Date:** 2026-12-08  
**Work order:** WO90234 — IN_PROGRESS  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian  
**Pinned LST:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst  
**LST MD5:** 99635224d16ab7705445e27bf233e549  
**LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

## 1. Why V11 supersedes part of V10

V10 reported allocation-only exact-address searches for FFFF2C92 (+0xB42) and FFFF2CA2 (+0xB52). Those literal-string negatives remain true, but they are not evidence of no direct readers: the code accesses these locations through FFFF2150 plus literal offsets. V11 records those offset-based readers and withdraws any terminal/no-reader interpretation for +0xB42 and +0xB52.

The investigation remains consumer-led: the correct search key is the effective base-plus-offset access, not only a formatted absolute-address string.

## 2. +0xB42 is consumed by three target-base readers

sub_68146 writes UWORD FFFF2150+0xB42 at PC 0x682C0. The offset census identifies three direct code readers with base FFFF2150:

### 2.1 Feedback into sub_68CD0

At 0x68D4C–0x68D5A, sub_68CD0's alternate path:
- sets R6=FFFF2150;
- loads UWORD at +0xB42 at 0x68D52;
- passes it as the query input to sub_2319C with ROM vectors 0x128FE / 0x12D58;
- returns to the common store at FFFF1054+0x730 (0x68D62).

This links the +0xB42 output from sub_68146 into the +0x730 branch. It is a real cross-routine feedback path, not a terminal output. The same sub_68CD0 routine has a separate path that reads +0x6E2 (FFFF1736), combines it with +0x474 and signed +0x10BC state, and writes +0x730. Keep those two input branches separate.

### 2.2 Difference calculation and conditional dispatcher

sub_810A0 at 0x810A0:
- reads UWORD FFFF33E6+4;
- reads UWORD FFFF2150+0xB42 at 0x810AA;
- subtracts the +0xB42 value from FFFF33E6+4;
- returns the absolute magnitude of that difference.

Caller loc_81048 executes sub_8106C, sub_810A0, sub_810BC and sub_810E8 in sequence. sub_8106C returns a one-byte qualification result only when all its independent gates pass (byte 0x12844+0x20 bit 3, FFFF3628+5 bit 1, FFFF860B bit 5, FFFF99F0 bit 7 and FFFF3614 bit 6 are tested).

When the qualification byte is nonzero and the absolute difference exceeds 0x5C, sub_810BC checks FFFF38DF+0xC8. If that byte is zero, it tail-dispatches to sub_71F74 with R4=0x4E. If the callback/status byte is already nonzero, it takes the return path. Independently, sub_810E8 stores the difference UWORD at FFFF2150+0x2D6 when the qualification byte is nonzero (PC 0x810F4).

sub_71F74 is a general event/record dispatcher: it establishes GBR=FFFFA074 and uses the selector 0x4E to enter its event-record routing. This proves a gated event-dispatch consequence of +0xB42, but does not prove a DTC identity, sensor name or physical meaning.

Exact literal search for FFFF2426 (FFFF2150+0x2D6) found the allocation and a pointer-table entry but no direct code reader. The +0x2D6 output therefore remains at a bounded direct-reader boundary.

### 2.3 Packed status contribution

At 0x98F7E–0x98F9C, a separate routine:
- uses base FFFF2150 and reads UWORD +0xB42 at 0x98F84;
- shifts the value right by five bits;
- saturates the contribution at 0x7F;
- combines it with a status mask selected from FFFF1E6E+7 bit 3;
- writes the resulting byte to GBR+0xBA at 0x98F9C.

This is a numeric contribution to a GBR-relative status byte, not evidence of a physical unit or an identified flag.

A fourth textual +0xB42 occurrence at 0x85E7C is not an FFFF2150 access: that routine's base is FFFFA378 and the offset is added to that different structure. Do not merge it with the three FFFF2150 readers.

## 3. +0xB52 is read and copied to +0x740

The V10 chain remains:
- FFFF1054+0x730 -> sub_68B78 -> U32 FFFF1054+0x720 at 0x68BB0;
- sub_68BB2 reads +0x720 and writes UWORD +0x72A at 0x68BDE or 0x68C00;
- sub_68C08 reads +0x72A, multiplies it by ROM byte 0x97F4, and writes UWORD FFFF2150+0xB52 at 0x68C22.

V11 adds the next reader in the same caller:
- loc_68C7E calls sub_68B78, sub_68BB2, sub_68C08 and sub_68C28;
- its common continuation loc_68C70 reads UWORD FFFF2150+0xB52 at 0x68C74;
- it then writes that value to UWORD FFFF1054+0x740 at 0x68C7C.

Thus +0xB52 is not terminal; it is copied into a separate target state field +0x740. The exact-address search for FFFF1794 (FFFF1054+0x740) returned allocation only, and the h'740 offset sweep shows the FFFF1054-base occurrence at 0x68C78 is a store. No later direct read of target FFFF1054+0x740 was found in this bounded sweep. This is not a global computed-pointer/callback negative.

## 4. Reconciled branch graph

The +0x1028 / +0x6E2 branch now has this additional consumer chain:

FFFF1028 -> FFFF10CA -> FFFF1736 (+0x6E2)

Two independent +0x6E2 consumers:
- sub_68146 -> FFFF2150+0xB42; +0xB42 is later consumed by sub_68CD0, sub_810A0 and the GBR+0xBA status packer.
- sub_68CD0 -> FFFF1054+0x730.

The +0x730 branch:
- sub_680FC -> FFFF1054+0x702;
- sub_68146 has a separate gated +0x730 read;
- sub_68B78 -> FFFF1054+0x720 -> FFFF1054+0x72A -> FFFF2150+0xB52 -> FFFF1054+0x740.

The +0xB40 store from sub_68146 still has no later direct target-base read in the h'B40 offset sweep. The +0xB24 store similarly has no later direct target-base read in the h'B24 sweep. Do not extend those bounded negatives to the +0xB42 sibling field.

## 5. Current bounded dispositions

| Field | Latest disposition |
|---|---|
| FFFF2150+0xB24 | Store confirmed; no later direct target-base reader in the h'B24 sweep |
| FFFF2150+0xB40 | Store confirmed; no later direct target-base reader in the h'B40 sweep |
| FFFF2150+0xB42 | **Multiple direct readers confirmed**; feeds lookup feedback, difference/dispatcher logic and GBR+0xBA status contribution |
| FFFF1054+0x702 | Store confirmed; no later direct target-base reader in the h'702 sweep |
| FFFF2150+0xB52 | Read at 0x68C74; copied to FFFF1054+0x740 |
| FFFF1054+0x740 | Store confirmed; no later direct target-base reader in the h'740 sweep |
| FFFF2150+0x2D6 | Difference store from the +0xB42 comparison; exact-address search has no direct reader |

No physical identity, engineering unit, sensor definition, DTC code, spark/fuel/torque/throttle/cam/actuator endpoint is established by these chains. Do not rename the source surfaces or promote a physical interpretation.

## 6. Verification and remaining work

Source instruction blocks were read from the pinned LST:
- 0x681D2–0x682C0: +0x6E2 reader and +0xB24/+0xB40/+0xB42 stores.
- 0x68D4C–0x68D62: +0xB42 alternate lookup reader and +0x730 store.
- 0x810A0–0x810F4: +0xB42 difference, gated sub_71F74 selector 0x4E dispatch, and +0x2D6 store.
- 0x98F7E–0x98F9C: +0xB42 contribution to GBR+0xBA.
- 0x68C08–0x68C7C: +0xB52 read and copy into +0x740.

**No XML, ROM, LST, A2L or calibration scaling was changed.** WO90234 remains IN_PROGRESS.

Next bounded tasks:
1. Trace any concrete later readers of FFFF1054+0x740 and FFFF2150+0x2D6 through actual base/offset or proven pointer/record consumers.
2. If continuing the +0xB42 dispatcher, trace the 0x4E route only to its next state/event stores; do not infer a DTC identity from the selector.
3. Continue the independent FFFF1632 consumer search, without repeating the completed FFFF10CA/FFFF10CC/FFFF1630 route.
