# WO90234 — Trustful +0x57C threshold reader and event follow-through V5

**Date:** 2026-12-08  
**Work order:** CONTROL/WO90234.md — IN_PROGRESS  
**Target ROM:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB  
**Target SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Pinned annotated LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Definition baseline:** V17 validated working XML. No XML, ROM or LST changes.

## 1. Correction to the V4 stop boundary

The V4 post-processing report bounded FFFF1054+0x57C = FFFF15D0 as a stored UWORD with no later direct reader identified in that pass. That stop is now superseded.

A concrete gated reader is present in sub_816FE at 0x81752:
- U16[FFFF8494] is loaded at 0x8174A and zero-extended into R6 at 0x81750.
- UWORD[FFFF1054+0x57C] = UWORD FFFF15D0 is read at 0x81752.
- The result is zero-extended, subtracted from U16[FFFF8494] at 0x81758, and compared against U16[ROM 0x9828] at 0x8175E.

Target arithmetic:
delta = U16[FFFF8494] - U16[FFFF15D0]
and the main branch tests delta > U16[0x9828].

This is a target-proven UWORD threshold comparison. No engineering units for either input or the threshold are identified.

## 2. sub_816E8 caller and main gating sequence

sub_816E8 at 0x816E8 calls, in order:
1. sub_816FE at 0x816EA;
2. sub_8184A at 0x816EE;
3. sub_8188E at 0x816F2;
4. sub_81916 at 0x816F6;
5. loc_81974 via branch at 0x816FA.

The +0x57C comparison is gated before it executes:
- FFFF99F0.bit6 must be set (0x8170A–0x81710).
- UBYTE[FFFF84D4+0x56] must be at least 0x64 (0x81716–0x81722).
- ROM UBYTE[0x85F7].bit6 must be clear (0x81724–0x8172E).
- FFFF1E6E+9.bit7 must be clear (0x81730–0x8173A).

Then FFFF3614.bit6 selects one of two branches (0x8173C–0x81742).

### 2.1 Main branch: FFFF3614.bit6 clear

The main branch:
- writes 0x96 to FFFF3971 at 0x81748;
- calculates U16[FFFF8494] - U16[FFFF15D0];
- compares against U16[0x9828].

If the difference is not greater than that threshold, control reaches loc_8182E, which writes:
- UBYTE 0x32 to FFFF391A;
- UBYTE 0x96 to FFFF3971.

If the difference exceeds the threshold:
- FFFF391A must be zero;
- ROM UBYTE[0x12844+0x3B].bit6 must be clear;
- then it calls sub_71F74 with event selector 0xAD at 0x8177A and immediately calls it again with selector 0xAF at 0x81782 (delay slot adds 2 to R4).

This is a paired event/status transition path from the +0x57C delta comparator. It does not directly write a peripheral or engine actuator.

### 2.2 Alternate branch: FFFF3614.bit6 set

The alternate branch:
- sets FFFF391A to 0x32 at 0x8178E;
- loads U16[FFFF9860+0x98];
- reads ROM UBYTE[0x8E83];
- computes an absolute difference between these two U16/UBYTE inputs;
- derives a bounded comparison value based on the ROM byte plus 0x1A;
- exits to the FFFF391A/FFFF3971 status writes if the absolute difference is not greater than 0x1A (0x817A0–0x817CA).

If it passes:
- FFFF3971 must be zero;
- ROM UBYTE[0x12844+0x3B].bit7 controls whether the first paired event check is bypassed;
- with bit7 clear and U16[FFFF9860+0x98] greater than the saved derived threshold, it dispatches event 0xAC and then event 0xAE (0x817E6–0x817F6);
- the later ROM bit6 check and comparison against another saved U16 value can separately dispatch event 0xAD at 0x8181E–0x81828.

Therefore:
- 0xAC and 0xAE are a paired event dispatch from one alternate-branch comparison.
- 0xAD is also possible as a separate alternate-branch event.
- These are distinct from the main-branch 0xAD/0xAF pair.

No semantic name is inferred for the ROM thresholds or these event selectors.

## 3. Descriptor rows for event IDs 0xAC–0xAF

The descriptor table begins at ROM 0x12E38 and uses 12-byte rows. The event rows are:

| Event | Row address | Row bytes | Row+0 key | Row+4 U32 | Row+8 |
|---|---:|---|---:|---:|---:|
| 0xAC | 0x13648 | 3B 07 00 00 00 00 02 23 00 00 00 00 | 0x3B07 | 0x00000223 | 0x00 |
| 0xAD | 0x13654 | 3B 06 00 00 00 00 02 22 00 00 00 00 | 0x3B06 | 0x00000222 | 0x00 |
| 0xAE | 0x13660 | 3B 05 00 00 00 00 01 23 00 00 00 00 | 0x3B05 | 0x00000123 | 0x00 |
| 0xAF | 0x1366C | 3B 04 00 00 00 00 01 22 00 00 00 00 | 0x3B04 | 0x00000122 | 0x00 |

