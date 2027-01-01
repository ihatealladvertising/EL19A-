# EL19A A/F state: internal commit boundary and external RAM-copy capability — V1

**Date:** 2026-12-31  
**Disposition:** Additive target-evidence reconciliation; RECORD_ONLY.  
**Target:** Stock VERSA `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned annotated LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## 1. Executive result

This note joins the current internal A/F state-commit boundary with the separately proven Path-B serial command-`0x34` packet-copy capability.

- The typed LTFT factor is `U16[FFFF1C82]`; its only currently established ordinary-code writer is the `0x6400` neutral initialization at `sub_51E48@0x51E84`. Its downstream consumption is established; an ordinary adaptive update/commit to this word remains unlocated.
- The earlier `sub_915A4` adaptive-LTFT designation is withdrawn as an established target fact. Its traced caller `sub_90EA4` uses it in a `FFFF97xx` status/qualification working area. The post-call store at `0x910EE` resolves to `FFFF337A`, not `FFFF1C82`.
- Independently, `sub_2C574 → sub_2BD74 → sub_2BDA6` is a verified conditional packet-directed RAM-copy path. The destination is supplied by the received packet and the local copy helper has no destination-region check. In principle, an accepted packet can write `FFFF1C82` (two or more bytes) or `FFFF860D` (one or more bytes). No accepted packet or actual write to either destination has been observed.
- `FFFF860D.bit3` is initialized clear by the power-on RAM fill. The known normal bit-composition routines preserve bit 3. The command-`0x34` route is now a concrete *potential external/service writer* to the byte, but the actual packet, authorization and runtime write remain unproven.

Do not conflate the generic service-copy capability with an adaptive fuel-trim algorithm, ordinary engine-runtime learning, or proof of a received diagnostic command.

## 2. LTFT internal commit boundary

### 2.1 Typed state, initialization and consumer

The RAM declaration identifies one typed UWORD at `FFFF1C82`. `sub_51E48` establishes `R7=FFFF1C6C`, forms neutral `0x6400`, and stores it at `[R7+0x16]` at PC `0x51E84`, which resolves to `FFFF1C82`. The same routine seeds `FFFF1C6C) at `0x51E88`. Its setup caller is `loc_28C5A) via `sub_24F42) at `0x290BA`.

The consumer `sub_706B6` reads the STFT factor at `FFFF1C6C` and LTFT factor at `FFFF1C82`, then combines them around the `0x6400` neutral baseline in the fuel-related correction path. This establishes the field's functional consumption, not a live adaptation writer.

### 2.2 Rejected adaptive-writer candidates

- `sub_915A4` has one direct caller, `sub_90EA4`, in the `loc_70C4C) status/qualification branch. Its inspected outputs use caller-supplied `FFFF97xx` working pointers, including the `FFFF9728 → FFFF976C` comparator-state copy/echo.
- `sub_90EA4` explicitly reloads `R8=FFFF3370` at `0x90F6C`. Therefore `mov.w r0,@(0x0A,r8)` at `0x910EE` writes `FFFF337A`. It is not a store to `FFFF1C82` or `FFFF1C84`; `FFFF337A/B` remain untyped.
- The V6 literal-base/computed-offset audit covered 94 direct pointer-load sites resolving to `FFFF1C78`. Its non-LTFT stores and the indexed candidate with minimum offset `+0x0E` do not resolve to `FFFF1C82). Callback/arbitrary-pointer stores were not globally excluded.

**Disposition:** `FFFF1C82` remains typed, neutral-initialized and consumed. The adaptive persistent commit is not located. Do not restore `sub_915A4 = adaptive LTFT updater` as an established target fact; equally, do not conclude that no adaptation exists.

## 3. Conditional command-0x34 generic RAM-copy capability

The separately traced Path-B SCI1 service path establishes the following packet layout and copy behavior:

| Buffer field | Meaning |
|---|---|
| `FFFF8003` | Command selector; `0x34` selects the copy handler |
| `FFFF8004` | Second header byte; not checked by this handler |
| `FFFF8005..FFFF8008` | Big-endian U32 destination pointer |
| `FFFF8009` | UBYTE copy count |
| `FFFF800A..` | Payload bytes |

