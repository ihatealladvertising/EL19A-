# EL19A Path-B first-seed reconciliation V4 — phase-zero 0x80/0x19 packet copy

**Date:** 2027-01-01  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058-SH705822N / 1 MiB  
**Target SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f9d5f64fd6a  
**Listing:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst  
**Listing SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Companion:** [V3 SCI1 framing-error ISR first-seed analysis](EL19A_PATH_B_FFFF82E0_BIT6_FIRST_SEED_SCI1_ERROR_LATCH_V3_2027-01-01.md)  
**Disposition:** RECORD_ONLY. No ROM/calibration or tooling changes.

## 1. Executive result

This V4 adds a second packet-directed first-seed-capable route to the V3 SCI1 framing-error latch. It also corrects a source-offset error in the immediately preceding work-order addendum.

The State-5 outer selector `0x80`, subcommand `0x19` path is conditionally reachable in phase zero through the corrected State-4 → State-3 → State-5 route. It accepts a one-byte copy length, takes a packet-supplied destination, and calls `sub_2BDA6` with source offset 5. Because the source base is `FFFF8005`, source offset 5 means payload begins at **`FFFF800A`**, not at `FFFF8005`.

A concrete, one-byte static candidate to set E0.bit6 is:
- `FFFF8003 = 0x80` — outer selector;
- `FFFF8004 = 0x19` — subcommand;
- `FFFF8005 = 0x01` — requested copy length;
- `FFFF8006..FFFF8009 = FF FF 82 E0` — big-endian destination `FFFF82E0`;
- `FFFF800A = 0x40` — one-byte payload.

If this frame is parsed and dispatched through the described State-5 branch, `sub_2BDA6` writes `0x40` to `FFFF82E0), setting bit6 without requiring the SCI1 FER gate. This is a static packet layout/copy capability only: no matching packet, live copy, or E0.bit6 transition has been observed.

The V3 ISR result remains independently valid: `sub_2B88A:0x2B8B8` conditionally sets E0.bit6 on an SCI1 framing-error path. The selector-0x34 copy route remains a further packet-directed capability. First-seed-capable mechanisms now identified statically are:
1. ISR RMW at `0x2B8B8), gated by SSR1.FER and PCDR_W.bit1 clear;
2. State-5 selector-`0x34` packet copy via `sub_2C574` → `sub_2BDA6`;
3. State-5 selector-`0x80/0x19` packet copy via `loc_2CE04` → `sub_2BDA6`.

## 2. Phase-zero receive and dispatch path

### 2.1 Parser framing

In `sub_2B9A4`:
- The selector byte at `FFFF8003` is examined at `0x2BA8E–0x2BA98`.
- When it equals `0x80`, the parser branches directly to `loc_2BAC2` and selects a two-byte header width at `0x2BAC4–0x2BAC6), before the phase checks at `0x2BA9A–0x2BAA6).
- Therefore the outer `0x80` header shape is not phase-1/3-gated. The next byte at `FFFF8004` is staged as the subcommand.
- The parser ISR gate remains the one documented in V2/V3: phase must not equal 2, `FFFF8212` must not equal 6, and E3 bits3/0 must be clear. The parser does not gate directly on outer `FFFF821C).

### 2.2 State-4 to State-5 dispatch

The controlling State-4 correction in `CONTROL/WO90391.md` establishes the normal startup-derived phase-zero route:
- State-1 setup through `loc_2C00E` writes `0x80` to `FFFF8444) at `0x2C076`; periodic `sub_31070` reasserts it at `0x31132`.
- After the prior State-5 operation leaves outer state 4, the State-4 poll can pass the recorded all-clear / status / checksum gates.
- At `loc_2B65A`, `TST #0xC0` on `FFFF8444) followed by `BT loc_2B678` means nonzero `FFFF8444 & 0xC0` falls through to the state-3 store at `0x2B676`.
- When `U32[FFFF8220] == 0`, the `BF` at `0x2B684` is not taken; `BRA loc_2B6B6` with the delay-slot `MOV #5,R6` selects State 5. The call to `sub_2C220` follows at `0x2B6F6`.
- This phase-zero branch does not require E1.bit4 set and does not require the State-2 `0x81` selector to be rechecked.

### 2.3 Dispatcher

