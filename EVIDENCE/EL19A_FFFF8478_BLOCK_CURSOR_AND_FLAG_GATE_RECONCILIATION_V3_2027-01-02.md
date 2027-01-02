# FFFF8478 block cursor, FFFF8444 flag gates, and 0x36 dispatch reconciliation — V3 (2027-01-02)

## Purpose and supersession

This V3 addendum corrects the cursor-field attribution in `EL19A_FFFF8478_BLOCK_LOADER_AND_CALL_REACHABILITY_AUDIT_V2_2027-01-02.md` and reconciles the state-3 flag prerequisites for the `0x36` block decoder. It does not change the byte-level arithmetic conclusion from V2. Stock target ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`; pinned annotated listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

**Primary correction:** `FFFF844E`, not `FFFF8454`, is the 16-bit sequential block cursor used by `sub_30D04`. `FFFF8454` is the separate 16-bit expected/checksum word. V2's assignment of cursor reset/update semantics to `FFFF8454` is withdrawn.

**Gate finding:** the state-3 `0x36` decoder needs `FFFF8444.bit7` and `.bit6` both set. The fixed-address producer inventory does not by itself prove a clean-boot state-3 route with bit7 retained. However, the alternate `0x34/0x83` arm can set bit6 when bit7 is already set even if bit6 was previously clear; if the inner service state is already 3, that arm skips the `sub_31070` path that clears both flag bytes. The Path-B generic packet-copy helper is also an unwhitelisted packet-directed writer and can in principle target the flag byte. This makes the two-flag gate a coherent *conditional static candidate*, not a proven live transaction.

## 1. Correct block-cursor and checksum fields

Listing and the controlling RAM-layout inventory in `EL19A_SECURITY_STATIC_EVIDENCE_MAP.md` §4 establish:

| RAM field | Meaning in this traced path | Reset / writers | Readers |
|---|---|---|---|
| `U16[FFFF844E]` | Current/sequential `0x36` block index | `sub_2C00E` writes 0 at `0x2C080`; `sub_30B2C` delay slot at `0x30BFC` writes 0; `sub_30D04` stores accepted index at `0x30D60` | `sub_30D04` at `0x30D20`, `0x30D28`; `sub_312BC` at `0x312DE` |
| `U16[FFFF8454]` | Expected word used by checksum/verify path; not the sequential block cursor | `sub_2C00E` writes 0 at `0x2C086`; `sub_30DAC` writes the big-endian word from request bytes at `0x30E38` | `sub_312BC` at `0x31326`; `sub_30DAC` at `0x30E2E..0x30E38` |

Therefore V2's statements that the cursor is reset at `0x2C086` and updated at `0x30D60` are incorrect: the reset corresponding to `0x30D60` is the adjacent field `FFFF844E`, initialized at `0x2C080`. `FFFF8454` is a separate field and has no role in the `sub_30D04` sequential-index comparison.

## 2. FFFF8444 bit-7 / bit-6 producer and clear lifecycle

The fixed-address writer census in `EL19A_SECURITY_STATIC_EVIDENCE_MAP.md` §3.1 is:

- `0x2C076` and `0x2C07A`: reset writes zero to `FFFF8444` and `FFFF8445`.
- `0x30B88`: `OR #0x80` into `FFFF8444` in the main `sub_30B2C` branch, reached when the inner service state is 2.
- `0x30C86`: `OR #0x40` into `FFFF8444` in the alternate `loc_30C08` path, after its preceding status tests.
- `0x31130` delay slot and `0x31132`: `sub_31070` writes zero to `FFFF8445` and `FFFF8444`, respectively.
- Other entries in the byte writer inventory affect only bit 1 of `FFFF8444` / bits 0–1 of `FFFF8445`; they do not set bits 6 or 7.

### 2.1 Main 0x34/0x80 route and bit 7

