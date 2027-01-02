# Path-B FFFF8220 phase-1/phase-3 producer reconciliation — V1

**Date:** 2026-12-31  
**Target:** stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned annotated listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Evidence basis:** Stage-16 annotated LST plus corrected `WO65803_ram_byte_bit_xref_corrected.tsv`; read-only.

## 1. Executive result

The producer of the Path-B receive phase values `U32[FFFF8220] == 1` and `== 3` is now statically identified: **`sub_2BEAC`**.

- It is called by the main Path-B wrapper `loc_2B380` at `0x2B39E`, before that wrapper rereads `U32[FFFF8220]` and chooses `sub_3188C` for phase 2 or `sub_2B4A4` for other phases.
- It is also called by the periodic service path `sub_31070` at `0x31274`, immediately before calls to `sub_2B414` and `sub_2B4A4`.
- In `sub_2BEAC`, the actual phase stores are `mov.l` instructions at `0x2BF36`, `0x2BF74`, and `0x2BF92`. `0x2BF74` writes either 0 or 3 according to the preceding branch.
- The receive parser consumes the values: in `sub_2B9A4`, its header-state logic compares the dword with 3 and 1 at `0x2BA9A–0x2BAA6`. For either value, an accepted command byte including `0x34` selects a two-byte header length, after which the receiver advances to the body at `FFFF8005+index`.

Thus the former question 'who produces phase 1/3?' is **CLOSED at the static producer level**. What remains unproven is whether the prerequisite state and port conditions occur in an ordinary running ECU session, and whether a corresponding accepted `0x34` message reaches the later copy handler.

## 2. Full-width writer inventory

The corrected effective-address cross-reference identifies four full-width stores whose effective destination is `FFFF8220`: three in `sub_2BEAC` and one reset store in `sub_33E90`.

| PC | Routine | Value / effect |
|---:|---|---|
| `0x2BF36` | `sub_2BEAC` | `U32[FFFF8220] := 1` (conditional counter 2–3 branch) |
| `0x2BF74` | `sub_2BEAC` | `U32[FFFF8220] := 0` for counter 4–6, or `:= 3` for counter 7–8 |
| `0x2BF92` | `sub_2BEAC` | `U32[FFFF8220] := 1` for counter `0x30–0x34` |
| `0x33EC4` | `sub_33E90` | `U32[FFFF8220] := 0`; R2 is explicitly initialized to zero at `0x33E98` |

`sub_33E90` also writes `U32[FFFF8224] := 0` at `0x33ECA`. It is invoked from the phase-2 handling routine `sub_3188C` at `0x318B6`, subject to that routine's `FFFF846x` state checks. This is a reinitialization/phase-reset route, not the source of phase 1 or 3.

Do not conflate these with the separate byte-width RMW operations targeting `U8[FFFF8220]` in `sub_3458`, `sub_36A6`, `sub_3D1E`, and `sub_3DA6`. Those operations manipulate bits in the first byte at the same base address; they are not the `mov.l` phase-value stores above. The SH7058 target is big-endian, so `U8[FFFF8220]` is the most-significant byte of the longword. Keep the byte-field and full-width phase accesses distinct in future xref joins.

## 3. `sub_2BEAC` phase-generation state machine

`sub_2BEAC` establishes `GBR=FFFF8220` at `0x2BEB0`. It first reads `U32[FFFF8224]` and uses that separate word as its progression state. The phase-generation table is reached only when the progression state is 2 and the relevant port-I/O condition permits the counter path.

### 3.1 Progression into state 2

- When `U32[FFFF8224] == 0`, the routine examines the word at `PCIOR_W+4` (`FFFFF73E`) and tests mask `0x0002`. Its set path performs the SCI1 SCR operation at `0x2BECA–0x2BED2` and advances `U32[FFFF8224]` to 1.
- When `U32[FFFF8224] == 1`, the routine tests `FFFF82E0.bit6` at `0x2BEDA–0x2BEDE`. If set, it clears that bit at `0x2BEE8–0x2BEEA`, writes the associated setup/status bytes, clears the progression counter byte `FFFF82E5` at `0x2BEFA`, and advances `U32[FFFF8224]` to 2.
- When the routine is in its state-2 branch, it reads `U8[FFFF82E5]` and checks the port condition at `FFFFF73E.bit1`. With bit1 clear, the counter is compared against the phase bands below.

