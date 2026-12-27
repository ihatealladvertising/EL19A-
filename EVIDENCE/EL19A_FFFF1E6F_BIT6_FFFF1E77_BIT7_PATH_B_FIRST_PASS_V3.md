# EL19A — FFFF1E6F.bit6 / FFFF1E77.bit7 Path-B startup and first callback (V3)

Date: 2026-12-26  
Target: VERSA f501.bin / FID 8CMCKRN5 / SH7058 / SH705822N  
ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
ROM Git blob: `3c0b1a261a13801ecd703ba05f8f4e88d8bb4267`  
Pinned annotated LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
Disposition: ADDITIVE RECORD_ONLY lifecycle closure. No calibration or definition artifact changed.

This V3 supersedes the startup-value uncertainty in V1/V2 for the pinned target's selected Path-B reset sequence. V1's exact producer/consumer analysis and V2's callback-table mapping remain controlling.

## 1. Result

For the pinned `f501.bin`, the reset-state computation selects Path B. That path enters `INT_TRAPA62`, and before its first explicit interrupt unmask the startup helper `sub_24EA8` performs two non-empty RAM zero-fill loops and a ROM-to-RAM descriptor copy.

Those operations establish:

- `FFFF1E6F.bit6 = 0`
- `FFFF1E77.bit7 = 0`
- `FFFF8641.bit0 = 0` (the `INT_TRAPA62` release/wait bit)
- `U16[FFFFB62A] = 0` (the ATU31 event counter)

Path-B setup then configures ATU31/IMI3A to priority 6 and lowers SR IMASK before polling `FFFF8641.bit0`. ATU31 increments the seeded counter and sets the release bit only when the incremented counter equals ten. Therefore, absent an intervening writer, the first release—and thus the first `sub_20DCE` callback sweep—occurs after the **tenth eligible ATU31 handler invocation**.

The first callback sweep reaches the paired evaluator at table slot 113 (`0x21A3C → 0x671A2`). The two queried flags enter that sweep in their startup-zero state, subject to the writer boundary below. This is an event count, not a time or fixed-millisecond cadence.

## 2. Pinned reset route

The static contents of the pinned target ROM select Path B:

- `ROM[0x8000] = 0xFF`
- `ROM[0x8080] = 0xEE`
- Reset-state arithmetic: `(0xEE | 0xF0) & 0xFF = 0xFE`.
- `ROM[0xFFF84..0xFFF87] = 4E 48 55 F9`, matching the reset signature constant `0x4E4855F9`.

At `Poweron_Reset`, the computed state byte passes the Path-B gates and reaches `TRAPA #0x3E` at `0x26BC). The vector route leads through `alt_Poweron_Reset` at `0x21A9C), which sets VBR to `0x20004` and jumps to `INT_TRAPA62` at `0x25004`.

This is target-specific to the pinned ROM bytes; it is not a claim that every related ECU image selects the same route.

## 3. Startup zero-fill establishes both flags and the release bit

At `0x2503A`, `INT_TRAPA62` sets SR interrupt mask to `0xF0` (IMASK 15) before invoking `sub_24EA8` at `0x25066`.

The routine reads its descriptor block at ROM `0x13B00`. Two non-empty spans are zero-filled using longword stores of immediate zero:

| RAM interval (end-exclusive) | Length | Target byte(s) |
|---|---:|---|
| `[FFFF8478, FFFF9840)` | `0x11C8` | `FFFF8641` |
| `[FFFF1000, FFFF2118)` | `0x1118` | `FFFF1E6F`, `FFFF1E77` |

Exact offsets from each span's start:

- `FFFF8641 - FFFF8478 = 0x01C9`
- `FFFF1E6F - FFFF1000 = 0x0E6F`
- `FFFF1E77 - FFFF1000 = 0x0E77`

