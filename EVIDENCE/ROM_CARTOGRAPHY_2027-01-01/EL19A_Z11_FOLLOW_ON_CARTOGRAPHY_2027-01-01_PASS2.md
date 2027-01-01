# EL19A Z11 Follow-On Cartography — 2027-01-01 Pass 2

**Scope:** Read-only static cartography from `0x05B1F4` through `0x05B770`, continuing the `2027-01-01` pass. This increment maps the `0x05B1F4` entry, the `0x05B29C` and `0x05B336` routines, and the `0x05B5AC` routine, including their trailing restores and far literal pools. No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

**Disposition:** RECORD_ONLY.

## Evidence basis and pins

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- Boundary rows are ROM byte addresses. `RTS` on SH-2 has no delay slot. Instructions after an `RTS` are unreachable unless a branch or literal reference targets them.
- Companion register: `EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01_PASS2.tsv`.

## Executive summary

`0x05B1F4` is a confirmed entry. It saves `r13/pr/macl/gbr`, sets GBR to `FFFF1D12`, tests `byte_8CD3` bit 4, and either returns a bounded value through `sub_22F28` or falls through to the `0x05B28E` epilogue. It returns at `RTS 0x05B294`; `0x05B296` is an unreachable trailing `r13` restore. The far literal pool is `0x05B40C–0x05B45C`.

`0x05B29C` saves `r13/r14/pr/macl/gbr`, sets GBR to `FFFF1D99`, tests the `8CD3` status byte, and branches to `0x05B326` when the test fails. Otherwise it computes a bounded byte and stores it at `FFFF1054+0x490`; it returns at `RTS 0x05B332`, with `0x05B334` an unreachable trailing `r13` restore. The far literal pool is `0x05B40C–0x05B45C`.

`0x05B336` saves `r12/r13/pr/macl/gbr`, adds 4 longwords of stack, and branches on the `84C9`/`85FF` status bits. Its active path stores a table-selected byte at `FFFF1054+0x490` and updates `FFFF2150`; the inactive path clears the selector. It returns at `RTS 0x05B59C`, with `0x05B59E` an unreachable trailing `r12` restore. The far literal pool is `0x05B40C–0x05B45C`.

`0x05B5AC` saves `r8/r10/r11/r12/r13/r14/pr/macl` (no GBR), reads `FFFF1D99+0x86`, and either clears a 10-word block at `FFFF1054+0x608` or shifts and multiplies it. It returns at `RTS 0x05B76E`, with `0x05B770` an unreachable trailing `r8` restore. Its literal pool is `0x05B6BA–0x05B708`.

## Corrections to the 2027-01-01 record

| Prior claim | Evidence | Disposition |
|---|---|---|
| `0x05B1F4` next entry; body and return boundary not mapped | `0x05B1F4` starts `2F D6`; prologue saves `r13/pr/macl/gbr`; epilogue `0x05B28E–0x05B294` restores `gbr/macl/pr/r13`; `RTS 0x05B294`; `0x05B296` is `6D F6`, an unreachable trailing `r13` restore. | `0x05B1F4–0x05B294` is a balanced routine. `0x05B296` is an unreachable trailing restore, not an entry. |
| `0x05B1F4` far literal at `0x05B410` | `0x05B1FC` loads `off_5B410` (`FFFF1D12`) into GBR; `0x05B40C–0x05B45C` contains the offsets used by `0x05B1F4`, `0x05B29C`, and `0x05B336`. | Record `0x05B40C–0x05B45C` as the far literal pool for all three routines. |

## 1. `0x05B1F4–0x05B296`: balanced routine and trailing restore

- Entry `0x05B1F4` saves `r13/pr/macl/gbr` (4 longwords).
- Main body `0x05B1FC–0x05B28D`: sets GBR to `FFFF1D12`; tests `byte_8CD3` bit 4; if set, stores `0` in `r6` and jumps to `0x05B28E`; otherwise computes `r13 = byte_FFFF1D3B - byte_FFFF1D4C`, clamps it to `0..255`, calls `sub_22F28`, scales the result, clamps it to `-128..127`, and stores it at `FFFF1054+0x491`.
- Epilogue `0x05B28E–0x05B294` restores `gbr/macl/pr/r13`; `RTS 0x05B294`.
- `0x05B296–0x05B297` is `6D F6` (`mov.l @r15+,r13`), an unreachable trailing restore after `RTS`.
- Far literal pool `0x05B40C–0x05B45C`, including `FFFF1D12`, `8CD3`, `E2ED`, `DE6E`, `22F28`, `FFFF1054`, `FF00`, `FFFF34C1`, `8956`, `828F`, `FFFF3628`, and `sub_22F28`.
- `0x05B298–0x05B299` is `04 91` and `0x05B29A–0x05B29B` is `85 FF`; both are data, not code.

## 2. `0x05B29C–0x05B334`: branch-selected bounded store

- Entry `0x05B29C` saves `r13/r14/pr/macl/gbr` (5 longwords).
- Main body `0x05B2A4–0x05B32A`: sets GBR to `FFFF1D99`; loads `byte_FFFF1DCA` into `r13`; tests `byte_8CD3` bit 4; if clear, tests `FFFF85FF+7` bit 3 and `FFFF85FF+1` bit 3, jumping to `0x05B326` when either is set.
- The active path computes `r14 = 4 - extu.b(FFFF1054+0x491)`, clamps it, calls `sub_21AC0`, stores a byte at `FFFF1054+0x19B`, and conditionally calls `sub_22B44` with `FFFF34C1`.
- The inactive path sets `r0 = r13 & 0xEF`.
- `0x05B32A` stores `r0` at `FFFF1D99+0x31`; epilogue `0x05B32C–0x05B332` restores `gbr/pr/r14/r13`; `RTS 0x05B332`.
- `0x05B334–0x05B335` is `6D F6` (`mov.l @r15+,r13`), an unreachable trailing restore after `RTS`.
- Far literal pool `0x05B40C–0x05B45C`, including `FFFF1D99`, `8CD3`, `FFFF1054`, `21AC0`, `FFFF33E6`, `91D4`, `835B`, `FFFF34C1`, `8956`, `828F`, `FFFF2150`, `B002`, `22B44`, `AFF2`, `E5CC`, and `E5C8`.

