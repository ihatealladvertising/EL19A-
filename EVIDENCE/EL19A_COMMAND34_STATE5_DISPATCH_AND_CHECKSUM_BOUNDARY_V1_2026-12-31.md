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
