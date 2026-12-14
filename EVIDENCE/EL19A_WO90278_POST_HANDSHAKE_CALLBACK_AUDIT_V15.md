# EL19A WO90278 — post-handshake callback/dispatch audit for sub_31070 (V15)

**Status:** ADDITIVE RECORD_ONLY continuation; WO90278 remains **IN_PROGRESS**.
**Target:** `VERSA f501.bin` · SH705822N · FID `8CMCKRN5`
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**Pinned LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
**Execution:** RECORD_ONLY. No ROM/LST/A2L/XML/workbook/Findings/tool source changed.

## 1. Slot 71 continuation closed at direct-call level

The 122-entry `sub_20DCE` callback table entry at `0x21998` is `0x31864`. It branches to `loc_314E0`.

The inspected `loc_314E0` body (`0x314E0–0x31860`) contains data/state reads and writes but no `JSR`, `BSR`, or indirect call instruction. It therefore cannot directly reach `sub_31070` or either direct caller. This closes the specific slot-71 branch as a direct source of the later IPRF clear.

## 2. Other relevant callback entries

The table's other entries in the nearby control-code ranges were checked:

- Slot 35: `0x21908 → loc_3C478`. It calls `sub_3E2D2`, `sub_3D9FC`, `sub_3E30C`, `sub_3E390`, `sub_401F4`, `sub_3E67C`, `sub_3F390`, `sub_4035C`, `sub_403D8`, `sub_4110C), and further routines. The Gemini-highlighted `sub_403D8` is present; no direct call to `sub_31070` or its two direct callers is present in the inspected callback body.
- Slot 78: `0x219B4 → loc_2B31E`. This routine updates state bytes and may call `sub_BE352`; it returns at `0x2B356). It does not directly call `sub_31070` or either direct caller.
- Slot 114: `0x21A44 → loc_30F48`. The inspected body through its return at `0x3104A) performs state/data operations; no call to `sub_31070` or either direct caller is present.

The 122-entry table contains no direct pointer to `sub_31070`, `sub_30B2C`, `sub_2C574`, `sub_2C220), or `sub_2C74E`.

## 3. Separate `0x13AD8` dispatch targets

The post-`sub_20DCE` dispatch uses `U32[0x13AD8 + 4×index]` with the index from `[FFFFB638+0x38]). The first three entries are:

| Index | Target | Inspected behavior |
|---:|---:|---|
| 0 | `0x24BCC` | RTS/NOP stub |
| 1 | `0x24E50` | calls `sub_86118`, `sub_24EA8`, `sub_24F42`, then branches to `loc_24F48` |
| 2 | `0x24BD0` | calls `sub_9AA0A`, `sub_AD070`, `sub_8157A`, `sub_2A11C`, `loc_23830`, `sub_9A8AC), and related setup helpers |
| — | `0x3C8F3C87` | data word, not an established fourth code target |

No direct call to `sub_31070` or its direct caller chain appears in the inspected entry blocks. The `sub_24BD0` / `sub_24E50` deeper helper trees are not exhaustively closed for arbitrary computed function-pointer aliases, so this is a direct-call boundary, not a proof that every indirect route is impossible.

## 4. Direct clear path remains a separate command/state route

The only direct callsites to `sub_31070` in the pinned LST remain:
- `0x30BFA), in `sub_30B2C` after the state field is set to 3.
- `0x30CCE), in the alternate state branch.

The direct caller path is:
`sub_2C220` or `sub_2C74E` → `sub_2C574` → `sub_30B2C` / alternate branch → `sub_31070`.

The inspected Path B post-handshake callback table and the direct entries of the `0x13AD8` dispatch do not directly invoke that chain. The later IPRF clear therefore remains possible through other command/state activity or an untraced indirect alias, but it is not established as part of the Path B initial wait release or the audited callback dispatches.

## 5. First-use counter disposition unchanged

`FFFFB62A) remains unresolved:
- V6's corrected-xref census contains only the ISR read at `0x20444), increment write at `0x2044C), and reset write at `0x20492).
- The audited Path B startup chain does not initialize it.
- The first ATU31 ISR increments the unknown UWORD and sets `FFFF8641.bit0` only if the incremented value equals ten.
- The `INT_TRAPA62` loop branches while the bit is clear; the post-handshake service loop runs only after the bit is set.

No zero-start assumption or fixed event/time count is permitted.

## 6. Next discriminator

The target-side direct call paths no longer show a pre-first-event IPRF blocker. The remaining bounded work is:
1. Keep `FFFFB62A` first-use unresolved unless a matching loader image, entry-state capture, or non-CPU writer is found.
2. If continuing the indirect audit, inspect only the deeper `sub_24BD0` / `sub_24E50` helper paths for a call into `sub_2C220`, `sub_2C74E), or `sub_30B2C`; do not reopen broad SCI/parser work.
3. Continue with the next Gemini-designated selector/state trace once the first-use counter evidence boundary is documented.

WO90278 remains **IN_PROGRESS / RECORD_ONLY**. No physical semantics, selector maximum, or calibration promotion.
