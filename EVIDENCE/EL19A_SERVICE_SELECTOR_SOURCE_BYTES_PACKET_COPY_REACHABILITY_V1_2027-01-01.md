# EL19A service-selector source-byte packet-copy reachability V1

**Date:** 2027-01-01  
**Target:** stock `VERSA f501.bin` / FID `8CMCKRN5` / SH7058-SH705822N / 1 MiB  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f9d5f64fd6a`  
**Pinned annotated LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Disposition:** RECORD_ONLY. No ROM/calibration/tooling or live ECU changes.

## 1. Executive result

The four service-selector source bytes have a statically reachable packet-directed writer that was outside the fixed-destination writer populations in the prior audit:

- `FFFF2FCC` / `FFFF2FCD` — selector/payload read by `sub_B1D56` (record key `0xAC00`);
- `FFFF2FD1` / `FFFF2FD2` — selector/payload read by `sub_B0C1A` (record key `0x4A20`).

The writer is `sub_2BDA6`, reached from the Path-B SCI1 State-5 command handlers `sub_2C574` (selector `0x34`) and `loc_2CE04` (outer selector `0x80`, subcommand `0x19`). It accepts a runtime destination pointer and performs byte stores without a local destination-region whitelist.

The latest controlling `CONTROL/WO90391.md` reconciliation establishes a conditional phase-zero State-4 → State-3 → State-5 re-entry route. The parser can stage a new selector while the outer state is 4; that route does not require the initial `0x81` handshake to be the selector dispatched by the later State-5 call. In phase zero, selector `0x34` uses a one-byte header and still reaches the common body staging and `sub_2C574` copy arm. Selector `0x80` is parsed with a two-byte header independent of phase and can dispatch subcommand `0x19`.

**Result:** packet-directed population of all four source bytes is statically reachable under the recorded state, parser, and packet conditions. This is a writer-capability/reachability result, not observation of an accepted packet or live write. No evidence yet shows the service-record handlers subsequently consumed packet-populated values, or that the data came from HCAN1.

## 2. Source-byte consumers

The local service-selector consumer chain remains:

| Source byte | Role | Consumer |
|---|---|---|
| `FFFF2FCC` | selector | `sub_B1D56`, key `0xAC00` |
| `FFFF2FCD` | payload | `sub_B1D56`, key `0xAC00` |
| `FFFF2FD1` | selector | `sub_B0C1A`, key `0x4A20` |
| `FFFF2FD2` | payload | `sub_B0C1A`, key `0x4A20` |

Both consumers stage their respective pair into `FFFF2F5C/FFFF2F5D` before calling `sub_B0A5C`. The parent record walker `call_sub_B0850` selects the two local handlers from keys in its `FFFF9A66`-rooted record list. That local chain does not establish the producer or transport.

## 3. Generic copy primitive — destination and source semantics

`sub_2BD74` reconstructs a big-endian 32-bit destination from four bytes beginning at `FFFF8005 + R4`.

`sub_2BDA6` takes:
- `R4`: destination pointer;
- `R5`: source offset within the receive-body region;
- `R6`: byte count.

The helper uses source base `FFFF8005`. At entry it sets the loop index from `R5`; each iteration reads `[FFFF8005 + index]`, writes one byte to `[R4]`, then increments both source index and destination pointer. Its guard rejects an 8-bit source-index wrap; it does not range-check or whitelist the destination pointer. In both Path-B callers, `R5=5`, so the first copied payload byte is **`FFFF800A`**, not `FFFF8005`.

The following `sub_2BDEA` call reads the same source offset and compares the copied bytes with destination memory. It is a readback/integrity check, not a pre-copy destination authorization check.

## 4. Route A — selector 0x34, contiguous write

`sub_2C574` has the following call setup:

- `0x2C57C` calls `sub_2BD74`; delay slot `0x2C57E` supplies `R4=0`.
- Destination is therefore reconstructed from `FFFF8005..FFFF8008`.
- `0x2C588` reads the count from `FFFF8009`.
- `0x2C584` sets source offset `R5=5`; `0x2C58E` calls `sub_2BDA6`.
- Payload starts at `FFFF800A` and is copied byte-by-byte to the packet-supplied destination.

A seven-byte copy with destination `FFFF2FCC` writes the contiguous interval `FFFF2FCC..FFFF2FD2`. That interval includes all four selector/payload source bytes, with the three intervening workspace bytes `FFFF2FCE..FFFF2FD0` also written. The helper's non-wrapping source-index guard admits this length.

### State and parser reachability

The controlling 2027-01-01 addenda in `CONTROL/WO90391.md` resolve the earlier State-5 caller objection:

- State-1 setup normally establishes `FFFF8444=0x80` via `loc_2C00E`.
- After a prior State-5 completion has placed the outer state at 4, the State-4 poll can take its ordinary clear-bit/status/checksum path and use the nonzero `FFFF8444 & 0xC0` mask to promote outer state 4 → 3.
- The phase-zero continuation selects State 5 and calls `sub_2C220`. This branch bypasses the later phase-nonzero gates and does not require the initial `0x81` selector to be the value dispatched on this re-entry.
- The RXI1 parser does not gate parsing on the outer `FFFF821C` state, so it can stage a new frame while the outer state is 4.
- In phase zero, the parser selects a one-byte header for selector `0x34`; this does not reject the selector. The body staging path is the common `FFFF8005+index` region expected by `sub_2C574`.
- The State-5 dispatcher compares the selector at `FFFF8003` and routes `0x34` to `sub_2C574`.

This is conditional static reachability. The controlling report records the state/status/checksum gates; no accepted frame or live invocation was captured.

## 5. Route B — selector 0x80 / subcommand 0x19, pair-wise writes

The parser treats outer selector `0x80` as a special two-byte-header form at `0x2BA8E–0x2BA98`, independently of the phase-1/phase-3 extended-header check used by other selectors.

In the State-5 dispatcher, outer selector `0x80` selects its subcommand branch; `FFFF8004==0x19` reaches `loc_2CE04`.

That handler:
- reads requested length from `FFFF8005`;
- accepts only lengths `1`, `2`, or `4`;
- calls `sub_2BD74` with `R4=1), reconstructing destination from `FFFF8006..FFFF8009;
- calls `sub_2BDA6` with `R5=5, so the payload begins at `FFFF800A;
- performs the same post-copy comparison using `sub_2BDEA`.

This can populate the two selector/payload pairs without touching the three intervening bytes. For example, two separate two-byte copies can target `FFFF2FCC` and `FFFF2FD1`, respectively. The actual two payload bytes for each operation come from `FFFF800A..FFFF800B`.

The phase-zero State-4 → State-3 → State-5 route also makes this `0x80/0x19` arm statically reachable: the `0x80` header width is special-cased, and the State-5 dispatcher routes its second byte `0x19` to `loc_2CE04`. This is still a conditional code path, not an observed transaction.

## 6. Correction to the earlier 0x80/0x19 bit6 example

A source-index review corrects the candidate example in the latest interim `CONTROL/WO90391.md` addendum that described the descriptor bytes at `FFFF8005..FFFF8009` as the copied data.

The call at `0x2CE36` sets `R5=5` before entering `sub_2BDA6`. Inside the helper, the first read uses `FFFF8005 + R5`, i.e. `FFFF800A`. Therefore the length byte and destination-pointer bytes are metadata, not the copy source. For a two-byte destination write to `FFFF82DF`, the copied pair must be supplied at `FFFF800A..FFFF800B`; a candidate payload `00 40` would write `00` to `FFFF82DF` and `40` to `FFFF82E0`. For the corrected phase-zero E0.bit6 packet example, see [Path-B first-seed reconciliation V4](EL19A_PATH_B_FIRST_SEED_PHASE_ZERO_0X80_0X19_COPY_CANDIDATE_V4_2027-01-01.md): length 1, destination `FFFF82E0`, and payload byte `0x40` at `FFFF800A`. This is still an unobserved static candidate; the separate SCI1 ISR setter at `0x2B8B8` remains the controlling statically identified first-seed source in V3.

## 7. Reconciliation with the previous source-window census

The prior `EL19A_HCAN1_ETC_QH0_CROSSCHECK_V1` Section 8 remains accurate within its stated populations:
- no corrected direct-effective-address xref row covered the four source bytes;
- none of the 397 resolved `FFFF2F00)-based indexed stores intersected offsets `0x0CC–0x0D2);
- none of the 91 reviewed direct `sub_2245C` destinations covered the source bytes;
- the other reviewed fixed-destination copy/fill helpers did not target the window.

That was a bounded negative over those fixed/explicit destinations. It did not include `sub_2BDA6`, whose destination arrives through a packet-derived pointer. The present finding does not invalidate the earlier census; it closes one of the expressly open computed-destination boundaries.

## 8. What remains unresolved

- No accepted SCI1 frame containing selector `0x34) or `0x80/0x19) was observed.
- No dynamic execution of either `sub_2C574` or `loc_2CE04` was observed.
- No live write to `FFFF2FCC–FFFF2FD2` was observed.
- No timing/ordering join proves that values written by Path-B are then consumed by the `0xAC00` or `0x4A20` service-record handlers.
- No target evidence assigns the service-record keys, the four source bytes, or their payload values to HCAN1, ETC, QH0, or a physical throttle controller.
- No live CAN capture, vehicle interaction, or external ECU/service peer was identified.

**Disposition:** `sub_2BDA6` is a statically reachable, packet-directed writer capable of populating all four service-selector source bytes. The producer identity for any actual observed contents, the execution/consumption sequence, and transport origin remain unresolved. RECORD_ONLY.

## 9. Non-changes

No ROM bytes, live ECU contents, calibration cells, V23/V24 XML, XDF, axes, scalings, patcher, live descriptor manifest, scanner, or tooling were changed. No vehicle test, live bus capture, or hardware operation was performed.
