# EL19A Z11 Follow-On Cartography - 2027-01-01 Pass 11

**Scope:** Read-only static cartography of the ROM zone `0x05D0D6-0x05D2AB`, continuing the `2027-01-01` pass. This increment maps one SCI/control routine with a buffer-driven transmit loop, its trailing restore, a helper routine, its trailing nop, and a far literal pool. No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

**Disposition:** RECORD_ONLY.

## Evidence basis and pins

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- `RTS` on SH-2 has no delay slot. Instructions after `RTS` are unreachable unless a branch or literal reference targets them.
- Companion register: `EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01_PASS11.tsv`.

## Executive summary

`0x05D0D6-0x05D2AB` contains one SCI/control routine with a buffer-driven transmit loop, its trailing restore, a helper routine, its trailing nop, and a far literal pool:

- `0x05D0D6-0x05D27A`: SCI/control routine: saves `r8-r14` and `pr`, moves `r5` to `r12`, `r4` to `r10`, and `r6` to `r13`, calls `sub_5D79E`, calls `sci_write_control_06_and_poll` from `off_5D2A8`, manipulates `SR`/`SMR2`/`IVECT1`/`PCIOR_W`, loops over `IVECT1`, then reads bytes from the caller-provided buffer through `r12` and writes them to the SCI transmit register while `r13` counts, calls `sci_write_control_04_and_poll` from `off_5D2A4` and `sub_5D828`, restores `pr`/`r14`/`r13`/`r12`/`r11`/`r10`/`r9`/`r8`; RTS `0x05D27A`; unreachable trailing `r8` restore `0x05D27C`. Embedded word pool `0x05D232-0x05D238`.
- `0x05D27C-0x05D27D`: trailing `mov.l @r15+,r8` after `RTS`; unreachable; not an entry.
- `0x05D27E-0x05D2A0`: helper routine: saves `pr`, allocates 4 bytes, splits `r5` into `r2`/`r0`, stores `r2` to `@r15` and `r0` to `@(8+var_7,r15)`, extends `r4`, calls `sub_5D0D6` with `r6=2`, restores `pr`; RTS `0x05D2A0`; unreachable trailing nop `0x05D2A2`; no literal pool.
- `0x05D2A2-0x05D2A3`: trailing `nop` after `RTS`; unreachable; not an entry.
- `0x05D2A4-0x05D2AB`: far literal pool for `0x05D0D6`; includes `sci_write_control_04_and_poll` at `0x05D2A4` and `sci_write_control_06_and_poll` at `0x05D2A8`.

The next confirmed entry is `0x05D2AC` (`sub_5D2AC`), which begins by saving `r8-r14` and `pr`.

## Routine details

### `0x05D0D6-0x05D27A`

- Entry: `0x05D0D6`.
- Saves `r8-r14` and `pr`.
- Moves `r5` to `r12`, `r4` to `r10`, and `r6` to `r13`.
- Calls `sub_5D79E`, then `sci_write_control_06_and_poll` from `off_5D2A8`.
- Manipulates `SR`, `SMR2`, `IVECT1`, and `PCIOR_W`, then loops over `IVECT1`.
- Reads bytes from the caller-provided buffer through `r12` and writes them to the SCI transmit register while `r13` counts.
- Calls `sci_write_control_04_and_poll` from `off_5D2A4` and `sub_5D828`.
- Restores `pr`, `r14`, `r13`, `r12`, `r11`, `r10`, `r9`, and `r8`; RTS `0x05D27A`.
- Trailing `mov.l @r15+,r8` at `0x05D27C`; unreachable.
- Embedded word pool `0x05D232-0x05D238` contains `word_5D232`, `word_5D234`, `word_5D236`, and `word_5D238`.
- Far pool `0x05D2A4-0x05D2AB` contains `sci_write_control_04_and_poll` at `0x05D2A4` and `sci_write_control_06_and_poll` at `0x05D2A8`.

### `0x05D27E-0x05D2A0`

- Entry: `0x05D27E`.
- Saves `pr`; allocates 4 bytes.
- Splits `r5` into `r2`/`r0`, stores `r2` to `@r15` and `r0` to `@(8+var_7,r15)`.
- Extends `r4`, calls `sub_5D0D6` with `r6=2`.
- Restores `pr`; RTS `0x05D2A0`.
- Trailing `nop` at `0x05D2A2`; unreachable.
- No literal pool.

## Literal pools

| Range | Role |
|---|---|
| `0x05D232-0x05D238` | Embedded word pool for `0x05D0D6`; includes `word_5D232`, `word_5D234`, `word_5D236`, and `word_5D238` |
| `0x05D2A4-0x05D2AB` | Far literal pool for `0x05D0D6`; includes `sci_write_control_04_and_poll` at `0x05D2A4` and `sci_write_control_06_and_poll` at `0x05D2A8` |

## Confidence and open items

- High confidence: entry/`RTS` boundaries, trailing restore/nop bytes, pool extents, and the two literal targets.
- Provisional: exact SCI control semantics and the roles of `sub_5D79E`/`sub_5D828`; the physical meaning of the `PCIOR_W`/`SMR2`/`IVECT1` writes is not assigned.
- Open: whether `0x05D27C` is compiler padding or an intentional trailing restore; whether `0x05D27E` is a standalone helper or a compiler-generated continuation; semantic labels for `sub_5D79E`, `sub_5D828`, and the SCI helper calls; and whether `0x05D2AC` is the intended next entry rather than a continuation of a larger routine.

## Next steps

1. Use the companion TSV as the boundary register; do not re-enter the trailing restore, nop, or far pool as entries.
2. Map `0x05D2AC` and continue through the next SCI/control cluster.
3. Reconcile `0x05D0D6-0x05D2AB` with the Z11 neighborhood census and the R11/R12 object census.

**Change control:** evidence only; no ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.