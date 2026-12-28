# EL19A FFFF1992 initialization-latch re-entry boundary — 2026-12-28

**Target ROM:** `VERSA f501.bin` / FID `8CMCKRN5` / SH7058–SH705822N / 1 MiB  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned annotated listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Disposition:** RECORD_ONLY. No ROM, calibration, A2L, XML/XDF, tooling, or work-order lifecycle changes.

## 1. Result

The byte controlling the zero-seed path for `FFFF1992` is `FFFF1E55.bit7` (`FFFF1E54 + 1)), not `FFFF1E68.bit7`.

The bit is **mutable runtime state**, with a target-side set path and a later clear path inside `INT_ATU02_ICI0A`. It is therefore not a monotonic one-time initialization latch. The timing updater can load the ROM zero seed `ROM[0x82D4] = 0x00` whenever it observes the bit clear; later clearing of the bit can make that seed path available again.

The initial state before the first timing update is still not guaranteed by the reviewed normal reset path. The MBT reference remains unlocated.

## 2. Timing updater's latch semantics

The actual function entry is `calculate_state_dependent_correction_1992 @ 0x46E3E` (the earlier `0x46E42` address lies inside its prologue).

At `0x470A2–0x470B6`, it tests bit 7 of `FFFF1E55`:

- If the bit is set, it writes the bounded result of the current state/request calculation to `FFFF1992`.
- If the bit is clear, it loads ROM byte `0x82D4` (value `0x00`), sets `FFFF1E55.bit7`, and writes that zero value to `FFFF1992`.

This is a zero-state reinitialization branch. The seed is not a nonzero base-advance or MBT value.

The distinction from the map activation gate is important:

| RAM flag | Address | Role established by target evidence |
|---|---|---|
| `FFFF1E55.bit7` | `FFFF1E54 + 1`, tested near `0x470A2` | Selects calculated state versus ROM-zero reinitialization for `FFFF1992`; can be set and cleared by the phase ISR. |
| `FFFF1E68.bit7` | `FFFF1E54 + 0x14` | Live call/no-call gate for lookup `0x0A0F2` on stock f501; separate producer boundary is documented in `EL19A_FFFF1E68_BIT7_PRODUCER_BOUNDARY_2026-12-27.md`. |

These flags must not be conflated.

## 3. Phase-ISR writer and clearer

The vector entry for `INT_ATU02_ICI0A` is at `0x20154`, with ISR code beginning at `0x25D5A`.

Within this ISR:

1. The callback dispatcher `sub_2088C` is called at `0x268DE–0x268E2`. Its ninth-entry callback table includes `sub_47276` as entry five; the timing update runs on every second dispatcher invocation.
2. Later in the same ISR, the conditional path at `0x26B02–0x26B0E` may set `FFFF1E55.bit7`. It reads the current byte at `FFFF1E55`, ORs `0x80`, and writes it back.
3. This set is conditional. The branch tests bit 3 of the ROM-derived byte loaded from `0x1285C`; a separate precondition tests bit 7 of the byte read from `FFFF8684 + 6`. These are distinct predicates, not a generic “status byte” with an assigned physical meaning.
4. When the same control path continues, it increments `FFFF1990 + 0x25` (`FFFF19B5`). If that counter reaches at least four, execution enters the later latch check at `0x26B76`; both branches rejoin at `0x26BAA`, where `0x26BAC–0x26BAE` masks off bit 7 and writes the updated byte to `FFFF1E55`.

Thus the ISR can set and subsequently clear the latch. The callback dispatch occurs earlier in the ISR than these set/clear instructions, so this logic does not establish that the latch is initialized before a timing callback in the same ISR invocation. It can affect subsequent timing updates.

The code and branch predicates establish set/clear mechanics only. They do not establish the physical meaning of the ROM selector or the counter.

## 4. Startup implication

The normal `Poweron_Reset` route reaches `sub_2AA4` and selected RAM initializers such as `sub_275C`; the reviewed initializer does not clear the broad `FFFF1000..FFFF3B85` region containing `FFFF1992` and `FFFF1E55`.

A separate conditional command/service route can clear a broad RAM range that includes these locations, but the reviewed evidence does not establish that this path executes on every engine start. It is therefore not justified to assume that `FFFF1E55.bit7` is always clear before the first timing-state update.

The newly identified ISR writer/clearer resolves the earlier assumption that the timing updater itself was the only identified setter. It does **not** close the initial-state question: the pre-first-update value and whether a particular boot path runs the conditional RAM clear remain unresolved.

## 5. Timing-reference disposition

- `FFFF1992` remains a recurrent, state-dependent, bounded timing target.
- `0x82D4` is a zero-state seed that can be used again after the latch is cleared; it is not an MBT/base-advance calibration.
- The `0x0A0F2` contribution remains a provisional requested-angle surface in the ECU's downstream command-coordinate path. Its X-axis physical domain is not established.
- The PID `$0E` / `FFFF85CB` relationship establishes a degree-BTDC diagnostic command coordinate in the ordinary no-extra-offset branch, not an MBT reference.
- No target-proven MBT calculation/reference, cylinder-TDC anchoring, or complete physical spark-phase reference has been located.

**Next discriminator:** establish the pre-first-update value of `FFFF1E55` for each actual startup route, including whether the conditional command/service RAM clear is invoked during ordinary start. Do not infer this from the ISR's later set/clear activity.

## 6. Evidence boundary

This is an instruction-level static result from the pinned target listing. The ISR proves that the latch can be changed during runtime and that the updater may re-seed `FFFF1992` to zero when it next observes a clear latch. It does not prove the first state at key-on, an MBT angle, an engineering unit for the other signed correction inputs, or the actual spark event's absolute crank-angle reference.

**Disposition:** RECORD_ONLY. `CONTROL/WO90274.md` remains IN_PROGRESS and is not modified.