For all four, row+8 bit6 is clear. Therefore sub_71F74 takes the sub_722FE branch at 0x71FBC, rather than the alternate top-level route.

## 4. Metadata pointer table and selected sub_722FE descriptor action

The per-event metadata pointer table is at ROM 0x13780. Its entries are:

| Event | Slot address | Pointer value | First UWORD at target |
|---|---:|---:|---:|
| 0xAC | 0x13A30 | 0x1168E | 0x02E3 |
| 0xAD | 0x13A34 | 0x11690 | 0x02E3 |
| 0xAE | 0x13A38 | 0x11692 | 0x02E3 |
| 0xAF | 0x13A3C | 0x11694 | 0x02E3 |

Each target UWORD 0x02E3 has bit7 set. In sub_722FE, this causes the conditional sub_8081C call to be skipped and processing to continue to sub_80884.

sub_80884:
- ORs 0x10 into the event record's byte+2 at 0x80890–0x80896;
- writes UBYTE 1 to FFFFA378+0xB56 at 0x80898–0x8089E.

sub_802BE is called by sub_71F74 before this sub_722FE branch. Its per-event three-byte records are based at FFFFA074+3×event:
- 0xAC: FFFFA278..FFFFA27A;
- 0xAD: FFFFA27B..FFFFA27D;
- 0xAE: FFFFA27E..FFFFA280;
- 0xAF: FFFFA281..FFFFA283.

The dispatcher therefore updates event-record and FFFFA378 status state. The 0x13780 entries are metadata pointers for this route, not code callback addresses.

## 5. Conditional sub_72E44 record construction for these four events

sub_722FE has two conditional call sites for sub_72E44, at 0x72368 and 0x723C2. Their call arguments are:
- R4 = 0 (delay slot loads IVE​​CT1/zero);
- R5 = event ID in R14.

The calls are gated by FFFFB5E6+9 and FFFFB605 flags; do not assume that sub_72E44 runs on every invocation.

If one of these calls is reached, sub_72E44 uses the event descriptor row to:
- write the row+0 event key to UWORD FFFF2150+0x2A0:
  - 0xAC -> 0x3B07
  - 0xAD -> 0x3B06
  - 0xAE -> 0x3B05
  - 0xAF -> 0x3B04
- write the row+4 low UWORD into the fixed working-structure field FFFFB4A8+0x58:
  - 0xAC -> 0x0223
  - 0xAD -> 0x0222
  - 0xAE -> 0x0123
  - 0xAF -> 0x0122.

FF​​FFB4A8 is a fixed working structure; it is not an event-indexed FFFFA074+3×event record.

The sub_722FE special descriptor check at 0x723DA–0x723E4 compares row+4 with 0x300. None of these four row+4 values equals 0x300, so that specific 0x300 override path is not selected.

These are metadata/state fields. Their numeric values are not assigned a physical type or engineering unit by this report.

## 6. Post-dispatch state updates

After sub_816FE returns, sub_816E8 invokes the following routines:
- sub_8184A: reads FFFF85FF and FFFF38DF+0x1C and updates status bits in the FFFF3628 group.
- sub_8188E: under FFFF864A / FFFF34C1-relative / FFFF84D4 / FFFF85FF gates, updates FFFF363C+0x0E and the FFFF2150+0xABD/+0xABE/+0xABF state bytes, and writes a FFFF34C1-relative status byte.
- sub_81916: calls sub_228F0 with selector 0x5B and, if nonzero, sets FFFF3628+3.bit5.
- loc_81974: performs additional FFFF85FF / FFFF1E6E / FFFF38DF state checks and updates FFFF3628/FFFF38DF status bytes.

These are RAM-resident state/qualification updates following the event threshold processing. The inspected block does not establish a direct MMIO/peripheral output, spark command, fuel command, VTC/throttle command or actuator sink.

## 7. Updated bounded disposition and remaining work

The V4 statement that FFFF15D0 had no later direct reader is superseded by the proven read at 0x81752.

Current path:
121C4/123C4 -> FFFF1028 -> FFFF10CA -> FFFF10CC -> FFFF1630 -> +0x52C -> +0x5C4 -> FFFF2BC8 -> FFFF2BC6 -> FFFF15D0 -> sub_816FE threshold/event logic

The threshold/event branch now has four concrete event descriptors:
- main branch: 0xAD then 0xAF;
- alternate branch: 0xAC then 0xAE, with a separate possible 0xAD;
- all four route through sub_71F74 -> sub_722FE and select sub_80884 by their metadata word 0x02E3.

The event records, FFFF2150+0x2A0 keys, FFFFB4A8+0x58 metadata, FFFFA378 status and FFFF3628/FFFF363C/FFFF38DF/FFFF2150+0xABD..+0xABF state remain internal RAM. No event identity, DTC meaning, physical unit or actuator output is established.

**Stop boundary:** the +0x57C result is not terminal; it is an input to a gated threshold/status-event manager. The dispatcher metadata and reached event-record path are traced, but any later board/peripheral consequence remains unproven. WO90234 remains IN_PROGRESS; V17 is unchanged.
