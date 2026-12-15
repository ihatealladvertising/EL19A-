# WO90190 — Trace 0x1007E / 0x1008E in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90190.

## Roots

| Root | Bytes | GE uint16 (8) |
|---|---|---|
| 0x1007E | `00 32 00 0A 00 05 00 02 00 02 00 02 00 02 00 02` | 50, 10, 5, 2, 2, 2, 2, 2 |
| 0x1008E | `00 01 00 01 00 01 00 02 00 04 00 0F 00 32 00 32` | 1, 1, 1, 2, 4, 15, 50, 50 |

Both roots are 16-byte / 8×uint16 contiguous tables (no padding observed). Geometry matches the resolver's `?×8` label as a flat 8-entry count; no 2-D shape is proven.

## Caller and shared setup

Caller `sub_90384` / entry `0x000905A0`, function prologue sets `gbr = 0xFFFF9694` (`word_906AC`). All `gbr` offsets below are relative to `0xFFFF9694`. Both roots share helper `sub_22F54` (helper 0x22F54) and output pointers `0x112AA` (0x1007E) / `0x112BA` (0x1008E).

Each root is selected by a byte-valued branch selector:
- 0x1007E: selector at gbr+`h'4D'` = `0xFFFF96E1` (written at `0x00090A22` from the branch logic at `0x00090A00`-`0x00090A20`).
- 0x1008E: selector at gbr+`h'4B'` = `0xFFFF96DF` (written at `0x00090C70` from `0x00090C48`-`0x00090C6E`).

The selector value is re-read and compared to 1/2/3/4 at `0x00090A42` (0x1007E) and `0x00090C9C` (0x1008E).

## Callsite 0x00090A70 — 0x1007E

Branch on selector (`0x00090A42`-`0x00090A54`):
- `=1`: `r0 = 0`, stores zero to `gbr+h'28'` = `0xFFFF96BC`; no table read (branch-bounded no-read path).
- `=4`: `r6 = 0x915C` (`off_90B74`), `mov.w @r6,r0` reads word at `0x0000915C`; store to `0xFFFF96BC`.
- `=3`: `r5 = 0x9024` (`off_90B78`), `mov.w @(2,r5),r0` reads word at `0x00009026`; store to `0xFFFF96BC`.
- `=2` (table path): `r2 = 0xFFFF2150`, `r0 = 0x51`, `shll2` → `0x144`, `r4 = 0x1007E`, `r6 = mov.w @(r0,r2)` = word at `0xFFFF2294`, `r5 = 0x112AA`, `r2 = 0x22F54`, `jsr @r2` at `0x00090A70` with delay-slot `extu.w r6,r6`. Result `r0` stored to `0xFFFF96BC` at `0x00090A7A`.

Catalog query `r6 <- FFFF2294` is confirmed exactly (0xFFFF2150 + 0x144). Catalog destination `FFFF96BC:w@90A7A` is confirmed.

## Callsite 0x00090AAE — second 0x1007E lane

Selector re-read from `0xFFFF96E2` (gbr+`h'4E'`) at `0x00090A7C`; branch `0x00090A80`-`0x00090A8E`:
- `=1`: zero to `0xFFFF96BE` (`gbr+h'2A'`).
- `=4`: word at `0x0000915C`; store `0xFFFF96BE`.
- `=3`: word at `0x00009026`; store `0xFFFF96BE`.
- `=2`: `r6 = word @ 0xFFFF2294` (`0x00090AA8`), `r4 = 0x1007E`, `r5 = 0x112AA`, `jsr @r2` at `0x00090AAE` with delay-slot `extu.w r6,r6`; `r0` stored to `0xFFFF96BE` at `0x00090AB8`.

## Callsite 0x00090CCA — 0x1008E

Selector `0xFFFF96DF` re-read at `0x00090C9C`; branch `0x00090CA0`-`0x00090CAE`:
- `=1`: zero to `gbr+h'24'` = `0xFFFF96B8`.
- `=4`: `r6 = 0x915A` (`off_90D90`), `mov.w @r6,r0` reads word at `0x0000915A`; store `0xFFFF96B8`.
- `=3`: `r5 = 0x9024`, `mov.w @r5,r0` reads word at `0x00009024`; store `0xFFFF96B8`.
- `=2`: `r6 = word @ 0xFFFF2294` (`0x00090CC4`), `r4 = 0x1008E`, `r5 = 0x112BA`, `jsr @r2` at `0x00090CCA`, delay-slot `extu.w r6,r6`; `r0` stored to `0xFFFF96B8` at `0x00090CD4`.

Catalog query `r6 <- FFFF2294` and destination `FFFF96B8:w@90CD4` are confirmed.

## Callsite 0x00090D08 — second 0x1008E lane

Selector `0xFFFF96E0` (gbr+`h'4C'`) re-read at `0x00090CD6`; branch `0x00090CDA`-`0x00090CE8`:
- `=1`: zero to `gbr+h'26'` = `0xFFFF96BA`.
- `=4`: word at `0x0000915A`; store `0xFFFF96BA`.
- `=3`: word at `0x00009024`; store `0xFFFF96BA`.
- `=2`: `r6 = word @ 0xFFFF2294`, `r4 = 0x1008E`, `r5 = 0x112BA`, `jsr @r2` at `0x00090D08`, delay-slot `extu.w r6,r6`; `r0` stored to `0xFFFF96BA` at `0x00090D12`.

## First meaningful consumers

At `0x00090D36`-`0x00090D60`:
- `r13 = extu.w(u16 0xFFFF96BC) + u16 @ (0xFFFFA378 + 0x2C)` = `0xFFFF96BC + @0xFFFFA3A4`; the 32-bit sum is stored to `gbr+h'14'` = `0xFFFF96A8` (`0x00090D46`).
- `r13 -= extu.w(u16 0xFFFF96B8)`; the raw difference is stored to `gbr+h'18'` = `0xFFFF96AC` (`0x00090D54`).
- The difference is compared against `0x7FFF` and `-0x8000` (`0x00090D4C`-`0x00090D5E`) and the clamped/sign-extended value is stored to `gbr+h'1C'` = `0xFFFF96B0` (`0x00090D62`).

So the two 0x1007E results (0xFFFF96BC/0xFFFF96BE) and 0x1008E results (0xFFFF96B8/0xFFFF96BA) feed a summed-difference pipeline with a signed 16-bit clamp. The second lanes (0xFFFF96BE/0xFFFF96BA) are stored but were not observed as inputs to this clamp block; their consumers are unresolved.

## Disposition

RECORD_ONLY. No XML, ROM, LST or scanner changes.

## Unresolved

- Physical meaning/units of both 8×uint16 roots and of the 4-way selector bytes.
- Provenance of selectors 0xFFFF96E1/0xFFFF96E2 (written earlier in the same large caller; not exhaustively traced).
- Contents/meaning of data words at 0x915A, 0x915C, 0x9024, 0x9026.
- Geometry and semantics inside shared helper sub_22F54 (not re-derived; only call arguments verified).
- Consumers of 0xFFFF96BE and 0xFFFF96BA beyond the stores.
- Meaning of the 0xFFFFA3A4 addend and of 0xFFFF96A8/0xFFFF96AC.
