# EL19A Z11 Follow-On Cartography - 2027-01-01 Pass 13

**Scope:** Read-only static cartography of the ROM zone `0x05D5D8-0x05D775`, continuing the `2027-01-01` pass. This increment maps one SCI/control routine and its trailing r8 restore. No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

**Disposition:** RECORD_ONLY.

## Evidence basis and pins

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- `RTS` on SH-2 has no delay slot. Instructions after `RTS` are unreachable unless a branch or literal reference targets them.
- Companion register: `EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01_PASS13.tsv`.

## Executive summary

`0x05D5D8-0x05D775` contains one SCI/control routine and its trailing restore:

- `0x05D5D8-0x05D772`: SCI/control routine: saves `r8-r14`/`pr`, moves `r6` to `r11`, `r4` to `r13`, and `r5` to `r14`, calls `sub_5D79E`, programs `SR`/`SMR2`/`IVECT1`/`PCIOR_W`, loops over `IVECT1`, conditionally writes to SCI TDR and a second buffer, calls `sub_5D828`, restores `pr`/`r14`/`r13`/`r12`/`r11`/`r10`/`r9`/`r8`; RTS `0x05D772`; unreachable trailing `r8` restore `0x05D774`. Embedded word pool `0x05D6E0-0x05D6E7`.
- `0x05D774-0x05D775`: trailing `mov.l @r15+,r8` after `RTS`; unreachable; not an entry.

The next confirmed entry is `0x05D776` (`sub_5D776`), which begins by saving `r8`, `r14`, and `pr`.

## Routine details

- Entry: `0x05D5D8`.
- Saves `r8-r14` and `pr`.
- Moves `r6` to `r11`, `r4` to `r13`, and `r5` to `r14`.
- Calls `sub_5D79E`, then programs `SR`, `SMR2`, `IVECT1`, and `PCIOR_W`, then loops over `IVECT1`.
- Conditionally writes to SCI TDR and a second buffer.
- Calls `sub_5D828`.
- Restores `pr`, `r14`, `r13`, `r12`, `r11`, `r10`, and `r9`; RTS `0x05D772`.
- Trailing `mov.l @r15+,r8` at `0x05D774`; unreachable.
- Embedded word pool `0x05D6E0-0x05D6E7` contains `word_5D6E0`, `word_5D6E2`, `word_5D6E4`, and `word_5D6E6`.

## Literal pools

| Range | Role |
|---|---|
| `0x05D6E0-0x05D6E7` | Embedded word pool for `0x05D5D8`; includes `word_5D6E0`, `word_5D6E2`, `word_5D6E4`, and `word_5D6E6` |

## Confidence and open items

- High confidence: entry/`RTS` boundaries, trailing restore bytes, pool extents, and the literal targets.
- Provisional: exact SCI control semantics and the roles of `sub_5D79E`/`sub_5D828`; the physical meaning of the `PCIOR_W`/`SMR2`/`IVECT1` writes is not assigned.
- Open: whether `0x05D774` is compiler padding or an intentional trailing restore; semantic labels for `sub_5D79E`, `sub_5D828`, and the SCI helper calls; and whether `0x05D776` is the intended next entry rather than a continuation of a larger routine.

## Next steps

1. Use the companion TSV as the boundary register; do not re-enter the trailing restore as an entry.
2. Map `0x05D776` and continue through the next SCI/control cluster.
3. Reconcile `0x05D5D8-0x05D775` with the Z11 neighborhood census and the R11/R12 object census.

**Change control:** evidence only; no ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.