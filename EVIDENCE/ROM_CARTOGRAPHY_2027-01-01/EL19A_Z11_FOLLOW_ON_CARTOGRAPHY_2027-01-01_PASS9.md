# EL19A Z11 Follow-On Cartography — 2027-01-01 Pass 9

**Scope:** Read-only static cartography of the ROM zone `0x05CBEC–0x05CD8B`, continuing the `2027-01-01` pass. This increment maps one SCI initialization/write-control routine, its trailing restore, and its far literal pool. No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

**Disposition:** RECORD_ONLY.

## Evidence basis and pins

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- `RTS` on SH-2 has no delay slot. Instructions after `RTS` are unreachable unless a branch or literal reference targets them.
- Companion register: `EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01_PASS9.tsv`.

## Executive summary

`0x05CBEC–0x05CD8B` contains one routine, its trailing restore, and its far literal pool:

- `0x05CBEC–0x05CD80`: SCI initialization/write-control routine: saves `r9`–`r14` and `pr`, calls `sub_5D79E`, moves `r4` to `r14`, calls `sci_write_control_06_and_poll`, manipulates `SR`/`SMR2`/`IVECT1`/`PCIOR_W`, calls `sci_write_control_04_and_poll` and `sub_5D828`, then restores `pr`/`r14`/`r13`/`r12`/`r11`/`r10`; RTS `0x05CD80`; unreachable trailing `r9` restore `0x05CD82`.
- `0x05CD82–0x05CD83`: trailing `mov.l @r15+,r9` after `RTS`; unreachable; not an entry.
- `0x05CD84–0x05CD8B`: far literal pool for `0x05CBEC`; includes `sci_write_control_06_and_poll` at `0x05CD84` and `sci_write_control_04_and_poll` at `0x05CD88`.

The next confirmed entry is `0x05CD8C` (`sub_5CD8C`), which begins by saving `r8`/`r9` and continues a separate routine.

## Literal pools

| Range | Role |
|---|---|
| `0x05CD84–0x05CD8B` | Far literal pool for `0x05CBEC`; includes `sci_write_control_06_and_poll` at `0x05CD84` and `sci_write_control_04_and_poll` at `0x05CD88` |

## Confidence and open items

- High confidence: entry/`RTS` boundary, trailing restore bytes, pool extents, and the two literal targets.
- Provisional: exact SCI control semantics and the roles of `sub_5D79E`/`sub_5D828`; the physical meaning of the `PCIOR_W`/`SMR2`/`IVECT1` writes is not assigned.
- Open: whether `0x05CD82` is compiler padding or an intentional trailing restore; semantic labels for `sub_5D79E`, `sub_5D828`, and the SCI helper calls; and whether `0x05CD8C` is the intended next entry rather than a continuation of a larger routine.

## Next steps

1. Use the companion TSV as the boundary register; do not re-enter the trailing restore or pool as entries.
2. Map `0x05CD8C` and continue through the next SCI/control cluster.
3. Reconcile `0x05CBEC–0x05CD8B` with the Z11 neighborhood census and the R11/R12 object census.

**Change control:** evidence only; no ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.