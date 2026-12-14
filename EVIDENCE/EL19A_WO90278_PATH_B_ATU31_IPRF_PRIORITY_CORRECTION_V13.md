# EL19A WO90278 — Path B ATU31 priority established; prior IPRF blocker corrected (V13)

**Status:** ADDITIVE CORRECTION / RECORD_ONLY. WO90278 remains **IN_PROGRESS**.
**Target:** `VERSA f501.bin` · SH705822N · FID `8CMCKRN5`
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**Pinned LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
**Execution:** RECORD_ONLY. No ROM/LST/A2L/XML/workbook/Findings/tool source changed.

## 1. Correction to V10/V12 IPRF dependency statement

The earlier V10/V12 records correctly established that Path B is selected for the pinned target, but incorrectly stated that the target-side `sub_259C4` setup did not establish a nonzero IPRF[15:12] value. That conclusion came from an incomplete read of the routine and is withdrawn.

The pinned LST shows that `sub_259C4` writes the complete IPR register block beginning at `FFFFED00`, including IPRF at offset `+0x0A`. The literal at `0x259FE` is `0x6FFF`, stored at `0x259DE` to `[FFFFED00 + 0x0A] = FFFFED0A`.

Per the SH7058 vector/IPR mapping already used in V14:
- ATU31 / IMI3A uses IPRF[15:12].
- `IPRF = 0x6FFF` therefore gives **ATU31 priority 6**.

Thus the initial Path B ATU31 priority is configured by target ROM code. A loader-side nonzero IPRF write is **not required** to explain the initial priority setup, provided no later IPRF-clearing path executes before the first eligible ATU31 event.

## 2. Exact `sub_259C4` IPR register writes

Base register pointer:
- `0x259C4–0x259C6`: R5 = `0xFFFFED00`.

| Offset | Register | Value written | Source / operation |
|---:|---|---:|---|
| `+0x00` | IPRA | `0xFFFF` | R6 = `0xFFFFFFFF`, UWORD store |
| `+0x02` | IPRB | `0xFFFF` | R0 copied from R6 |
| `+0x04` | IPRC | `0xF7F8` | ROM word `0x259FC` |
| `+0x06` | IPRD | `0xFF8A` | immediate `0xFF8A` |
| `+0x08` | IPRE | `0xFFFF` | `0xFF8A + 0x75` |
| `+0x0A` | IPRF | **`0x6FFF`** | ROM word `0x259FE` |
| `+0x0C` | IPRG | `0xAFFF` | ROM word `0x25A00` |
| `+0x0E` | IPRH | `0xFFFF` | R6 |
| `+0x10` | IPRI | `0xFFFF` | R6 |
| `+0x12` | IPRJ | `0x8FFF` | ROM word `0x25A02` |
| `+0x14` | IPRK | `0x798F` | ROM word `0x25A04` |
| `+0x16` | IPRL | `0xF9F9` | ROM word `0x25A06` |

The final delay-slot store at `0x259FA` writes zero to `[R5+0x18]`, after the RTS instruction. The IPRF conclusion does not depend on that trailing ICR write.

## 3. Initial Path B eligibility window

The target reset-state computation and branch are established in V12: Path B is selected for the pinned ROM.

The Path B startup chain is:
`Poweron_Reset → TRAPA #0x3E → alt_Poweron_Reset → INT_TRAPA62 → sub_24D98 → sub_246EC → sub_259C4`.

`sub_259C4` is called at `0x246FC). The `INT_TRAPA62` setup then reaches `loc_2508E), where it restores SR using mask `0xFFFFFF0F`, clearing the SR IMASK field before polling `FFFF8641.bit0` at `0x25098).

Therefore, within the published direct writer inventory and the observed setup order:
- IPRF[15:12] is set to 6 before the wait loop.
- The SR mask is lowered to 0 at the wait loop.
- ATU31/IMI3A at priority 6 is eligible to interrupt and execute its handler.

This resolves the **priority-zero** blocker. It does not yet prove that the handler reaches the handshake condition or that the wait bit is set on the first event.

## 4. Remaining first-use counter uncertainty

V6 remains controlling for `FFFFB62A`:
- The ISR reads and increments UWORD `FFFFB62A`.
- It sets `FFFF8641.bit0` only when the incremented counter equals `0x0A), then resets the counter to zero.
- The corrected 22,308-row RAM xref has only the ISR read/increment/reset accesses; no separate pre-first-event initializer is present in that xref.
- Neither Path A's fill nor Path B's audited startup chain initializes `FFFFB62A`.

Therefore ATU31 is interrupt-eligible, but the first-use counter value and the event on which the handshake bit becomes set remain unresolved. Do not assume the counter starts at zero or infer a fixed number of events/time to release the wait.

## 5. Later full-IPR clear path remains a separate risk

`sub_31070` writes zero to all IPR words from `FFFFED00` through `FFFFED16`, then sets IPRK=`0x0F00` and IPRL=`0x00E0`. This clears IPRF as well as IPRC/IPRD.

Its two direct callers are:
- `0x30BFA`, reached from `sub_30B2C` when the state field at `GBR+0x33C` is below 3; the caller first writes state value 3.
- `0x30CCE`, reached from the alternate branch at `loc_30C7E` when the same state field is below 3.

`sub_30B2C` is called by `sub_2C574` at `0x2C548`. The `sub_2C574` command handler is reached from `sub_2C220` and from `sub_2C74E`; the inspected dispatches test `FFFF8003` for command byte `0x34`.

This is a real later full-IPR clear path, but the inspected evidence does **not** place it inside the initial `INT_TRAPA62 → sub_24D98 → sub_246EC` setup chain. Whether it is reached from a callback/command path after the wait is released, and whether it can clear IPRF while the handshake still needs ATU31, remains open. Do not treat the existence of `sub_31070` as proof it runs before the first ATU31 event.

## 6. Corrected disposition and next step

**Resolved:**
- Path B is selected for the pinned target ROM (V12).
- `sub_259C4` sets IPRF=`0x6FFF`; ATU31 priority is 6.
- The initial Path B setup lowers SR IMASK before the `FFFF8641.bit0` wait; ATU31 is eligible under the configured priority.
- The prior claim that loader-side IPRF setup is needed for initial ATU31 eligibility is withdrawn.

**Still unresolved:**
1. First-use value and release event for `FFFFB62A).
2. Whether the `sub_31070` command/state path can execute during the continuing Path B service loop and clear IPRF after the handshake.
3. Any computed/indirect IPRF aliases outside the direct setup/clear routines.
4. First ATU31 versus ATU02/ATU12 event order after IPR setup.

**Next bounded discriminator:** trace only the `FFFFB62A` initialization/first-use boundary and the post-handshake reachability of `sub_31070`. Keep the loader search secondary; it is no longer required to explain the initial IPRF priority. Do not widen into SCI/parser semantics or assign physical meaning.

WO90278 remains **IN_PROGRESS / RECORD_ONLY**. No selector maximum, physical units, sensor identity, actuator role, or calibration semantics are promoted.
