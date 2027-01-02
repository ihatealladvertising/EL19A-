# EL19A Z11 Follow-On Cartography - 2027-01-01 Pass 20

**Scope:** Read-only static cartography of the ROM zone `0x05EAA0-0x05F32F`, continuing the `2027-01-01` pass. This increment maps `sub_5EAA0` through `sub_5F2DC`, including their trailing restores, padding, embedded/far pools, the `loc_5EE50` branch-target entry, the `loc_5EF00` dispatcher, the unnamed `loc_5EF80` entry, and the two SCI write-control helpers. The next confirmed entry is `0x05F330` (`sub_5F330`). No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

**Disposition:** RECORD_ONLY.

## Evidence basis and pins

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- `RTS` on SH-2 has no delay slot. Instructions after `RTS` are unreachable unless a branch or literal reference targets them.
- Companion register: `EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01_PASS20.tsv`.
- Reference check: `loc_5EF00` is referenced in a data table at `0x021980`; `loc_5EE50` is the branch target of `bra loc_5EE50` at `0x05EF1E`; `0x05EF80` is an unnamed entry with no direct reference found; and `0x05F330` is the next entry. The check is static and limited to the supplied listing.

## Executive summary

`0x05EAA0-0x05F32F` contains 17 entries: `sub_5EAA0`, `sub_5EAD2`, `sub_5EB10`, `sub_5EB26`, `sub_5EBAA`, `sub_5EBF8`, `sub_5EC0E`, `loc_5EE50`, `loc_5EF00`, `sub_5EF24`, the unnamed `0x05EF80`, `sci_write_control_04_and_poll`, `sci_write_control_06_and_poll`, `sub_5F1C4`, `sub_5F21E`, `sub_5F294`, and `sub_5F2DC`. The region also includes trailing GBR/r9/r13 restores, NOP padding, and several shared/embedded pools. The next confirmed entry is `0x05F330`.

- `0x05EAA0-0x05EACF` / `0x05EAD0-0x05EAD1`: `sub_5EAA0` with trailing GBR restore; shared pool `0x05EBA0-0x05EBA7`.
- `0x05EAD2-0x05EB0D` / `0x05EB0E-0x05EB0F`: `sub_5EAD2` with trailing GBR restore; shared pool `0x05EBA0-0x05EBA7`.
- `0x05EB10-0x05EB23` / `0x05EB24-0x05EB25`: `sub_5EB10` with NOP padding; shared pool `0x05EBA0-0x05EBA7`.
- `0x05EB26-0x05EB9D` / `0x05EB9E-0x05EB9F`: `sub_5EB26` with trailing GBR restore; shared pool `0x05EBA0-0x05EBA7`.
- `0x05EBAA-0x05EBF5` / `0x05EBF6-0x05EBF7`: `sub_5EBAA` with trailing GBR restore; shared pool `0x05ECB0-0x05ECBF`.
- `0x05EBF8-0x05EC0B` / `0x05EC0C-0x05EC0D`: `sub_5EBF8` with NOP padding; far pool `0x05ECAA-0x05ECD7`.
- `0x05EC0E-0x05EE4D` / `0x05EE4E-0x05EE4F`: `sub_5EC0E` with trailing r9 restore; far pool `0x05ECAA-0x05ECD7`.
- `0x05EE50-0x05EED7` / `0x05EED8-0x05EED9`: `loc_5EE50` with trailing GBR restore; far pool `0x05EEDA-0x05EEFF`.
- `0x05EF00-0x05EF21` / `0x05EF22-0x05EF23`: `loc_5EF00` dispatcher with NOP/alignment; no pool.
- `0x05EF24-0x05EF69` / `0x05EF6A-0x05EF6B`: `sub_5EF24` with NOP padding; pool `0x05EF6C-0x05EF7B`.
- `0x05EF80-0x05F063` / `0x05F064-0x05F065`: unnamed `loc_5EF80` with trailing r14 restore; pool `0x05F066-0x05F06D` and alignment padding `0x05F06E-0x05F06F`.
- `0x05F070-0x05F113` / `0x05F114-0x05F115`: `sci_write_control_04_and_poll` with trailing r14 restore; shared pool `0x05F1BC-0x05F1C3`.
- `0x05F116-0x05F1B9` / `0x05F1BA-0x05F1BB`: `sci_write_control_06_and_poll` with trailing r14 restore; shared pool `0x05F1BC-0x05F1C3`.
- `0x05F1C4-0x05F21B` / `0x05F21C-0x05F21D`: `sub_5F1C4` with trailing GBR restore; external far pool `0x05F3D0+` is in the next pass.
- `0x05F21E-0x05F291` / `0x05F292-0x05F293`: `sub_5F21E` with trailing r13 restore; external far pool `0x05F3D0+` is in the next pass.
- `0x05F294-0x05F2D5` / `0x05F2D6-0x05F2D7`: `sub_5F294` with trailing GBR restore; pool `0x05F2D8-0x05F2DB`.
- `0x05F2DC-0x05F32D` / `0x05F32E-0x05F32F`: `sub_5F2DC` with NOP padding; external far pool `0x05F3F0+` is in the next pass.

