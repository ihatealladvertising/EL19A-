# EL19A WO90278 — ATU31 counter first-use and startup-arm reconciliation (V6)

**Status:** ADDITIVE RECORD_ONLY continuation; WO90278 remains **IN_PROGRESS**.
**Target:** `VERSA f501.bin` · SH705822N · FID `8CMCKRN5`
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**ROM Git blob:** `3c0b1a261a13801ecd703ba05f8f4e88d8bb4267`
**Pinned LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
**Corrected RAM xref:** `WO65803_ram_byte_bit_xref_corrected.tsv`, 22,308 rows, blob `2e7771338842e6700874ca00bfafea5fe8f1ceee`.
**Execution:** RECORD_ONLY. ROM/LST read-only; no A2L, XML, workbook, Findings or tool source changed.

## 1. Scope and relationship to V5

V5 corrected the wait address to `FFFF8641.bit0` and identified its conditional set in `INT_ATU31_IMI3A`. V6 follows only the exact `INT_TRAPA62` setup chain that arms the interrupt path and audits initialization coverage for `FFFFB61C+0x0E = FFFFB62A`. This is directly relevant to the unresolved first-use selector/handshake question; no broad SCI/parser or unrelated reset trace is included.

V3 remains controlling for the DAD6 caller guard, selector-zero bypass, active rows 1–4, DAB6 hold, and the later `sub_275C` fill boundary. V4 remains controlling for conditional command zero-fill and unchecked F2 ROM indexing. V5 remains controlling for the `FFFF8641.bit0` wait/set address.

## 2. Startup chain arms the timer path before the wait

The target reset path is:

1. `Poweron_Reset` executes `trapa #0x3E` at `0x26BC`.
2. `INT_TRAPA62` enters at `0x25004` and calls `sub_24D98` at `0x2508A`.
3. `sub_24D98` calls `sub_246EC` at `0x24D9A`, then branches to `loc_24B08` and returns.
4. `sub_246EC` calls `sub_24310`, `sub_243AE`, `sub_246AA`, `sub_259C4`, `sub_25860`, `sub_25A08`, `sub_258A4`, `sub_25898`, `sub_246B4`, and `sub_246D8`.
5. `sub_24310` clears the ATU-II TSR3 register at `FFFFF480` (`ATUII_TSR3_W`) at `0x24354–0x2435A`.
6. `sub_243AE` uses the ATU-II register base `FFFFF420` and writes UWORD `1` to base+`0x0E = FFFFF42E` at `0x243D4–0x243D6`. Raw target bytes at `0x243D4` are `E0 01 81 67`.
7. The same setup chain calls `sub_246B4`, which configures ATU0 as already recorded in V3.
8. Back in `INT_TRAPA62`, the interrupt mask is restored/unmasked at `0x2508E–0x25094`; the handler polls `U8[FFFF8634+0x0D] = U8[FFFF8641]` at `0x25098), testing bit 0 and looping while clear.

Raw-ROM checks:
- `0x24D98–0x24D9F`: `4F 22 BC A7 00 09 AE B3`.
- `0x243D4–0x243D7`: `E0 01 81 67`.
- `0x2508A–0x2509D`: `BE 85 C0 03 55 D4 02 02 22 E9 42 0E 96 27 84 6D C8 01 89 FC`.
- V5's raw checks for the handler setter and wait instruction remain unchanged.

This establishes that the TRAPA startup path configures the ATU-II and ATU0 paths before entering the `FFFF8641.bit0` wait. No physical meaning is assigned to the status bit.

## 3. Exact counter equation and handshake set

`INT_ATU31_IMI3A` begins at `0x2040C`; its prologue loads `r11 = FFFFB61C` at `0x20432`.

`counter = U16[FFFFB61C + 0x0E] = U16[FFFFB62A]`.

| PC | Operation | Effect |
|---:|---|---|
| `0x20444` | `mov.w @(0x0E,r11),r0` | read counter |
| `0x20448` | `add #1,r12` | increment |
| `0x2044C` | `mov.w r0,@(0x0E,r11)` | write incremented counter |
| `0x20484–0x20488` | compare incremented value with `0x0A` | continue only if equal |
| `0x2048A–0x2048E` | read `FFFF8641`, OR `0x11`, store | set bit 0 and bit 4 |
| `0x20490–0x20492` | write `IVECT1` to `[r11+0x0E]` | reset counter to zero |

