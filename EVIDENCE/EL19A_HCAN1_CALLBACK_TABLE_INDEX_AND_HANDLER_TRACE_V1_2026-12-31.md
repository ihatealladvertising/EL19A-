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

For each channel, it tests status bit 2 at 0xB4C6C. With SH-2 TST/BT polarity, a clear bit branches to the skip path; a set bit proceeds, is cleared at 0xB4C88, and the adjacent selector byte is then read. The selector byte is extended to UBYTE and converted to a byte offset as follows:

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


## 11. HCAN1 receive-buffer provenance and two-stage selector dispatch — 2026-12-31

This section traces the bytes that reach the selector lookup back to the HCAN1 receive mailboxes. It also corrects the bit-2 polarity in Section 2 and distinguishes the ID-specific parser table from the later callback table.

### 11.1 Common receive-ISR framing

INT_HCAN1_RM1 selects HCAN1 mailbox 30, 29, or 27 from the pending bits in HCAN1_RXPR1_W. sub_B57D8 copies eight consecutive mailbox bytes to a local stack frame without changing their values. The ISR then reads mailbox byte 5, masks it with 0x0F, and passes the result as the stack-frame metadata byte at SP+8. Both sub_B437E and sub_B5392 require that metadata byte to equal 8 before accepting their respective frame paths.

The mailbox byte-5 low-nibble check is a separate frame-format gate. It is not the selector byte used by sub_B49D0.

### 11.2 Mailbox 30 / mailbox 27: fixed seven-byte buffer copy

For mailbox 30 and mailbox 27, the ISR calls sub_B5392.

- The helper rejects a frame if the first copied byte has a nonzero high nibble, is zero, or is greater than 7. Thus mailbox data byte 0 must be 0x01..0x07.
- It then skips mailbox data byte 0 and copies mailbox data bytes 1 through 7, unchanged, into FFFF3DBC..FFFF3DC2.
- Therefore FFFF3DBC[0], the byte later consumed by the selector lookup, is mailbox data byte 1. This second byte is not constrained by the helper's 1..7 check; values 0x10 and 0x27 are not excluded by this copy routine.

There is also a second, internal caller of sub_B5392 at sub_BC578, which constructs an eight-byte local frame from FFFF2CAC+0x2E. That is an additional working-state source for FFFF3DBC, not proof of a separate hardware receive event.

### 11.3 Mailbox 29: simple frame and segmented reassembly

For mailbox 29, the ISR calls sub_B437E.

- The helper first requires its local busy/status gate to permit entry and the same SP+8 == 8 metadata check.
- In the simple path, mailbox data byte 0 has a zero high nibble and must be in 0x01..0x07. The helper copies bytes 1 through 7, unchanged, into FFFF3BA4..FFFF3BAA. In this form, FFFF3BA4[0] is mailbox data byte 1.
- In the segmented start path, the high nibble of mailbox data byte 0 is 0x10. The low nibble of that control byte and mailbox data byte 1 are used in the length/control calculation; the first payload copy begins at mailbox data byte 2. Subsequent continuation/final fragment paths use the fragment state and progress index (FFFF3B8A / FFFF3B8C) to append further bytes into the same CAN-local assembly area. The copied payload bytes are not transformed by those byte-copy operations.
- The other recognized control classes include 0x20 continuation and 0x30 completion/control handling. The frame-control byte is not itself the application selector byte later read from FFFF3BA4.

Thus the selector lookup sees the first assembled application-data byte. It is mailbox data byte 1 in the simple form, or the first copied payload byte (mailbox data byte 2 in the segmented-start path), not the frame's transport/control byte.

### 11.4 Selector mapping and the distinct parser table

sub_B49D0 chooses the source buffer from off_163A4: channel index 0 reads FFFF3BA4; channel index 1 reads FFFF3DBC. It reads byte 0 of that source buffer and maps it through the table at 0x165F0 for the low-range class. In the stock table:

- raw source byte 0x10 maps to ID 0x00;
- raw source byte 0x27 maps to ID 0x08.

The mapped ID is first staged at FFFF3DA5, then the dynamic store at PC 0xB4AF6 writes it into the channel's selector field: index 0 -> FFFF3DA9; index 1 -> FFFF3DAD.

There are three distinct ID-indexed pointer arrays with 24-byte stride. They must not be conflated:

