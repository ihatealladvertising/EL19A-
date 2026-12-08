# WO90234 — Event 0x53 / 0x58 dispatcher and record follow-through V5

**Date:** 2026-12-08  
**Work order:** CONTROL/WO90234.md — IN_PROGRESS  
**Target ROM:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB  
**Target SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Pinned annotated LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Definition baseline:** V17 validated working XML. No definition change in this investigation.

## 1. Correction to the preliminary dispatcher interpretation

The previous preliminary statement that events 0x53 and 0x58 selected sub_72A2A through the 0x13780 pointer table was incorrect and is superseded here.

For both event IDs:
- The descriptor row at ROM 0x12E38 + 12×event has byte +8 = 0.
- In sub_71F74, this makes the event take the sub_722FE branch at 0x71FBC.
- The 0x13780 values are read as per-event metadata/descriptor pointers by sub_802BE and sub_722FE. They are not code callback addresses selected by sub_71F74 for these two events.
- The sub_72A2A alternate route is not the selected branch for either event.

This correction is important: no actuator or control-handler identity may be inferred from the earlier 0x13780 pointer interpretation.

## 2. Trigger sources and descriptor rows

The two originating callsites remain:
- Event 0x58: sub_8B8A4 calls sub_71F74 with R4=0x58 at 0x8B904 after the +B2E delta path exceeds 0x64 and its additional status gate passes.
- Event 0x53: sub_82D82 calls sub_71F74 with R4=0x53 at 0x82DBE after the absolute difference based on +0x73C exceeds 0x64 and its status gate passes.

These are distinct callsites and calculations. The 0x53 path does not read +B2E; the 0x58 path does.

The 12-byte descriptor rows in ROM:
- Event 0x53: row address 0x1321C; bytes 21 02 00 00 00 00 06 05 00 00 00 00.
  - row+0 word: 0x2102
  - row+4 longword: 0x00000605
  - row+8 byte: 0x00
- Event 0x58: row address 0x13258; bytes 22 05 00 00 00 00 06 05 00 00 00 00.
  - row+0 word: 0x2205
  - row+4 longword: 0x00000605
  - row+8 byte: 0x00

Thus both rows use the same +4 descriptor value, but have different +0 event keys and enter the same sub_722FE state-processing branch.

## 3. sub_71F74 / sub_722FE control path

sub_71F74:
1. Calls sub_802BE at 0x71F8E.
2. Computes the descriptor row address from event ID and 12-byte row size.
3. Tests descriptor row+8 bit 0x40. For 0x53 and 0x58 this bit is clear, so control branches to sub_722FE at 0x71FBC.
4. It does not select sub_72A2A for these event IDs.

Within sub_722FE:
- The descriptor row+4 longword is compared with 0x300 in the special-case check around 0x723DA–0x723E4. Both events supply 0x605, so they do not take that special 0x300 case.
- The normal descriptor-processing route loads the event's pointer from the 0x13780 metadata table:
  - Event 0x53: table slot address 0x138CC -> pointer value 0x1166E.
  - Event 0x58: table slot address 0x138E0 -> pointer value 0x114AE.
- These pointed-to blocks begin with UWORD 0x43E3. In the later descriptor check, bit 0x80 is set, so sub_8081C is skipped and the path continues to sub_80884.
- sub_80884 ORs 0x10 into the event record's byte+2 and writes UBYTE 1 to FFFFA378+0xB56.
- sub_8085E is a separate conditional path within sub_722FE, not an unconditional side effect. If that branch is taken, it ORs 0x08 and 0x40 into event record byte+2 and writes UBYTE 1 to FFFFA378+0xB18.
- sub_72E44 is also conditional under the sub_722FE state/flag gates. On the calls issued from sub_722FE it receives R4=0 and R5=event ID.

sub_802BE, called at 0x71F8E, computes the event record address as FFFFA074 + 3×event. It updates the event record's byte+1 flags and associated FFFFA378 state under its own gates. The 0x13780 descriptor pointer is used as metadata here too; it must not be mistaken for a callback address.

## 4. sub_72E44 event context and fixed FFFFB4A8 structure

When the conditional sub_72E44 branch is reached from sub_722FE, the caller supplies R4=0 and R5=event ID.

The routine reads the descriptor row at 0x12E38 + 12×event and:
- combines row+0 bytes into an event key and stores it at UWORD FFFF2150+0x2A0 at 0x72EAA:
  - event 0x53 -> 0x2102
  - event 0x58 -> 0x2205
