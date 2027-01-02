# EL19A Z11 Follow-On Cartography - 2027-01-01 Pass 19

**Scope:** Read-only static cartography of the ROM zone `0x05E90E-0x05EA9F`, continuing the `2027-01-01` pass. This increment maps `sub_5E90E`, its trailing `r8` restore, the two-byte alignment padding, the four-word embedded pool `0x05EA72-0x05EA79`, and the five-long far pool `0x05EA8C-0x05EA9F`. The next confirmed entry is `0x05EAA0`. No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

**Disposition:** RECORD_ONLY.

## Evidence basis and pins

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- `RTS` on SH-2 has no delay slot. Instructions after `RTS` are unreachable unless a branch or literal reference targets them.
- Companion register: `EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01_PASS19.tsv`.
- Reference check in the annotated listing: `0x05E90E` is called by `jsr @r2` at `0x0239F2`, `0x023D5A`, and `0x024144`, with pointers `0x023AAC`, `0x02403C`, and `0x0242EC` set to `0x05E90E`. `0x05EAA0` is the next entry. The check is static and limited to the supplied listing.

## Executive summary

`0x05E90E-0x05EA9F` contains the DMA/SCI routine `sub_5E90E`, an unreachable trailing `r8` restore, alignment padding, a four-word embedded pool, and a five-long far pool. The next confirmed entry is `0x05EAA0` (`sub_5EAA0`).

- `0x05E90E-0x05EA87`: `sub_5E90E`, a DMA/SCI routine. It saves `r8-r14`, `pr`, and `gbr`, sets `gbr` from `off_5EA90` (`0xFFFF34C1`), subtracts `8` from `r15`, and uses `DMAC_DMAOR_W` `0x0000ECB0` (`r12`), `SCI_SMR2_B` `0x0000F010` (`r13`), and `PCIOR_W` `0x0000F73A` (`r9`). It writes DMAOR `1`, DMAOR+0x20 `0xF015`, stages `r4/r5` at `+0x24/+0x28`, calls `sub_5D79E` with `r1=0x00060100`, writes the result to `+0x2C`, clears PCIOR_W bit `0x10`, polls SCI bits `0x80/0x40/0x20`, manipulates `r13+3/+4` with `r14/r11` and `r8=0x33`, sets DMAOR+0x2C to `IVECT1`, calls `sub_5D828` with `PCIOR_W|0x10`, writes PCIOR_W, clears DMAOR, and epilogues at `0x05EA68-0x05EA87`. `RTS 0x05EA86`.
- `0x05EA88-0x05EA89`: two-byte `68 F6` trailing `r8` restore after `RTS 0x05EA86`; unreachable; not an entry.
- `0x05EA8A-0x05EA8B`: two-byte alignment padding `00 00` before the four-aligned far pool at `0x05EA8C`.
- `0x05EA72-0x05EA79`: four-word embedded pool `0xECB0`, `0xF010`, `0xF73A`, `0xFF7F`; referenced by `0x05E926-0x05E96C`; not executable.
- `0x05EA8C-0x05EA9F`: five-long far pool `0xFFFF2150`, `0xFFFF34C1`, `0x00060100`, `0x0005D79E`, and `0x0005D828`; referenced by `0x05E920-0x05EA4E`; not executable.
- `0x05EAA0`: next confirmed entry, `sub_5EAA0`.

## Routine details

### `0x05E90E-0x05EA87`