1. 0x163B8 + 24*ID: optional pointer field; all 24 entries are null in this ROM.
2. 0x163BC + 24*ID: ID-specific parser entry. For ID 0 the pointer is 0x000B5428; for ID 8 it is 0x000B7AA6. sub_B49D0 calls this entry with the bytes after the selector byte (buffer+1) and the remaining length (length-1).
3. 0x163C0 + 24*ID: later callback entry used by loc_B4C44. Its two non-null entries remain ID 0 -> 0x000B54B8 and ID 8 -> sub_B86C0@0xB86C0.

The prior description of the 0x163B8 array as the all-null optional table remains correct; the additional, non-null parser table at 0x163BC is a separate array and is now explicitly accounted for.

### 11.5 Separate producer and consumer status gates

The status bits used around this pipeline have different roles:

- The buffer-parse gate is bit 6. In loc_B4D58, the channel-1 status byte at FFFF3DAC is tested; if bit 6 is clear the branch skips parsing, and if set the code clears it and calls sub_B49D0 with channel index 1. In loc_B4D8A, the same pattern applies to FFFF3DA8 and channel index 0.
- The callback-pending gate is bit 2 and is evaluated in loc_B4C44's initial per-channel loop, before the subsequent bit-6 buffer-parse checks. TST #4 followed by BT skips the callback when bit 2 is clear. When bit 2 is set, the routine clears bit 2 before reading the selector at FFFF3DA9 / FFFF3DAD and dispatching through 0x163C0 + 24*ID.

This supersedes the earlier Section 2 sentence that gave the wrong bit-2 polarity. Bit 2 set is the pending-callback condition; bit 2 clear is the skip condition. Bit 6 is the separate gate that allows the buffer to be parsed and the selector field to be refreshed.

The bit-2 callback loop runs before the bit-6 buffer-parse checks within this loc_B4C44 invocation. The asynchronous status handoff and ATU31 worker scheduling do not establish an exact CAN-to-callback latency or fixed period. The static gates and dispatch tables are resolved; the producer lifecycle for every pending bit is not fully promoted here.

### 11.6 Bounded conclusion

A valid mailbox-30/27 frame can place its second data byte unchanged at FFFF3DBC[0]. A mailbox-29 simple frame can place its second data byte at FFFF3BA4[0]; the segmented path can place its first copied application byte there. The traced copies do not exclude 0x10 or 0x27 in those selector positions. The lookup maps those values to IDs 0 and 8, respectively, and the corresponding ID-specific parser entries and later callback entries are present.

This establishes static source-to-buffer-to-selector and table reachability, conditional on the receive framing, the bit-6 selector-parse gate, and the separate bit-2 callback-pending gate. The bit-2 callback loop is evaluated before the bit-6 parse pass in loc_B4C44. It does not establish that either value appeared on the vehicle's CAN bus, that a receive frame was accepted in a live session, that either final callback executed, or that this route writes Path-B state / FFFF82E3. RECORD_ONLY.


### 11.5.1 Producer-side distinction for the bit-6 parse-pending flag

The receive helpers do not raise the channel-0 and channel-1 parse-pending flags through identical paths:

- On the mailbox-30/27 route, successful sub_B5392 copying sets FFFF3DAC.bit6 directly at PCs 0xB53FA–0xB53FE.
- On the mailbox-29 simple-data route, sub_B437E reaches the simple path at loc_B4674 and calls sub_B5356 at 0xB46C4; sub_B5356 sets FFFF3DA8.bit6 at 0xB5374–0xB5378.
- The mailbox-29 0x10-class segmented-start branch at loc_B45DE instead stages payload beginning at mailbox byte 2 into FFFF3BA4 and updates fragment state. That start-fragment branch does not itself follow the simple-path call to sub_B5356. Do not infer that every segmented start fragment immediately raises FFFF3DA8.bit6; the complete fragment-completion-to-parse-pending handoff remains unpromoted here.

This narrows the producer trace without claiming accepted segmented-message completion or a live parser/callback pass.


## 12. Callback-pending bit-2 producers and parser-to-handler paths — 2026-12-31

### 12.1 Single positive bit-2 setter and its exact condition

The positive writer found for the per-channel callback-pending bit is sub_B52CE. It establishes GBR=FFFF3DA8 and uses the channel index in R4 to test the companion status byte at FFFF3DB4+channel. It ORs 0x04 into FFFF3DA8+4*channel only when:
- U8[FFFF3DB4+channel] == 0; and
- R5 == 0.

The other work after the condition (sub_B5104 and channel-0 bookkeeping) does not create another bit-2 writer. sub_B5104 does not set FFFF3DB9.bit2. loc_B4C44 is the consumer: when channel bit2 is set, it clears the bit before selecting the final callback pointer. Startup/reset sub_B4B86 clears bit2 for both channel status bytes; it sets channel-0 bit1 and leaves channel-1 bit1 clear.