At `sub_2C220`:
- `0x2C22A–0x2C22C` detects outer selector `0x80` and branches to `loc_2C27A`.
- `loc_2C27A` reads the second byte at `FFFF8004).
- `0x2C286` compares it with `0x19`; `0x2C28A` branches to `loc_2CE04`.

This closes the static selector → subcommand → copy-routine link for the phase-zero State-5 route. It does not prove that a particular frame reaches the dispatcher.

## 3. Exact destination and source offsets

At `loc_2CE04`:
- `0x2CE0A`: R2 is set to `FFFF8005`.
- `0x2CE0C`: R4 is set to 1.
- `0x2CE0E`: the byte at `FFFF8005` is loaded as the requested length.
- `0x2CE10–0x2CE12`: `sub_2BD74` assembles the big-endian destination address using the offset R4=1. The four bytes are `FFFF8006..FFFF8009`.
- `0x2CE1E–0x2CE28`: only lengths 1, 2, and 4 are accepted.
- `0x2CE32–0x2CE36`: calls `sub_2BDA6` with R5=5, R6=length, and R4=the reconstructed destination.
- `0x2CE3A–0x2CE42`: calls `sub_2BDEA` to read back/compare the copied payload.

In `sub_2BDA6`:
- `0x2BDA6–0x2BDAE` computes the endpoint from source index R5 and length R6 and rejects source-index wrap.
- `0x2BDB4` sets the source buffer base to `FFFF8005`.
- The loop at `0x2BDB6–0x2BDC4` uses initial source index 5, so the first copied byte is `FFFF8005 + 5 = FFFF800A`. The destination pointer R4 is incremented for each copied byte.

**Important correction:** the four destination descriptor bytes at `FFFF8006..FFFF8009` and the length at `FFFF8005` are not the copied payload. They are used to form the destination/count. The copy payload begins at `FFFF800A). This is verified directly from the LST loop; do not use the earlier work-order example that treated the descriptor bytes as payload.

### One-byte E0.bit6 candidate

For the concrete descriptor above:
- the length check accepts `0x01`;
- the destination reconstructs as `0xFFFF82E0`;
- `sub_2BDA6` begins reading at `FFFF800A);
- the sole source byte `0x40` is written to `FFFF82E0).

That sets E0.bit6. Unlike the earlier proposed two-byte `FFFF82DF` example, this uses the actual payload area and can write an isolated `0x40) byte to E0 (subject to any concurrent runtime writer, which was not tested).

## 4. Relationship to other first-seed paths

- **SCI1 ISR:** V3 proves `sub_2B88A` is called at `0x2B83E` before parser gates and sets E0.bit6 at `0x2B8B8` when SSR1.FER is set and PCDR_W.bit1 is clear. Normal State-1 setup enables SCR1 RIE/TE/RE; ERI1 and RXI1 vector slots share the ISR entry. No live FER event is observed.
- **Selector 0x34:** the State-5 dispatcher routes selector `0x34` to `sub_2C574` at `0x2C246`. Its descriptor offset is zero, destination is assembled from `FFFF8005..FFFF8008), count at `FFFF8009), and payload starts at `FFFF800A). The same `sub_2BDA6` helper receives the packet-supplied destination. In phase zero the parser stages a one-byte selector header; the handler remains reachable from State 5.
- **Selector 0x80/0x19:** this V4 report closes the distinct two-byte-header/subcommand route above. Both packet paths remain conditional on receive/dispatcher state and an accepted frame.

## 5. What is and is not established

**Closed statically**
- Phase-zero parser accepts the outer selector `0x80` framing and stages its subcommand.
- Phase-zero State-4 re-entry can select State 5 through the `FFFF8444 & 0xC0` branch.
- State 5 dispatches `0x80/0x19` to `loc_2CE04`.
- The command accepts length 1 and constructs its destination from `FFFF8006..FFFF8009`.
- The copy source begins at `FFFF800A), and the copy helper has no destination-region whitelist.
- A one-byte payload `0x40` directed to `FFFF82E0` sets E0.bit6.

**Still unobserved**
- An accepted incoming `0x80/0x19` frame with this destination/data descriptor.
- Execution of `loc_2CE04` or `sub_2BDA6` on the target.
- A live write to E0.bit6 or subsequent `sub_2BEAC` progression.
- Any micro-ROM staging, valid `FFFF85FC` handler install, dynamic flash primitive call at `0x4B34`, or completed flash handoff.

**Disposition:** selector-`0x80/0x19` is now a statically closed packet-to-E0.bit6 candidate, not an observed transaction or proven exploit. The SCI1 FER latch and selector-`0x34` path remain independent candidates. WO90391 remains OPEN/P1. No hardware transaction or calibration/ROM change was performed.
