# EL19A Path-B SCI1 ingress and command-0x34 staging — V2

**Date:** 2026-12-31  
**Work order:** WO90391 (OPEN, P1)  
**Disposition:** Static path/caller closure advanced; authorization and flash handoff remain open. RECORD_ONLY.  
**Target:** stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Annotated listing SHA-256 pinned by WO90391:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Library instruction source used:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_WO64683_64684_CHECKPOINT_2026-11-11.lst`.

## 1. Executive result

The Path-B SCI1 route contains a real, conditional receive parser and a state-5 command-`0x34` handler that performs a packet-directed byte copy with readback verification. The packet layout and destination-field offset are now resolved. The local copy helper has no explicit destination-region/range check; the global session/authorization boundary remains unresolved.

This materially narrows the earlier negative finding: a generic RAM-copy/staging candidate exists. It is **not** proof of a valid flash micro-ROM image, a valid TRAPA handler, a successful write to the named staging addresses, or a call to flash primitive `0x4B34`.

## 2. Path-B reset and SCI1 interrupt eligibility

### 2.1 Vector base and startup mask

- `alt_Poweron_Reset` at `0x21A9C` sets `VBR=0x20004` and jumps to `INT_TRAPA62` at `0x25004`.
- Under that VBR, `0x20334` (SCI1 ERI1) and `0x20338` (SCI1 RXI1) both point to `INT_SCI1_RXI1` at `0x2B82C`. SCI1 TXI1 and TEI1 have separate vectors at `0x2033C` and `0x20340`.
- `INT_TRAPA62` masks maskable interrupts at `0x2503C`, waits on the startup status loop beginning `0x25044`, then clears the SR interrupt-mask nibble at `0x25094`. That unmasks CPU-level interrupts after startup; it does not itself set SCI1 SCR receive-enable bits.
- No unconditional SCI1 `SCR1` `RE/RIE` enable is established in the Path-B reset trampoline/first wait loop. Vector-table presence and global SR unmasking are not equivalent to an enabled SCI1 receiver.

### 2.2 First explicit SCI1 receive enable is conditional and temporary

The state-6 dispatcher `sub_2C2C0` checks selector byte `U8[FFFF8003]` for `0x80`, then checks `U8[FFFF8004]` for `0x08` before reaching `loc_2C634`.

At `loc_2C634`:
- `0x2C642`: `TST #0x20,r0` on `U8[FFFF860D]`.
- `0x2C644`: `BT loc_2C652`. Because SH-2 TST sets T when the masked bit is zero, the full setup path at `loc_2C652` is taken when `FFFF860D.bit5` is **clear**. When bit 5 is set, execution takes the short `0x80` response path and skips the full setup. This corrects the opposite polarity stated in the V1 note.
- The full setup sets `FFFF82E2.bit7`, writes `FFFFED14 |= 0x0F00` and `FFFFED16 |= 0x00E0`, and sets the CPU SR mask to level 14 (`0xE0`). The exact priority subfield-to-SCI1-vector mapping remains unverified.
- The routine clears SCI1 SCR bits 4 and 6 before the receive helper. In `sub_2C74E`, `0x2C79E–0x2C7A2` reads SCR1 at `FFFFF00A`, ORs `0x50`, and writes it at `0x2C7A2`: this is the first explicit target instruction found that sets SCI1 `RE` (bit 4) and `RIE` (bit 6).
- `0x2C81C` writes SCR1 after ANDing with `0xAF`, clearing `RE/RIE`; `0x2C86E` later clears `TE` (bit 5). The receive enable is therefore temporary within this command-gated service routine, not a persistent reset-time setup.

The state-6 `0x80/0x08` route and the state-5 `0x34` route are distinct dispatch branches. Neither dispatcher directly calls the other.

### 2.3 ISR-side receive eligibility

Both ERI1 and RXI1 vectors enter `INT_SCI1_RXI1`. It calls `sub_2B88A` first, then calls `sub_2B9A4` only when all of these post-error-handler conditions hold:

- `U32[FFFF8220] != 2` (state 2 instead routes to `sub_33D30`);
- `U8[FFFF8212] != 6`;
- `U8[FFFF82E3].bit3 == 0`;
- `U8[FFFF82E3].bit0 == 0).

The last two polarities follow the actual `TST` / `BF` sequence at `0x2B860–0x2B86A): a set bit branches to the skip path. The meanings/producers of these two gate bits remain unresolved. `sub_2B9A4` also derives its parser state from `FFFF82E0` and `FFFF82E2`; the state-6 setup's set of `FFFF82E2.bit7` allows the state byte to select the receive phase rather than taking the fallback path.

## 3. Receive-buffer provenance and one-stream packet assembly

`sub_2B9A4` reads SCI1 RDR1 and stages bytes into different bases according to `U32[FFFF8218]`; `sub_2B8FC` advances the receive index/phase metadata (`FFFF8105..FFFF8109`).

| Parser phase | Destination | Role |
|---|---|---|
| State 0 | `FFFF8000 + U8[FFFF8109]` | Initial prefix/synchronization bytes |
| State 1 | `FFFF8003 + U8[FFFF8109]` | Two-byte command header |
| State 2 | `FFFF8005 + U8[FFFF8109]` | Body: destination pointer, count, payload |
| State 3 | `FFFF8104` | Trailing/state byte; not part of the destination pointer |

For selector `0x34`, the state-1 parser selects a two-byte header phase when `U32[FFFF8220]` is `1` or `3`. After the header phase it resets the index and advances to state 2; state 2 stages the remaining body beginning at `FFFF8005`. Thus a single accepted serial byte stream can populate the command selector and the following body across the parser's phases; this is not a single flat write instruction or a runtime-observed packet capture.