At `sub_2C574@0x2C57C`, the delay slot at `0x2C57E` supplies `R4=0` to `sub_2BD74`. That helper therefore assembles the U32 destination from `FFFF8005..FFFF8008) with no additional pointer-field offset.

The caller reads the count from `FFFF8009` and invokes `sub_2BDA6` with source offset `5` from `FFFF8005`, making the payload source `FFFF800A`. `sub_2BDA6` byte-copies payload to the supplied destination. Its local source-index guard prevents an 8-bit wrap of `5+count`, giving a maximum non-wrapping count of 250 bytes. The helper does not perform a destination-region/range check. The handler then performs a destination readback comparison.

Consequences of the *static capability only*:

- A packet that supplies destination `FFFF860D` and count ≥1 can write that byte, including bit 3.
- A packet that supplies destination `FFFF1C82` and count ≥2 can write the typed LTFT UWORD.
- This route is not evidence of a normal adaptive trim calculation. It is a generic command/service memory-copy capability.

### 3.1 Runtime and authorization limits

The receive path is conditional. The ISR/parser has state and status gates; the serial receiver enable is temporary and command-path dependent. The state-5 `0x34` handler is distinct from the state-6 `0x80/0x08` reinitialization branch. The path analysis resolves the packet fields and lack of a local destination whitelist, but does not prove global authorization, an accepted session, any actual packet contents, or an executed write targeting `FFFF860D` or `FFFF1C82`.

Do not describe this as unrestricted operational access or a proven flash/programming path. It is a verified potential RAM-copy sink whose runtime reachability and transaction content remain open.

## 4. FFFF860D.bit3: source and mutation classes

### 4.1 Power-on initialization

In `sub_275C`, the loop-body store at `0x27F2` writes U32 `0x0000264C` through base `FFFF8500` at four-byte strides. At loop index `0x43`, the effective destination is `FFFF860C`, yielding bytes:

`FFFF860C..FFFF860F = 00 00 26 4C`.

Thus `FFFF860D=0x00` at this initialization point and bit 3 starts clear. This is a whole-longword initialization, not a bit-specific runtime setter.

### 4.2 Known normal software updates and mirror

- The periodic snapshot at `0x20FD4–0x20FE0` reads `FFFF860D/E` and copies them to `FFFF860B/C`. `FFFF860B.bit3` is therefore a snapshot of the source bit at this boundary.
- `sub_B119A` reconstructs bits 0, 1, 2 and 4 of `FFFF860D` from status-record inputs and preserves bit 3.
- `sub_B12A6` updates bit 6 and preserves bit 3.
- `sub_24740` is a separate bit-5 RMW producer. Do not conflate bit 5 with bit 3.

These paths do not establish a normal software setter for bit 3.

### 4.3 Conditional reinitialization clear

The state-6 selector `0x80` / second-byte `0x08` handler reaches `loc_2C634). It tests `FFFF860D.bit5). When bit 5 is set, the extended path zero-fills `FFFF8478..FFFFB613` and `FFFF1000..FFFF3B85`; the first interval contains `FFFF860D` and can clear bit 3. When bit 5 is clear, it takes the short response path instead.

This is a conditional bulk-clear effect, not a source that can set bit 3.

### 4.4 Current disposition

The best supported model is:
1. power-on seed: bit 3 clear;
2. ordinary identified composition/snapshot paths: preserve/copy the bit;
3. conditional reinitialization: can clear it;
4. packet-directed command-`0x34` service copy: can potentially set or clear it if an accepted message supplies `FFFF860D` as the destination.

No actual external write instance is observed. The semantic meaning of the bit remains unresolved. The A/F consumer behavior does not independently establish that it is a closed-loop flag or a coolant threshold.

## 5. Next bounded discriminator

Do not repeat the direct xref/offset census, the 94-site `FFFF1C78` audit, or the `FFFF860D` reader enumeration.

The next useful discriminator is the *runtime authorization/acceptance boundary* for the Path-B state-5 command-`0x34` copy path: determine whether the state/session gates can accept a packet with destination `FFFF860D` or `FFFF1C82`, or whether an upstream caller constrains the destination outside the local copy helper. Until that is resolved, both writes remain conditional capability only. The LTFT adaptive algorithm/ordinary commit remains unlocated independently of this service path.

**Change boundary:** RECORD_ONLY. No ROM, LST, A2L, calibration payload, XML/XDF, tuning values, live ECU state, hardware, or tooling were changed or tested.


## Addendum — state-5 dispatch and checksum boundary

The separate state-machine follow-up is recorded in `EL19A_COMMAND34_STATE5_DISPATCH_AND_CHECKSUM_BOUNDARY_V1_2026-12-31.md`.

The command-`0x34` copy sink is reached only through the conditional `FFFF821C` state machine. The observed state-5 route is: `FFFF821C==3` plus nonzero `FFFF8220` → `sub_2C220` → test of `U8[FFFF8003]` → `sub_2C574` when the selector is `0x34`. `FFFF821C) and `FFFF8220) are separate fields.

An earlier `sub_2BD18` helper performs a segmented additive checksum using lengths at `FFFF8105..FFFF8107`, ranges starting at `FFFF8000`, `FFFF8003), and `FFFF8005`, and comparison byte `FFFF8104`. This establishes a framing/integrity check in the state transition; it is not a keyed authorization mechanism, and the exact successful-checksum-to-specific-command-0x34-packet sequence is not observed.

Correction to avoid a false second-byte gate: `sub_31070` compares the header against `0x34` and `0x83`, but these comparisons choose an initialization/fill branch and then rejoin; they do not gate authorization to the state-5 copy handler. The main `sub_2C220) route to `sub_2C574` dispatches on `FFFF8003==0x34` without checking `FFFF8004==0x83`.

Therefore the conditional packet-directed write capability to `FFFF1C82` / `FFFF860D` stands, but no actual accepted destination write, keyed authorization, adaptive LTFT update, or normal runtime bit-3 setter has been demonstrated.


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