In `sub_30B2C`, `0x30B70..0x30B7A` selects the main branch when the inner state is 2. At `0x30B88..0x30B8A`, the routine sets `FFFF8444.bit7`. The subsequent ROM-word comparison and `FFFF1D12+0x36` test determine which response path is selected. When the routine reaches the successful state-advance path with inner state below 3, it stores state 3 at `0x30BF6` and calls `sub_31070` at `0x30BFA`; that call later clears `FFFF8444/45` at `0x31130..0x31132` before returning. Thus the ordinary successful state-2 `0x34/0x80` path does **not** leave bit7 set after its `sub_31070` call.

If the main path takes an earlier error/return branch before the state-advance call, bit7 may have been set while the inner state is still 2. That does not itself satisfy the state-3 `0x36` decoder gate.

### 2.2 Alternate 0x34/0x83 route and bit 6

The entry to `loc_30C08` is not limited to the case where bit6 was already set:

- If `FFFF8444.bit7` is clear, `sub_30B2C` takes the main path.
- If bit7 is set and bit6 is set, the early bit test enters `loc_30C08`.
- If bit7 is set but bit6 is clear, the routine checks `FFFF8004`; the value `0x83` also branches to `loc_30C08`. Other values do not take this alternate route.

Within `loc_30C08`, the path to `0x30C86` requires these preceding tests to pass: `FFFF99F1.bit7` clear; `FFFF860D.bit5` clear; `U8[FFFF8534+0x56] >= ROM[0x8F22]` (stock threshold `0x83`); `U8[FFFF1D12+0x36] == 0`; and `FFFF860D` bits 0 and 4 clear (the `TST #0x11` gate at `0x30C6A`). The `OR #0x40` at `0x30C86` occurs **before** the comparison at `0x30C8A..0x30C90` between ROM word `0x94C6` and `U16[FFFFB36E]`.

If that later comparison fails, control enters `loc_30CD6` and takes the `sub_2B792` status path; the `0x30C86` OR has already occurred. If the comparison succeeds, the routine continues through the response/update path. At `0x30CC6..0x30CCE`, it calls `sub_31070` only when `U32[FFFF8440] < 3`; when the state is already 3 or greater, it branches around that call. Consequently, for an already-state-3 invocation satisfying the alternate-path checks, bit6 can be set from zero and is not cleared by this `sub_30B2C` invocation. This corrects the previous interpretation that `0x30C86` was necessarily self-gated by bit6.

### 2.3 How bit 7 can be present at state 3

The fixed `0x30B88` bit-7 writer is inside the inner-state-2 main branch. Its normal successful transition to state 3 calls `sub_31070`, which clears both flag bytes. It therefore does not by itself provide a proven state-3 + bit7 retained combination.

Separately, Path-B `sub_2BDA6` is a packet-directed byte-copy helper reached through the state-5 selector handlers. Its destination pointer is packet-derived and the helper has no local destination-region whitelist. Under its conditional static call path, it can write to `FFFF8444`; a payload can therefore in principle supply bit7 (and could also write bit6 directly). This is a writer-capability result only: no accepted packet, destination value, or live store is observed. The source report is `EL19A_SERVICE_SELECTOR_SOURCE_BYTES_PACKET_COPY_REACHABILITY_V1_2027-01-01.md`.

Accordingly, the most defensible current state is:

- Bit7 has a fixed ROM setter (`0x30B88`) and a potential packet-directed writer (`sub_2BDA6`); the normal state-2 successful setter path then clears it during `sub_31070`.
- Bit6 has a conditional fixed setter (`0x30C86`) that can be a first setter through the `0x34/0x83` alternate route when bit7 is already set, and a potential packet-directed writer through `sub_2BDA6`.
- A state-3 context with both bits set is a coherent conditional static possibility, but the normal clean-boot fixed-writer sequence alone is not shown to produce it. The packet-directed route is not a proven accepted transaction.

## 3. Impact on the 0x36 block decoder and bounds defect

