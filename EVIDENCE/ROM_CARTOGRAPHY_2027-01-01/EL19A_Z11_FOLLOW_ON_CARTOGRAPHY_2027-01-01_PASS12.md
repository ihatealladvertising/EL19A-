# EL19A Z11 Follow-On Cartography - 2027-01-01 Pass 12

**Scope:** Read-only static cartography of the ROM zone `0x05D2AC-0x05D5D7`, continuing the `2027-01-01` pass. This increment maps two SCI/control routines, their trailing r8/r11 restores, embedded word pools, and one trailing word constant. No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

**Disposition:** RECORD_ONLY.

## Evidence basis and pins

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- `RTS` on SH-2 has no delay slot. Instructions after `RTS` are unreachable unless a branch or literal reference targets them.
- Companion register: `EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01_PASS12.tsv`.

## Executive summary

`0x05D2AC-0x05D5D7` contains two SCI/control routines, their trailing restores, embedded word pools, and a trailing word constant:

- `0x05D2AC-0x05D45C`: SCI/control routine: saves `r8-r14`/`pr`, allocates 20 bytes, splits `r4`/`r5` into `r2`/`r11`/`r10`, calls `sub_5D79E`, programs `SR`/`SMR2`/`IVECT1`/`PCIOR_W`, loops over `IVECT1`, conditionally stores a two-byte value through `r15+0x0C` when `r12` is set, calls `sub_5D828`, restores `pr`/`r14`/`r13`/`r12`/`r11`/`r10`/`r9`/`r8`; RTS `0x05D45C`; unreachable trailing `r8` restore `0x05D45E`. Embedded word pool `0x05D3F4-0x05D3FB`.
- `0x05D45E-0x05D45F`: trailing `mov.l @r15+,r8` after `RTS`; unreachable; not an entry.
- `0x05D460-0x05D5D2`: SCI/control routine: saves `r8-r14`/`pr`, moves `r6` to `r11`, `r4` to `r13`, and `r5` to `r14`, calls `sub_5D79E`, programs `SR`/`SMR2`/`IVECT1`/`PCIOR_W`, loops over `IVECT1`, conditionally stores a byte through `r13` and writes the transmit register, calls `sub_5D828`, restores `pr`/`r14`/`r13`/`r12`/`r11`/`r10`/`r9`; RTS `0x05D5D2`; unreachable trailing `r11` restore `0x05D5D4`. Embedded word pool `0x05D540-0x05D547`; trailing word constant `0x05D5D6`.
- `0x05D5D4-0x05D5D5`: trailing `mov.l @r15+,r11` after `RTS`; unreachable; not an entry.
- `0x05D5D6-0x05D5D7`: trailing word constant/pool `0x7FFF`, referenced by `0x05D460`; not an entry.

The next confirmed entry is `0x05D5D8` (`sub_5D5D8`), which begins by saving `r8-r14` and `pr`.

## Routine details

### `0x05D2AC-0x05D45C`

- Entry: `0x05D2AC`.
- Saves `r8-r14` and `pr`; allocates 20 bytes.
- Splits `r4`/`r5` into `r2`, `r11`, and `r10`.
- Calls `sub_5D79E`, then programs `SR`, `SMR2`, `IVECT1`, and `PCIOR_W`, then loops over `IVECT1`.
- Conditionally stores a two-byte value through `r15+0x0C` when `r12` is set.
- Calls `sub_5D828`.
- Restores `pr`, `r14`, `r13`, `r12`, `r11`, `r10`, and `r9`; RTS `0x05D45C`.
- Trailing `mov.l @r15+,r8` at `0x05D45E`; unreachable.
- Embedded word pool `0x05D3F4-0x05D3FB` contains `word_5D3F4`, `word_5D3F6`, `word_5D3F8`, and `word_5D3FA`.

### `0x05D460-0x05D5D2`

- Entry: `0x05D460`.
- Saves `r8-r14` and `pr`.
- Moves `r6` to `r11`, `r4` to `r13`, and `r5` to `r14`.
- Calls `sub_5D79E`, then programs `SR`, `SMR2`, `IVECT1`, and `PCIOR_W`, then loops over `IVECT1`.
- Conditionally stores a byte through `r13` and writes the transmit register.
- Calls `sub_5D828`.
- Restores `pr`, `r14`, `r13`, `r12`, `r11`, `r10`, and `r9`; RTS `0x05D5D2`.
- Trailing `mov.l @r15+,r11` at `0x05D5D4`; unreachable.
- Embedded word pool `0x05D540-0x05D547` contains `word_5D540`, `word_5D542`, `word_5D544`, and `word_5D546`.
- Trailing word constant `0x05D5D6-0x05D5D7` is `0x7FFF` and is referenced at `0x05D56C`.

## Literal pools

| Range | Role |
|---|---|
| `0x05D3F4-0x05D3FB` | Embedded word pool for `0x05D2AC`; includes `word_5D3F4`, `word_5D3F6`, `word_5D3F8`, and `word_5D3FA` |
| `0x05D540-0x05D547` | Embedded word pool for `0x05D460`; includes `word_5D540`, `word_5D542`, `word_5D544`, and `word_5D546` |
| `0x05D5D6-0x05D5D7` | Trailing word constant/pool for `0x05D460`; includes `0x7FFF` |

## Confidence and open items

- High confidence: entry/`RTS` boundaries, trailing restore bytes, pool extents, and the literal targets.
- Provisional: exact SCI control semantics and the roles of `sub_5D79E`/`sub_5D828`; the physical meaning of the `PCIOR_W`/`SMR2`/`IVECT1` writes is not assigned.
- Open: whether `0x05D45E` and `0x05D5D4` are compiler padding or intentional trailing restores; whether `0x05D5D6-0x05D5D7` is a pool, padding, or a shared constant; semantic labels for `sub_5D79E`, `sub_5D828`, and the SCI helper calls; and whether `0x05D5D8` is the intended next entry rather than a continuation of a larger routine.

## Next steps

1. Use the companion TSV as the boundary register; do not re-enter the trailing restores or trailing word constant as entries.
2. Map `0x05D5D8` and continue through the next SCI/control cluster.
3. Reconcile `0x05D2AC-0x05D5D7` with the Z11 neighborhood census and the R11/R12 object census.

**Change control:** evidence only; no ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.