## Routine details

### `0x05EAA0-0x05EACF`

- Entry: `0x05EAA0`.
- Saves `gbr`, loads `FFFF34B3`, `0x8E90`, and `FFFF84B4`, compares the selected bytes, applies the `0xF7`/`0x08` mask at `FFFF34B9+6`, and executes `RTS 0x05EACE`.
- Trailing GBR restore: `0x05EAD0-0x05EAD1`.
- Shared pool: `0x05EBA0-0x05EBA7`.

### `0x05EAD2-0x05EB0D`

- Entry: `0x05EAD2`.
- Tests `FFFF99E7` bit `0x10` and `+4` bit `0x10`; when active and `r1` is nonzero, scans `FFFF2150+0x226` for a nonzero byte and returns `FFFF226`/`0x227`; otherwise executes `RTS 0x05EB0C`.
- Trailing GBR restore: `0x05EB0E-0x05EB0F`.
- Shared pool: `0x05EBA0-0x05EBA7`.

### `0x05EB10-0x05EB23`

- Entry: `0x05EB10`.
- Reads `FFFF860B`, tests bit `0x20`, and if clear executes `RTS 0x05EB22`; if set writes `FFFF34C1+3 |= 2`.
- NOP padding: `0x05EB24-0x05EB25`.
- Shared pool: `0x05EBA0-0x05EBA7`.

### `0x05EB26-0x05EB9D`

- Entry: `0x05EB26`.
- Saves `gbr`, gates on `FFFF34C4+2`, `FFFF34B9+8`, `FFFF2150+0x226 >= 3`, `dword_8CC8` bits `2`/`1`, `FFFF2150+0xE` bit `0x10`, `FFFF3628+7` bit `0x40`, `FFFF84D4+0x32 >= 0xE0`, and `FFFF99E7` bit `0x10`; updates `FFFF34B9`/`FFFF34B6` bits and executes `RTS 0x05EB9C`.
- Trailing GBR restore: `0x05EB9E-0x05EB9F`.
- Shared pool: `0x05EBA0-0x05EBA7`.

### `0x05EBAA-0x05EBF5`

- Entry: `0x05EBAA`.
- Saves `gbr`, gates on `FFFF34B3+6` bit `8` and `FFFF34BA+8` bit `8`, then `FFFF34B3+3`/`FFFF34BD+0x40` bit `0x40`; clears `FFFF34B3+0xBF` and `FFFF34BD+0x7F`; reads `FFFF9BF0` bits `3`/`0xC` and updates `FFFF34B3`/`FFFF34BD`; executes `RTS 0x05EBF4`.
- Trailing GBR restore: `0x05EBF6-0x05EBF7`.
- Shared pool: `0x05ECB0-0x05ECBF`.

### `0x05EBF8-0x05EC0B`

- Entry: `0x05EBF8`.
- Reads `FFFF99F0`, tests bit `0x40`; if clear executes `RTS 0x05EC0A`; if set reads `dword_82CE+A` and writes `FFFF371E+4`.
- NOP padding: `0x05EC0C-0x05EC0D`.
- Far pool: `0x05ECAA-0x05ECD7`.

### `0x05EC0E-0x05EE4D`

- Entry: `0x05EC0E`.
- Saves `r9-r14`, `pr`, and `gbr`, sets `gbr` to `FFFF3454`, saves the `FFFF9BF0`/`FFFF34C5`/`FFFF34C4`/`FFFF34DC` bytes, processes `FFFF3454`/`FFFF34C1`/`FFFF3628`/`FFFF34C4`/`FFFF34DC`/`FFFF34B9`/`FFFF34B6`/`FFFF34B5`/`FFFF34C5`/`FFFF3557`/`FFFF99F0`/`FFFF84D4`/`FFFF860B`/`FFFF9BD8`/`FFFFB4A8`, updates `FFFF3454`/`FFFF34C4`/`FFFF34DC`/`FFFF3455`/`FFFF34C5`/`FFFF3628`/`FFFF2150+0x744`/`FFFF9BD8`, and executes `RTS 0x05EE4C`.
- Trailing r9 restore: `0x05EE4E-0x05EE4F`.
- Far pool: `0x05ECAA-0x05ECD7`.