### 3.2 Counter-to-phase mapping

| `U8[FFFF82E5]` band | Target action | Resulting `U32[FFFF8220]` |
|---|---|---:|
| `2–3` | At `0x2BF28`, test bit 2 of ROM byte `ROM[0x8405]`; if clear, `0x2BF36` stores 1. | `1` (conditional code branch) |
| `4–6` | `0x2BF5E` loads zero and `0x2BF74` commits it. | `0` |
| `7–8` | `0x2BF72` loads 3 and `0x2BF74` commits it. | `3` |
| `0x30–0x34` | `0x2BF8E` loads 1 and `0x2BF92` commits it; `U32[FFFF8224]` is also set to 5 at `0x2BF96`. | `1` |

For the pinned f501 image, the ROM byte at `0x8405` is `0x0C`, whose bit 2 is set. Therefore the special phase-1 store at `0x2BF36` is not taken for the 2–3 band in this build; that branch follows the alternate SCI configuration path at `0x2BF38`. The separate `0x30–0x34` band still provides the actual phase-1 store at `0x2BF92`.

When the routine remains in the state-2 branch and the port bit is clear, the counter increment is performed at `0x2BFF6`. The increment is conditional on `R1==2` and `(U16[FFFFF73E] & 0x0002) == 0`; it is not an unconditional timebase or a measured millisecond counter. Retain `FFFF82E5` as a protocol/setup progression counter candidate, with cadence and external pin meaning unassigned.

### 3.3 Main and periodic callers

**Main wrapper:** `loc_2B380` sets the CPU interrupt mask to level 7, calls `sub_2BEAC` at `0x2B39E`, then calls `sub_2B414` at `0x2B3A2`. It subsequently reads `U32[FFFF8220]` at `0x2B3E0`: value 2 branches to `sub_3188C`; otherwise it enters `sub_2B4A4` at `0x2B3F0`. Thus the phase producer runs before the dispatcher's phase decision in this wrapper.

**Periodic service wrapper:** `sub_31070` reaches its periodic path only when `U32[FFFF8440] == 5` and `FFFF82E0.bit1` is clear (`0x31134–0x3113E`). Its local byte counter at `FFFF82F0` is compared against 10; when the threshold is reached, the routine resets the counter and invokes `sub_2BEAC` at `0x31274`, followed by `sub_2B414` and `sub_2B4A4` at `0x31280`. This is a second, separately gated opportunity to update the same phase state.

## 4. Receive-parser consumer — phase 1/3 is used for the `0x34` header

`INT_SCI1_RXI1` continues to require the established gates: `U32[FFFF8220] != 2`, `U8[FFFF8212] != 6`, and `FFFF82E3.bit3/bit0` both clear.

Inside `sub_2B9A4`, the first header byte is staged at `FFFF8003+index`. When the parser reaches the two-byte-header decision, it reads `U32[FFFF8220]` at `0x2BA9A` and accepts either 3 (`0x2BA9C`) or 1 (`0x2BAA4`) for the extended command-header path. The command selector comparison includes `0x34` at `0x2BAAE`. The accepted header length is set to 2 at `0x2BAC2–0x2BAC6`; after that, the body parser uses `FFFF8005+index`.

This closes the static relation:

`sub_2BEAC` phase producer → `U32[FFFF8220] = 1 or 3` → `sub_2B9A4` accepts the extended `0x34` header → state-2 body staging at `FFFF8005+index` → poller selector check → `sub_2C574`.

It does not establish that an accepted serial frame was received, that the counter reached one of the necessary bands on a live ECU, or that the destination-copy operation ran.

## 5. Remaining prerequisite: `FFFF82E0.bit6`

