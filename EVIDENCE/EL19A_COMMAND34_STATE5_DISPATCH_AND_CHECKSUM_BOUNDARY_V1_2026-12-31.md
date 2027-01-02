# EL19A command-0x34 state-5 dispatch and checksum boundary — V1

**Date:** 2026-12-31  
**Disposition:** Bounded caller/state-machine reconciliation; RECORD_ONLY.  
**Target:** Stock VERSA `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned annotated LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## 1. Executive result

The command-`0x34` copy sink is reached through a real state machine, not by a buffer-selector match alone. The trace establishes a conditional state-5 dispatcher and a preceding segmented additive-checksum/header validation path. It does **not** establish a keyed authorization mechanism, a destination whitelist, a live accepted packet, or a write to `FFFF1C82` / `FFFF860D`.

Important address distinction:
- `FFFF821C` is the U32 state consumed by `sub_2B4A4` and used to select state 5.
- `FFFF8220` is a separate U32 parser/phase field read by that state machine. Do not conflate it with the state word.

## 2. Main caller and state-5 transition

### 2.1 Main caller

`loc_2B380` establishes GBR=`FFFF35AE`, runs `sub_2BEAC` and `sub_2B414`, then:
- if `U32[FFFF8220] == 2`, calls `sub_3188C`;
- otherwise calls `sub_2B4A4` at PC `0x2B3F0`.

This is one of the two direct caller sites of `sub_2B4A4`; the other is `sub_31070@0x31280`. The `0x2B6F0` label is inside `sub_2B4A4`, not a separate function.

### 2.2 State machine

`sub_2B4A4` establishes GBR=`FFFF8000` and reads `U32[FFFF821C]` at `0x2B4AE`.

When the current state is 3, the routine reads `U32[FFFF8220]` at `0x2B680`. **If zero**, the not-taken `BF` at `0x2B684` falls through the branch/delay-slot pair at `0x2B686–0x2B688`, loading local state value 5; it is committed at `0x2B6B6–0x2B6B8`. The state-5 branch at `0x2B6F0–0x2B6F8` then calls `sub_2C220`. If `FFFF8220` is nonzero, execution takes the additional qualification path beginning at `0x2B68A`; state 5 is **not** selected by that nonzero test.

The earlier state-3 transition is conditional. In the `FFFF8220==0` route, the routine calls `sub_2BD18`, then checks:
- `U8[FFFF8001]` is `0x10`, `0x11`, or `0x01`;
- `U8[FFFF8002] == 0xFD`;
- `U8[FFFF8003] == 0x81).

On success it writes 3 to `FFFF821C` at `0x2B504`. In the `FFFF8220==1/3` branch, it performs the checksum helper and its own header tests (including `U8[FFFF8003]==0x81)) before reaching the state-3 path. These are observed framing/state gates; their complete session/authorization meaning is not established.

### 2.3 Command dispatch

`sub_2C220` reads only `U8[FFFF8003]` for its selector. The `0x34` comparison at `0x2C242` branches directly to `sub_2C574` at `0x2C246`. This particular dispatcher does **not** test `FFFF8004 == 0x83` before entering the copy handler.

The `0x80` selector is a separate branch that checks `FFFF8004` for subcommand `0x08` before entering `loc_2C634). Do not merge the state-5 `0x34` copy route with the state-6 `0x80/0x08` reinitialization route.

## 3. Checksum helper: framing integrity, not authorization

`sub_2BD18` reads:
- `U8[FFFF8104]` as the comparison byte;
- `U8[FFFF8105]`, `U8[FFFF8106]`, and `U8[FFFF8107]` as three segment lengths.

It accumulates the bytes in three regions beginning at `FFFF8000`, `FFFF8003`, and `FFFF8005`, respectively, zero-extending each byte and accumulating into a byte-compared sum. At the end it compares the low byte of the sum with `U8[FFFF8104]` and returns the equality result.

This is an additive segmented checksum/framing-integrity check. It is not a cryptographic MAC or proof of caller/session authorization. The state-machine invokes it before particular state/header transitions; the exact temporal association between a particular successful checksum and the subsequent destination-bearing `0x34` packet is not demonstrated in the static trace.

## 4. Separate `sub_31070` caller — correction to the apparent 0x34/0x83 gate

`sub_31070` also has a call to `sub_2B4A4` at `0x31280`, but this is a separate periodic service/setup context.

At its entry it establishes GBR=`FFFF82E0`. It compares `U8[FFFF8003]` with `0x34`; if unequal it branches to `loc_31108`. If equal, it compares `U8[FFFF8004]` with `0x83`; equality also branches to `loc_31108`. A non-`0x83` second byte takes an alternate initialization/fill sequence and then rejoins at `loc_31108`.

