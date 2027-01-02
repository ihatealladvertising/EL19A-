# EL19A Z11 Follow-On Cartography - 2027-01-01 Pass 15

**Scope:** Read-only static cartography of the ROM zone `0x05D864-0x05D91C`, continuing the `2027-01-01` pass. This increment maps an SCI constant-write routine, a two-byte orphan, its literal data, a fixed-point helper, a large unreachable block after its `RTS`, an unreachable trailing `r14` restore, and a shared far literal pool, with the boundary into `0x05D920`. No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

**Disposition:** RECORD_ONLY.

## Evidence basis and pins

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- `RTS` on SH-2 has no delay slot. Instructions after `RTS` are unreachable unless a branch or literal reference targets them.
- Companion register: `EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01_PASS15.tsv`.
- Reference check in the annotated listing: `0x05D864` and `0x05D87C` have call sites and/or data pointers; `0x05D872`, `0x05D8A4`, and `0x05D90C` have no direct reference, branch, `jsr`, or data pointer found. The check is static and limited to the supplied listing.

## Executive summary

`0x05D864-0x05D91C` contains an SCI constant-write routine, a two-byte orphan, literal data, a fixed-point helper, a large unreachable block, an unreachable trailing `r14` restore, and a shared far literal pool, then the boundary into `0x05D920`:

- `0x05D864-0x05D870`: SCI constant-write routine: loads `word_5D874`/`word_5D876`/`word_5D878`/`word_5D87A` and writes the `0x8000` word from `word_5D874` to `0x3D0+0xA378` and `0x3D2+0xA378`; RTS `0x05D870`; no trailing restore.
- `0x05D872-0x05D873`: two-byte `E0 55` orphan (`mov #0x55,r0`) after the `RTS`; unreachable; not an entry.
- `0x05D874-0x05D87A`: literal data for `0x05D864`: `word_5D874` (`0x8000`), `word_5D876` (`0xA378`; listing annotation `h'FFFFA378`), `word_5D878` (`0x3D0`), and `word_5D87A` (`0x3D2`).
- `0x05D87C-0x05D8A2`: fixed-point scale/multiply helper: saves `macl`, loads `0x3D2`/`0xA378`, reads a word, multiplies by `r4`, clamps/shifts, and stores to `@r5`; RTS `0x05D8A2`; the `macl` restore at `0x05D8A4` is unreachable; `macl`/SP imbalance is unresolved; shares the far pool `0x05D90E-0x05D91C` with the `0x05D8A4` block.
- `0x05D8A4-0x05D90A`: large unreachable block with no direct reference/entry: starts `lds.l @r15+,macl`, saves `r14`/`macl`, uses `off_5D914`/`off_5D918`/`dword_5D91C`, and ends with RTS `0x05D90A`; if treated as an entry, `r14` restore is missing in-body; `0x05D90C` is an unreachable trailing `r14` restore; not a confirmed entry.
- `0x05D90C-0x05D90D`: two-byte `6E F6` trailing `r14` restore after `RTS 0x05D90A`; unreachable; not an entry.
- `0x05D90E-0x05D91C`: far literal pool for `0x05D87C` and the `0x05D8A4` block: `word_5D90E` (`0xA378`; annotated `h'FFFFA378`), `word_5D910` (`0x3D2`), `off_5D914` (`0xFFFF0000`), `off_5D918` (`0x00008000`), and `dword_5D91C` (`0x7FFFFFFF`).

The next confirmed entry is `0x05D920` (`sub_5D920`), referenced by multiple call sites in the listing. It begins by saving `r11-r14`/`pr`/`gbr`, setting `GBR` from `off_5D9F0`, and using `off_5D9F4` (`0x8B95`) in an `IVECT1` loop.

## Routine details

### `0x05D864-0x05D870`

- Entry: `0x05D864`.
- Loads `word_5D874` (`0x8000`) into `r2`, `word_5D876` (`0xA378`) into `r5`, and `word_5D878` (`0x3D0`) into `r0`.
- Writes `r2` to `@(r0,r5)` for `0x3D0`, then reloads `word_5D87A` (`0x3D2`) into `r0` and writes `r2` to `@(r0,r5)`.
- `RTS 0x05D870`.
- No trailing restore.
- `0x05D872-0x05D873` is an unreachable two-byte `mov #0x55,r0`; it is not an entry and precedes the literal data at `0x05D874`.
- `0x05D874-0x05D87A` is literal data for this routine, not executable code.
- Call sites in the listing include `0x038150`, `0x0381CC`, `0x03822A`, and `0x05F2FE`.

