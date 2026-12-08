# WO90234 — Selector 0x4E Event-Record Follow-through V12

**Date:** 2026-12-08  
**Work order:** WO90234 — IN_PROGRESS  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian  
**Pinned LST:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst  
**LST MD5:** 99635224d16ab7705445e27bf233e549  
**LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

## 1. Scope

Continue only the +0xB42 -> sub_810A0 -> conditional sub_71F74 selector 0x4E branch discovered in V11. This is a target-side event/record path. It does not establish a DTC identity or physical sensor/function.

## 2. Selector 0x4E descriptor resolution

sub_71F74 receives R4=0x4E from sub_810BC when the +0xB42-derived absolute difference exceeds 0x5C, the qualification result from sub_8106C is nonzero, and FFFF38DF+0xC8 is zero.

At PC 0x71FA0, the dispatcher computes a 12-byte record stride from R14=0x4E and uses base 0x12E38. Therefore the selector-specific record is at:
- 0x12E38 + (0x4E * 12) = 0x131E0.
- The record bytes at 0x131E0 are 20 03 00 00 00 00 06 05 00 00 00 00.
- The descriptor-pointer table is dword_13780. Entry index 0x4E is at 0x13780 + (0x4E * 4) = 0x138B8.
- Parsing the big-endian dword_13780 byte array at that index yields pointer 0x00011678.
- The UWORD at descriptor 0x11678 is 0x43E3.

sub_71F74 tests bit 0x40 of the descriptor word. Since 0x43E3 has bit 0x40 set, selector 0x4E follows loc_7224A / loc_7224C and calls sub_72A2A, not sub_72884.

The later sub_72A2A check tests bit 0x80 of the same descriptor. 0x43E3 has bit 0x80 set, so the sub_8081C branch is skipped; the path calls sub_80884 instead.

## 3. sub_72A2A next event-record and state stores

sub_72A2A sets GBR=FFFFA074. With R14=0x4E, it computes 3*R14 = 0xEA. The selector-specific event record byte at GBR+0xEA+2 = FFFFA160 is read and ORed with bit 0 at PC 0x72A4C.

The routine also:
- ORs bit 0x20 into byte FFFF34C1+0x5B = FFFF351C at PC 0x72A5A;
- checks FFFFA160 bits 0x20, 0x02 and 0x40 under the event path gates;
- on the qualified branch, sets bit 0x02 in FFFFA160 and calls sub_8085E with R4=0x4E;
- later sets bit 0x20 in FFFFA160, invokes sub_80884, sets bit 0x02 and clears bit 0x40 in the record byte;
- writes the I V E C T 1 token to the record's first byte at FFFFA074+0xEA = FFFFA15E (PC 0x72B56).

### 3.1 sub_8085E branch

When the record gates permit the call, sub_8085E:
- ORs bit 0x08 into FFFFA160;
- ORs bit 0x40 into FFFFA160;
- writes byte 1 to FFFFA378+0xB18 = FFFFAD90.

The later sub_72A2A path clears bit 0x40 from FFFFA160 at PC 0x72B4E. Preserve the intermediate set and later clear as separate operations; do not infer a persistent final bit from the first store alone.

### 3.2 sub_80884 branch

For the descriptor 0x43E3, bit 0x80 is set and sub_8081C is bypassed. sub_80884 is called and:
- ORs bit 0x10 into FFFFA160;
- writes byte 1 to FFFFA378+0xB56 = FFFFADCE.

These are event/record-state stores. They do not identify the selector as a DTC.

## 4. Conditional sub_72E44 follow-on

sub_72A2A can call sub_72E44 with R5=0x4E and R4 selected as 0 or 2 after comparing FFFF2150+0x9BE against the selector-specific record value at 0x12E38 + 4 + (0x4E*12).

The first verified sub_72E44 stores include:
- bit 0x10 into FFFF34C1+0x53 = FFFF3514;
- a UWORD derived from the selector record bytes into FFFF2150+0x2A0 at PC 0x72EAA;
- a U32 pointer/record field at FFFFB4A8+0x58 at PC 0x72EC0;
- additional byte/word fields at FFFFB4A8+0x4A, +0x3E, +0x73, +0x34, +0x54, +0x32 and +0x5E/+0x38 during the continuation.

The routine uses sub_21AC0 and additional ROM/RAM values while preparing these stores. This report records the next state writes but does not assign physical meaning to the FFFFB4A8 structure or to the selector's table payload.

## 5. Corrected +0xB42 branch graph

The confirmed path is now:

FFFF2150+0xB42
-> sub_810A0 absolute-difference calculation against UWORD FFFF33E6+4
-> sub_8106C qualification gates
-> threshold > 0x5C and FFFF38DF+0xC8 == 0
-> sub_71F74(R4=0x4E)
-> selector record 0x131E0
-> descriptor pointer dword_13780[0x4E] = 0x11678
-> descriptor UWORD 0x43E3
-> sub_72A2A
-> FFFFA160 event-record byte, FFFF351C status byte, conditional FFFFAD90 / FFFFADCE writes, and conditional sub_72E44 stores.

The separate sub_68CD0 and sub_98F7E readers of +0xB42 remain as recorded in V11.

## 6. Limits and next work

**Proved:** selector-to-record arithmetic, table entry, descriptor pointer, descriptor word, branch selection, and the instruction-level event/status stores listed above.

**Not proved:** DTC number/name, sensor identity, physical event class, knock/cam/torque interpretation, external output, diagnostic protocol semantics, or whether the event-record bits persist beyond later managers.

**Remaining:** sub_72E44's later state/record stores and any concrete later consumers of FFFFA160, FFFFAD90, FFFFADCE, FFFF3514/351C, FFFF2150+0x2A0 and the FFFFB4A8 fields. These are separate bounded tasks; do not infer physical semantics from selector 0x4E or descriptor 0x43E3.

No XML, ROM, LST, A2L or calibration scaling was changed. WO90234 remains IN_PROGRESS.
