# EL19A Z11 Follow-On Cartography - 2027-01-01 Pass 10

**Scope:** Read-only static cartography of the ROM zone `0x05CD8C-0x05D0D5`, continuing the `2027-01-01` pass. This increment maps two SCI/control routines, their trailing restores, their embedded literal areas, and one trailing word constant. No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

**Disposition:** RECORD_ONLY.

## Evidence basis and pins

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- `RTS` on SH-2 has no delay slot. Instructions after `RTS` are unreachable unless a branch or literal reference targets them.
- Companion register: `EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01_PASS10.tsv`.

## Executive summary

`0x05CD8C-0x05D0D5` contains two related SCI/control routines, their trailing restores, embedded literal areas, and a trailing word constant:

- `0x05CD8C-0x05CF40`: SCI initialization/write-control routine: saves `r8-r14` and `pr`, adjusts SP by -8, writes a byte from `r4` to a `var_25` buffer, calls `sub_5D79E`, stores the result through `var_22`, calls `sci_write_control_06_and_poll`, manipulates `SR`/`SMR2`/`IVECT1`/`PCIOR_W`, loops over `IVECT1`, calls `sci_write_control_04_and_poll` and `sub_5D828`, restores `pr`/`r14`/`r13`/`r12`/`r11`/`r10`/`r9`; RTS `0x05CF40`; unreachable trailing `r8` restore `0x05CF42`. Embedded word pool `0x05CE90-0x05CE97`.
- `0x05CF42-0x05CF43`: trailing `mov.l @r15+,r8` after `RTS`; unreachable; not an entry.
- `0x05CF44-0x05D0D0`: SCI/control routine: saves `r11-r14` and `pr`, moves `r4` to `r14` and `r5` to `r13`, calls `sub_5D79E`, calls `sci_write_control_06_and_poll`, manipulates `SR`/`SMR2`/`IVECT1`/`PCIOR_W`, loops over `IVECT1`, calls `sci_write_control_04_and_poll` and `sub_5D828`, restores `pr`/`r14`/`r13`/`r12`/`r11`/`r10`/`r9`/`r8`; RTS `0x05D0D0`; unreachable trailing `r11` restore `0x05D0D2`. Embedded word pool `0x05D008-0x05D021`, including the `0x05D008-0x05D00F` word pool, `0x05D01A-0x05D01B` alignment, and far pool `0x05D01C-0x05D021`; it also references the trailing word constant `0x05D0D4-0x05D0D5`.
- `0x05D0D2-0x05D0D3`: trailing `mov.l @r15+,r11` after `RTS`; unreachable; not an entry.
- `0x05D0D4-0x05D0D5`: word constant/pool `0x7FFF`, referenced by `sub_5CF44` and likely by `sub_5D0D6`; not an entry.

The next confirmed entry is `0x05D0D6` (`sub_5D0D6`), which begins by saving `r8`/`r9` and continues a separate routine.

## Routine details

### `0x05CD8C-0x05CF40`

- Entry: `0x05CD8C`.
- Saves `r8-r14` and `pr`; adjusts SP by -8.
- Moves `r4` to `r0`, writes a byte to `var_25`, calls `sub_5D79E`, and stores the result through `var_22`.
- Calls `sci_write_control_06_and_poll` from `off_5D01C`.
- Manipulates `SR`, `SMR2`, `IVECT1`, and `PCIOR_W`, then loops over `IVECT1`.
- Calls `sci_write_control_04_and_poll` from `off_5D020` and `sub_5D828`.
- Restores `pr`, `r14`, `r13`, `r12`, `r11`, `r10`, and `r9`; RTS `0x05CF40`.
- Trailing `mov.l @r15+,r8` at `0x05CF42`; unreachable.
- Embedded word pool `0x05CE90-0x05CE97` contains `word_5CE90`, `word_5CE92`, `word_5CE94`, and `word_5CE96`.

### `0x05CF44-0x05D0D0`

- Entry: `0x05CF44`.
- Saves `r11-r14` and `pr`; moves `r4` to `r14` and `r5` to `r13`.
- Calls `sub_5D79E`, then `sci_write_control_06_and_poll` from `off_5D01C`.
- Manipulates `SR`, `SMR2`, `IVECT1`, and `PCIOR_W`, then loops over `IVECT1`.
- Calls `sci_write_control_04_and_poll` from `off_5D2A4` and `sub_5D828`.
- Restores `pr`, `r14`, `r13`, `r12`, `r11`, `r10`, `r9`, and `r8`; RTS `0x05D0D0`.
- Trailing `mov.l @r15+,r11` at `0x05D0D2`; unreachable.
- Word pool `0x05D008-0x05D00F` contains `word_5D008`, `word_5D00A`, `word_5D00C`, and `word_5D00E`.
- Alignment `0x05D01A-0x05D01B` (`00 00`).
- Far pool `0x05D01C-0x05D021` contains `sci_write_control_06_and_poll` at `0x05D01C` and `sci_write_control_04_and_poll` at `0x05D020`.
- Trailing word constant `0x05D0D4-0x05D0D5` is `0x7FFF` and is referenced at `0x05D030` and `0x05D066`.

## Literal pools

| Range | Role |
|---|---|
| `0x05CE90-0x05CE97` | Embedded word pool for `0x05CD8C`; includes `word_5CE90`, `word_5CE92`, `word_5CE94`, and `word_5CE96` |
| `0x05D008-0x05D00F` | Embedded word pool for `0x05CF44`; includes `word_5D008`, `word_5D00A`, `word_5D00C`, and `word_5D00E` |
| `0x05D01A-0x05D01B` | Alignment for `0x05CF44` |
| `0x05D01C-0x05D021` | Far literal pool for `0x05CF44`; includes `sci_write_control_06_and_poll` at `0x05D01C` and `sci_write_control_04_and_poll` at `0x05D020` |
| `0x05D0D4-0x05D0D5` | Trailing word constant/pool for `0x05CF44` and likely `0x05D0D6`; includes `0x7FFF` |

## Confidence and open items

- High confidence: entry/`RTS` boundaries, trailing restore bytes, pool extents, and the two literal targets.
- Provisional: exact SCI control semantics and the roles of `sub_5D79E`/`sub_5D828`; the physical meaning of the `PCIOR_W`/`SMR2`/`IVECT1` writes is not assigned.
- Open: whether `0x05CF42` and `0x05D0D2` are compiler padding or intentional trailing restores; whether `0x05D0D4-0x05D0D5` is a pool, padding, or a shared constant; semantic labels for `sub_5D79E`, `sub_5D828`, and the SCI helper calls; and whether `0x05D0D6` is the intended next entry rather than a continuation of a larger routine.
- Open: the register mapping difference between the two routines (`r4` to `r14` in the second, `r4` to `r0` in the first) and whether the routines are related implementations or duplicated paths.

## Next steps

1. Use the companion TSV as the boundary register; do not re-enter the trailing restores, alignment, or trailing word constant as entries.
2. Map `0x05D0D6` and continue through the next SCI/control cluster.
3. Reconcile `0x05CD8C-0x05D0D5` with the Z11 neighborhood census and the R11/R12 object census.

**Change control:** evidence only; no ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.