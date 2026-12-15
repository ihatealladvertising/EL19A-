# EL19A WO90278 — normal-path interrupt mask and F2 seed chain (V8)

**Status:** ADDITIVE RECORD_ONLY continuation; WO90278 remains **IN_PROGRESS**.
**Target:** `VERSA f501.bin` · SH705822N · FID `8CMCKRN5`
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**Pinned LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
**Corrected RAM xref:** `WO65803_ram_byte_bit_xref_corrected.tsv`, 22,308 rows, blob `2e7771338842e6700874ca00bfafea5fe8f1ceee`.
**Execution:** RECORD_ONLY. No ROM/LST/A2L/XML/workbook/Findings/tool source changed.

## 1. Path A interrupt masking: fill precedes first ordinary interrupt delivery

V7 distinguishes Path A (conditional branch from `Poweron_Reset` to `loc_26BE`) from Path B (TRAPA #0x3E → `alt_Poweron_Reset` → `INT_TRAPA62`). This section resolves the pre-fill interrupt window on Path A.

The Path A call sequence is:

`Poweron_Reset → loc_26BE → sub_2AA4`

`sub_2AA4` calls, in order:

1. `sub_281E`
2. `sub_2832`
3. `sub_283E`
4. `sub_2898`
5. `sub_258C`
6. `sub_2562` (which calls `sub_2478` / `loc_24C2`)
7. `sub_275C` — RAM fill
8. `sub_28EE`, `sub_2982`, `sub_41D6`, then the `loc_DD0` continuation

The pre-fill routines and their nested helpers were checked for SR writes; none executes `ldc sr` before `sub_275C`. The SH7058 reset SR interrupt mask is `I=15` (all mask levels blocked; Renesas SH7058 hardware manual). The first explicit mask lowering in the Path A startup sequence is in `sub_3A0` at `0x3C0–0x3C8), after `sub_2AA4` has completed; raw bytes at `0x3C0–0x3C9` are `00 02 91 67 20 19 CB E0 40 0E`, ending in `ldc r0,sr` with `I=14`.

Therefore, on Path A under the documented reset SR state, the timer-register setup performed by `sub_2898` precedes the RAM fill, but interrupt delivery remains masked until after the fill. The first ATU02/ATU12 handler event on this path occurs after the `sub_275C` fill has established the following RAM bytes:

| Address | Fill value | Consequence |
|---|---:|---|
| `FFFF85C4` | `00` | initial selector is zero |
| `FFFF866D` | `00` | ATU02 bit-7 reset branch is selected initially |
| `FFFF866F` | `4C` | bit 6 is set; ATU12 takes its bit-6-set path |
| `FFFF8684` | `00` | initial latch bit 7 is clear |

This is conditional on Path A. Path B does not run `sub_2AA4 → sub_275C`.

## 2. Path A first ATU02 state transition

The ATU02 handler tests `FFFF866D.bit7` at `0x25E0A). With Path A's post-fill value `FFFF866D=0), its first event takes the clear-bit branch:

- write zero to `FFFF1132` at `0x25EA6`;
- set `FFFF8684.bit7` at `0x25EAE`;
- clear `FFFF866D.bit7` at `0x25EB4).

Thus the first ATU02 event initializes its status counter `FFFF1132` to zero before the subsequent status dispatch, even though `FFFF1132` itself is not part of the `sub_275C` fill.

Later in the same handler, the code at `0x25FC2–0x25FD6` conditionally sets `FFFF866D.bit7` again after comparing the GBR-relative status counter with the ROM threshold at `0x8E42). This is the state transition that can arm the increment branch for a later ATU02 event; it is not a separate startup initializer.

The corrected xref has no FFFF1132 writer outside the ATU02 handler. The two resolved writes are `0x25EA6` (reset) and `0x25EEE` (increment).

## 3. ATU12 selector seed is driven by FFFF1101, not prior F2

The ATU12 path at `0x27212` tests `FFFF866F.bit6`:

- If clear, it branches to `loc_276AC), sets bit 6, writes zero to `FFFF1101` at `0x276B6`, then increments that byte and writes it at `0x276D2`.
- If set, it uses the alternate path at `0x26FFE–0x27022), which increments the existing `FFFF1101` value with UBYTE saturation at `0xFF`, then writes it back.