The resulting command-buffer layout used by the state-5 handler is:

| Address | Meaning |
|---|---|
| `FFFF8003` | Command selector; `0x34` selects the copy handler |
| `FFFF8004` | Second header byte; this handler does not compare it |
| `FFFF8005..FFFF8008` | Four-byte big-endian destination address |
| `FFFF8009` | UBYTE copy count |
| `FFFF800A..` | Copy payload |

The state-5 dispatcher `sub_2C220` checks `U8[FFFF8003]`; when it equals `0x34`, it branches to `sub_2C574`. It does **not** test `FFFF8004 == 0x83` in this route. Do not state a required `0x34/0x83` pair unless another caller path independently proves that second-byte condition.

## 4. Command-0x34 destination pointer and copy semantics

At `0x2C57C`, `sub_2C574` calls `sub_2BD74`; the delay-slot instruction at `0x2C57E` is bytes `E4 00`, `MOV #0,R4`. The `IVECT1` symbolic annotation is an immediate-zero alias here, not `0xFF`. Therefore the effective offset passed to `sub_2BD74` is **zero**.

`sub_2BD74` assembles a big-endian U32 from `FFFF8005..FFFF8008`. The caller then:
- reads the UBYTE count from `FFFF8009`;
- calls `sub_2BDA6` with destination pointer in R4, source offset R5=`5`, and count in R6;
- `sub_2BDA6` copies from `FFFF8005 + 5 = FFFF800A` to the supplied destination, byte by byte;
- its local source-index guard rejects an 8-bit wrap of `5 + count`, so the maximum non-wrapping count is 250 bytes;
- it does not perform a destination-address range/region check in this helper;
- `sub_2BDEA` reads the destination back and compares it with the source payload.

The `sub_2C574` handler contains no local destination whitelist before the copy. This is a packet-directed generic memory-copy capability, conditional on the receive/session state. It is not enough to claim unrestricted memory write: global authorization, accepted-session reachability, memory-region behavior, and actual transaction contents remain unproven.

**Target-address implication:** if an accepted packet supplies a destination such as `FFFF1810`, `FFFF1820`, `FFFF83D3`, or `FFFF85FC`, the local copy helper's byte-store sequence does not itself reject that address. A count of at least four can write four sequential bytes to a supplied pointer such as `FFFF85FC`. This establishes a conditional static capability, not proof that any such packet was accepted, that the writes occurred, that a valid micro-ROM/handler was installed, or that the flash routine executed.

## 5. Correct `sub_2B4A4` caller map and dispatcher separation

The direct callsites to `sub_2B4A4` in the pinned listing are:
- `0x2B3F0`, inside the separate prologue/epilogue region beginning at `0x2B380`;
- `0x31280`, inside `sub_31070`.

The prior attribution of the first callsite to `sub_2B306` is incorrect: `sub_2B306` is a separate short bit-clear helper ending with `RTS` at `0x2B31C`; it does not contain the call at `0x2B3F0`. The caller region at `0x2B380` is left as an address-identified entry rather than inventing a function name.

The incoming R4 value at `sub_2B4A4` entry is not used as a caller argument before the function overwrites R4 with its own local pointer at `0x2B65A`. The meaningful R4 resolution for the destination-copy path is instead the separate `0x2C57E` delay-slot value passed to `sub_2BD74`, resolved above as zero.

`sub_2B4A4` dispatches state 5 to `sub_2C220` and state 6 to `sub_2C2C0`. They are separate branches, not one shared command dispatcher. The state-5 command-`0x34` copy handler and state-6 `0x80/0x08` service setup must not be conflated.

## 6. Flash handoff: still not proven

This new static evidence adds a **generic packet-directed memory-copy candidate** to the Path-B picture. It does not close the flash path:

- No direct call edge from `sub_2C574`, `sub_2BDA6`, or `sub_2BDEA` to `0x4B34` is present in the traced path.
- The copy helper does not configure FTDAR or execute the SH7058 flash erase/program sequence.
- No accepted packet with a destination in `FFFF1800..FFFF1848` has been observed.
- No valid micro-ROM bytes at `FFFF1810/FFFF1820` have been established.
- No complete, authorized handler-pointer installation at `FFFF85FC` has been observed, and no dynamic TRAPA-handler-to-`0x4B34` edge is established.
- The normal CAN dispatcher remains separate and rejects the relevant UDS programming SIDs; this SCI1 command path is not proof that CAN SID `0x34` is supported.

Carry forward the bounded negative from WO90382 for the **direct application invocation / dynamic flash handoff**. Narrow its wording: do not interpret it as proof that no generic packet-directed RAM-copy primitive exists.

## 7. Remaining closure items

1. Confirm the exact IPR subfield-to-SCI1 ERI1/RXI1 priority mapping from the SH7058 register definition; the target code writes the priority words but the vector-field association is not yet closed.
2. Trace the producers/authorization meaning of `FFFF860D.bit5`, `FFFF8212`, `FFFF8220`, and `FFFF82E3); establish which session/sequence can reach state 5 and state 6.
3. Establish whether the state-5 copy command is authorized only for a constrained address window elsewhere, or whether the packet pointer remains unconstrained through the full caller path.
4. Determine whether any accepted packet actually targets `FFFF1810/FFFF1820`, `FFFF83D3`, or `FFFF85FC`, and whether the copy is followed by a valid TRAPA handler installation.
5. Continue the bounded search for a producer of `FFFF1800..FFFF1848`, a complete handler pointer at `FFFF85FC`, and a dynamic call to `0x4B34`.

No live ECU transaction or hardware operation was performed. No ROM, calibration, XML/XDF, A2L, LST, workbook, scanner, or tooling was changed. WO90391 remains OPEN.
