# EL19A FFFF8566 cross-reader and TRAPA62 dispatch reconciliation

**Date:** 2026-12-31  
**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Disposition:** Additive, read-only evidence reconciliation. No ROM, LST, A2L, XML/XDF, or calibration-value change.

## 1. FFFF8566 has an additional UWORD reader

The corrected RAM xref `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv` contains three established byte reads from the `FFFF8534` bank:

| PC | Routine | Access |
|---|---|---|
| `0x4707A` | `calculate_state_dependent_correction_1992` | UBYTE read of `FFFF8566` |
| `0x4BC32` | `sub_4B94E` | UBYTE read of `FFFF8566` |
| `0x66240` | `sub_661D6` | UBYTE read of `FFFF8566` |

This is not the complete reader inventory for the address. The separately traced `sub_69B24` path reads **UWORD `FFFF8566`** as a cap for its derived UWORD `FFFF8570`. The producer/consumer report records that:

- `sub_69B24` is called from `loc_69C2A` at `0x69C2C`.
- With `FFFF8CD3.bit7` clear, it derives a candidate from `U32[FFFF2D18]` (arithmetic right shift by five), forms the scaled intermediate, and calls `sub_21AC0` with divisor `0x0AC8`.
- The result is capped by `U16[FFFF8566]` and stored as `U16[FFFF8570]`.
- `FFFF1E4D.bit7` selects either direct copy to `FFFF8572` or smoothing against the previous `FFFF8572` using ROM byte `0x8E22`.
- `loc_69DA4`, referenced by the 122-entry dispatch table at `0x218B8`, consumes `FFFF8572` in subsequent zero/fallback and scaled-division/bound paths.

The previous statement that `sub_69B24` does not read `GBR+0x32` remains correct as a statement about that specific GBR-relative access form. It must not be broadened into a claim that the routine never reads the absolute address `FFFF8566`. The new UWORD cap read is documented separately in `EVIDENCE/EL19A_UNM159_READER_QUERY_AND_BOUND_TRACE_V1.md`, `FINDINGS/records/FND-000062.md`, and `FINDINGS/reconciliations/REC-000063.md`.

**Interpretation limit:** this establishes a further read use, not a producer. The UWORD cap and the UBYTE selector input are distinct access contexts; do not assign physical units or a common semantic label from their shared address alone.

## 2. Callback placement and read ordering

The `sub_20DCE` dispatcher walks 122 four-byte function pointers beginning at ROM `0x2187C`. Its loop loads a pointer, calls it, advances the table pointer by four, decrements the count, and repeats.

| One-based slot | Pointer cell | Target | Relevance |
|---:|---:|---|---|
| 16 | `0x218B8` | `loc_69DA4` | Reads the `FFFF8572` query described above |
| 24 | `0x218D8` | `loc_660CC` | Calls `sub_661D6`; that path reads UBYTE `FFFF8566` at `0x66240` |

Both entries receive one invocation opportunity on each complete 122-entry dispatch pass. The 24th entry's internal threshold processing remains subject to its own branch/state conditions; table membership alone does not prove every internal branch executes on every pass.

### Live source versus snapshot alias

The `sub_20DCE` service sequence clears the release latch and performs the RAM snapshots before it reaches the 122-entry callback loop:

- The `0x60)-byte copy from `FFFF8534` to `FFFF84D4` is the copy call at `0x20EF0`.
- Thus source byte `FFFF8566` (bank offset `+0x32`) is mirrored to `FFFF8506` (snapshot offset `+0x32`).
- The 122-entry callback loop begins at `0x21210`; slot 24's `sub_661D6` read at `0x66240` is a read from the live `FFFF8534` bank, not from the snapshot alias `FFFF8506`.

This separates the callback's selector input from consumers that read the snapshot alias. The existence of the earlier copy does not make the slot-24 read a snapshot read, nor prove that the source byte was freshly written in that pass.

## 3. TRAPA62 readiness latch and repeated dispatch

The selected Path B startup chain is established by the existing WO90278 corrections:

1. The pinned Path B sequence enters `INT_TRAPA62`.
2. `sub_24EA8` copies the descriptor block from ROM `0x16CD0` to RAM beginning at `FFFFB61C`. Since `FFFFB62A = FFFFB61C + 0x0E` and `ROM[0x16CDE..0x16CDF] = 00 00`, the startup seed is `U16[FFFFB62A] = 0`.
3. `sub_259C4` writes IPRF=`0x6FFF`; ATU31/IMI3A priority is 6 before the TRAPA wait is unmasked.
4. `INT_ATU31_IMI3A` increments `U16[FFFFB62A]`. On the increment that reaches `0x000A`, it sets `FFFF8641.bit0` (and bit 4), then resets the counter to zero.
5. `INT_TRAPA62` polls `FFFF8641.bit0`; when set, it calls `sub_20DCE`, then returns to the wait loop.
6. Within `sub_20DCE`, interrupts are masked and `FFFF8641.bit0` is cleared at PC `0x20E0E`. The service then continues through its snapshot/callback work.

Therefore the **first** 122-entry dispatch pass after the Path B startup wait is released by the tenth eligible ATU31 handler invocation. Because the latch is cleared in the service pass and the counter resets at its threshold, the path is not a permanent one-shot readiness latch: later releases can start further dispatch passes when the counter again reaches ten.

This does **not** establish a fixed time interval. ATU31 invocation timing is not converted to milliseconds here, and ATU31 events may accrue while a prior service pass is still executing after interrupts are re-enabled. The safe statement is: each pass is event-gated by the readiness bit; the first release follows the tenth eligible ATU31 invocation, and later pass spacing depends on the event timing relative to the prior service pass.

### Superseded note

`EVIDENCE/EL19A_TRAPA62_SNAPSHOT_FRESHNESS_AND_IAT_RETARD_V1.md` described the bit as a readiness latch for which the reviewed references did not show a clear. The later, more specific PC-level trace in `EVIDENCE/EL19A_WO90232_FFFF85A4_RPM_DOMAIN_RECONCILIATION_V1.md` identifies the clear at `0x20E0E`; that later instruction-level result controls.

## 4. FFFF8566 producer disposition

The additional `sub_69B24` read does not change the writer conclusion:

- The corrected fixed/base-address write xref still contains no write overlapping `FFFF8566`.
- The bounded callback-group and copy-helper audits found no ordinary writer to `FFFF8566`.
- The conditional `0x74` service/loader route can write within the permitted RAM window that includes this address, but no actual descriptor/transaction targeting `FFFF8566` has been observed.
- No ordinary engine-runtime producer, startup seed, engineering unit, knock-event count, knock-strength scale, or ignition-retard unit is established.

Keep `FFFF8566` raw and producer-unresolved. No XML/XDF promotion is justified by this reconciliation.

## 5. Reused evidence

- `EVIDENCE/EL19A_UNM159_READER_QUERY_AND_BOUND_TRACE_V1.md`
- `FINDINGS/records/FND-000062.md`
- `FINDINGS/reconciliations/REC-000063.md`
- `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv`
- `EVIDENCE/EL19A_FFFF8566_CONDITIONAL_SERVICE_LOADER_WRITE_PATH_2026-12-27.md`
- `EVIDENCE/EL19A_WO90232_FFFF85A4_RPM_DOMAIN_RECONCILIATION_V1.md`
- `EVIDENCE/EL19A_WO90278_FFFFB62A_DESCRIPTOR_COPY_FIRST_USE_CORRECTION_V18.md`
- `EVIDENCE/EL19A_WO90278_PATH_B_ATU31_IPRF_PRIORITY_CORRECTION_V13.md`
- `CONTROL/WO65019.md`, `CONTROL/WO65092.md`, `CONTROL/WO65094.md`, and `CONTROL/WO90278.md`

**Repository impact:** this additive evidence file only. No existing work order status changed; no ROM, LST, XML/XDF, A2L, calibration value, or tool source changed.