At `0x27546–0x27558), the handler reads `U8[FFFF1101]`. If the value is below five, it indexes the ROM sequence at `0x13C1E`; if it is five or greater, it substitutes zero. The sequence prefix is `0,3,1,4,2`.

The resulting byte is written to both destinations:

- `0x27560`: `GBR+0xF2 = FFFF1146`
- `0x27562`: `FFFF85C4)

**Bounded producer conclusion:** regardless of the first-use value of `FFFF1101`, the ATU12 seed output is always in `0..4`. It does not use the previous F2 byte as its index.

For Path A, `FFFF866F=0x4C) means bit 6 is initially set, so the first ATU12 event increments the existing `FFFF1101` value before mapping. If that unknown initial value is (n), the first output is:
- (n=0 ightarrow 3)
- (n=1 ightarrow 1)
- (n=2 ightarrow 4)
- (n=3 ightarrow 2)
- (n\ge4 ightarrow 0)

For Path B, if bit 6 is clear, the handler first resets `FFFF1101` to zero and increments to one, yielding table value `3`; if bit 6 is set, it increments the existing value and still clamps the table index to the safe prefix.

## 4. FFFF1101 writer census and ATU02 table clamp

Filtering the 22,308-row corrected RAM xref for exact `FFFF1101` gives ten accesses, all in the two ATU handlers:

| PC | Handler | Access |
|---:|---|---|
| `0x26968` | ATU02 | read |
| `0x26AA2` | ATU02 | write zero |
| `0x26BD6` | ATU02 | write zero |
| `0x26FFE` | ATU12 | read |
| `0x27022` | ATU12 | write incremented value |
| `0x27230` | ATU12 | read |
| `0x27546` | ATU12 | read for table map |
| `0x276B6` | ATU12 | write zero on bit-6-clear path |
| `0x276B8` | ATU12 | read |
| `0x276D2` | ATU12 | write incremented value |

No separate initialization write to `FFFF1101` appears in this corrected-xref population. The ATU02 path at `0x26968–0x26976` also checks the value against five before indexing `0x13C1E); values five or greater select zero. Thus the identified `FFFF1101 → 0x13C1E` table accesses are bounded on both ATU02 and ATU12 paths.

## 5. F2 consumer remains the unresolved bound

The corrected xref for `FFFF1146` shows reads and writes only in the ATU02/ATU12 handlers. The resolved writes are:
- ATU02: `0x26A9E`, `0x26C9E`
- ATU12: `0x27560`

A critical ATU02 status-0B path at `0x268BC` reads `GBR+0xF2 = FFFF1146` and uses that byte as an index into `0x13C23`, then writes the result to `FFFF85C4` at `0x268CA`. There is no range check between the F2 read and the `0x13C23` table access. The table prefix is identity `0,1,2,3,4`; an F2 value above four would read beyond that prefix.

The ATU12 path writes F2 from its bounded `FFFF1101 → 0x13C1E` mapping. The ATU02 feedback paths also write F2. But the relative order of the first ATU12 seed, the relevant ATU02 feedback writes, and the first status-0B F2 read is not established. Path A's fill does not cover FFFF1146. V4's conditional command zero-fill includes FFFF1146 and FFFF1101, but it is a command-dispatch path, not an identified pre-first-event startup call.

Therefore:
- ATU02/ATU12 producers using `FFFF1101 → 0x13C1E` are bounded to `0..4`.
- The ATU12 seed writes a bounded F2/C4 pair.
- The status-0B F2 consumer remains potentially unbounded if it executes before a bounded F2 producer or command clear.
- Do not promote a global maximum selector until that event ordering or first-use F2 value is proven.

## 6. Path B and remaining unknowns

Path B enters `alt_Poweron_Reset → INT_TRAPA62` and does not run `sub_275C`. Its first-use values for `FFFF85C4`, `FFFF866D`, `FFFF866F`, `FFFF8684`, `FFFF1101`, and `FFFF1146` are not established by the target startup chain. The ATU31 wait counter `FFFFB62A` remains uninitialized by resolved target-side writers on either path.

**Next discriminator:** establish Path A versus Path B at runtime, then resolve whether the ATU12 bounded seed or ATU02 status-0B F2 consumer runs first. Do not broaden beyond reset-state selection and the timer event ordering needed to settle that dependency.

WO90278 remains **IN_PROGRESS / RECORD_ONLY**. DAD6 active rows remain selectors 1–4 in the identified reader; selector zero bypasses it; DAB6 remains held; no global maximum or physical semantics are promoted.