- reads row+4 and initially stores UWORD 0x0605 at FFFFB4A8+0x58 at 0x72EC0.
- copies other state and descriptor-derived fields into the fixed FFFFB4A8 working structure and FFFF2150+0x980..0x9EC region, subject to the routine's internal gates.

**Important address distinction:** FFFFB4A8 is a fixed working-structure base. Its +0x58 field is not an event-indexed record at FFFFB4A8+3×event. The event-indexed three-byte status records are based at FFFFA074+3×event:
- Event 0x53: base FFFFA16D; byte+1 FFFFA16E; byte+2 FFFFA16F.
- Event 0x58: base FFFFA17C; byte+1 FFFFA17D; byte+2 FFFFA17E.

### 4.1 +0x58 overwrite condition

The same sub_72E44 routine has a later block at 0x73E00–0x73E0C that can replace FFFFB4A8+0x58 with UWORD FFFF2150+0x9BE. That block is conditional:
- saved input argument R4 must equal 2;
- FFFFB605.bit5 must be set.

The event-specific calls from sub_722FE pass R4=0. They therefore fail the saved-R4==2 condition and skip this overwrite. On that reached route, the initial descriptor-derived 0x0605 remains the +0x58 value for the following processing in sub_72E44.

This is a path-specific conclusion only; other callers of sub_72E44 can pass R4=2 and take the alternate +0x9BE copy.

## 5. Bounded downstream use of FFFFB4A8+0x58

The target listing's 0x58-offset search returned 338 total occurrences. The references using base FFFFB4A8 include the initial store at 0x72EC0, the conditional overwrite at 0x73E0C, and later selector comparisons in routines around:
- 0x7133C / 0x713B6: compare the UWORD field with 0x172 or 0x175 before calling sub_71F06.
- 0x714FC: compare it with 0x171 or 0x174 before calling sub_71F06.
- 0x71574: compare it with 0x171 or 0x174 before calling sub_71F06.
- 0x718FC: compare it with 0x172 or 0x175 before calling sub_71F06.
- 0x7198C: compare it with 0x171 or 0x174 before calling sub_71F06.

For the 0x53/0x58 event-specific sub_72E44 calls, +0x58 is 0x0605 as explained in section 4.1. It does not equal any of 0x171, 0x172, 0x174 or 0x175; those particular conditional sub_71F06 calls are therefore not taken on that descriptor state.

This identifies a metadata/type-gating role for +0x58. It does not reveal a physical actuator command or a DTC identity. The bounded search is not proof that no other computed-pointer or alternate-base consumer exists.

## 6. FFFF2150+0x2A0 writer disposition

Two distinct direct writers are confirmed:
1. sub_72E44 at 0x72EAA writes event key 0x2102 or 0x2205, depending on the event row.
2. sub_75E7C at 0x75FF2 writes zero to FFFF2150+0x2A0. sub_75E7C is called from sub_756B8 at 0x756BA as part of a broader event/state initialization routine.

A listing search for literal offset 0x2A0 returns many unrelated operations with different base registers/GBR contexts. This pass does not establish a later direct read whose base is proven to be FFFF2150. It also does not establish a global negative for computed-pointer or callback reads. Do not call +0x2A0 single-writer or globally unread.

## 7. Bounded event-path disposition

For the selected event IDs 0x53 and 0x58:
- sub_71F74 -> sub_722FE is the selected route; the earlier sub_72A2A interpretation is withdrawn.
- sub_802BE updates the per-event FFFFA074+3×event status record and related FFFFA378 status.
- The 0x13780 values are metadata pointers; pointed descriptor word 0x43E3 causes sub_8081C to be skipped and processing to continue to sub_80884.
- Conditional sub_72E44 processing builds internal RAM state from descriptor values. For this invocation R4=0; +0x58 receives 0x0605 and the +0x9BE overwrite branch is not taken.
- Later +0x58 checks against 0x171/0x172/0x174/0x175 do not match 0x0605, so those specific sub_71F06 callback branches are bypassed.
- +0x2A0 gets an event key, but a separate initialization routine can clear it. No direct same-base reader of FFFF2150+0x2A0 is proven in this pass.

The inspected path updates per-event flags, counters, fixed work structures and state fields. No direct MMIO/peripheral write, spark/fuel/throttle/VTC actuator command, DTC identity, or engineering unit is established. Do not label event 0x53 or 0x58 as an actuator action based solely on their event number or dispatcher participation.

**Stop boundary:** event dispatch and its selected metadata/state path are now reconciled for the two concrete selectors. The physical interpretation and any indirect hardware consequence remain unproven. WO90234 remains IN_PROGRESS; no XML, ROM or LST changed.
