# EL19A Z11 Follow-On Cartography - 2027-01-01 Pass 18

**Scope:** Read-only static cartography of the ROM zone `0x05E6DE-0x05E90D`, continuing the `2027-01-01` pass. This increment maps `sub_5E6DE`, its unreachable trailing `r12` restore, the `0x05E8FA` tail trampoline, the trailing data pool `0x05E904-0x05E90D`, and the three inline data/long pools used by the handler. The next confirmed entry is `0x05E90E`. No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

**Disposition:** RECORD_ONLY.

## Evidence basis and pins

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- `RTS` on SH-2 has no delay slot. Instructions after `RTS` are unreachable unless a branch or literal reference targets them.
- Companion register: `EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01_PASS18.tsv`.
- Reference check in the annotated listing: `0x05E6DE` is the target of `bsr sub_5E6DE` at `0x05E8FC`; `0x05E8FA` has no direct reference found; `0x05E90E` is called by `jsr @r2` at `0x0239F2`, `0x023D5A`, and `0x024144`, with pointers `0x023AAC`, `0x02403C`, and `0x0242EC` set to `0x05E90E`. The check is static and limited to the supplied listing.

## Executive summary

`0x05E6DE-0x05E90D` contains a no-call IVECT1/state handler `sub_5E6DE`, its unreachable trailing `r12` restore, a tail trampoline `0x05E8FA-0x05E903` that calls the handler and then branches to `0x05D9FC`, a five-word data pool `0x05E904-0x05E90D`, and three inline data/long pools used by the handler. The next confirmed entry is `0x05E90E` (`sub_5E90E`), which has three direct `jsr` call sites in the supplied listing.

- `0x05E6DE-0x05E8F7`: `sub_5E6DE`, a no-call IVECT1/state handler. It saves `r12`/`r13`/`gbr`, sets `gbr` from `off_5E884` (`0xFFFF34B3`), subtracts `0x10` from `r15`, and processes IVECT1/status state at `0xFFFF9BF9`, `0xFFFF99F0`, `0xFFFF2150` offsets `0x74`/`0x744`/`0x746`/`0x372`/`0x37E`, and `0xFFFF34B3`/`0x34C4`/`0x34C5`/`0x34DC`/`0x34F3`/`0x3544`/`0x3556`/`0x3557`/`0x34B5`. Its epilogue at `0x05E8F0` adds `0x10` to `r15`, restores `gbr` and `r13`, and executes `RTS 0x05E8F6`. It does not restore `r12` in-body; the trailing `r12` restore at `0x05E8F8` is unreachable. SP/GBR balance is unresolved.
- `0x05E8F8-0x05E8F9`: two-byte `6C F6` trailing `r12` restore after `RTS 0x05E8F6`; unreachable; not an entry.
- `0x05E8FA-0x05E903`: tail trampoline `loc_5E8FA`. It executes `sts.l pr,@-r15` at `0x05E8FA`, `bsr sub_5E6DE` at `0x05E8FC`, `nop` at `0x05E8FE`, `bra loc_5D9FC` at `0x05E900`, and `lds.l @r15+,pr` at `0x05E902`; it has no `RTS`. No direct reference was found, so its reachability is unproven.
- `0x05E904-0x05E90D`: five-word data pool `0x372`, `0xFFFFA378`, `0x03BC`, `0x037E`, and `0xFFFFB5E6`; referenced by `0x05E89C-0x05E8E8`; not executable.
- Inline data/long pools: `0x05E814-0x05E821`, `0x05E878-0x05E87F`, and `0x05E880-0x05E88F`; not executable.
- `0x05E90E`: next confirmed entry, `sub_5E90E`, with direct `jsr` call sites at `0x0239F2`, `0x023D5A`, and `0x024144` and pointers at `0x023AAC`, `0x02403C`, and `0x0242EC`.

## Routine details

### `0x05E6DE-0x05E8F7`