The two descriptor pairs are `[FFFF8478, FFFF9840)` and `[FFFF1000, FFFF2118)`. The loop bodies at `0x24EBA`, `0x24ED0`, `0x24EE6`, and `0x24EFC` load `IVECT1` as immediate zero. The first two loops execute because their start values are below their end-exclusive values; the later two fill spans are empty.

Consequently, on completion of these startup loops:
- the queried producer/suppressor bits are both clear;
- the first `INT_TRAPA62` poll cannot pass because `FFFF8641.bit0` is clear.

This is a direct Path-B startup write, distinct from the separate conditional command `0x80/0x08` zero-fill discussed in V1/V2. The command-triggered path remains valid as an additional reinitialization route; it is not the only route that can zero these bytes.

## 4. Startup descriptor copy seeds the ATU31 counter

After the two fills, `sub_24EA8` copies a ROM block into RAM:

| Descriptor | Value |
|---|---:|
| ROM `0x13B20` destination start | `FFFFB61C` |
| ROM `0x13B24` destination end-exclusive | `FFFFBA64` |
| ROM `0x13B28` source start | `0x00016CD0` |

The loop at `0x24F08–0x24F22` copies big-endian longwords from ROM to RAM. `FFFFB62A` is destination offset `+0x0E), matching source offset `0x16CDE`. The pinned source bytes `ROM[0x16CDE..0x16CDF] = 00 00`; therefore:

```text
U16[FFFFB62A] := U16[0x16CDE] = 0x0000
```

This descriptor copy is separate from the two zero-fill loops. It completes during the same `sub_24EA8` call and before the explicit interrupt unmask later in `INT_TRAPA62`.

## 5. Interrupt setup, wait and first release

After `sub_24EA8`, the handler calls `sub_24E42` and `sub_24F42`, then enters the peripheral/setup path at `0x2508A`:

1. `sub_24D98 → sub_246EC → sub_259C4` configures IPRF to `0x6FFF`.
2. ATU31/IMI3A uses IPRF[15:12], so its interrupt priority is 6.
3. `0x2508E–0x25094` clears the SR IMASK field before the wait.
4. `0x25098–0x2509C` polls `FFFF8641.bit0` and loops while that bit is clear.

The ATU31 vector at `0x201E4` targets `INT_ATU31_IMI3A` at `0x2040C). Its handshake counter operations are:

| PC | Operation | Effect |
|---|---|---|
| `0x20444` | read UWORD `FFFFB62A` | first read sees startup seed `0`, absent an intervening write |
| `0x20448–0x2044C` | increment and store | first invocation stores `1` |
| `0x20484–0x20488` | compare incremented value with `0x000A` | threshold only at ten |
| `0x2048A–0x2048E` | OR `0x11` into `FFFF8641` | sets release bit 0 and bit 4 |
| `0x20490–0x20492` | write zero to `FFFFB62A` | resets counter after threshold |

The first ten eligible ATU31 invocations therefore produce the sequence 1 through 10, with the tenth setting `FFFF8641.bit0`. The ATU31 ISR completes its `sub_209A6` dispatcher and returns by RTE before the suspended single-core `INT_TRAPA62` handler resumes.

## 6. First 122-callback pass and paired evaluator

When the wait is released, `INT_TRAPA62` enters `sub_20DCE`. The service clears the release bit at `0x20E0E` before the later callback-table walk, then dispatches 122 four-byte callback pointers from ROM table `0x2187C`.

The paired evaluator's pointer is:

| Field | Value |
|---|---|
| Table slot address | `0x21A3C` |
| Target pointer | `0x000671A2` |
| Target label | `loc_671A2` |
| Zero-based index | 112 |
| One-based slot | **113 of 122** |
| Parent function range | `sub_67110` |

At that callback:
- `loc_671A2` reestablishes GBR=`FFFF1E6E`.
- The P2138-associated and P2135-associated prerequisite groups either invoke `sub_670A4` / `sub_67110` or clear their corresponding bits.
- Its combined reject path at `0x6727E–0x67290` can clear both bits.

