# EL19A WO90278 — reset-state byte evaluated from target ROM; Path B confirmed (V12)

**Status:** ADDITIVE CORRECTION / RECORD_ONLY. WO90278 remains **IN_PROGRESS**.
**Target:** `VERSA f501.bin` · SH705822N · FID `8CMCKRN5`
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**Pinned LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
**Execution:** RECORD_ONLY. No ROM/LST/A2L/XML/workbook/Findings/tool source changed.

## 1. V11 correction to the correction

V11 correctly identified that `Poweron_Reset` tests a computed reset-state byte before the signature comparison, but incorrectly left that byte unresolved. The two input bytes are read from fixed ROM addresses `0x8000` and `0x8080`; both are present in the pinned target ROM and can be evaluated directly. Therefore the earlier computed-byte gates are not unknown for this image.

V10's final Path B conclusion is restored, now with the complete byte-level derivation below. V11's statement that Path A/Path B remained unresolved is superseded.

## 2. Exact input bytes from the hash-pinned ROM

Raw ROM read from `VERSA f501.bin`:

| ROM address | Byte |
|---:|---:|
| `0x8000` | `0xFF` |
| `0x8080` | `0xEE` |
| `0xFFF80` | `0x01` |
| `0xFFF84..0xFFF87` | `4E 48 55 F9` |

The target ROM identity is pinned by the SHA-256 above. These are ROM offsets, not assumed live RAM contents.

## 3. Reconstruct the computed reset-state byte

The pinned LST at `Poweron_Reset` (`0x264C`) gives this exact sequence:

- `0x267E`: load address `0x8000` into R5.
- `0x2682`: load address `0x8080` into R2.
- `0x2684`: read byte `[R2]` (ROM `0x8080`) into R6.
- `0x2686`: read byte `[R5]` (ROM `0x8000`) into R2.
- `0x268A–0x268C`: zero-extend R6 and OR `0xF0`.
- `0x268E–0x2690`: zero-extend R2 and AND with that result.
- `0x2692`: zero-extend the resulting byte into R2.
- `0x2696`: zero-extend R5 (initialized to `0xFFFFFFFF`) to `0xFF`.
- `0x2698`: compare `0xFF` against the computed byte.
- `0x26A4`: compare the computed byte against `0xF0`.

Exact arithmetic:

`U8[0x8080] = 0xEE`

`0xEE OR 0xF0 = 0xFE`

`U8[0x8000] = 0xFF`

`0xFF AND 0xFE = 0xFE`

Therefore the computed reset-state byte is **`0xFE`**.

## 4. Evaluate every reset-dispatch gate

1. At `0x2698`, `0xFE == 0xFF` is false; the `bt/s loc_26BE` is not taken.
2. At `0x26A4`, `0xFE >= 0xF0` is true; the following `bf loc_26BE` is not taken.
3. At `0x26AC–0x26AE`, `U32[0xFFF84] = 0x4E4855F9`, exactly equal to the comparison constant loaded at `0x26AA`.
4. The `bt loc_26B8` at `0x26B0` is taken. The `0xFFF80.bit0` test at `0x26B2–0x26B6` is skipped.
5. Execution reaches `0x26BC`, executes `TRAPA #0x3E`, and dispatches through the recorded vector to `alt_Poweron_Reset` at `0x21A9C`, which sets SP/VBR and jumps to `INT_TRAPA62` at `0x25004`.

**Target-specific result: Path B is selected by the static contents of this pinned ROM.** This is no longer an inference from the signature alone; it follows from the complete reset-state computation and branch evaluation.

## 5. Consequences for WO90278

- The target's selected startup path is Path B; it does not execute `sub_2AA4 → sub_275C` on the observed TRAPA/alternate-reset route.
- Path A's fill and selector-seed closure cannot be used as first-use evidence for this target's selected path.
- The Path B ATU31/IPRF question is now an active target-specific dependency, not merely a conditional branch analysis.
- V6/V7 still establish that `FFFFB62A` has no resolved separate initializer in the audited target startup chain; its first-use value remains unknown.
- V9's 256-slot DAD6 addressability remains structural. Runtime selector subset and first-use F2/selector values remain unresolved.

## 6. Next bounded discriminator

Continue the loader-to-ROM / Path B handoff investigation:

1. Determine whether a pre-ROM loader or retained-state mechanism writes IPRF[15:12] / `FFFFED0A` before the Path B wait is armed.
2. Determine whether the actual reset mode initializes IPR registers to zero or preserves prior IPR state.
3. Complete a narrow computed/indirect alias census for IPRF[15:12], distinguishing reads, full-register clears, and nonzero writes.
4. Only after ATU31 eligibility is established, resolve first ATU31 versus ATU02/ATU12 event ordering and the `FFFFB62A` first-use counter value.

The current repository contains the pinned target ROM and related `.dat` archive, but the archive inventory contains 19 `.dat` images and no separately named loader executable or runtime register-state capture. Treat loader-side initialization as unproven unless a matching loader image or capture is located.

No selector maximum, physical units, sensor identity, actuator role, or calibration semantics are promoted. WO90278 remains **IN_PROGRESS / RECORD_ONLY**.