When `sub_2C2C0` dispatches inner state 3, its `0x36` case calls `sub_30D04` only when both `FFFF8444.bit7` and `.bit6` are set. The sequential cursor checked by this handler is `U16[FFFF844E]`. The accepted index must match the current cursor or the next sequential index according to the comparison at `0x30D20..0x30D3A`; the accepted index is stored back to `FFFF844E` at `0x30D60`.

The V2 arithmetic defect remains unchanged: `sub_30D04` calculates the range-check value using `FFFF8478 << 2`, then adds `index*32 + 0x1F`, and compares it to `FFFFB614`; the subsequent actual destination uses the unscaled `FFFF8478 + index*32`. With the cursor at 395, next index 396 passes the comparison but writes `FFFFB5F8..FFFFB617`, four bytes beyond the declared end. Further sequential indices can pass while the destination moves beyond the region and eventually wraps. The exact calculations and examples remain in V2 §3; use `FFFF844E` as the cursor field in those examples.

**Reachability qualifier:** V3 closes the earlier uncertainty about whether bit6 could only be set when already set: it can be newly set by the 0x34/0x83 alternate route. It does not close how a valid state-3 context with bit7 set is obtained using only the fixed ROM setters. The packet-directed copy gives a possible writer but is not evidence of a live accepted packet. Therefore the decoder and its unsafe guard are statically present behind a conditional state/flag gate; actual execution remains unobserved.

## 4. The two FFFF8478 call sites remain distinct

- `0x31196`: remains statically unreachable from its only two direct `sub_31070` callers. Those enter with inner state 3 or below 3, while the body containing this call requires state 5. No new route to this call is established.
- `0x2C8C6`: is reached after the full `sub_2C634` setup path zero-fills `[FFFF8478, FFFFB614)`. The later fill in `sub_2C74E` only reaches `FFFF8473`; no valid block image is restored before the indirect call.

Neither call establishes execution of the staged blocks, a valid RAM callback image, or a path to ROM flash helper `0x4B34`.

## 5. Final disposition

Use this V3 report to correct V2's cursor field and its interpretation of the `0x34/0x83` bit6 setter. Retain V2's descriptor correction (`0x13B1C = FFFFB614`, `0x13B20 = FFFFB61C`) and its byte arithmetic, corrected here to use `FFFF844E` as the cursor.

**Disposition: RECORD_ONLY; full flash chain remains NO-GO.** No accepted packet, runtime flag sequence, block write, executable callback contents, vector install, call to `0x4B34`, or flash operation is established. Static only; no ECU, bus, J2534, pin/RAM/SFR, boot-mode, erase, write, or programming action.

## Source anchors

- `FFFF844E` cursor reset/read/update: `0x2C080`, `0x30D20`, `0x30D28`, `0x30D60`.
- `FFFF8454` expected/checksum word: `0x2C086`, `0x30E38`, `0x312BC/0x31326`.
- `FFFF8444` fixed writers and clear: `0x2C076`, `0x2C07A`, `0x30B88`, `0x30C86`, `0x31130`, `0x31132`; writer/read inventory: `EL19A_SECURITY_STATIC_EVIDENCE_MAP.md` §3.
- Alternate 0x34/0x83 path: `0x30B2C..0x30CD6`.
- State-3 0x36 dispatch: `sub_2C2C0`, `0x2C4F8..0x2C51A`.
- Block range arithmetic: `sub_30D04`, `0x30D3C..0x30D64`; decode loop `sub_313D4`, `0x313D4..0x3146A`.
- Packet-directed writer: `EL19A_SERVICE_SELECTOR_SOURCE_BYTES_PACKET_COPY_REACHABILITY_V1_2027-01-01.md` §3–5.
- Prior arithmetic report: `EL19A_FFFF8478_BLOCK_LOADER_AND_CALL_REACHABILITY_AUDIT_V2_2027-01-02.md`.