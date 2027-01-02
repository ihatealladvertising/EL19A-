# EL19A Z11 Follow-On Cartography - 2027-01-01 Pass 17

**Scope:** Read-only static cartography of the ROM zone `0x05D9FC-0x05E6CA`, continuing the `2027-01-01` pass. This increment maps `sub_5D9FC`, its internal state blocks, embedded pools, epilogue, unreachable trailing `r11` restore, and trailing data `0x05E6D8-0x05E6DC`, with the boundary into `0x05E6DE`. No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

**Disposition:** RECORD_ONLY.

## Evidence basis and pins

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- `RTS` on SH-2 has no delay slot. Instructions after `RTS` are unreachable unless a branch or literal reference targets them.
- Companion register: `EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01_PASS17.tsv`.
- Reference check in the annotated listing: `0x05D9FC` is the target of `bra loc_5D9FC` at `0x05E900`; `0x05E13C` is targeted by `bt loc_5E13C` at `0x05E0CE`; `0x05E3B8` is targeted by `bra loc_5E3B8` at `0x05E1BC`; `0x05E6D6` has no direct reference found. The check is static and limited to the supplied listing.

## Executive summary

`0x05D9FC-0x05E6CA` is a large IVECT1 state handler with many internal blocks and embedded pools, followed by an epilogue, an unreachable trailing `r11` restore, a small data pool, and the next entry at `0x05E6DE`:

- `0x05D9FC-0x05E6CA`: `sub_5D9FC`, a large IVECT1 handler. It saves `r11-r14`, `pr`, and `gbr`; sets `gbr` from `off_5DC28` (`0xFFFF2150`); reads the byte at `0xFFFF2150+0x370`; and runs internal state blocks at `0x05DA16`, `0x05DA6E`, `0x05DAC0`, `0x05DAF4`, `0x05DB46`, `0x05DBCE`, `0x05DC30`, `0x05DC78`, `0x05DCAE`, `0x05DDAA`, `0x05DDEA`, `0x05DE28`, `0x05DEBE`, `0x05DF02`, `0x05DF46`, `0x05E13C`, and `0x05E3B8`. The epilogue at `0x05E6CA` adds `0x60` to `r15`, restores `pr`/`r14`/`r13`/`r12`, and executes `RTS 0x05E6D4`.
- `0x05E6CC-0x05E6D7`: epilogue tail (`lds pr`, restores `r14`/`r13`/`r12`, `RTS 0x05E6D4`) followed by the unreachable two-byte `r11` restore at `0x05E6D6`; not an entry.
- `0x05E6D8-0x05E6DC`: three-word data pool `0x9BF8`, `0x370`, `0x34F`; not executable.
- `0x05E6DE`: next confirmed entry.
- Embedded pools: `0x05DB26-0x05DC2F`, `0x05DD64-0x05DD8E`, `0x05DE78-0x05DEA0`, `0x05DF9E-0x05DFC4`, `0x05E104-0x05E138`, `0x05E24C-0x05E268`, `0x05E378-0x05E3B4`, `0x05E4DC-0x05E4FA`, and `0x05E5F8-0x05E61C`.

## Routine details

### `0x05D9FC-0x05E6CA`

- Entry: `0x05D9FC`.
- Saves `r11-r14`, `pr`, and `gbr` with push stores.
- Sets `gbr` from `off_5DC28` (`0xFFFF2150`).
- Reads the byte at `0xFFFF2150+0x370` (`word_5DB26`), zero-extends it, and tests it; a zero byte branches to the first state block at `0x05DA16`.
- The first state block at `0x05DA16` reads `0xFFFF9BF8`, tests bits `0x40`/`0x80`, and uses `0xFFFF2F00` offsets `0x25C-0x268` and writes `0x370`; other blocks follow the same pattern at the listed addresses, reading a byte from IVECT1, branching on `0x10`/`0x20`/`0x40`/`0x80`, updating offsets at `0xFFFF2F00`, and setting IVECT1 bits.
- `0x05E13C-0x5E372` is an internal block that sets `r13` from `off_5E390`, calls `sub_5D776` twice, copies `0x272`, branches on the `0x20F` count, and calls `sub_5CD8C`, `sub_5CF44`, `sub_5D0D6`, `sub_5D27E`, `sub_5D2AC`, and `sub_5D460` as state requires.
- `0x05E3B8-0x5E6CA` is another internal block that sets IVECT1 bit `0x80`, writes state `3` at `0x370`, and branches to the epilogue at `0x05E6CA`.
- Epilogue at `0x05E6CA`: adds `0x60` to `r15`, executes `lds.l @r15+, pr`, restores `r14`, `r13`, and `r12`, then `RTS 0x05E6D4`.
- The routine does not restore `r11` or `gbr` in-body; the trailing `r11` restore at `0x05E6D6` is unreachable. `r11`/GBR and SP/GBR balance are unresolved; do not call the routine balanced.
- Static reference at `0x05E900` branches to `0x05D9FC`.
- Uses the embedded pools listed below.

