# EL19A HCAN1 Callback Table Index and Handler Trace V1 — 2026-12-31

## 1. Result

The indirect callback dispatch at loc_B4C44@0xB4C44 indexes a 24-byte-stride ROM record table. The callback pointer is at each record's +8 field, starting at ROM 0x163C0. Across all 24 possible selector IDs (0x00..0x17), only two slots are non-null:

| Selector ID | Callback slot address | Pointer | Handler |
|---:|---:|---:|---|
| 0x00 | 0x163C0 | 0x000B54B8 | entry at 0xB54B8 |
| 0x08 | 0x16480 | 0x000B86C0 | sub_B86C0 |
| all other IDs | 0x163D8, 0x163F0, …, 0x165E8 | 0x00000000 | none |

Thus this dispatch site has two callable handlers, not 24. This is a static ROM table result; it does not by itself prove that a CAN frame reaches either handler in a live ECU session.

## 2. Dispatch arithmetic and active channel records

loc_B4C44 sets GBR to FFFF3DA8, sets R14=1, and iterates down through R14=0. The two per-channel status bytes are therefore FFFF3DAC and FFFF3DA8; their adjacent selector bytes are FFFF3DAD and FFFF3DA9, respectively.

For each channel, it checks status bit 2 at 0xB4C6C. If the bit is clear, it clears that bit and reads the adjacent selector byte. The selector byte is extended to UBYTE and converted to a byte offset as follows:

- ID << 1;
- add ID to obtain 3*ID;
- shift left twice to obtain 12*ID;
- shift left once more to obtain 24*ID.

R13 is initialized to 0x163B0 + 0x10 = 0x163C0, so mov.l @(r0,r13),r6 at 0xB4CB0 loads the 32-bit callback pointer from 0x163C0 + 24*ID. A nonzero pointer is called with jsr @r6 at 0xB4CB6.

The 24 pointer fields were enumerated from the LST bytes. Only selector 0 and selector 8 are nonzero. The other adjacent fields in the 24-byte records are distinct metadata/pointer fields and must not be mistaken for this +8 callback slot.

## 3. Selector producer and mapping tables

The selector bytes are prepared by sub_B49D0, called from loc_B4D58 with channel index R4=1 at 0xB4D86 and R4=0 at 0xB4DB8.

sub_B49D0 uses off_163A4 to select the corresponding source buffer:
- channel index 0 selects FFFF3BA4;
- channel index 1 selects FFFF3DBC.

It reads the first byte from that selected buffer and maps it to a selector ID. If the lookup returns 0xFF, it takes the invalid/unmapped path; otherwise it stores the mapped value in FFFF3DA9 or FFFF3DAD. The two mapping branches are:

- When the source byte's 0xC0 mask is zero, lookup is through the 256-byte table at 0x165F0, indexed by the byte value.
- When the 0xC0 mask is nonzero, only the 0x80 masked case is accepted; it uses the same table with the effective index source_byte - 0x40. Other high-bit classes are treated as unmapped.

Enumerating the active input range shows:

- Normal low-range inputs 0x00..0x3F have 22 mapped values. Among them, 0x10 -> selector 0x00 and 0x27 -> selector 0x08. The other mapped IDs are 0x02..0x07, 0x09..0x0F, and 0x10..0x16; their callback slots in loc_B4C44 are null.
- In the accepted high-bit class 0x80..0xBF, only input 0xA0 maps, producing selector 0x17. Slot 0x17 is null.
- No other accepted mapping produces selector 0 or selector 8.

Therefore the only source-buffer first-byte values that can select a non-null loc_B4C44 callback are 0x10 and 0x27.

## 4. Callable handler 0 — entry 0xB54B8

The selector-0 pointer at 0x163C0 resolves to code entry 0xB54B8 (the listing does not give this entry a sub_ label).

It establishes GBR=FFFF3DA4 and tests the current event/state byte at FFFF3DA4 against five values:

| FFFF3DA4 value | R4 mask passed to sub_B5486 |
|---:|---:|
| 0x81 | 0x01 |
| 0xC0 | 0x02 |
| 0x85 | 0x04 |
| 0xFA | 0x40 |
| 0xFB | 0x80 |

For a recognized value, it calls sub_B5486 and updates FFFF3DCE: code 0x81 stores IVECT1 (zero), while 0xC0, 0x85, 0xFA, and 0xFB store 0x1313. The helper conditionally updates the status word at FFFF3DB8 using the selected mask. The handler then writes IVECT1 (zero) to FFFF3DA4 and returns. An unrecognized value also reaches the clear/return path.

Conservative functional description: CAN-side event/status-code acknowledgement and flag update. The physical meaning of the five event codes and the individual status bits is not promoted here.

## 5. Callable handler 8 — sub_B86C0

The selector-8 pointer at 0x16480 resolves to sub_B86C0@0xB86C0.

This routine:
- checks bit 5 of FFFF3F3F and returns early when it is already set;
- otherwise accesses WDT_RSTCSR_W at 0xEC12 using the protected write sequence;
- changes timer/interrupt-related registers, including the addresses represented by 0xF440, 0xF756, and the 0x6280/0x6300/0x6380 timer-counter set;
- records the selected counter state to FFFF3E28 / FFFF3E2A;
- sets VBR to IVECT1 and executes TRAPA #0x3E in a loop while the timer-counter checks are unresolved.

Conservative functional description: watchdog/timer/exception-control reinitialization path. It is not safe to reduce this to a simple “CAN reset command” label without tracing the trap vector and the broader caller state.

sub_B86C0 is not exclusive to loc_B4C44: it also has direct callsites at 0xB7944 and 0xB7A1C. The table therefore exposes a reusable handler, not a handler unique to this CAN callback route.

