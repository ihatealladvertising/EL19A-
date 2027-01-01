# EL19A Path-B FFFF82E0.bit6 packet-copy reachability audit V1

**Date:** 2027-01-01  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058-SH705822N / 1 MiB  
**Target SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f9d5f64fd6a  
**Listing:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst  
**Listing SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Disposition:** RECORD_ONLY. No ROM/calibration or tooling changes.

## 1. Question and result

The Path-B phase progression helper `sub_2BEAC` requires `FFFF82E0.bit6 == 1` before it advances `U32[FFFF8224]` from 1 to 2 (test at PC `0x2BEDA`, clear at `0x2BEEA`). The prior corrected direct-store census found 11 explicit byte stores to `FFFF82E0`, none an ordinary 0-to-1 bit6 setter.

The generic packet-copy primitive `sub_2BDA6` is an additional, statically proven *capability* to write that bit: both of its only two callsites supply a packet-derived destination pointer, and the copy helper does not constrain the destination address. A one-byte payload of `0x40` to `FFFF82E0` would set bit6.

This does **not** close the bootstrap question. The two command routes have different phase/state dependencies:
- selector `0x34` is only accepted by the receive parser in phase 1 or 3, so this route is downstream of the unresolved bit6 transition;
- outer selector `0x80`, subcommand `0x19` has a parser header form accepted while the phase field is zero, but its only identified dispatcher is the State-5 `sub_2C220` path. The normal State-5 entry is reached immediately after a frame with selector `0x81`; no independent ordinary entry with a fresh `0x80/0x19` frame is established.

The bit6 producer remains OPEN pending proof that the latter packet can be dispatched before phase advancement, or discovery of a non-serial/alternate-context writer.

## 2. Copy primitive and destination semantics

`sub_2BD74` reconstructs a 32-bit address from four receive-buffer bytes. `sub_2BDA6` copies bytes from the receive buffer to that address:

- Source base is `FFFF8005`.
- `sub_2BDA6` starts its source index at 5, so the payload begins at `FFFF800A`.
- The helper calculates the source end/index and rejects an 8-bit source-index wrap. It does not range-check or whitelist the destination address in R4.
- Stores are byte-at-a-time through the destination pointer, then increment the pointer.
- The later `sub_2BDEA` comparison is a post-copy equality check, not a pre-copy destination authorization guard.

The two callsites in the pinned listing are the only direct `sub_2BDA6` invocations found.

## 3. Route A — selector 0x34

At `sub_2C574`:
- PC `0x2C57E` delay slot sets R4=0 for `sub_2BD74`, making the destination pointer bytes `FFFF8005..FFFF8008`.
- PC `0x2C588` reads the count from `FFFF8009`.
- PCs `0x2C58A–0x2C58E` call `sub_2BDA6` with source index 5 and that count; payload begins at `FFFF800A`.

The State-5 dispatcher `sub_2C220` routes selector `0x34` to `sub_2C574` at `0x2C242–0x2C246`. However, `sub_2B9A4` only selects the two-byte header for selector `0x34` when `U32[FFFF8220]` is 1 or 3 (checks at `0x2BA9A–0x2BAB0)). Therefore the selector-0x34 copy path cannot be the first producer of bit6 in the current phase model: its receive-header prerequisite is downstream of `sub_2BEAC` progressing through the bit6 gate.

## 4. Route B — outer selector 0x80, subcommand 0x19

The receive parser treats selector `0x80` specially at `0x2BA8E–0x2BA96`: it selects a two-byte header directly, before the conditional phase-1/phase-3 checks used for selectors such as `0x34`. Thus the receive-buffer framing for selector `0x80` does not itself require `U32[FFFF8220]` to be 1 or 3.

The State-5 dispatcher branch is:
- outer selector `0x80`: `0x2C27A–0x2C28A`;
- second byte `0x19`: branch to `loc_2CE04` at `0x2C28A`.

At `loc_2CE04`:
- PC `0x2CE0E` captures the byte at `FFFF8005`; it must be 1, 2, or 4 (checks at `0x2CE1E–0x2CE28`);
- `sub_2BD74` is called with R4=1, so it reconstructs the destination from `FFFF8006..FFFF8009`;
- `sub_2BDA6` is called with source index 5 and length 1, 2, or 4, copying from `FFFF800A` to the packet-supplied destination (call at `0x2CE36), without a local destination-region check.

Consequently, a correctly framed and dispatched one-byte `0x80/0x19` operation could target `FFFF82E0) and set bit6 using a payload byte with bit6 set.

**Reachability qualification:** `sub_2C220` has one direct callsite, at `0x2B6F8` inside `sub_2B4A4`. The normal State-5 transition is entered after the state-3 qualification of a frame whose selector at `FFFF8003` is `0x81` (header checks at `0x2B4D8–0x2B500`; state-3 store at `0x2B504`; State-5 selection/call at `0x2B678–0x2B6F8)). The ordinary invocation therefore dispatches the already-buffered `0x81) selector. The parser's ability to buffer a phase-zero `0x80` frame is not, by itself, proof that this separate State-5 dispatcher will be invoked with that frame. An interleaved RX event or alternate entry would need to be demonstrated; neither is established here.

## 5. What this closes and what remains open

**Closed statically**
- `sub_2BDA6` is a packet-directed arbitrary-destination byte-copy primitive with no local destination whitelist.
- It has exactly two direct callsites in the pinned listing.
- The selector-0x34 path's packet layout and phase dependency are explicit.
- The selector-0x80/subcommand-0x19 path's packet layout, accepted 1/2/4-byte lengths, and destination argument are explicit.
- The post-copy comparison helper does not prevent the initial copy.

**Still open**
- No accepted `0x80/0x19` packet is observed.
- No invocation of `loc_2CE04` with a fresh phase-zero `0x80/0x19` buffer is established.
- No store setting `FFFF82E0.bit6` is observed dynamically.
- No normal, independent State-5 entry with selector `0x80/0x19` has been identified.
- No successful Path-B session, micro-ROM staging, `FFFF85FC` handler installation, or dynamic flash handoff is inferred.

## 6. Next discriminator

Trace whether a fresh selector-`0x80` frame can replace the initial `0x81` buffer before the sole `sub_2C220` call, including the exact SCI1 interrupt-preemption window and any alternate State-5 entry. If not, close the selector-`0x80/0x19` bootstrap candidate as a dispatcher capability without a demonstrated pre-phase caller, then move to non-serial/computed-pointer writers and other contexts capable of setting `FFFF82E0.bit6`.

Preserve the existing 11-site direct-store census; do not repeat it. No hardware action or live ECU transaction was performed.