Therefore `0x34/0x83` is **not** an authorization gate in this routine: the comparisons select which initialization path is performed, and all paths rejoin. The later periodic caller path requires `U32[FFFF8440] == 5`, `FFFF82E0.bit1` clear, and its local counter/timer threshold to be met before it reaches `sub_2B4A4`. This is distinct from the main `loc_2B380` caller and does not prove that the command-`0x34` copy handler is authorized.

## 5. Destination and authorization boundary

The state-5 dispatcher plus `sub_2C220` can select `sub_2C574` when `U8[FFFF8003]==0x34`. The handler assembles its U32 destination from `FFFF8005..FFFF8008`, reads count from `FFFF8009`, and copies payload from `FFFF800A` using `sub_2BDA6`. The local copy helper has no destination-region/range check; the packet-supplied destination is carried as the write pointer.

Consequently this is a **conditional potential writer capability** to arbitrary RAM destinations represented by the packet pointer, subject to the preceding receive/parser/state gates. A message naming `FFFF860D` (count ≥1) or `FFFF1C82` (count ≥2) is not locally rejected by the traced copy helper. No actual accepted packet, target-address transaction, or live write is observed.

The traced source does not establish:
- a cryptographic/session authorization check;
- a destination allowlist or range gate outside the traced helper/caller sequence;
- that the relevant state-5 sequence was reached on a live ECU;
- that either A/F state address was ever selected as a destination.

Do not interpret the additive checksum as authorization, or the service-copy capability as an adaptive LTFT algorithm or normal engine-runtime learning.

## 6. Next discriminator and stop boundary

The static local-copy and main state-5 dispatcher are now sufficiently characterized. Do not repeat the packet-field, direct destination pointer, or fixed-xref work.

The remaining useful discriminator is the higher-level producer/authorization for the state-machine inputs and accepted serial message sequence, especially the unresolved meanings/producers of `FFFF8220`, `FFFF8212`, `FFFF82E3.bit3/bit0`, and related status flags. Without a live accepted packet or stronger state/session provenance, the potential writes to `FFFF860D` and `FFFF1C82` remain conditional capability only.

**Change boundary:** RECORD_ONLY. No ROM, LST, A2L, calibration payload, XML/XDF, tuning value, live ECU state, hardware or tooling was changed or tested.


## Addendum — FFFF82E5 counter and address-space corrections

A closer effective-address review corrects the preceding interpretation of the helper's state input:

- The ROM bytes at `0x82E4` (`53 05 04 00`) are code/data used as a symbolic displacement anchor. With GBR=`FFFF8220`, the expression `dword_82E4+1-h'8220` resolves to RAM `FFFF82E5`; the ROM bytes themselves are **not** the initial RAM contents.
- The RAM map declares `FFFF82E5` undefined. The `sub_275C` startup fill writes zero through the interval beginning at `FFFF8260` and ending at `FFFF83CD` (four-byte loop stride); `FFFF82E5` is within that initialized interval. Its initial value on this path is therefore zero, not `0x05`.
- `sub_2BEAC` clears this RAM byte at PC `0x2BEFA` on the `U32[FFFF8224]==1` / `FFFF82E0.bit6 clear` transition.
- The same helper reads the byte at PCs `0x2BF14`, `0x2BFB2`, and `0x2BFF0`, and increments it at `0x2BFF6`. The increment is conditional on the helper's internal `R1==2` branch and `(U16[PCIOR_W+4] & 0x0002)==0` at `0x2BFEC). The UBYTE store has no explicit saturation in this sequence.
- Values are compared in bands `2..3`, `4..6`, `7..8`, and `0x30..0x34` to select subsequent state/configuration branches. This supports classifying `FFFF82E5` as a protocol/setup progression counter candidate, with cadence and exact operational meaning still unassigned.
- The apparent `FFFF8405.bit2` input was an effective-address error. PC `0x2BF24` loads ROM pointer `0x8405` (literal `off_2C000`); PC `0x2BF26` reads ROM byte `0x0C` from `dword_8404+1`. Its bit 2 is set in this stock image. This is not a read of RAM `FFFF8405`.
- `sub_2BEAC` is called at `0x2B39E` from `loc_2B380` and at `0x31274` from `sub_31070`. The latter caller has its own counter/timer gate; no fixed cadence is inferred.

This corrects the previous working note that treated `FFFF82E5` as ROM-seeded `0x05) and `FFFF8405.bit2` as a RAM status input. The corrected target evidence shows a zero-initialized RAM counter with a clear path and a conditional increment path. It does not establish a keyed/authentication mechanism, a destination whitelist, or accepted-packet authorization.


## 7. SCI1 receive-parser ingress gate and byte-state distinction

The direct SCI1 receive interrupt path exists, but its parser entry is conditional:

- `INT_SCI1_RXI1` begins at `0x2B82C` and calls `sub_2B88A` before checking its receive path.
- If `U32[FFFF8220] == 2`, the interrupt diverts to `sub_33D30`.
- Otherwise, at `0x2B854–0x2B86E`, it requires `U8[FFFF8212] != 6`, `FFFF82E3.bit3 == 1`, and `FFFF82E3.bit0 == 1` before calling `sub_2B9A4`. The `TST #8` / `BF` and then `TST #1` / `BF` polarity is important: a clear bit skips the parser.