Raw bytes at `0x20444–0x2044D` are `85 B7 6C 03 7C 01 60 C3 81 B7`; V5 checked the status-byte setter bytes `60 23 CB 11 C0 0D`.

The ISR also maintains a separate UWORD counter at `FFFFB61C+0x10 = FFFFB62C), incremented at `0x2044E–0x20456` and reset when it reaches four at `0x2047C–0x2047E`. Do not conflate it with the bit-0 handshake counter.

## 4. Corrected-xref writer census for FFFFB62A

Filtering the full 22,308-row WO65803 corrected RAM xref for `FFFFB62A` yields exactly three rows:

| PC | Access | Function |
|---:|---|---|
| `0x20444` | UWORD read | `INT_ATU31_IMI3A` |
| `0x2044C` | UWORD write | `INT_ATU31_IMI3A` |
| `0x20492` | UWORD write | `INT_ATU31_IMI3A` |

Both writes are inside the handler: increment writeback and reset-to-zero. **No separate pre-first-event initialization write to FFFFB62A appears in this corrected-xref population.**

Two adjacent-field writes at `0x2383C` and `0x23842` target `FFFFB618` from `GBR=FFFFB614` plus `0x04`; they do not target FFFFB62A. The separate FFFFB62C counter likewise has only its ISR read/increment/reset rows in the corrected xref.

This is a bounded, listing-anchored negative result. It does not exclude every computed-pointer alias, DMA write, loader-side initialization, or retained-RAM behavior outside the target listing.

## 5. Initialization coverage and first-use result

The audited `INT_TRAPA62 → sub_24D98 → sub_246EC` chain does not write FFFFB62A. The later `sub_2AA4` main initialization call occurs only after the TRAPA handler returns; `sub_2AA4` calls `sub_275C` at `0x2AC2`, whose fill range is `FFFF8500..FFFF889C`, not FFFFB62A.

V4's conditional command clear also cannot initialize this counter: its first zero-fill interval is end-exclusive at `FFFFB614`, stopping before `FFFFB61C` and FFFFB62A. Its second interval is `FFFF1000..FFFF3B86`.

**First-use disposition:** the initial UWORD at FFFFB62A is not established by the audited target startup code or corrected-xref population. The first ATU31 interrupt increments that unknown value; the handshake bit is set only when the incremented UWORD equals ten. Do not assume the counter starts at zero or infer a fixed interrupt count/time to release the wait.

ATU0 is also configured before the wait and before the later `sub_275C` fill. This preserves V3's concern that ATU02 activity may overlap the wait window; this trace does not establish first ATU02/ATU12 event order or first-use values of `FFFF1132`, `FFFF1146`, `FFFF866D`, `FFFF8684`, or `FFFF85C4`.

## 6. Disposition and next discriminator

**Confirmed:** the TRAPA startup path configures ATU-II and ATU0 before polling `FFFF8641.bit0`; `INT_ATU31_IMI3A` sets the waited-on bit only when incremented UWORD FFFFB62A equals ten, then resets that counter; the corrected xref shows no separate pre-first-event initializer.

**Still unresolved:** loader/alternate-reset or retained-RAM initialization of FFFFB62A; possible non-CPU/DMA or unresolved computed aliases; first ATU02/ATU12 event order; first-use selector/F2/latch state; global selector maximum.

**Next discriminator:** inspect only the exact loader/alternate-reset handoff preceding `INT_TRAPA62`, if an available target loader image or entry trace can establish whether FFFFB62A is initialized before ATU-II is armed. Do not reopen broad SCI/parser or general reset tracing without a concrete pointer.

WO90278 remains **IN_PROGRESS / RECORD_ONLY**. No selector maximum, DAD6 extent, physical units, sensor identity, actuator role, or calibration semantics are promoted.