Thus the first pass begins with both queried bits initialized clear, and slot 113 performs their first established scheduled paired revalidation. A condition-qualified producer branch may set a flag during that callback; startup-zero does not imply that either flag remains zero after the evaluator executes.

The existing V1 limits remain: these are provisional diagnostic/operating-state qualification flags associated with P2138/P2135 paths, not simple DTC-present booleans, not generic APP-track selectors, and not a global injector-cut enable. Physical APP track identity and inverse DTC helper return polarity remain unresolved.

## 7. Repeat behavior and stop boundary

After the callback sweep, `INT_TRAPA62` returns to the wait loop. The current evidence supports this repeated event-gated pattern:

- startup seeds the counter and release bit to zero;
- the ATU31 ISR increments the counter;
- the threshold event sets release bit 0 and resets the counter;
- the TRAPA service acknowledges bit 0, executes one 122-entry sweep, and waits again.

Accordingly, in the absence of intervening writers and while IPRF continues to leave ATU31 eligible, subsequent releases are also associated with each next ten ATU31 handler invocations. No elapsed-time, millisecond period, or fixed event frequency is assigned.

Boundaries retained:
- V18's first-use counter seed is established, but a globally exhaustive exclusion of every computed CPU alias or hardware/loader writer after the copy is not claimed.
- V19's zero-fill is a direct target-ROM startup operation. Its own bounded caveat remains: computed aliases or opaque nested helper side effects are not globally excluded.
- The later `sub_31070` IPR clear path may affect subsequent ATU31 eligibility if reached; its reachability in ongoing Path-B operation is not closed here.
- No claim is made that the two flags remain zero after callback slot 113 runs.
- No physical sensor/channel identity, calibration meaning, or ECU-wide real-time cadence is promoted.

## 8. Supersession and evidence references

This V3:
- supersedes V1/V2's uncertainty about the initial Path-B values of `FFFF1E6F.bit6` and `FFFF1E77.bit7`;
- adds the Path-B startup clear for `FFFF8641.bit0`, closing the first-wait-release state;
- integrates V18's `FFFFB62A=0` descriptor-copy seed with V19's two earlier zero-fill spans;
- leaves V1's direct writer, DTC, and consumer conclusions unchanged.

Sources:
- `EVIDENCE/EL19A_FFFF1E6F_BIT6_FFFF1E77_BIT7_PRODUCER_TRACE_V1.md` — direct bit producers/consumers and DTC-path boundary.
- `EVIDENCE/EL19A_FFFF1E6F_BIT6_FFFF1E77_BIT7_INIT_CALLBACK_CONTEXT_V2.md` — callback slot 113 and initial conditional-command zero-fill context.
- `EVIDENCE/EL19A_WO90278_RESET_STATE_BYTE_AND_PATH_B_CONFIRMATION_V12.md` — pinned ROM selects Path B.
- `EVIDENCE/EL19A_WO90278_PATH_B_ATU31_IPRF_PRIORITY_CORRECTION_V13.md` — IPRF and ATU31 priority setup.
- `EVIDENCE/EL19A_WO90278_FFFFB62A_DESCRIPTOR_COPY_FIRST_USE_CORRECTION_V18.md` — startup counter seed.
- `EVIDENCE/EL19A_WO90278_PATH_B_MULTI_SPAN_ZERO_FILL_AND_FIRST_ATU_PHASE_V19.md` — Path-B fill spans and execution order.
- `EVIDENCE/EL19A_WO90232_FFFF85A4_RPM_DOMAIN_RECONCILIATION_V1.md` §4 — ATU31 dispatcher/RTE order and `sub_20DCE` release-bit acknowledgement at `0x20E0E`.
- `CONTROL/WO65092.md`, `CONTROL/WO65094.md`, `CONTROL/WO65019.md`, `CONTROL/WO65104.md` — wait loop, callback service and software-TRAPA scheduling boundaries.

No ROM, LST, XML, XDF, calibration bytes, workbook, or scanner artifacts changed.