The phase table is not autonomous: state 2 of the `FFFF8224` progression requires `FFFF82E0.bit6` to be set while `U32[FFFF8224] == 1`. The corrected RAM xref was filtered for all direct store spans covering `FFFF82E0`; the resulting bounded inventory contains 11 byte-store sites:

- `sub_2B4A4` stores at `0x2B560`, `0x2B5A4`, and `0x2B64E`: these clear bit5 or set bit4, preserving bit6.
- `sub_2B88A` stores at `0x2B89E` and `0x2B8E6`: these set or clear bit7, preserving bit6.
- `sub_2B9A4` stores at `0x2B9D6`, `0x2B9F0`, `0x2B9F6`, and `0x2BB5E`: the reviewed masks change bits4, 3, or 1 and do not set bit6.
- `sub_2BEAC` at `0x2BEEA` explicitly clears bit6; it is not a setter.
- `sub_2C1E8` at `0x2C202` changes other control bits and does not set bit6.

No ordinary fixed-address 0-to-1 producer for `FFFF82E0.bit6` is established by this bounded direct-store census. This is not a global negative: computed-pointer stores, unjoined copies, alternate ingress contexts, and the generic packet-copy helper remain separate possible routes. In particular, `sub_2BDA6` is a packet-supplied-destination writer and cannot be counted as a normal bit6 producer without an actual accepted packet targeting this byte.

**Updated next discriminator:** identify whether a non-serial/alternate control path sets `FFFF82E0.bit6` and permits `U32[FFFF8224]` to advance from 1 to 2. Do not resume broad `FFFF8220` store searching; its phase-1/phase-3 full-width producers are now identified.

## 6. Disposition

- **CLOSED — static phase-1/phase-3 producers:** `sub_2BEAC` at `0x2BF36`, `0x2BF74`, and `0x2BF92`, with counter and state gates recorded above.
- **CLOSED — static receive consumer:** `sub_2B9A4` compares the same longword with 1 and 3 and routes selector `0x34` through its two-byte-header phase.
- **CLOSED — main wrapper ordering:** `loc_2B380` calls `sub_2BEAC` before testing `U32[FFFF8220]` for phase 2 / normal dispatch.
- **OPEN — activation prerequisite:** no ordinary direct 0-to-1 writer for `FFFF82E0.bit6` is identified in the bounded direct-store inventory; alternate or computed paths are not excluded.
- **OPEN — runtime transaction:** no accepted SCI1 packet, target-specific destination copy, valid RAM flash-kernel contents, complete `FFFF85FC` handler pointer, or dynamic `0x4B34` invocation is observed.

**Disposition:** RECORD_ONLY. Keep WO90391 OPEN/P1. No ROM, calibration, XML/XDF, A2L, LST, workbook, scanner, tooling, live ECU or hardware state was changed.

## 2027-01-02 V14 corrective addendum — include E0.bit5 effect in E5=4..6 and pin the low ROM gate

The table and ROM-constant polarity in this report are confirmed by the complete pinned listing window `0x2BF24–0x2BF96` and the SH-2 TST/BF semantics. One consequential side effect not represented in the earlier phase-only table is now recorded:

- For E5=`4..6`, `0x2BF5A` executes `OR.B #0x20,@(R0,GBR)` with GBR=`FFFF8220` and R0=`0xC0`; this sets `FFFF82E0.bit5`. The delay-slot load at `0x2BF5E` supplies phase zero, committed at `0x2BF74`. This branch can therefore satisfy the separate outer-State-0→State-1 E0.bit5 gate even though the phase remains zero.
- For E5=`2..3`, `ROM[0x8405].bit2 CLEAR` is required for the inline phase1/E0.bit5 path at `0x2BF30/0x2BF36`. Stock byte `0x0C` has bit2 set, so `BF loc_2BF38` is taken to the alternate SCI setup/E3.bit0 setter; no phase1 or E0.bit5 is produced by that low-band arm on stock f501.
- E5=`7..8` sets E0.bit5 and phase3; E5=`0x30..0x34` sets E0.bit5 and phase1/progression5. All require progression2 and PCDR_W.bit1 SET.

The rest of the original phase-value table is unchanged. RECORD_ONLY; no runtime state or branch is observed.