### `0x05E6CC-0x05E6D7`

- `0x05E6CC-0x05E6D5`: `lds.l @r15+, pr`, restores `r14`/`r13`/`r12`, and `RTS 0x05E6D4`.
- `0x05E6D6-0x05E6D7`: two-byte `6B F6` trailing `r11` restore after `RTS 0x05E6D4`; unreachable; not an entry.

### `0x05E6D8-0x05E6DC`

- Three-word data pool: `0x9BF8`, `0x370`, `0x34F`.
- Not executable.

## Embedded pools and data

| Range | Role |
|---|---|
| `0x05DB26-0x05DC2F` | Embedded word/long offset table; includes `0x370`/`0x9BF8`/`0x350`/`0x359`/... words, `0x5DC26` alignment, and `off_5DC28` (`0xFFFF2150`), `off_5DC2C` (`0xFFFF2F00`) |
| `0x05DD64-0x05DD8E` | Embedded word table; `0x357`/`0x359`/`0x26A`/`0x26C`/... and `0x286-0x29E` offsets |
| `0x05DE78-0x05DEA0` | Embedded word table plus `off_5DEA0` (`0xFFFF2F00`); `0x280`/`0x284`/`0x29A`/`0x29E`/... and `0x373-0x386` offsets |
| `0x05DF9E-0x05DFC4` | Embedded word table; `0x282`/`0x284`/`0x29C`/`0x29E`/... and `0x376-0x38A` offsets |
| `0x05E104-0x05E138` | Embedded word table, `0x5E126` alignment, and `off_5E128` (`0xFFFF2F00`), `off_5E12C` (`0xFFFF34C1`), `off_5E130` (`0x00008B95`), `off_5E134` (`0x0005D2AC`), `off_5E138` (`0x0005D460`) |
| `0x05E24C-0x05E268` | Embedded word table for the `0x05E13C` internal block; `0x25A`/`0x272`/`0x20F`/`0x370`/... and `0x2A0-0x2C0` offsets |
| `0x05E378-0x05E3B4` | Embedded word table, `off_5E390` (`0xFFFF2F00`), `off_5E394` (`0x0005D776`), and function offsets `0xFFFF34C1`, `0x00008FFB`, `0x0005CD8C`, `0x0005CF44`, `0x0005D0D6`, `0x0005D27E`, `0x0005D2AC`, `0x0005D460` |
| `0x05E4DC-0x05E4FA` | Embedded word table for the `0x05E3B8` internal block; `0x392`/`0x370`/`0x34F`/`0x9BF8`/... and `0x36C-0x360` offsets |
| `0x05E5F8-0x05E61C` | Embedded word table plus `off_5E614` (`0xFFFF34C1`), `off_5E618` (`0xFFFF3628`), and `off_5E61C` (`0xFFFF2F00`) |
| `0x05E6D8-0x05E6DC` | Three-word data pool: `0x9BF8`, `0x370`, `0x34F` |

## Confidence and open items

- High confidence: entry/`RTS` boundaries for `0x05D9FC` and `0x05E6D4`; the trailing restore/data boundaries; the pool ranges and offset values; the internal branch targets `0x05E13C` and `0x05E3B8`; and `0x05E6DE` as the next entry.
- Provisional: the exact IVECT1 state semantics, the roles of bits `0x40` and `0x80`, whether `0x05E13C` and `0x05E3B8` are reached only through internal branches, and how the `0x05E900` reference relates to normal entry.
- Open: missing `r11`/GBR restores and SP/GBR balance in `sub_5D9FC`; semantic labels for the state blocks; and reconciliation with the Z11 neighborhood census and R11/R12 object census.

## Next steps

1. Use the companion TSV as the boundary register; do not enter `0x05E6CC-0x05E6D7` or `0x05E6D8-0x05E6DC` as entries, and treat the embedded pools as data.
2. Map `0x05E6DE` and continue through the next cluster.
3. Reconcile `0x05D9FC-0x05E6CA` with the Z11 neighborhood census and the R11/R12 object census.

**Change control:** evidence only; no ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.