`message_update_state` provides a useful negative check: at `0x2C124–0x2C12A` it reads E3.bit3 and, when the bit is clear under its descriptor checks, calls `sub_2C204`. That helper only masks `SCI_SMR1_B` byte `+2` with `0xAF` (`0x2C204–0x2C210`). On return, `message_update_state` sets bit0 of `FFFF82E0` (not E3) and updates SCI registers/descriptor state (`0x2C12E–0x2C15A`). This is a serial-hardware reconfiguration path in response to E3.bit3 being clear; it is not an E3 bit3/bit0 setter.\n\nThe audited explicit mutators do not provide an ordinary setter for either required bit:

- `sub_2B792` clears `FFFF82E3.bit3` at `0x2B7AE–0x2B7B0` when its R4 argument is zero. With nonzero R4, it only ORs bit3 when bit3 was already set (`0x2B7E2–0x2B7EA`); that branch preserves/reasserts an existing 1, not a 0-to-1 transition.
- `sub_2B88A` clears `FFFF82E3.bit0` at `0x2B8B0–0x2B8B4` (R0 is set to offset 3, GBR is `FFFF82E0`, and `AND.B #0xFE` is applied to byte `FFFF82E3`) under its SCI status and port-I/O conditions.
- The other identified byte-`+3` RMW at `0x306B0–0x306B6` ORs `0x40` only; it changes bit6 and preserves bits3/0.
- The `sub_275C` startup zero-fill interval `[FFFF8260, FFFF83CD)` includes `FFFF82E3`, so these two gate bits start clear on that initialization path.

Thus the static references examined establish clear/preserve operations, not an ordinary software 0-to-1 producer for bit3 or bit0. This does not prove no such producer exists: indirect pointer writes, bulk copies, alternate execution modes, or unexamined contexts remain possible. Accordingly, the Path-B state-5 command-`0x34` sink is a conditional capability, but this trace does not yet prove it is reached through an ordinarily active SCI1 receive path from startup.

`FFFF8212` must not be conflated with the U32 state at `FFFF821C`. The RX interrupt reads `FFFF8212` as a byte gate, but other service paths write it: the branch at `0x2D34C–0x2D35A` compares `U16[FFFF2150+0x6B4]` with `0x1FFF` and writes either 6 or 0 to `FFFF8212`; separately, `sub_2E97C` stores parsed command bytes into `FFFF8212` / `FFFF8214` when called from the selector-`0x22` route at `0x2C38C`. Its single global semantic label remains unassigned.

The `FFFF821C` U32 state interpretation is scoped to `sub_2B4A4`; other code also addresses bytes within this RAM area in separate dispatch contexts. Do not generalize the Path-B dword use to every reference to the address.

### State-polarity correction

This section supersedes the earlier sentence in §2.2 that said nonzero `FFFF8220` selects state 5. The state-5 selection is the **zero** case. The state-2-to-state-3 path at `0x2B4C8–0x2B512` likewise enters the checksum/header validation route when `U32[FFFF8220]` is zero; a successful validation writes state 3 at `0x2B504` and proceeds to the zero-case state-5 selection.

No accepted runtime SCI1 packet, completed command-`0x34` copy, or target-specific write is thereby established.


## 8. Indirect-write and generic-copy audit for FFFF82E3

This pass distinguishes ordinary software copy/fill helpers from the packet-directed service-copy paths.

### 8.1 Ordinary copy/fill helpers — no E3 destination at their audited callers

- `memory_copy_bytes@0x53C` takes destination R4, source R5, and length R6. Its only direct callers in this LST are:
  - `0x87C`: destination is the local hash-function stack frame (`R15+0x14`);
  - `0x4170`: destination is the HCAN1 transmit message buffer beginning at `HCAN1_MB28`, not the E3 RAM block;
  - `0x42EA` and `0x433E`: destination is the local stack frame in the CAN receive/format routines.
  No audited call passes an E3-containing destination.
- `sub_528@0x528` is a byte-fill helper (R4 destination, R5 fill byte, R6 count). Its audited callsites fill local hash stack buffers, the small `FFFF8248` work buffer, or the tail of that same buffer. In the dynamic case at `0x32B2`, R4 is `FFFF8248 + 8 - length` and the fill ends at `FFFF8250`; it cannot reach `FFFF82E3`.
- The fixed message-buffer copy helper `message_buffer_copy@0x2BDCA` writes into `FFFF810A + index`, not a caller-provided destination pointer. It is not an E3 writer.

### 8.2 Additional direct E3 clear — setup/reset masks