### `0x05EE50-0x05EED7`

- Entry: `0x05EE50` (branch target from `0x05EF1E`).
- Saves `gbr`, gates on `FFFF99F0` bit `0x80` and `+4` bit `0x40`, `FFFF34B9+8`, `FFFF860B+0x20`, `FFFF34B6+0x40`, `FFFF3628+7` bit `0x40`, `FFFF3557+0x80`, `FFFF87C8+2` bit `1`, and `FFFF34C5+0x40`; updates `FFFF3557`/`FFFF3628` and executes `RTS 0x05EED6`.
- Trailing GBR restore: `0x05EED8-0x05EED9`.
- Far pool: `0x05EEDA-0x05EEFF`.

### `0x05EF00-0x05EF21`

- Entry: `0x05EF00` (referenced in data table at `0x021980`).
- Dispatcher: saves `pr`, `bsr` `sub_5EAA0`/`sub_5EAD2`/`sub_5EB10`/`sub_5EB26`/`sub_5EBAA`/`sub_5EBF8`/`sub_5EC0E`, then `bra loc_5EE50`, then restores `pr` with `lds.l @r15+,pr`; it has no `RTS`.
- NOP/alignment: `0x05EF22-0x05EF23`.

### `0x05EF24-0x05EF69`

- Entry: `0x05EF24`.
- Saves `pr`, subtracts `4`, gates on `FFFF3628+7` bit `0x40`, calls `sub_5D920` with `r4='t'` and `'~'`, writes `FFFF2150+0x746` and `FFFF2150+0xB4A8+0xA`, restores `pr`, and executes `RTS 0x05EF68`.
- NOP padding: `0x05EF6A-0x05EF6B`.
- Pool: `0x05EF6C-0x05EF7B`.
- Return stub: `0x05EF7C-0x05EF7F` (`rts;nop`); unreachable from `sub_5EF24`.

### `0x05EF80-0x05F063`

- Entry: `0x05EF80` (unnamed; no direct reference found).
- Saves `r14`/`pr`, calls `sci_write_control_06_and_poll`, manipulates the SR mask, reads/writes `PCIOR_W` and `SCI_SMR2_B`, polls SCI bits `0x80/0x20/0x40`, writes `SCI+3/+4`, sets `IVECT1`, restores `pr`, and executes `RTS 0x05F062`.
- Trailing r14 restore: `0x05F064-0x05F065`.
- Pool: `0x05F066-0x05F06D`.

### `sci_write_control_04_and_poll` (`0x05F070-0x05F113`)

- Entry: `0x05F070`.
- Saves `r14`, manipulates the SR mask, clears/writes `PCIOR_W`, writes `SCI_SMR2_B`, polls SCI bits `0x80/0x20/0x40`, writes `SCI+3/+4`, restores SR, writes `PCIOR_W|0x10`, sets `IVECT1`, loops six times, and executes `RTS 0x05F112`.
- Trailing r14 restore: `0x05F114-0x05F115`.
- Shared pool: `0x05F1BC-0x05F1C3`.

### `sci_write_control_06_and_poll` (`0x05F116-0x05F1B9`)

- Entry: `0x05F116`.
- Same control/SR/SCI sequence as `sci_write_control_04_and_poll`, but writes byte `0x06` to `SCI+3`; executes `RTS 0x05F1B8`.
- Trailing r14 restore: `0x05F1BA-0x05F1BB`.
- Shared pool: `0x05F1BC-0x05F1C3`.

### `0x05F1C4-0x05F21B`

- Entry: `0x05F1C4`.
- Saves `gbr`, reads `FFFF1990+0xC`/`+0x34`, `FFFF1E54+1`, `FFFF19C0`, `FFFF860B`, `dword_8CC8`/`dword_82CE`, `FFFF3628+0xA`, and `FFFF1990+0x34`; updates `FFFF1E54+1` and `FFFF19C0`; executes `RTS 0x05F21A`.
- Trailing GBR restore: `0x05F21C-0x05F21D`.
- External far pool `0x05F3D0+` is in the next pass.

### `0x05F21E-0x05F291`

- Entry: `0x05F21E`.
- Saves `r13`/`pr`/`macl`/`gbr`, reads `FFFF859C`, `FFFF1E54+1`, `FFFF1990+0x24/0x28/0x2C/0x34`, `FFFF860B`, `dword_8CC8`/`dword_82CE`, and `FFFF3628+0x20`; multiplies, calls `sub_21BE4`, and writes `FFFF1990+0x34`; restores `gbr`/`macl`/`pr`/`r13` and executes `RTS 0x05F290`.
- Trailing r13 restore: `0x05F292-0x05F293`.
- External far pool `0x05F3D0+` is in the next pass.