- Entry: `0x05E6DE`.
- Saves `r12`, `r13`, and `gbr` with push stores, then subtracts `0x10` from `r15`.
- Sets `gbr` from `off_5E884` (`0xFFFF34B3`).
- Reads the byte at `0xFFFF9BF9` into `r12`; if bit `0x10` is set it branches to `0x05E6FE`, otherwise it writes the byte to the stack, masks `0xCF`, sign-extends, writes back to `0xFFFF9BF9`, and stores the byte to the stack.
- At `0x05E6FE`, it reads the byte at `0xFFFF99F0` and tests bit `0x80`; if clear it stores a local byte and, when `0xFFFF34C5` bit `0x40` is clear, sets bit `0x20` at `0xFFFF34C5`. At `0x05E710`, it loads `gbr` from `off_5E888` (`0xFFFF3628`) and branches on bits `0x10`/`0x00` of `0xFFFF34C4`; when both are set it also sets bit `0x20` at `0xFFFF34C5`.
- At `0x05E722`, if the stack byte has bit `0x20` set, it updates a 16-bit field built from the `0xB4A8` word table at `0xFFFF2150` offsets `0x74`/`0x372`/`0x746`/`0x37E`, writes bit `0x20` to `0xFFFF9BF9`, and clears bits `0x20`/`0x40` at `0xFFFF34C5`.
- At `0x05E76A`, it branches on the stack byte and `0xFFFF3557` bit `0x80`; at `0x05E776` it tests `0xFFFF3628` bit `0x10` and `0xFFFF3556` bit `0x02`. When neither gate is set, `0x05E784` sets bit `0x40` at `0xFFFF3557`.
- `0x05E78A` and `0x05E7D0` are state-dependent blocks that update `0xFFFF2150+0x74`/`0x372`/`0x37E`, `0xFFFF9BF9`, and status bits, using `r13` and the stack byte.
- At `0x05E7FE`, it loads the local byte from `0x00008692`, tests bit `0x04`, and uses `0xFFFF34B5` bit `0x40`; when the gate is clear it sets the local byte to `1`.
- At `0x05E82C`, if `r13` is nonzero, the local byte equals `1`, and `0xFFFF34F3` bit `0x40` is clear, it writes `0x73` (`'s'`) to `0xFFFF2150+0x74`, reads a word from `0xFFFFB4A8+0x108`, writes it to `0xFFFF2150+0x37E`, sets bit `0x40` at `0xFFFF34F3`, and updates `0xFFFF9BF9`.
- At `0x05E890`, if `0xFFFF3544` bit `0x02` is clear, it writes `0x4E` (`'N'`) to `0xFFFF2150+0x74`, reads a word from `0xFFFFA378+0x3BC`, writes it to `0xFFFF2150+0x37E`, and sets bit `0x02` at `0xFFFF3544`.
- At `0x05E8CA`, if `r13` is nonzero, the local byte equals `1`, and `0xFFFFB5EA` bit `0x40` is clear, it writes `0x70` (`'p'`) to `0xFFFF2150+0x74`, writes `1` to `0xFFFF2150+0x37E`, sets bit `0x40` at `0xFFFFB5EA`, and updates `0xFFFF9BF9`.
- Epilogue at `0x05E8F0`: adds `0x10` to `r15`, restores `gbr` and `r13`, and executes `RTS 0x05E8F6`. The trailing `r12` restore at `0x05E8F8` is unreachable.
- The routine makes no calls. Its exact peripheral/control semantics remain unresolved; the access pattern is consistent with an IVECT1/status handler, but that label is provisional.

### `0x05E8F8-0x05E8F9`

- Two-byte `6C F6` trailing `r12` restore after `RTS 0x05E8F6`; unreachable; not an entry.

### `0x05E8FA-0x05E903`

- `0x05E8FA-0x05E903` is a tail trampoline: `sts.l pr,@-r15`, `bsr sub_5E6DE`, `nop`, `bra loc_5D9FC`, and `lds.l @r15+,pr`.
- It has no `RTS`; the final `lds.l` restores `pr` after the branch to `0x05D9FC`.
- No direct reference was found; reachability is unproven.

### `0x05E904-0x05E90D`

- Five-word data pool: `0x372`, `0xFFFFA378`, `0x03BC`, `0x037E`, and `0xFFFFB5E6`.
- Referenced by `0x05E89C-0x05E8E8`; not executable.

## Embedded pools and data

| Range | Role |
|---|---|
| `0x05E814-0x05E821` | Seven-word data pool: `0x9BF9`, `0x99F0`, `0xB4A8`, `0x372`, `0x746`, `0x37E`, and `0x744` |
| `0x05E878-0x05E87F` | Three-word data pool plus `0x05E87E` alignment: `0x372`, `0xB4A8`, `0x37E`, and `0x0000` |
| `0x05E880-0x05E88F` | Four-long data pool: `0xFFFF2150`, `0xFFFF34B3`, `0xFFFF3628`, and `0x00008692` |
| `0x05E904-0x05E90D` | Five-word data pool: `0x372`, `0xFFFFA378`, `0x03BC`, `0x037E`, and `0xFFFFB5E6` |

## Confidence and open items

- High confidence: entry/`RTS` boundaries for `0x05E6DE` and `0x05E8F6`; the trailing `r12` restore `0x05E8F8-0x05E8F9`; the trampoline bytes `0x05E8FA-0x05E903`; the data/long pool ranges and values; and `0x05E90E` as the next confirmed entry.
- Provisional: the exact IVECT1/peripheral semantics of `sub_5E6DE`; the roles of bits `0x20`, `0x40`, and `0x80`; and whether the `0x05E8FA` trampoline is reachable through a vector or table not present in the supplied listing.
- Open: `r12`/SP/GBR balance in `sub_5E6DE`; semantic labels for the state blocks; and reconciliation with the Z11 neighborhood census and the R11/R12 object census.

## Next steps

1. Use the companion TSV as the boundary register; do not enter `0x05E8F8-0x05E8F9` or `0x05E8FA-0x05E903` as entries, and treat the pools as data.
2. Map `0x05E90E` and continue through the next cluster.
3. Reconcile `0x05E6DE-0x05E90D` with the Z11 neighborhood census and the R11/R12 object census.

**Change control:** evidence only; no ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.