## 6. Adjacent dispatch field and null result

sub_B49D0 contains a separate optional pointer check using 0x163B8 + 24*ID (at 0xB4B34). Enumeration of those 24 fields shows they are all zero, so that optional call is skipped for every selector ID in the enumerated table. This is distinct from loc_B4C44, which reads the +8 callback field at 0x163C0 + 24*ID.

The +4 values in the same records are another data field and include other ROM addresses; they are not loaded by loc_B4C44 and must not be presented as its callable handlers.

## 7. Outer callback-list caveat

The ROM data list at off_216EC contains loc_B4C44 as entry 6 (zero-based; address 0x21704). The data pointer off_20B24 points to this list. This establishes a static registration/reference. The direct consumer and runtime cadence of that outer list were not closed in this bounded pass, so do not claim that the list is necessarily active or that loc_B4C44 has been observed executing.

## 8. Relevance to the Path-B / E3 investigation

Neither of the two resolved handlers provides the missing direct CAN-to-Path-B bridge in the inspected code:
- entry 0xB54B8 operates on FFFF3DA4, FFFF3DB8, and FFFF3DCE;
- sub_B86C0 operates on watchdog/timer/exception controls and FFFF3Exx state.

The direct HCAN1 receive/reassembly route remains a bounded negative for direct writes to FFFF8000+ and FFFF82E3. The outer callback-list consumer, alternate VBR/runtime contexts, and any separate indirect routes outside this resolved loc_B4C44 table remain open. The controlling SCI1 parser-gate interpretation remains the corrected one: E3.bit3 and bit0 clear are permissive; bit3 is an inhibit/skip bit.

## 9. Disposition

The loc_B4C44 callback table is resolved as a 24-entry, 24-byte-stride table with exactly two non-null callbacks (selector 0 / 0xB54B8, selector 8 / sub_B86C0). Their only mapped source header bytes are 0x10 and 0x27, respectively. The high-bit 0xA0 mapping yields selector 0x17, whose callback slot is null.

No accepted CAN frame, actual callback execution, CAN-to-Path-B ingress, E3 mutation, or live ECU behavior is established. RECORD_ONLY.


## 10. Outer consumer resolved — ATU31_IMI3A callback group

The previous statement in Section 7 that the outer callback-list consumer/cadence was not closed is superseded by this section.

### 10.1 Direct consumer and interrupt caller

The reference at off_20B24 is actively consumed by sub_209A6: PC 0x20A12 loads off_20B24 (pointer 0x216EC) into R13, and the loop at 0x20A16–0x20A22 indexes eight 32-bit function pointers at four-byte stride and calls each with jsr @r6. The eight entries are therefore executed in list order, not merely registered.

sub_209A6 has one direct callsite in the audited LST: INT_ATU31_IMI3A at PC 0x20854. The alternate vector table entry at ROM 0x201E4 points to INT_ATU31_IMI3A@0x2040C. The ISR completes its preceding counter/status work and calls sub_209A6 before restoring registers and executing RTE. This places the callback group in the ATU31_IMI3A interrupt-service context. No fixed interrupt period or physical tick interval is assigned.

### 10.2 Bit gates and callback-group selection

sub_209A6 establishes GBR=FFFF8596, so its byte_8641 accesses resolve to FFFF8641.

- Entry gate: PC 0x209C0 performs TST #2 and PC 0x209C2 branches to the worker body on T=1. For SH-2 TST, T=1 when the masked result is zero; therefore it enters only when FFFF8641.bit1 is clear. If bit1 is already set, it returns through the common exit.
- Active/loop state: PC 0x209F0 ORs 0x02 into FFFF8641, setting bit1. At the bottom of each pass, PCs 0x20D90–0x20D94 test bit1 and branch back to loc_209FC while it remains set; when it has been cleared, the worker exits. The bit's higher-level semantic name remains unassigned.
- Group selector: at loc_209FC, PC 0x209FE tests bit7 and PC 0x20A00 uses BT/S to branch to the alternate group path when bit7 is clear. Thus the off_216EC group is selected when FFFF8641.bit7 is set.
- The INT_ATU31_IMI3A ISR sets bit7 at PC 0x2045A using GBR=FFFF8634 and byte offset 0x0D (effective target FFFF8641) before its call to sub_209A6. This is the setup for the bit7-selected callback group in that interrupt invocation.
- After all eight callbacks return, the worker clears bit7 at PC 0x20A44 with AND.B #0x7F against FFFF8641, performs its timer-delta bookkeeping, and rechecks bit1. If bit1 remains set, it can continue through the other status-selected callback groups or loop again. The complete lifecycle of bit1 and all status transitions caused by every callback is not assigned here.

### 10.3 Position of loc_B4C44

The eight function pointers at off_216EC are:

0. loc_25220
1. loc_2525C
2. message_timer_tick
3. loc_AF47A
4. loc_534A8
5. loc_BC59A
6. loc_B4C44
7. loc_B85C2

Therefore loc_B4C44 is the seventh callback (zero-based index 6) in the ATU31_IMI3A worker's bit7-selected callback group. During that call it tests channel status bit2 for each of the two channel records and dispatches only if that per-channel gate permits. Its selector table then reaches only the two non-null handlers already resolved in Sections 1–6: raw first-byte 0x10 -> selector 0 -> entry 0xB54B8, or 0x27 -> selector 8 -> sub_B86C0.

This establishes a static, instruction-level route from the ATU31_IMI3A interrupt service routine to the HCAN-related callback dispatcher and its two callable handler slots. It does not establish an accepted CAN frame, an observed execution, a specific interrupt frequency, or CAN-to-Path-B/E3 writes. RECORD_ONLY.