There are two distinct ways into the setter.

### 12.2 Parser/status route through sub_B512A

sub_B512A is the shared parser-side wrapper. It reads channel status FFFF3DA8+4*channel. If bit1 is clear, it takes loc_B52BA; that block explicitly sets R5=0 and calls sub_B52CE with the channel index in R4. Thus the caller's original R5 value is not decisive on this branch. The setter still refuses to set bit2 if the companion status byte FFFF3DB4+channel is nonzero.

If bit1 is set, sub_B512A takes its longer status-qualified path. Several error/status codes (including 0x11/0x12/0x80) can route toward the setter, but sub_B52CE's independent companion-byte-zero test remains controlling. Therefore do not reduce all calls to sub_B512A to an unconditional bit2 set.

### 12.3 Channel-0 preparation message: selector ID 0x0E / raw byte 0x3E

The mapping table at 0x165F0 maps raw source byte 0x3E to parser ID 0x0E. Its parser pointer at 0x163BC+24*0x0E is 0x000B5524 (sub_B5524). Its final callback pointer at 0x163C0+24*0x0E is null.

sub_B5524 accepts a one-byte payload:
- payload 0x02 calls sub_B4982, which clears bit1 of FFFF3DA8+4*channel, then reaches the common sub_B512A call;
- payload 0x01 reaches the common call without that explicit bit1 clear;
- other payloads, or a payload length other than one, write status code 0x12 into FFFF3DB4+channel before calling sub_B512A.

For the 0x02 case, the clean-state path is concrete: the parser clears channel bit1; sub_B512A then takes its bit1-clear branch, forces R5=0, and sub_B52CE raises bit2 provided FFFF3DB4+channel remains zero. This provides a channel-0 state-preparation path despite channel-0 bit1 being set by startup initialization.

Important limitation: ID 0x0E has a null final-callback pointer. The resulting bit2 is consumed by loc_B4C44 with no final handler call for that ID. The value of this parser is its state transition (clearing bit1), which can leave a later ID-0 or ID-8 parser event eligible to raise bit2. The two-stage sequence is statically possible; no live message sequence is observed.

### 12.4 Parser ID 0: event staging and final handler 0xB54B8

sub_B5428 accepts a one-byte payload in the set {0x81, 0xC0, 0x85, 0xFA, 0xFB}. It stores the accepted event byte in FFFF3DA4. Other payloads set FFFF3DB4+channel to 0x12. The parser then calls sub_B512A with an original R5 value of 1.

When channel bit1 is clear, sub_B512A's loc_B52BA path replaces that R5 value with zero. If the companion byte remains zero, sub_B52CE sets the channel's bit2. The later final callback lookup uses the selector ID already staged in FFFF3DA9/FFFF3DAD; ID 0 selects entry 0xB54B8. That handler consumes FFFF3DA4, performs the event/status update, and clears the event byte.

Thus for a channel already eligible (channel 1 starts with bit1 clear), a valid ID-0 event can stage the event and set pending bit2, subject to the companion status being zero. Channel 0 can become eligible after its bit1 is cleared by a qualifying state-preparation path such as ID 0x0E / payload 0x02.

### 12.5 Parser ID 8: direct invocation plus pending callback path

sub_B7AA6 selects either the normal ID-8 parser sub_B7890 or a special handler sub_B7A68 based on sub_B4976's result.

- In the normal parser, the payload byte must be 0x81. The success route has several additional RAM/status/threshold qualifications. When those pass, it calls sub_5CF44 and invokes sub_B86C0 directly at PC 0xB7944. It then reaches the common sub_B512A call at 0xB7982. Failure routes write 0x22 or 0x11 into FFFF3DB4+channel before that call, which blocks the sub_B52CE bit2 write.
- The special 0xFA / 0xFB handling uses sub_B7A68 and its subordinate branches. Some qualified paths can also reach sub_B86C0 directly (including the 0xFA path through 0xB7A1C); error/status paths write a nonzero companion code before sub_B512A. Do not promote every FA/FB message to a successful callback event.

There are therefore two distinct ways sub_B86C0 can run for ID 8: a direct parser-side invocation when the ID-8 parser's qualifications pass, and the later loc_B4C44 final callback pointer at 0x163C0+24*8. These are separate calls in the code. The existence of the direct parser call is not proof that the pending-bit path also ran in a given transaction.

### 12.6 Independent channel-0 SLE1 event route through sub_B4E30

sub_B4E30 is a second entry route to sub_B52CE that bypasses sub_B512A's channel-bit1 gate.