`loc_2C00E` establishes GBR=`FFFF82D4`. It loads offset `0x0F` at `0x2C044`, making the target `FFFF82E3`, then applies masks `0x7F`, `0xBF`, `0xDF`, `0xEF`, and `0xF7` at `0x2C046–0x2C04E`. These clear bits 7, 6, 5, 4 and 3 respectively. They do not set bit3 or bit0; the sequence is another explicit clear/reset path for bit3. It preserves bit0. This reinforces the prior bit3 clear/preserve-only conclusion.

### 8.3 Packet-directed copy sinks — two callsites of sub_2BDA6

The actual byte writer is `sub_2BDA6`, which copies from `FFFF8005 + source_offset` to the destination pointer in R4, for R6 bytes. It guards source-index wrap but contains no destination-region whitelist. In the state-5 command dispatcher, two handlers call it:

1. **Selector `0x34` — existing Path-B copy sink.** `sub_2C220` routes `U8[FFFF8003]==0x34` to `sub_2C574`. The call to `sub_2BD74` supplies R4=0 in the delay slot, so the big-endian destination pointer is assembled from `FFFF8005..FFFF8008`; count is `FFFF8009`; payload starts at `FFFF800A`. `sub_2BDA6` then copies from source offset 5 to that destination. The no-wrap source bound permits up to 250 bytes.
2. **Outer selector `0x80`, subcommand `0x19`.** The `U8[FFFF8003]==0x80` route checks `U8[FFFF8004]==0x19` and enters `loc_2CE04`. It calls `sub_2BD74` with R4=1, so the destination pointer is assembled from `FFFF8006..FFFF8009`; the length is the first byte at `FFFF8005`, accepted only when it is 1, 2, or 4; payload again starts at `FFFF800A`. On those accepted lengths, `sub_2BDA6` writes 1/2/4 bytes to the packet-supplied destination and the handler follows with `sub_2BDEA` readback comparison. A one-byte destination of `FFFF82E3` is therefore a possible packet-directed write in principle.

Both actual `sub_2BDA6` callsites are downstream of the same state-5 `sub_2C220` dispatcher. The `INT_SCI1_RXI1` parser call that populates this message path itself requires `FFFF82E3.bit3==1` and `FFFF82E3.bit0==1`, as well as `U8[FFFF8212]!=6` and `U32[FFFF8220]!=2`. Therefore neither packet-directed copy path explains how those two bits become set from their startup-zero state through that same ordinary SCI1 ingress path. They are conditional external-write capabilities after parser ingress is already active, not demonstrated bootstrap setters or normal adaptive/engine-control producers.

### 8.4 Selector `0xA0` pointer-list route — not promoted as a copy

The selector-`0xA0` branch enters `loc_2C97C`, which calls `sub_2BD74` with successive source offsets and stores the returned pointer values in a table beginning at `FFFF8234`. In this branch, the inspected code does not call `sub_2BDA6` or dereference those returned pointers; it finalizes/checksums a message. Do not describe this as an observed E3 write. Its later pointer-table consumer, if any, is outside this bounded pass.

### 8.5 Result and remaining limit

The explicit software producers found for E3 bits 3/0 still only clear or preserve them; the new setup/reset mask also clears bit3. Ordinary memcpy/memset callsites are not aimed at E3. Two state-5 packet-directed handlers can write an arbitrary destination, and could set E3 if reached with a suitable payload, but both require the parser/message path whose SCI1 entry is already gated by those bits. Indirect pointer stores, alternate ingress modes, and unexamined bulk copies are not globally excluded. No accepted packet or actual E3 write was observed.


## 9. Alternate serial ingress and state-6 setup audit

### 9.1 Active SCI receive vectors do not feed the Path-B message buffer

The alternate vector table contains three active SCI receive entries:

- SCI0 ERI0/RXI0 vectors at `0x20324/0x20328` point to `INT_SCI0_RXI0@0xAD094`. This ISR sets GBR=`FFFF34C1`; when its status gate passes, it stores the received byte into `FFFF2150+0x13F` and `FFFF9F4C`. It does not write `FFFF8000+`, call `sub_2B9A4`, or call the Path-B dispatcher.
- SCI1 ERI1/RXI1 vectors at `0x20334/0x20338` point to `INT_SCI1_RXI1@0x2B82C`. This remains the only direct callsite found for `sub_2B9A4`, and it retains the E3.bit3/bit0 and `FFFF8212` gates recorded in §7.
- SCI2 ERI2/RXI2 vectors at `0x20344/0x20348` point to `INT_SCI2_RXI2@0xAE338`. This ISR uses GBR=`FFFF9F50` and appends received bytes into `FFFF2F00+0x322`, tracking the buffer with `FFFF9831`. It does not call `sub_2B9A4` or populate the `FFFF8000` Path-B message buffer.
- SCI3 and SCI4 RX/error vector entries in this table point to `alt_Poweron_Reset`, not active receive handlers.

Thus no other active SCI RX vector in this alternate table is an independently demonstrated ingress to the same `FFFF8000` command buffer. This does not exclude non-serial sources, indirect buffer writes, or other VBR/runtime contexts.