### `0x05F294-0x05F2D5`

- Entry: `0x05F294`.
- Saves `gbr`, reads `FFFF1E54+1` and `FFFF19C4/19C8`, computes a scaled/clamped difference, writes `FFFF1990+0`, and executes `RTS 0x05F2D4`.
- Trailing GBR restore: `0x05F2D6-0x05F2D7`.
- Pool: `0x05F2D8-0x05F2DB`.

### `0x05F2DC-0x05F32D`

- Entry: `0x05F2DC`.
- Saves `pr`/`gbr`, reads `FFFF1E54+1`, calls `sub_2AA64`/`sub_223FE`/`sub_5D864`/`sub_5D87C`, writes `FFFF3370+0x42`/`+0x40`/`+0x1F`, clamps to `0xFFFF`, and executes `RTS 0x05F32C`.
- NOP padding: `0x05F32E-0x05F32F`.
- External far pool `0x05F3F0+` is in the next pass.

## Embedded pools and data

| Range | Role |
|---|---|
| `0x05EBA0-0x05EBA7` | Shared word pool: `0x84B4`, `0x99E7`, `0x226`, `0x860B`, `0x84D4` |
| `0x05ECAA-0x05ECD7` | Far pool for `sub_5EC0E`/`sub_5EBF8`: word `0x9BF0`, word `0x99F0`, alignment, `FFFF34B3`, `0x8E90`, `FFFF2150`, `FFFF34C1`, `dword_8CC8`, `FFFF3628`, `FFFF34BA`, `dword_82CE+A`, `FFFF371E`, `FFFF3454` |
| `0x05EEDA-0x05EEFF` | Far pool for `loc_5EE50`: words `0x9BD8`, `0xB4A8`, `0x99F0`, `0x860B`, alignment, and longs `FFFF371E`, `FFFF3628`, `FFFF34C1`, `0x1F8A00`, `FFFF2150`, `FFFF34B3`, `0x87CA00` |
| `0x05EF6C-0x05EF7B` | Pool for `sub_5EF24`: `0x746`, `0xB4A8`, `FFFF3628`, `sub_5D920`, `FFFF2150` |
| `0x05EF7C-0x05EF7F` | Return stub (`rts;nop`) after `sub_5EF24`; unreachable |
| `0x05F066-0x05F06D` | Pool for `0x05EF80`: `FFFF0F`, `F73A`, `F010`, `FF7F`, alignment |
| `0x05F1BC-0x05F1C3` | Shared SCI helper pool: `0xFF0F`, `F73A`, `F010`, `FF7F` |
| `0x05F2D8-0x05F2DB` | Pool for `sub_5F294`: `0x860B`, `0x859C` |

## Confidence and open items

- High confidence: entry/`RTS` boundaries for all listed entries; trailing restores and padding ranges; pool ranges and values; `loc_5EF00` data-table reference; `loc_5EE50` branch target; `0x05EF80` as an unnamed entry; and `0x05F330` as the next confirmed entry.
- Provisional: the exact semantic roles of the state/control bits at `FFFF3454`, `FFFF34B3`, `FFFF34B9`, `FFFF34BA`, `FFFF34BD`, `FFFF34C1`, `FFFF34C4`, `FFFF34C5`, `FFFF34DC`, `FFFF3557`, `FFFF3628`, `FFFF99E7`, `FFFF99F0`, `FFFF860B`, `FFFF84D4`, `FFFF87C8`, `FFFF8A1F`, `FFFFB4A8`, `FFFF1990`, `FFFF19C0`, `FFFF19C4`, `FFFF1E54`, and `FFFF3370`; the `sub_21BE4`, `sub_2AA64`, `sub_223FE`, `sub_5D864`, `sub_5D87C`, and `sub_5D920` contracts; and the exact SCI/DMAC protocol semantics.
- Open: semantic labels for the state-machine and SCI helpers; reconciliation with the Z11 neighborhood census and the R11/R12 object census; and confirmation of the external far pools at `0x05F3D0+` and `0x05F3F0+` in the next pass.

## Next steps

1. Use the companion TSV as the boundary register; do not enter trailing restores or padding as entries, and treat the pools as data.
2. Map `0x05F330` and continue through the next cluster, including the external far pools at `0x05F3D0+` and `0x05F3F0+`.
3. Reconcile `0x05EAA0-0x05F32F` with the Z11 neighborhood census and the R11/R12 object census.

**Change control:** evidence only; no ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.