- It first copies its input R4 to R5, then tests FFFF3DB9.bit2. On SH-2, TST sets T when the masked result is zero: therefore **bit2 clear** branches to loc_B4E44 and calls sub_B52CE, while **bit2 set** falls through, clears bit2 with AND #0xFB, and returns. It is a one-shot suppression bit for this route: set suppresses one attempt and self-clears; clear permits the attempt. The delay slot sets R4=0, so this route can only attempt to set the channel-0 callback-pending bit.
- The HCAN1 SLE1 ISR reaches sub_B48AC when the relevant HCAN1 transmit-acknowledgement bit is set. sub_B48AC checks FFFF3B9D; values 0x30 and 0x50 reach loc_B48F8, which calls sub_B4E30 with R4=0 in the delay slot. If FFFF3DB9.bit2 is clear and FFFF3DB4 is zero, sub_B52CE can set FFFF3DA8.bit2 even if channel-0 bit1 remains set.
- Five direct sub_B4E30 callsites are present in the listing. Four supply nonzero R4 values (3, 3, 2, and 5) and therefore pass nonzero R5, so they cannot satisfy sub_B52CE's R5==0 set condition. The SLE1 loc_B48F8 caller is the direct zero-argument case.

The SLE1 route is a conditional hardware-event path, not a demonstrated runtime event. Section 13 below traces the global FFFF3DB9.bit2 one-shot suppression behavior and the FFFF3B9D 0x30/0x50 producer/consumer lifecycle.

### 12.7 Consolidated conclusion and remaining bounds

The per-channel callback-pending bit is set by sub_B52CE, under a companion-byte-zero and R5-zero gate. Its two upstream entry families are:
1. parser/status calls through sub_B512A, whose bit1-clear branch explicitly supplies R5=0; and
2. sub_B4E30, which can supply channel index 0 / R5=0 from the qualifying HCAN1 SLE1 path.

For channel 0, ID 0x0E / payload 0x02 provides a parser-side way to clear bit1; a later valid ID-0 event may then set bit2 and stage an event for 0xB54B8. ID 8 has qualified parser-side direct calls to 0xB86C0 as well as the later final-callback pointer. A null callback slot such as ID 0x0E may consume a pending flag without calling a final handler.

These are static control/data-flow paths only. They do not prove a live accepted CAN message, actual HCAN1 SLE1 acknowledgement, callback execution, or CAN-to-Path-B / FFFF82E3 write. The parser bit-6 scheduling and final callback bit-2 consumption remain separate stages, with bit-2 consumption occurring before the later bit-6 parse loop in loc_B4C44. RECORD_ONLY.


## 13. Global FFFF3DB9.bit2 and FFFF3B9D state lifecycle — 2027-01-01

### 13.1 Global FFFF3DB9.bit2: exact polarity and action

FFFF3DB9 is the low byte of the UWORD at FFFF3DB8. sub_B4E30 is the relevant consumer:

- It copies input R4 to R5, loads FFFF3DB8, and tests bit2 of byte FFFF3DB9.
- SH-2 TST sets T when the masked result is zero. Thus, when FFFF3DB9.bit2 is **clear**, BT/S reaches loc_B4E44 and calls sub_B52CE with R4=0 in the delay slot. When the bit is **set**, execution falls through to AND #0xFB, writes the cleared byte, and returns without calling sub_B52CE.
- This makes FFFF3DB9.bit2 a one-shot suppression bit for this path: set suppresses the current sub_B52CE attempt and self-clears; clear permits the attempt. This is distinct from the per-channel callback-pending bit2 at FFFF3DA8 / FFFF3DAC.

The SLE1 caller supplies R4=0, so the saved R5 is also zero. Provided FFFF3DB4 is zero, sub_B52CE can then set FFFF3DA8.bit2. The other four direct sub_B4E30 callsites supply R4 values 3, 3, 2, and 5; those nonzero saved R5 values fail sub_B52CE's R5==0 condition and do not set the per-channel bit.

### 13.2 Local writer/lifecycle audit for FFFF3DB9.bit2

No ordinary positive setter for FFFF3DB9.bit2 was found in the audited HCAN1 transport / SLE1 code.