### 9.2 State-6 command handlers do not provide an E3 bootstrap

The state-6 dispatcher is separate from the state-5 `sub_2C220` path:

- Its `0x34` branch checks `U8[FFFF8004]==0x83` at `0x2C3D6–0x2C3E8` and routes to `sub_30B2C@0x30B2C`. In that handler, the two calls to `sub_2B792` use R4=0 (at `0x30BA4`) or R4=0x34 (at `0x30BB2`). The former clears E3.bit3; the latter only preserves/reasserts an already-set bit3. Neither can make a zero bit3 become one. This is a state-6 control route, not an authorization check for the state-5 `0x34` copy sink.
- Separately, the direct `0x08` selector case in `sub_2C2C0` (`0x2C296–0x2C29A`) enters `loc_2C634`. Do not conflate this direct `0x08` case with the separate outer `0x80` command branch elsewhere in the dispatcher.
- `loc_2C634` tests `FFFF860D.bit5`. If clear, it calls `sub_2C6DA` with R4=0x80 and returns. If set, it clears/reinitializes other RAM ranges beginning at `FFFF8478` and `FFFF1000`, updates `FFFF82E0` and SCI1 registers, and then calls `sub_2C6DA` / `sub_2C74E`.
- `sub_2C6DA` builds a message in `FFFF810A+` and calls `message_update_state`. `sub_2C74E` operates on `FFFF82E0` byte flags, `FFFF8003` message state, interrupt-controller state, and `SCI_SMR1_B`; the inspected code does not write byte `FFFF82E3`. The large fill begins above E3, so it cannot clear or set E3 through that range.
- The unconditional RXI1 tail `sub_2B8EC` only snapshots and masks the SCI status register; it does not alter E3.

Consequently, the inspected state-6 setup can configure SCI1 hardware independently of whether the E3 parser bits are set, but that configuration does not grant parser entry: `INT_SCI1_RXI1` still skips `sub_2B9A4` unless both E3 bits are already 1 and `FFFF8212 != 6`. No ordinary serial-vector bootstrap for E3.bit3/bit0 is established.

### Updated boundary

The active SCI0/SCI1/SCI2 RX vector set, the state-6 `0x34/0x83` control branch, the direct `0x08` setup branch, and the RXI1 cleanup tail have now been checked for the specific E3 bootstrap question. The remaining open categories are non-serial ingress, indirect stores/copies, alternate VBR/runtime contexts, or an as-yet-unidentified producer outside these traced paths. No accepted packet or actual E3 0-to-1 write is observed.


## 10. Alternate HCAN1 receive path check — 2026-12-31

### 10.1 Alternate vector-table boundary

The alternate vector table at ROM 0x20374–0x203A0 routes the listed HCAN0 ERS/OVR/RM/SLE entries and HCAN1 ERS1 entry to alt_Poweron_Reset. HCAN1 OVR1 is routed to INT_HCAN1_OVR1@0xAFB1A, HCAN1 RM1 to INT_HCAN1_RM1@0xB56F0, and HCAN1 SLE1 to INT_HCAN1_SLE1@0xB5674. This is a statement about the inspected alternate VBR table, not all possible VBR/runtime configurations.

### 10.2 HCAN1 receive ISR

INT_HCAN1_RM1 checks HCAN1_IRR_W, then HCAN1_RXPR1_W mailbox-pending bits. The examined branches select HCAN1_MB30, HCAN1_MB29, or HCAN1_MB27, acknowledge the selected RXPR1 bit, and copy eight bytes using sub_B57D8 into a local stack buffer. The MB29 branch calls sub_B437E; the MB30/MB27 path calls sub_B5392. No direct write to FFFF8000+ or FFFF82E3 occurs in the ISR sequence.

### 10.3 CAN-specific reassembly and fixed-buffer route

sub_B437E is passed the stack frame in R4, establishes GBR=FFFF3B88, checks the local CAN status byte at FFFF3B9D and the frame-length byte, then classifies the frame by its leading nibble. Its fragment path copies bytes into the CAN-local area beginning at FFFF3B88+0x1C and updates the CAN-local progress/length fields at FFFF3B8A and FFFF3B8C. Completion handling uses the separate FFFF3DD0 frame area and task/status state in the FFFF3Bxx / FFFF3Dxx structures.

sub_B5392 is the other receive-frame helper. It validates its local status/length/header conditions, obtains its destination from the ROM pointer table at 0x163A8 (FFFF3DBC), and copies seven bytes from the supplied stack frame into FFFF3DBC..FFFF3DC2. Its second direct caller, sub_BC578, first copies an eight-byte working frame from FFFF2CAC+0x2E into a local stack buffer and then calls sub_B5392; this is a separate internal working-state source, not evidence of a Path-B FFFF8000 ingress.

