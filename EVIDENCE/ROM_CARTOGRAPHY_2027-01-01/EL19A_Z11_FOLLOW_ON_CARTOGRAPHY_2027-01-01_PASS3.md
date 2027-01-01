# EL19A Z11 Follow-On Cartography — 2027-01-01 Pass 3

**Scope:** Read-only static cartography of the ROM zone `0x05B772–0x05BA7A`, continuing the `2027-01-01` pass. This increment maps the single routine beginning at `0x05B772`, including its trailing restore and far literal pools. No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

**Disposition:** RECORD_ONLY.

## Evidence basis and pins

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- Boundary rows are ROM byte addresses. `RTS` on SH-2 has no delay slot. Instructions after an `RTS` are unreachable unless a branch or literal reference targets them.
- Companion register: `EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01_PASS3.tsv`.

## Executive summary

`0x05B772` is a confirmed entry. It saves `r14/pr/macl/gbr`, allocates 8 bytes of stack, and sets GBR to `FFFF1054`. If `byte_87C8` bit 7 is clear, it enters the `0x05B86E` status path; otherwise it tests `FFFF1D8E+0x3D` and conditionally sets or clears bit 5 of `FFFF1D8E+0x90` and bit 3 of `FFFF1D83+3`. The routine then tests `FFFF1D83+3` bit 3 and, when set, conditionally updates `FFFF1054+0x494` from `FFFF1D12+0x40`, `FFFF2150+0x908`, and the `FFFF84C9`/`FFFF85FF` status bytes. It returns at `RTS 0x05BA78`; `0x05BA7A` is an unreachable trailing `r14` restore.

## 1. `0x05B772–0x05BA7A`: status-gated update

- Entry `0x05B772` saves `r14/pr/macl/gbr` and does `add #-8,r15` (6 longwords total).
- `0x05B77A` sets GBR to `FFFF1054`.
- If `byte_87C8` bit 7 is clear, control goes to `0x05B86E`.
- If `byte_87C8` bit 7 is set:
  - `0x05B788` tests `FFFF1D8E+0x3D` bit 5.
  - If clear, it sets that bit and may return early through `0x05BA68`.
  - If set, it tests `FFFF1D8E+0x28` bit 4.
  - If clear, it sets `FFFF1D8E+0x90` bit 5 and clears `FFFF1D83+3` bit 3.
  - If set, it tests `FFFF3628+6` bit 2 and, when clear, sets `FFFF1D8E+0x90` bit 5 and clears `FFFF1D83+3` bit 3.
- `0x05B7E0` tests `FFFF1D83+3` bit 3. If clear, control goes to `0x05B840`.
- If `FFFF1D83+3` bit 3 is set:
  - `0x05B7E8` loads `FFFF1D12+0x40`; if it is zero, control goes to `0x05BA68`.
  - Otherwise it computes a signed, clamped value using `sub_21AC0` and stores it at `FFFF1054+0x494`.
  - It then tests the `FFFF84C9`/`FFFF85FF` status bits and may update `FFFF1054+0x494`, `FFFF1054+0x496`, `FFFF1054+0x3E2`, `FFFF1054+0x3E6`, and `FFFF1054+0x3EA`.
- The `0x05B840` path tests `FFFF1D8E+0x90` bit 5 and, when clear, stores zero at `FFFF1054+0x494` and returns through `0x05BA70`.
- The `0x05B86E` path tests `byte_8CCC` bit 3 and, when clear, stores a computed value at `FFFF1054+0x494` from `FFFF2150+0x908` and `FFFF1054+0x494`.
- Epilogue `0x05BA70–0x05BA78` does `add #8,r15` and restores `gbr/macl/pr/r14`; `RTS 0x05BA78`.
- `0x05BA7A–0x05BA7B` is `6E F6` (`mov.l @r15+,r14`), an unreachable trailing restore after `RTS`.
- The routine is balanced: 6 longwords are allocated and 6 longwords are restored.

## Literal pools and data boundaries

| Range | Role | Notes |
|---|---|---|
| `0x05B834–0x05B83E` | Word pool for `0x05B772` | Includes `0x05CE`, `0x0A5C`, `0x05F2`, `0x049A`, and `0x7FFF` |
| `0x05B93A–0x05B94A` | Word pool for `0x05B772` | Includes `0x0494`, `0x84C9`, `0x0496`, `0x85FF`, `0x04A1`, `0x0908`, `0x03E6`, `0x03E2`, and `0x03EA` |
| `0x05B94C–0x05B974` | Far literal pool for `0x05B772` | Includes `FFFF2150`, `sub_21AC0`, `FFFF1054`, `87C8`, `FFFF1D8E`, `FFFF3628`, `FFFF1D83`, `FFFF1D12`, `9052`, `922A`, and `8CCC` |
| `0x05BB58–0x05BB68` | Far literal pool for `0x05B772` | Includes `FFFF3628`, `8CD3`, `FFFF1054`, `9722`, `21BE4` |

## Confidence and open items

- High confidence: the `0x05B772` entry/`RTS` boundary, the prologue/epilogue byte sequences, the `0x05BA7A` trailing restore, and the four literal-pool extents.
- Provisional: the exact branches taken for each `FFFF1D8E`/`FFFF1D83` status combination and the physical meaning of the `FFFF1054+0x494` update.
- Open: the next entry `0x05BA8A`; whether trailing restores after `RTS` are compiler artifacts, intentional padding, or an ABI/listing issue; and semantic labels for `byte_87C8`, `byte_8CCC`, and the `FFFF1D8E`/`FFFF1D83` status bytes.

## Next steps

1. Use the companion TSV as the boundary register; do not re-enter `0x05BA7A` as an entry.
2. Map `0x05BA8A` and continue through the following cluster.
3. Reconcile the `0x05B772–0x05BA7A` boundary with the Z11 neighborhood census.

**Change control:** evidence only; no ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.