- sub_B4E30 is the only direct byte writer found that explicitly addresses bit2. Its AND #0xFB store is reached only when bit2 is already set, so it consumes/clears the one-shot suppression bit; it does not set it.
- sub_B4E4E's AND #0xCF operation changes bits4/5 of FFFF3DB9 and preserves bit2.
- The sub_B4F4E/sub_B50F0 path changes bits3/4/5 of FFFF3DB9 (AND #0xDF, OR #0x10, or OR #8) and preserves bit2.
- sub_B4B86's whole-word update of FFFF3DB8 applies AND #0x7F and OR #0x80. It changes bit7 of the high byte FFFF3DB8 and preserves the low byte FFFF3DB9, including bit2. Its channel-status initialization separately clears the per-channel callback bit2 in FFFF3DA8/FFFF3DAC; do not confuse those bytes with FFFF3DB9.
- sub_B5104 reads the word at FFFF3DB8 but does not write FFFF3DB9.bit2. sub_B4226 resets the FFFF3B88 protocol state and FFFF3B9D byte but does not initialize FFFF3DB9.bit2.

Therefore the normal local CAN code can consume a set global bit2 but does not explain who sets it or what its power-on value is. The seed/initialization source remains unresolved.

There is one separate, conditional nonlocal write capability: the Path-B state-5 generic copy helper sub_2BDA6 takes a packet-derived destination pointer and writes packet bytes to that address; the command-0x34 and selector-0x80/subcommand-0x19 call paths do not impose a destination-region whitelist in that helper. A suitably accepted packet could theoretically target FFFF3DB9 and set bit2. This is not an ordinary HCAN1 writer, does not prove that such a packet was accepted, and is not evidence that the bit is normally set at runtime. See the existing command-0x34 evidence report for the bounded packet-copy path.

### 13.3 FFFF3B9D state reset and 0x50 producers

sub_B4226 is the explicit protocol-state initializer/reset: it writes zero to FFFF3B9D at PC 0xB426E while rebuilding the neighboring FFFF3B88 transport context. It has multiple callers in transport cleanup/error and reinitialization paths; this is not just a one-time power-on seed.

The value 0x50 has three static producers:

1. **sub_B4278, ordinary callback-worker/queue path.** It first requires FFFF3B9D==0 and the FFFF3B88 mode bits 0x30 clear. For the small-index branch (R4<=7), it prepares the transmit buffer, calls sub_B4E4E, and, on a zero result, writes 0x50 to FFFF3B9D and schedules substate 0x19. This is a normal transport/queue progression, not a diagnostic-only entry.
2. **sub_B434A, callback-worker follow-on path.** It requires FFFF3B9D==0 and FFFF3B88&0x30 nonzero. It writes 0x50, stages the supplied command byte, and schedules substate 0x19.
3. **sub_B437E, HCAN1_RM1 mailbox-29 receive path.** For an accepted eight-byte frame while FFFF3B9D==0, a qualified 0x10-class transport frame whose computed accumulated size crosses the 0x200 threshold builds a 0x32 response and writes 0x50 to FFFF3B9D. Thus 0x50 is not exclusively a transmit-ack marker; it is also used by a receive-driven transport response path.

### 13.4 FFFF3B9D state 0x30 producer and SLE1 consumption

The only direct 0x30 assignment found is in sub_B46D2 at PC 0xB4834. sub_B46D2 is reached from the regular callback-worker path after sub_B4278. Its 0x30 branch follows the timer/countdown logic, requires FFFF3B88&0x30==0x30, requires sub_B560E to return 1, and then takes the zero word-at-GBR+8 branch that prepares data through sub_B57C4 before storing 0x30 and substate 0x19. This is best described as a normal transport timer / transmit-slot progression; the exact semantic distinction between the 0x30 and 0x50 phases remains unlabelled.

INT_HCAN1_SLE1 is present in the alternate vector table at 0x203A0. When its primary HCAN1_TXACK1 status bit 0x1000 is set, the ISR acknowledges that condition, raises the HCAN1 interrupt request, clears FFFF3DE3, and calls sub_B48AC. sub_B48AC branches on FFFF3B9D: both 0x30 and 0x50 reach loc_B48F8, which calls sub_B4E30 with R4=0. The state byte is then written back to zero at PC 0xB48FE. The 0x30/0x50 values are therefore normal internal transport states consumed by the SLE1 transmit-acknowledgement path; the ISR event itself remains unobserved.

### 13.5 Can the SLE1 path coincide with the parser-generated selector state?

Yes, as a static possibility; the two data items are independent:

- sub_B49D0 stages the final selector IDs in FFFF3DA9 (channel 0, source FFFF3BA4) and FFFF3DAD (channel 1, source FFFF3DBC). The raw first-byte mappings 0x10->ID 0 and 0x27->ID 8 are unchanged by the SLE1 path.
- For FFFF3B9D==0x30 or 0x50, SLE1 calls sub_B4E30 with R4=0. If FFFF3DB9.bit2 is clear and FFFF3DB4==0, sub_B52CE sets the channel-0 per-channel callback-pending bit FFFF3DA8.bit2.
- On the next loc_B4C44 ATU31 callback pass, per-channel bit2 set is consumed (cleared) and the staged selector at FFFF3DA9 is dispatched through the final callback table. If FFFF3DB9.bit2 was set instead, sub_B4E30 clears that one-shot suppression bit and does not set FFFF3DA8.bit2 for this SLE1 event.
- Because sub_B4E30 forces R4=0, this SLE1 shortcut only stages channel 0. It does not set FFFF3DAC.bit2 for channel 1 / selector FFFF3DAD.

So the SLE1 route can coincide with a parser-generated channel-0 selector ID 0 or 8 already staged in FFFF3DA9. It does not generate or overwrite that selector. Whether the one-shot suppression bit is normally clear, or is ever set through the conditional Path-B copy route, remains unresolved; no live CAN selector, accepted packet, or SLE1 event is proven.

RECORD_ONLY. No ROM, calibration, XML/XDF, scanner/tooling, live ECU, or hardware changes.


## 14. FFFF3DB9 word-wide writer correction — 2027-01-01

This section corrects the byte-lane description of the word-wide writes already mentioned in Section 13. The target listing represents the word literal `word_B5126` as bytes `FF 0F` and value `h'FF0F`, confirming that the byte at the lower ROM/RAM address is the high byte of the word. For `word_FFFF3DB8`, that means FFFF3DB8 is the high byte and FFFF3DB9 is the low byte.

### 14.1 Two word-wide writes preserve DB9.bit2

At `sub_B4B86`:
- PC `0xB4B9A` loads the word at FFFF3DB8.
- PCs `0xB4B9E–0xB4BA0` apply `AND #0x7F` followed by `OR #0x80`.
- PC `0xB4BA2` writes the word back to FFFF3DB8.

The resulting word is `(old_word & 0x007F) | 0x0080`. Its byte lanes are therefore:
- FFFF3DB8 = `0x00`;
- FFFF3DB9 = `(old_FFFF3DB9 & 0x7F) | 0x80`.

So this operation sets FFFF3DB9.bit7, clears the adjacent FFFF3DB8 byte, and preserves FFFF3DB9.bits0–6—including bit2. It does **not** set DB8.bit7 while preserving the entire DB9 byte; that earlier byte-lane description is superseded.

The independent helper `sub_B5408` repeats the same operation: it loads the word at FFFF3DB8, applies the same `AND #0x7F / OR #0x80` sequence, and stores it in the RTS delay slot at PC `0xB5416`. It likewise preserves DB9.bit2 while forcing DB9.bit7 and zeroing DB8.

### 14.2 Other fixed-address DB9 writes in the audited xref set

The fixed-address references to `word_FFFF3DB8` / its `+1` byte resolve to the following relevant DB9 write behaviors:

- `loc_B4AE6` writes DB9 after `AND #0xFD`; it clears bit1 and preserves bit2.
- `sub_B4E30` is the bit2 consumer/suppression gate: when bit2 is set it clears bit2 and returns; when clear it takes the SLE1 path toward `sub_B52CE`.
- `sub_B4E4E` writes `DB9 & 0xCF`, clearing bits4–5 and preserving bit2.
- `sub_B4F4E` and its exits clear bit5 (`AND #0xDF`) or set bit4 (`OR #0x10`) / bit3 (`OR #0x08`); these operations preserve bit2.
- `sub_B4B86` and `sub_B5408` are the word-wide bit7 operations above; both preserve bit2.

This bounded direct-xref audit still finds no ordinary positive local setter for FFFF3DB9.bit2. The previously identified Path-B `sub_2BDA6` remains a separate conditional packet-directed generic-copy possibility because its destination pointer is packet-derived; no accepted packet or actual write to FFFF3DB9 is established. The RAM `.res.b` declaration at FFFF3DB8 is storage reservation, not evidence of a power-on value. Initial/seed value and any out-of-band writer remain unresolved.

The one-shot SLE1 suppression interpretation in Section 13 is unchanged. RECORD_ONLY.


## 15. States 0x30 / 0x50 share the HCAN1 mailbox-28 transmit/ACK route — 2027-01-01

This section narrows the distinction between the two protocol-state values. They have different producers and different staged payload contexts, but the traced paths converge on the same scheduler, HCAN1 mailbox-28 submission routine, TXPR1 bit, and TXACK1 SLE1 consumer. Their exact higher-level semantic names remain unassigned.

### 15.1 Common submission path

The common caller is `sub_B41FE`. It establishes GBR=FFFF3B88, calls `sub_B560E`, and sets R4=IVECT1 (zero) in the JSR delay slot. If the submission helper does not return 1, `sub_B41FE` changes FFFF3B88 bits 4–5 by clearing them and then ORing 0x30. This is a deferred/busy state indication; no more specific physical meaning is assigned.

`sub_B560E` uses FFFF3DE2.bit0 as a busy gate and FFFF3DE3 as a one-slot owner/selection marker. When the marker is available, it reserves it with the caller's selector and calls `sub_B5580`. The traced `sub_B41FE` calls pass selector 0.

`sub_B5580` prepares the HCAN1 mailbox-28 register block:
- It loads the base address 0xDC80 (the listing's `HCAN1_MB28[0][1]_W` symbol).
- It writes 0x7E80 to the word at 0xDC80, writes zero to byte offset +4, and writes 8 to byte offset +5.
- It copies eight bytes from FFFF3DD0 to mailbox offsets +8 through +15 using `sub_B57D8`.
- When the reserved selector matches and FFFF3DE2.bit0 is clear, it ORs 0x1000 into `HCAN1_TXPR1_W` at 0xD820 and returns 1. If the match/busy conditions fail, it restores FFFF3DE3 to 0xFF and returns 0.

The exact semantic encoding of the literal 0x7E80 is not assigned here; the evidence supports the mailbox register writes and eight-byte payload staging, not a decoded CAN identifier.

### 15.2 SLE1 acknowledgement and shared state consumption

`INT_HCAN1_SLE1` tests bit 0x1000 in `HCAN1_TXACK1_W` at 0xD830. On that acknowledgement path it writes 0x1000 back to the TXACK1 register, writes 0x0100 to `HCAN1_IRR_W` at 0xD808, clears FFFF3DE3 to 0xFF, and calls `sub_B48AC`.

In `sub_B48AC`, states 0x30 and 0x50 both branch to `loc_B48F8`. That block calls `sub_B4E30` with R4=0, then the common exit writes zero to FFFF3B9D. Thus both states are consumed by the same mailbox-28 / TXACK1 acknowledgement route; the listing does not show them as distinct hardware acknowledgement classes.

### 15.3 Producer distinctions and branch-polarity correction

The three known 0x50 producers stage different contexts:
- `sub_B4278`: requires FFFF3B9D==0, FFFF3B88.bits4–5 clear, and R4<=7. It prepares the FFFF3DD0 frame, calls `sub_B4E4E` to copy the selected payload segment from FFFF3BA4 into the outgoing frame, and on success writes state 0x50 / substate 0x19 before calling `sub_B41FE`.
- `sub_B434A`: requires FFFF3B9D==0 and FFFF3B88.bits4–5 clear, writes the supplied R4 byte to FFFF3DD0[0], writes state 0x50, and calls `sub_B41FE`.
- `sub_B437E`: on its qualified receive/reassembly threshold branch, builds a response frame beginning with 0x32 in FFFF3DD0, stages the associated length/data fields, writes state 0x50, and calls `sub_B41FE`. This is a receive-driven response producer, so 0x50 is not exclusive to the ordinary callback-worker transmit path.

A prior state summary incorrectly said `sub_B434A` required FFFF3B88&0x30 to be nonzero. The actual `TST #0x30` followed by `BF` branches to the error path when either bit is set; the successful path therefore requires both bits 4 and 5 clear, matching the entry gate in `sub_B4278`.

The known 0x30 producer is `sub_B46D2`: after its timer/countdown and transport-state qualifications, it reaches the zero-remaining-data branch, pads the outgoing FFFF3DD0 frame through `sub_B57C4`, writes state 0x30 / substate 0x19, and calls `sub_B41FE`. Other `sub_B46D2` branches advance different transport substates; do not collapse all of them into state 0x30.

### 15.4 Conservative disposition

The 0x30 and 0x50 bytes are distinct internal protocol-state values with different producer contexts. In the traced paths, both converge on the same selector-0 submission route through mailbox 28 and the same TXACK1/SLE1 consumer. This supports a common transmit/acknowledgement pipeline, not a claim that the two values are synonyms or encode different CAN identifiers.

No live mailbox transmission, TXACK1 event, accepted packet, or callback execution is established. Exact state labels and the full meaning of the transport counters remain open. RECORD_ONLY.


## 16. FFFF3DE2 enable latch and FFFF3DE3 single-slot ownership lifecycle — 2027-01-01

This section corrects the Section 15 shorthand that called FFFF3DE2.bit0 a "busy gate". The SH-2 TST/BT polarity shows that bit0 is an **enable latch**: clear disables the submission path; set permits it. FFFF3DE3 is the one-slot ownership byte, with 0xFF as the free sentinel.

### 16.1 Enable-latch polarity

Both consumers test bit 0 and branch away when it is clear:
- In `sub_B560E`, PC 0xB5616 executes `TST #1,r0`, then PC 0xB5618 uses `BT/S loc_B566C`. Because SH-2 TST sets T when the masked result is zero, bit0 clear returns zero without entering the reservation path; bit0 set continues.
- In `sub_B5580`, PC 0xB55C0 tests the same bit and PC 0xB55C2 branches to the failure/release path when it is clear. A set bit permits the TXPR1 submission sequence.

Therefore FFFF3DE2.bit0 is a transmit-scheduler enable, not a busy indication. The previous Section 15 label is superseded.

### 16.2 Initializer and call context

`sub_B5600` is the only fixed-address writer found for the enable byte and the initializer for the owner byte:
- It writes 0xFF to FFFF3DE3 at PCs 0xB5600–0xB5604, establishing the free-slot sentinel.
- It writes 1 to FFFF3DE2 in the RTS delay slot at PC 0xB560C, enabling the transmit scheduler.
- It then branches to `loc_B4908`. If FFFF3B9D is zero, that helper returns immediately. If FFFF3B9D is nonzero, it loops through `sub_B560E` with selector 0 until a submission returns 1. This is a conditional retry/re-submit of the currently staged FFFF3DD0 message, not proof of an acknowledgement having occurred.

The only direct call to `sub_B5600` is from `sub_AFA9E` at PC 0xAFB06. `sub_AFA9E` has two direct callers in this listing: PC 0x297EC and PC 0xB01C8 (inside `callback_process_records_dispatch_30`). Thus the enable/free-slot initialization is part of the HCAN controller setup/reconfiguration routine and can be reached from more than one higher-level context. The exact runtime ordering and whether either caller executes in a given session are not observed.

### 16.3 FFFF3DE3 ownership transitions

The fixed-reference transition set is:
- **Initialize/free:** `sub_B5600` writes 0xFF to FFFF3DE3.
- **Reserve:** `sub_B560E` compares FFFF3DE3 with 0xFF. Only when it is free does it store the caller token from R7 at PC 0xB5658. The direct call paths identified for `sub_B560E` supply token 0: `sub_B41FE` sets R4=IVECT1 in its JSR delay slot, `sub_B46D2` does the same for its direct call, and `loc_B4916` sets R14=IVECT1 before passing it as R4.
- **Failed submit/release:** `sub_B5580` writes 0xFF to FFFF3DE3 at PC 0xB55EC when the owner/token or enable check does not permit submission.
- **Transmit acknowledgement/release:** `INT_HCAN1_SLE1` writes 0xFF to FFFF3DE3 at PC 0xB56A8 after recognizing TXACK1 bit 0x1000, then calls `sub_B48AC`.
- **Readers:** `sub_B560E` reads the byte to compare it with 0xFF; `sub_B5580` reads it again to ensure the reservation owner matches before setting TXPR1.

The practical state machine represented by the fixed writers is therefore:
- 0xFF = no reserved slot;
- 0x00 = reserved by the only selector value supplied in the traced direct call paths;
- return to 0xFF on failed submission, SLE1 TX acknowledgement, or reinitialization.

This is a one-slot reservation/ownership protocol. Because the direct call paths all pass selector 0, no nonzero owner token is established in the audited call graph.

### 16.4 Writer boundary and disposition

The named fixed-address cross-reference inventory contains one positive writer for FFFF3DE2 (the initializer's write of 1) and the above bounded writers for FFFF3DE3. No ordinary fixed-address clear writer for FFFF3DE2.bit0 was found. After `sub_B5600` runs, the enable bit remains set in the traced local code unless reset/reinitialization or a separate indirect/out-of-band write changes it.

The two bytes are declared as reserved RAM in the LST; that declaration does not establish their pre-initialization values. The previously identified Path-B `sub_2BDA6` packet-derived destination mechanism remains a conditional generic-write possibility outside the fixed-address writer set; no accepted packet or write to FFFF3DE2/FFFF3DE3 is established.

Conservative conclusion: `sub_B5600` initializes the local one-slot scheduler to enabled/free; `sub_B560E` reserves the free slot as owner 0; `sub_B5580` submits the staged eight-byte mailbox-28 frame; TXACK1/SLE1 or the failed-submit path releases the owner byte. No live controller setup, mailbox request, TX acknowledgement, or actual transmission is observed. RECORD_ONLY.