sub_B4E4E moves/reorders bytes between the FFFF3BA4 ring/staging data and the separate FFFF3DD0-side working area. The reviewed copies remain inside the CAN-specific FFFF3Bxx / FFFF3Dxx structures.

### 10.4 Dynamic-dispatch limitation

The CAN-side control worker at loc_B4C44 uses an indexed ROM callback table and calls a selected function pointer through jsr @r6 (0xB4CB0–0xB4CB8). The inspected handlers and their data copies are CAN-local, but the complete callback table and every possible indirect target have not been exhaustively closed. Accordingly, this result is a bounded negative for the direct HCAN1 receive/reassembly path, not proof that no indirect callback or alternate runtime context can ever reach Path-B state.

The inspected HCAN1 code region contains no direct literal reference to FFFF8000 or FFFF82E3. No accepted CAN frame, direct CAN-to-Path-B copy, E3 write, or E3 gate transition caused by CAN is demonstrated.

### 10.5 Controlling E3-gate correction

This report's older E3 conclusions in Sections 7–9 are superseded by EVIDENCE/EL19A_FFFF8566_WRITER_REACHABILITY_AND_SCI1_INGRESS_GATES_V1_2026-12-31.md and the latest CONTROL/WO90391.md addendum. The correct SCI1 RXI1 parser polarity is:

- The call to sub_2B9A4 at 0x2B86C is reached when FFFF82E3.bit3=0 and FFFF82E3.bit0=0, with the other gates U32[FFFF8220] != 2 and U8[FFFF8212] != 6.
- E3.bit3 is an ISR skip/inhibit bit. sub_2B792 can set it on a nonzero-R4 path; the State-6 0x09 handler sub_2DE1C also has conditional set/clear operations. The earlier statement that no ordinary bit3 setter existed is withdrawn.
- E3.bit0 is cleared in the identified RXI1-entry conditions; no ordinary direct 0-to-1 writer was found in the audited fixed references. Startup zero-fill leaves both bits in the permissive state.
- The State-6 0x80/0x08 full reset is entered when FFFF860D.bit5 is clear and its zero-fill includes E3, restoring the permissive parser-gate values.

Thus the State-5 command-0x34 route is structurally reachable after the traced reset path; that does not prove a packet was accepted or that a destination-specific write occurred. Do not reuse the superseded “both E3 bits must be set” or “no bit3 setter” statements from earlier sections without this correction.


## 11. HCAN1 callback-table selector and handler resolution — 2026-12-31

The follow-on table trace resolves loc_B4C44 as a 24-byte-stride callback lookup from base 0x163C0. Of its 24 possible IDs (0x00..0x17), only IDs 0 and 8 have non-null callback pointers: 0x000B54B8 at 0x163C0 and sub_B86C0 at 0x16480. All other 22 slot pointers are zero.

sub_B49D0 selects source buffers FFFF3BA4 / FFFF3DBC, maps their first byte through the table at 0x165F0, and writes the resulting selector to FFFF3DA9 / FFFF3DAD. For normal low-range bytes 0x00..0x3F, only raw header 0x10 maps to callable selector 0 and raw header 0x27 maps to callable selector 8. The alternate accepted high-bit mapping has only 0xA0 -> selector 0x17; that callback slot is null. The mapped IDs other than 0/8 also have null slots.

Handler 0 (entry 0xB54B8) recognizes FFFF3DA4 codes 0x81, 0xC0, 0x85, 0xFA, and 0xFB; 0x81 writes zero to FFFF3DCE, while the other four write 0x1313. It applies the corresponding 1/2/4/0x40/0x80 mask through sub_B5486 to status word FFFF3DB8, then clears FFFF3DA4. Conservative description: CAN-side event/status-code acknowledgement and flag update; physical meanings remain unassigned.

Handler 8 (sub_B86C0) checks FFFF3F3F.bit5, then on the active path performs protected WDT_RSTCSR access, timer/interrupt register setup, records timer samples at FFFF3E28/FFFF3E2A, sets VBR to IVECT1 and executes TRAPA #0x3E in a loop. Conservative description: watchdog/timer/exception-control reinitialization. It also has direct callers at 0xB7944 and 0xB7A1C, so it is reusable and not unique to the loc_B4C44 table.

The separate optional pointer lookup in sub_B49D0 reads 0x163B8 + 24*ID; all 24 such fields are zero, so that optional dispatch is skipped. The +4 fields in the same records are not the loc_B4C44 callback fields. The ROM list at off_216EC contains loc_B4C44 at entry 6 (0-based), and off_20B24 points at that list; the actual consumer/cadence of this outer list was not closed, so registration is not proof of live execution.

Full enumeration and handler instruction evidence: EVIDENCE/EL19A_HCAN1_CALLBACK_TABLE_INDEX_AND_HANDLER_TRACE_V1_2026-12-31.md. This closes the direct callback-table contents, but not accepted CAN traffic, the outer callback-list consumer, alternate VBR/runtime contexts, or any live ECU behavior. RECORD_ONLY.