### `0x05D872-0x05D873`

- Two-byte `E0 55` (`mov #0x55,r0`) after `RTS 0x05D870`.
- Unreachable; no direct reference found.
- Not an entry; precedes `0x05D874`.

### `0x05D874-0x05D87A`

- Literal data for `0x05D864`:
  - `word_5D874`: `0x8000`
  - `word_5D876`: `0xA378` (listing annotation `h'FFFFA378`)
  - `word_5D878`: `0x3D0`
  - `word_5D87A`: `0x3D2`
- Not executable.

### `0x05D87C-0x05D8A2`

- Entry: `0x05D87C`.
- Saves `macl` with `sts.l macl,@-r15`.
- Loads `word_5D90E` (`0xA378`; listing annotation `h'FFFFA378`) into `r6` and `word_5D910` (`0x3D2`) into `r0`; reads `word @(r0,r6)`.
- Extends `r4`, multiplies by the loaded word, applies the fixed-point shift/clamp sequence, and stores `r2` to `@r5`.
- `RTS 0x05D8A2`.
- The `lds.l @r15+,macl` at `0x05D8A4` would be the missing `macl` restore, but it follows `RTS` and is unreachable.
- `macl`/SP balance is unresolved; do not call the routine balanced. No `r14` save/restore is present.
- Call sites in the listing include `0x038160`, `0x0381D6`, `0x038236`, and `0x05F30A`.
- Uses the shared far pool `0x05D90E-0x05D91C`.

### `0x05D8A4-0x05D90A`

- Large block after `RTS 0x05D8A2`; no direct reference, branch, `jsr`, or data pointer found in the listing.
- Starts with `lds.l @r15+,macl`, then saves `r14` and `macl`, uses `off_5D914` (`0xFFFF0000`), `off_5D918` (`0x00008000`), and `dword_5D91C` (`0x7FFFFFFF`), and ends with `RTS 0x05D90A`.
- If treated as an entry, it restores `macl` at `0x05D908` but does not restore `r14` in-body; `0x05D90C` (`mov.l @r15+,r14`) is the missing `r14` restore, but it follows `RTS` and is unreachable. `r14`/SP balance is unresolved.
- The `lds.l @r15+,macl` at `0x05D8A4` suggests it may be the missing epilogue for `0x05D87C`, but the preceding `RTS` makes that unreachable. Do not merge or promote it without further evidence.
- Treat as an unreachable block, not a confirmed entry.

### `0x05D90C-0x05D90D`

- Two-byte `6E F6` (`mov.l @r15+,r14`) after `RTS 0x05D90A`.
- Unreachable; not an entry.

## Literal pools and data

| Range | Role |
|---|---|
| `0x05D874-0x05D87A` | Literal data for `0x05D864`; includes `word_5D874` (`0x8000`), `word_5D876` (`0xA378`; annotated `h'FFFFA378`), `word_5D878` (`0x3D0`), and `word_5D87A` (`0x3D2`) |
| `0x05D90E-0x05D91C` | Far literal pool for `0x05D87C` and the `0x05D8A4` block; includes `word_5D90E` (`0xA378`; annotated `h'FFFFA378`), `word_5D910` (`0x3D2`), `off_5D914` (`0xFFFF0000`), `off_5D918` (`0x00008000`), and `dword_5D91C` (`0x7FFFFFFF`) |

## Confidence and open items

- High confidence: entry/`RTS` boundaries for `0x05D864` and `0x05D87C`; the literal values; the unreachable `0x05D872` and `0x05D90C` rows; and `0x05D920` as the next entry.
- Provisional: exact fixed-point semantics of `0x05D87C`; the meaning of the `0x8000`/`0xA378` writes at `0x05D864`; and whether `0x05D8A4` is dead code, a separate indirect-entry routine, or the missing epilogue for `0x05D87C`.
- Open: `macl`/SP imbalance in `0x05D87C`; `r14`/SP imbalance if `0x05D8A4` is treated as an entry; whether `0x05D872` is padding or a stray instruction; whether `0x05D8A4` should be promoted to an entry; semantic labels for the SCI and fixed-point helpers; and reconciliation with the Z11 neighborhood census and R11/R12 object census.

## Next steps

1. Use the companion TSV as the boundary register; do not re-enter `0x05D872` or `0x05D90C` as entries, and treat `0x05D8A4` as unreachable unless new evidence appears.
2. Map `0x05D920` and continue through the next SCI/control cluster.
3. Reconcile `0x05D864-0x05D91C` with the Z11 neighborhood census and the R11/R12 object census.

**Change control:** evidence only; no ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.
