# EL19A Z11 Follow-On Cartography — 2027-01-01 Pass 7

**Scope:** Read-only static cartography of the ROM zone `0x05C470–0x05C86F`, continuing the `2027-01-01` pass. This increment maps nine routines and the shared word/far literal pools that serve them, plus the tail dispatcher at `0x05C6A8`. No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

**Disposition:** RECORD_ONLY.

## Evidence basis and pins

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- `RTS` on SH-2 has no delay slot. Instructions after `RTS` are unreachable unless a branch or literal reference targets them.
- Companion register: `EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01_PASS7.tsv`.

## Executive summary

`0x05C470–0x05C86F` contains a dense cluster of nine routines plus a tail dispatcher:

- `0x05C470–0x05C582`: computes a clamped value from `FFFF8494` and `byte_88BE` through `dword_97F4` and `FFFF9526`, calls `sub_21AC0`, stores `FFFF1054+0x50A`, then calls `sub_22E60` and stores `FFFF1054+0x4F0` and `FFFF1D12+0x3C`; trailing restore `0x05C584`.
- `0x05C586–0x05C5DE`: tests `byte_8CD3.bit0x10`, calls `sub_5C5E2`, reads `FFFF1D12+0x3C`, and stores `FFFF1054+0x32A` and `+0x4FC`; unreachable `nop` at `0x05C5E0`.
- `0x05C5E2–0x05C624`: helper that reads `FFFF1C70` / `FFFF1C7D` and `FFFF2150+0x55A`, special-cases `0xF` and `6`, and returns a small mode/selector value; trailing GBR restore `0x05C626`.
- `0x05C638–0x05C67C`: uses `dword_8898+0x1E` and `FFFF1054+0x4FC/+0x4FE` to compute and clamp a signed value, then stores `FFFF1054+0x4FE`; trailing MACL restore `0x05C67E`.
- `0x05C680–0x05C6A4`: clamps `FFFF1D12+0x42 − FFFF1054+0x4FE` to `[-0x8000, 0x7FFF]` and stores `FFFF1D12+0x3E`; trailing store `0x05C6A6`.
- `0x05C6A8–0x05C6CE`: tail dispatcher that calls `sub_5C802`, `sub_5C220`, `sub_5C470`, `sub_5C2A4`, `sub_5C398`, `sub_5C586`, `sub_5C638`, and `sub_5C680`, then jumps to `loc_5C1B6`; unreachable trailing PR restore `0x05C6CE`.
- `0x05C704–0x05C760`: conditional helper writing `FFFF1054+0x450`, using `FFFF1E5D`, `FFFF859C+0x0D`, `FFFF1054+0x3BB/+0x5C3`, and `sub_21AC0`; trailing store `0x05C762`.
- `0x05C764–0x05C7A6`: conditional helper writing `FFFF1054+0x5A8`, using `FFFF1E5D`, `FFFF859C+0x0D`, `FFFF1054+0x3C6/+0x5C3`, and `sub_21BE4`; trailing store `0x05C7A8`.
- `0x05C7AA–0x05C7FE`: conditional helper writing `FFFF1054+0x46E`, using `FFFF1E5D`, `FFFF859C+0x0D`, `FFFF1054+0x3BC/+0x5C3`, and `sub_21AC0`; trailing store `0x05C800`.
- `0x05C802–0x05C846`: calls `sub_5C704`, `sub_5C764`, and `sub_5C7AA`, then sums `FFFF1054+0x450/+0x5A8/+0x46E` and writes `FFFF1D12+0x42` clamped to `0xFFFFFFFF`; trailing store `0x05C848`.

The next confirmed entry after this region is `0x05C870` (`sub_5C870`).

## Literal pools

| Range | Role |
|---|---|
| `0x05C628–0x05C636` | Word pool for `0x05C470` and `0x05C586`; includes `0x50A`, `0x859C`, `0x4F0`, `0x32A`, `0x4FA`, `0x7FFF`, `0x4FC`, `0x55A` |
| `0x05C6D0–0x05C6D7` | Word pool / alignment for `0x05C638` and `0x05C680`; includes `0x4FC`, `0x4FE`, `0x7FFF`; `0x05C6D6` is alignment |
| `0x05C6D8–0x05C703` | Shared far literal pool for `0x05C470`, `0x05C586`, `0x05C5E2`, `0x05C638`, `0x05C680`, and `0x05C6A8`; includes `dword_951C+0xA`, `sub_21AC0`, `FFFF1054`, `dword_10D98+0xD2`, `sub_22E60`, `FFFF1D12`, `byte_8CD3`, `word_FFFF1C6C`, `FFFF2150`, `dword_8898+0x1E`, and `loc_5C1B6` |
| `0x05C84A–0x05C859` | Word pool for `0x05C704`, `0x05C764`, `0x05C7AA`, and `0x05C802`; includes `0x859C`, `0x3BB`, `0x5C3`, `0x450`, `0x3C6`, `0x5A8`, `0x3BC`, `0x46E`; `0x05C85A` is alignment |
| `0x05C85C–0x05C86F` | Far literal pool for `0x05C704`, `0x05C764`, `0x05C7AA`, and `0x05C802`; includes `FFFF1E5D`, `FFFF1054`, `sub_21AC0`, `sub_21BE4`, and `FFFF1D12` |

## Confidence and open items

- High confidence: entry/`RTS` boundaries, trailing restore/store/padding bytes, pool extents, and the literal table contents.
- Provisional: exact branch conditions and the physical meaning of the `FFFF1054` and `FFFF1D12` updates; the helper at `0x05C5E2` returns a small mode/selector value, but its semantic labels are not established.
- Open: semantic labels for `dword_97F4`, `byte_88BE`, `dword_8898+0x1E`, `dword_951C+0xA`, `dword_10D98+0xD2`, `byte_8CD3`, `FFFF1C70`, `FFFF1C7D`, `FFFF1E5D`, and the `FFFF1054+0x32A/+0x32B/+0x3C6/+0x3BC/+0x450/+0x46E/+0x4F0/+0x4FE/+0x5A8` fields; and whether `0x05C5E0` is compiler padding or intentional unreachable `nop`.

## Next steps

1. Use the companion TSV as the boundary register; do not re-enter trailing restores, stores, padding, or the far pool as entries.
2. Map `0x05C870` and continue through the following cluster.
3. Reconcile `0x05C470–0x05C86F` with the Z11 neighborhood census and the R11/R12 object census.

**Change control:** evidence only; no ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.