## 12. Outer callback-list consumer and interrupt context resolved — 2026-12-31

The former Section 11 caveat that off_216EC's consumer/cadence was unresolved is superseded.

off_20B24 (pointer 0x216EC) is loaded by sub_209A6 at PC 0x20A12. Its loop at PCs 0x20A16–0x20A22 calls all eight table entries in order. The list is actively consumed, not just a registration. sub_209A6 has one direct callsite in the inspected LST, INT_ATU31_IMI3A at PC 0x20854; the alternate vector table entry at 0x201E4 points to INT_ATU31_IMI3A@0x2040C.

sub_209A6 uses GBR=FFFF8596 and tests FFFF8641:
- Entry at 0x209C0/0x209C2 proceeds when bit1 is clear (SH-2 TST sets T when the masked result is zero); an already-set bit1 exits.
- It sets bit1 at 0x209F0 and loops at 0x20D8E–0x20D94 while the bit remains set. The bit's application-level identity is not promoted.
- The first callback group is chosen when bit7 is set: TST #0x80 at 0x209FE followed by BT/S at 0x20A00 branches to the alternate group only when bit7 is clear.
- INT_ATU31_IMI3A sets FFFF8641.bit7 at 0x2045A before calling sub_209A6.
- After the eight callbacks, sub_209A6 clears bit7 at 0x20A44, records timer delta state, and checks bit1 again. The actual ATU interrupt period and all state transitions made by every callback remain unassigned.

The eight-entry off_216EC order is loc_25220, loc_2525C, message_timer_tick, loc_AF47A, loc_534A8, loc_BC59A, loc_B4C44, loc_B85C2. Thus loc_B4C44 is callback 6 (zero-based), reached from the ATU31_IMI3A callback group, not from a dedicated CAN RX interrupt. Its per-channel status gate and selector then choose only entry 0xB54B8 or sub_B86C0 as previously traced.

Full callback-table and outer-dispatch report: EVIDENCE/EL19A_HCAN1_CALLBACK_TABLE_INDEX_AND_HANDLER_TRACE_V1_2026-12-31.md. Static dispatch reachability is now established; accepted CAN frame, actual handler execution, interrupt cadence, and any CAN-to-Path-B/E3 effect remain unobserved. RECORD_ONLY.


## 13. HCAN1 frame-byte provenance, parser table, and callback-gate polarity — 2026-12-31

The follow-on receive-buffer trace now closes the source-byte path into the selector lookup. INT_HCAN1_RM1 copies eight mailbox bytes to a stack frame; its separate mailbox-byte-5 low-nibble check must equal 8 before the receive helpers accept the frame.

- Mailbox 30/27 call sub_B5392. The first data byte must be 0x01..0x07; the helper skips it and copies data bytes 1..7 unchanged into FFFF3DBC..FFFF3DC2. Thus FFFF3DBC[0] is the second byte of the received mailbox payload and is not constrained by the first-byte 1..7 check. sub_BC578 is also an internal caller that builds a working frame from FFFF2CAC+0x2E.
- Mailbox 29 calls sub_B437E. Its simple form likewise copies data bytes 1..7 unchanged to FFFF3BA4..FFFF3BAA, making mailbox byte 1 the first lookup byte. Its segmented start form is different: byte 0 is a transport/control value in the 0x10 class, byte 1 participates in length/control derivation, and the first copied application payload byte begins at mailbox byte 2. Continuation/final fragment handling appends the remaining payload into the same CAN-local assembly area. The selector byte is the first assembled application-data byte, not the transport-control byte.
- sub_B49D0 maps the first source-buffer byte through 0x165F0: 0x10 -> ID 0 and 0x27 -> ID 8. It stores the ID at FFFF3DA9 or FFFF3DAD according to channel.

Three separate 24-byte-stride fields must remain distinct: 0x163B8+24*ID is the all-null optional pointer; 0x163BC+24*ID is the per-ID parser entry (ID 0 -> 0xB5428; ID 8 -> 0xB7AA6); 0x163C0+24*ID is the later loc_B4C44 callback pointer (ID 0 -> 0xB54B8; ID 8 -> sub_B86C0). The earlier all-null finding referred only to the optional field at 0x163B8, not the parser table at 0x163BC.

There are two distinct status gates around this processing. Bit 6 set on FFFF3DAC / FFFF3DA8 permits the buffer parser sub_B49D0 to run; the code clears bit 6 as it consumes that pending parse. Separately, loc_B4C44's initial per-channel callback loop tests bit 2 at PC 0xB4C6C: TST #4 followed by BT skips when bit 2 is clear. Bit 2 set is the callback-pending condition; the routine clears bit 2 before reading the selector and dispatching through 0x163C0+24*ID. This loop runs before the function's subsequent bit-6 selector-parse pass and corrects the earlier Section 2 description of bit-2 polarity.