- Entry: `0x05E90E`.
- Saves `r8` through `r14`, `pr`, and `gbr`, then subtracts `8` from `r15`.
- Sets `gbr` from `off_5EA90` (`0xFFFF34C1`).
- Loads `DMAC_DMAOR_W` (`0x0000ECB0`) into `r12`, `SCI_SMR2_B` (`0x0000F010`) into `r13`, and `PCIOR_W` (`0x0000F73A`) into `r9`.
- Writes `1` to DMAOR, writes `0xF015` to DMAOR+0x20, stages `r4` at `+0x24` and `r5` at `+0x28`, reads DMAOR+0x2C, and calls `sub_5D79E` with `r1=0x00060100`; it writes the returned value to DMAOR+0x2C.
- Clears PCIOR_W bit `0x10`, then polls SCI bit `0x80` until set. If SCI bit `0x80` remains clear, it writes `3` to SCI+3, masks SCI+4 with `0x7F`, and clears SCI bits `0x20` and `0x40`; otherwise it clears SCI bits `0x20` and `0x40`. It polls SCI bit `0x20`, then bit `0x40`, and finally clears `r14` to zero and writes the transformed value to SCI+3 while masking SCI+4 with `0x7F`.
- Reads DMAOR+0x2C, sets bit `0` to `IVECT1`, and writes it back.
- If DMAOR+0x2C bit `0x02` is clear, it masks SCI+2 with `0xBF`, calls `sub_5D828` with `PCIOR_W|0x10`, writes the result to PCIOR_W, sets DMAOR+0x2C to `IVECT1`, writes DMAOR `0`, epilogues at `0x05EA68` with `add #8, r15`, restores `gbr`/`pr` via `ldc.l`/`lds.l`, branches to `0x05EA7A`, and executes `RTS 0x05EA86`.
- The routine saves `r8` and `r9` but never uses them; `r6` is copied to `r14` at entry, so the incoming `r6` value is used, while incoming `r14` is overwritten. Stack and GBR restoration appear balanced, but the exact semantic roles of `sub_5D79E`, `sub_5D828`, the DMAC/SCI/PCIOR accesses, and the `IVECT1` write remain unresolved.

### `0x05EA88-0x05EA89`

- Two-byte `68 F6` trailing `r8` restore after `RTS 0x05EA86`; unreachable; not an entry.

### `0x05EA8A-0x05EA8B`

- Two-byte alignment padding `00 00` before the four-aligned far pool at `0x05EA8C`; not executable.

### `0x05EA72-0x05EA79`

- Four-word embedded pool: `0xECB0`, `0xF010`, `0xF73A`, and `0xFF7F`.
- Referenced by `0x05E926-0x05E96C`; not executable.

### `0x05EA8C-0x05EA9F`

- Five-long far pool: `0xFFFF2150`, `0xFFFF34C1`, `0x00060100`, `0x0005D79E`, and `0x0005D828`.
- Referenced by `0x05E920-0x05EA4E`; not executable.

## Embedded pools and data

| Range | Role |
|---|---|
| `0x05EA72-0x05EA79` | Four-word data pool: `0xECB0`, `0xF010`, `0xF73A`, and `0xFF7F` |
| `0x05EA8C-0x05EA9F` | Five-long data pool: `0xFFFF2150`, `0xFFFF34C1`, `0x00060100`, `0x0005D79E`, and `0x0005D828` |

## Confidence and open items

- High confidence: entry/`RTS` boundaries for `0x05E90E` and `0x05EA86`; the trailing `r8` restore `0x05EA88-0x05EA89`; the alignment padding `0x05EA8A-0x05EA8B`; the embedded pool and far pool ranges and values; and `0x05EAA0` as the next confirmed entry.
- Provisional: the exact semantics of `sub_5D79E` and `sub_5D828`; the peripheral roles of the DMAC, SCI, PCIOR, and IVECT1 accesses; the meaning of `r13+3/+4` and the `r14`/`r11` manipulation; and whether the apparent stack/GBR balance reflects a fully resolved contract.
- Open: semantic labels for the DMA/SCI controls and the `IVECT1` setup; reconciliation with the Z11 neighborhood census and the R11/R12 object census; and any runtime confirmation of the peripheral sequence.

## Next steps

1. Use the companion TSV as the boundary register; do not enter `0x05EA88-0x05EA89` or `0x05EA8A-0x05EA8B` as entries, and treat the pools as data.
2. Map `0x05EAA0` and continue through the next cluster.
3. Reconcile `0x05E90E-0x05EA9F` with the Z11 neighborhood census and the R11/R12 object census.

**Change control:** evidence only; no ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.
