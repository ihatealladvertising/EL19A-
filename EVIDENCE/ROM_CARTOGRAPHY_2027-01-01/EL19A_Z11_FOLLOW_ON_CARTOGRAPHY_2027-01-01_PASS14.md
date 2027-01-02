# EL19A Z11 Follow-On Cartography - 2027-01-01 Pass 14

**Scope:** Read-only static cartography of the ROM zone `0x05D776-0x05D863`, continuing the `2027-01-01` pass. This increment maps a short wrapper, an SCI/control routine, its trailing GBR restore, `sub_5D828`, its trailing GBR restore, embedded/far pools, and the boundary into `0x05D864`. No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

**Disposition:** RECORD_ONLY.

## Evidence basis and pins

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- `RTS` on SH-2 has no delay slot. Instructions after `RTS` are unreachable unless a branch or literal reference targets them.
- Companion register: `EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01_PASS14.tsv`.

## Executive summary

`0x05D776-0x05D863` contains a short wrapper, an SCI/control routine, its trailing GBR restore, `sub_5D828`, its trailing GBR restore, embedded/far pools, and the boundary into `0x05D864`:

- `0x05D776-0x05D79A`: short wrapper: saves `r14`/`pr`, allocates 4 bytes, shifts `r4`, calls `sub_5D5D8` with `r5=2`, reads two bytes through `r15` and combines them into a word stored at `@r14`, restores `pr`; RTS `0x05D79A`; no trailing restore.
- `0x05D79C-0x05D824`: SCI/control routine: saves `r14`/`GBR`, sets GBR from `off_5D860`, allocates 4 bytes, programs `PBIOR_W`/`SCI_SMR2_B`/`IVECT1`, writes SCI TDR, loops over `IVECT1` through offset 7, reads/writes offsets `0x332` and `0x3C4`, restores `pr`/`r14`/`GBR`; RTS `0x05D824`; trailing GBR restore `0x05D826`; embedded pool `0x05D852-0x05D85E`; far pool `0x05D860-0x05D863`.
- `0x05D826-0x05D827`: trailing GBR restore after `RTS`; unreachable; not an entry.
- `0x05D828-0x05D84E`: `sub_5D828`: saves GBR, sets GBR from `off_5D860`, reads/modifies SCI SMR2 and offsets `0x332`/`0x3C4`, writes back, restores GBR; RTS `0x05D84E`; trailing GBR restore `0x05D850`; embedded pool `0x05D852-0x05D85E`; far pool `0x05D860-0x05D863`.
- `0x05D850-0x05D851`: trailing GBR restore after `RTS`; unreachable; not an entry.
- `0x05D852-0x05D85E`: embedded/far literal pool for `0x05D79C` and `0x05D828`; includes `word_5D852`, `word_5D854`, `word_5D856`, `word_5D858`, `word_5D85A`, `word_5D85C`, and alignment `0x05D85E`.
- `0x05D860-0x05D863`: far literal pool for `0x05D79C` and `0x05D828`; includes `unk_FFFF2F00`.

The next confirmed entry is `0x05D864` (`sub_5D864`), which begins by loading `word_5D874`/`word_5D876` and writing to `0x3D0`/`0x3D2`.

## Routine details

### `0x05D776-0x05D79A`

- Entry: `0x05D776`.
- Saves `r14` and `pr`; allocates 4 bytes.
- Shifts `r4`; calls `sub_5D5D8` with `r5=2`.
- Reads two bytes through `r15` and combines them into a word stored at `@r14`.
- Restores `pr`; RTS `0x05D79A`.
- No trailing restore or literal pool.

### `0x05D79C-0x05D824`

- Entry: `0x05D79C`.
- Saves `r14` and `GBR`; sets GBR from `off_5D860`; allocates 4 bytes.
- Programs `PBIOR_W`, `SCI_SMR2_B`, and `IVECT1`; writes SCI TDR.
- Loops over `IVECT1` through offset 7.
- Reads/writes offsets `0x332` and `0x3C4`.
- Restores `pr`, `r14`, and `GBR`; RTS `0x05D824`.
- Trailing GBR restore at `0x05D826`; unreachable.
- Embedded pool `0x05D852-0x05D85E`; far pool `0x05D860-0x05D863`.

### `0x05D828-0x05D84E`

- Entry: `0x05D828` (`sub_5D828`).
- Saves GBR; sets GBR from `off_5D860`.
- Reads/modifies SCI SMR2 and offsets `0x332`/`0x3C4`; writes back.
- Restores GBR; RTS `0x05D84E`.
- Trailing GBR restore at `0x05D850`; unreachable.
- Embedded pool `0x05D852-0x05D85E`; far pool `0x05D860-0x05D863`.

## Literal pools

| Range | Role |
|---|---|
| `0x05D852-0x05D85E` | Embedded/far literal pool for `0x05D79C` and `0x05D828`; includes `word_5D852`, `word_5D854`, `word_5D856`, `word_5D858`, `word_5D85A`, `word_5D85C`, and alignment `0x05D85E` |
| `0x05D860-0x05D863` | Far literal pool for `0x05D79C` and `0x05D828`; includes `unk_FFFF2F00` |

## Confidence and open items

- High confidence: entry/`RTS` boundaries, trailing GBR restores, pool extents, and the literal targets.
- Provisional: exact SCI/PBIOR semantics and the roles of `sub_5D5D8`/`sub_5D828`; the physical meaning of the `PBIOR_W`/`SMR2`/`IVECT1` writes is not assigned.
- Open: whether `0x05D826` and `0x05D850` are compiler padding or intentional trailing GBR restores; semantic labels for `sub_5D5D8`, `sub_5D828`, and the SCI helper calls; and whether `0x05D864` is the intended next entry rather than a continuation of a larger routine.

## Next steps

1. Use the companion TSV as the boundary register; do not re-enter the trailing GBR restores or pools as entries.
2. Map `0x05D864` and continue through the next SCI/control cluster.
3. Reconcile `0x05D776-0x05D863` with the Z11 neighborhood census and the R11/R12 object census.

**Change control:** evidence only; no ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.