The receive-copy operations do not exclude 0x10 or 0x27 in the application selector position. This establishes static frame-to-buffer-to-selector/table reachability conditional on the mailbox format and status gates. It does not establish that either value appeared on the vehicle CAN bus, that a frame was accepted in a live session, that either callback executed, or that this route writes Path-B state / FFFF82E3. See the detailed instruction-level Section 11 in EVIDENCE/EL19A_HCAN1_CALLBACK_TABLE_INDEX_AND_HANDLER_TRACE_V1_2026-12-31.md. RECORD_ONLY.


Producer-side qualification: sub_B5392 sets FFFF3DAC.bit6 directly after its successful mailbox-30/27 copy (0xB53FA–0xB53FE). The mailbox-29 simple path calls sub_B5356, which sets FFFF3DA8.bit6 (0xB5374–0xB5378). The mailbox-29 0x10-class segmented-start path only stages its first payload fragment and fragment state in the inspected branch; it does not take the simple-path sub_B5356 call at that point. The exact completion-to-parse-pending handoff for segmented packets remains open. Do not assume a start fragment alone raises bit6.


## 14. HCAN1 callback-pending bit-2 producer closure — 2026-12-31

The positive per-channel bit-2 writer is sub_B52CE. It ORs 0x04 into FFFF3DA8+4*channel only when FFFF3DB4+channel is zero and R5 is zero. It has two upstream entry families:

1. Parser/status route through sub_B512A. If channel bit1 is clear, sub_B512A takes loc_B52BA, explicitly sets R5=0, and calls sub_B52CE with the channel index in R4. The parser's original R5 is therefore not decisive on that branch.
2. A direct route through sub_B4E30. This routine saves its input R4 as R5 and checks FFFF3DB9.bit2; if that latch is set it clears it and returns, otherwise it calls sub_B52CE with channel index 0. Its five direct callers provide R4 values 3, 3, 2, 5, and 0; only the zero-argument case can satisfy the setter's R5==0 condition.

The zero-argument sub_B4E30 caller is the HCAN1 SLE1 path. INT_HCAN1_SLE1 calls sub_B48AC when the TX acknowledgement bit is set. sub_B48AC routes FFFF3B9D values 0x30 or 0x50 to sub_B4E30(0). If FFFF3DB9.bit2 is clear and FFFF3DB4 is zero, it can set FFFF3DA8.bit2 without requiring channel-0 bit1 to be clear. This is conditional static capability, not an observed hardware event.

Parser-state example: raw selector byte 0x3E maps to parser ID 0x0E; its parser sub_B5524 accepts one-byte payload 0x02, calls sub_B4982 to clear channel bit1, then reaches sub_B512A. If the companion byte remains zero, bit2 can be raised. ID 0x0E's final callback slot is null, so this is a state-preparation route rather than a final callback. A subsequent valid ID-0 message can stage one of {0x81,0xC0,0x85,0xFA,0xFB} in FFFF3DA4 and raise bit2, allowing the later callback table to select 0xB54B8. This multi-message sequence is static only.

For ID 8, sub_B7AA6 dispatches to sub_B7890 or the special FA/FB handler. Its qualified normal 0x81 path calls sub_B86C0 directly at 0xB7944 before reaching sub_B512A; selected special paths can also call it directly, while error paths write a nonzero companion status and block the bit-2 set. ID 8 additionally has the final callback pointer sub_B86C0 at 0x163C0+24*8. The direct parser call and final callback call are distinct routes.

The bit-2 callback loop in loc_B4C44 runs before the following bit-6 parser pass. A pending ID 0x0E slot may therefore be consumed as a null pointer; a later ID 0/8 parse and subsequent pass are needed for the final callback route. No live packet, SLE1 acknowledgement, or final callback execution is demonstrated. Full instruction trace is in the HCAN1 callback report Section 12. RECORD_ONLY.


## 2027-01-02 — Correct dispatcher owner for loc_2C634

The preceding §9.2 bullet incorrectly attributes the direct `0x08` branch to `sub_2C2C0`. The branch at `0x2C296..0x2C29A` is inside the State-5 selector dispatcher `sub_2C220`, not inside `sub_2C2C0`. `sub_2C220` is called from outer State 5 at `0x2B6F8`; outer State 6 separately calls `sub_2C2C0` at `0x2B718`.

`loc_2C634` has one direct branch-in at `0x2C29A`, calls `sub_2C74E` at `0x2C6CC`, and that poller tail calls `sub_2C574` at `0x2C90E` for selector `0x34`. Thus the `0x2C90E` call is a State-5 descendant, not a State-6 poller. See `EVIDENCE/EL19A_SUB2C574_SECOND_CALLSITE_STATE5_TAIL_RECONCILIATION_V5_2027-01-02.md`.

All claims in this older report about the temporary SCI1 RE/RIE window, checksum validation, and E3 non-writes are retained subject to this caller correction. RECORD_ONLY.