## 3. `0x05B336–0x05B59E`: table-selected update

- Entry `0x05B336` saves `r12/r13/pr/macl/gbr` and does `add #-4,r15` (6 longwords total).
- Main body `0x05B340–0x05B58A`: sets GBR to `FFFF84C9`; tests `byte_8CD3` bit 4 and the `FFFF85FF` status byte; either enters the active path or tests the `FFFF85FF+1` bit 0 before jumping to `0x05B4CE`.
- Active path loads a byte from `FFFF2150+0x908`, stores it at `FFFF1054+0x490`, and calls `sub_22B44` with `E5C8`.
- The `0x05B4CE` path handles the inactive case and, when bit 8 of `FFFF99F4+0x0A` is clear, computes a scaled value and calls `sub_22DF8`.
- Epilogue `0x05B592–0x05B59C` does `add #4,r15` and restores `gbr/macl/pr/r13/r12`; `RTS 0x05B59C`.
- `0x05B59E–0x05B59F` is `6C F6` (`mov.l @r15+,r12`), an unreachable trailing restore after `RTS`.
- Far literal pool `0x05B40C–0x05B45C`, including `84C9`, `8CD3`, `FFFF2150`, `FFFF1054`, `FFFF33E6`, `91D4`, `835B`, `B002`, `22B44`, `AFF2`, `E5CC`, and `E5C8`.

## 4. `0x05B5AC–0x05B770`: 10-word block update

- Entry `0x05B5AC` saves `r8/r10/r11/r12/r13/r14/pr/macl` (8 longwords; no GBR).
- Main body `0x05B5BC–0x05B75C`: loads `byte_FFFF1D99+0x86`; if bit 5 is set, clears a 10-word block at `FFFF1054+0x608`; otherwise reads a byte, scales it through `sub_22E7C`, and updates the block.
- The routine also calls `sub_21AC0` and `sub_22DF8`, and stores the result at `FFFF2150+0xA5C`.
- Epilogue `0x05B760–0x05B76E` restores `macl/pr/r14/r13/r12/r11/r10/r8`; `RTS 0x05B76E`.
- `0x05B770–0x05B771` is `68 F6` (`mov.l @r15+,r8`), an unreachable trailing restore after `RTS`.
- Literal pool `0x05B6BA–0x05B708`, including `859C`, `7FFF`, `2CA`, `5EC`, `5CC`, `608`, `5CE`, `F1A6`, `FFFF2150`, `FFFF1054`, `E5F0`, `8850`, `FFFF33E6`, `E5D8`, `E5E0`, `E5D0`, `E5E8`, `22DF8`, `108B4`, `22E7C`, `FFFF1D12`, `FFFF1D99`, `8CD3`, `8E16`, and `8405`.

## Literal pools and data boundaries

| Range | Role | Notes |
|---|---|---|
| `0x05B40C–0x05B45C` | Far literal pool for `0x05B1F4`, `0x05B29C`, and `0x05B336` | Includes `21AC0`, `FFFF1D12`, `8CD3`, `E2ED`, `DE6E`, `22F28`, `FFFF1054`, `FF00`, `FFFF1D99`, `FFFF33E6`, `91D4`, `835B`, `FFFF34C1`, `8956`, `828F`, `FFFF2150`, `B002`, `22B44`, `AFF2`, `E5CC`, and `E5C8` |
| `0x05B6BA–0x05B708` | Literal pool for `0x05B5AC` | Includes `859C`, `7FFF`, `2CA`, `5EC`, `5CC`, `608`, `5CE`, `F1A6`, `FFFF2150`, `FFFF1054`, `E5F0`, `8850`, `FFFF33E6`, `E5D8`, `E5E0`, `E5D0`, `E5E8`, `22DF8`, `108B4`, `22E7C`, `FFFF1D12`, `FFFF1D99`, `8CD3`, `8E16`, and `8405` |

## Confidence and open items

- High confidence: the `0x05B1F4`, `0x05B29C`, `0x05B336`, and `0x05B5AC` entry/`RTS` boundaries; their prologue/epilogue byte sequences; the `0x05B296`, `0x05B334`, `0x05B59E`, and `0x05B770` trailing restores; and the two literal-pool extents.
- Provisional: semantic labels and physical channel identities for the `FFFF1054`, `FFFF2150`, and `FFFF1D99` state.
- Open: whether trailing restores after `RTS` are compiler artifacts, intentional padding, or an ABI/listing issue; exact roles of the `0x05B336` table and `0x05B5AC` 10-word block; and the next entry `0x05B772`.

## Next steps

1. Use the companion TSV as the boundary register; do not re-enter `0x05B296`, `0x05B334`, `0x05B59E`, or `0x05B770` as entries.
2. Map `0x05B772` and continue through the following cluster.
3. Reconcile the `0x05B1F4`–`0x05B770` boundaries with the Z11 neighborhood census.

**Change control:** evidence only; no ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.
