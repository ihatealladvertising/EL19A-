# EL19A Z11 Follow-On Cartography - 2027-01-01 Pass 16

**Scope:** Read-only static cartography of the ROM zone `0x05D920-0x05D9FB`, continuing the `2027-01-01` pass. This increment maps `sub_5D920`, its unreachable trailing `r11` restore, `sub_5D984`, its unreachable trailing `r10` restore, alignment padding, and the shared offset table at `0x05D9F0-0x05D9FB`, with the boundary into `0x05D9FC`. No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

**Disposition:** RECORD_ONLY.

## Evidence basis and pins

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- `RTS` on SH-2 has no delay slot. Instructions after `RTS` are unreachable unless a branch or literal reference targets them.
- Companion register: `EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01_PASS16.tsv`.
- Reference check in the annotated listing: `0x05D920` and `0x05D984` have multiple indirect call sites and/or data pointers; `0x05D982` and `0x05D9EC` have no direct reference, branch, `jsr`, or data pointer found. The check is static and limited to the supplied listing.

## Executive summary

`0x05D920-0x05D9FB` contains two IVECT1 state handlers, their unreachable trailing register restores, alignment padding, and a shared offset table, then the boundary into `0x05D9FC`:

- `0x05D920-0x05D981`: `sub_5D920`, an IVECT1 handler that drives a 16-bit table through `sub_5D2AC`, sets GBR from `0xFFFF3628`, allocates 4 bytes, clears IVECT1 bit `0x80` on table completion, and sets bit `0x40` on a negative count; RTS `0x05D980`; trailing `r11` restore `0x05D982`.
- `0x05D982-0x05D983`: two-byte `6B F6` trailing `r11` restore after `RTS 0x05D980`; unreachable; not an entry.
- `0x05D984-0x05D9EB`: `sub_5D984`, an IVECT1 handler that drives a byte table through `sub_5D460`, sets GBR from `0xFFFF3628`, allocates 4 bytes, clears IVECT1 bit `0x80` on table completion, and sets bit `0x40` on a negative count; RTS `0x05D9EA`; trailing `r10` restore `0x05D9EC`.
- `0x05D9EC-0x05D9ED`: two-byte `6A F6` trailing `r10` restore after `RTS 0x05D9EA`; unreachable; not an entry.
- `0x05D9EE-0x05D9EF`: two-byte alignment padding before the offset table; not executable.
- `0x05D9F0-0x05D9FB`: shared offset table for both handlers: `off_5D9F0` (`0xFFFF3628`), `off_5D9F4` (`0x00008B95`), and `off_5D9F8` (`0x0005D460`).
- Next confirmed entry: `0x05D9FC` (`sub_5D9FC`).

## Routine details

### `0x05D920-0x05D981`

- Entry: `0x05D920`.
- Saves `r11-r14`, `pr`, and `gbr` with push stores.
- Sets `gbr` from `off_5D9F0` (`0xFFFF3628`).
- Allocates 4 bytes with `add #-4, r15`.
- Loads `off_5D9F4` (`0x00008B95`) into `r11`, sets `r12 = r4`, and loads `IVECT1` into `r13`.
- Reads the byte at `r11`, zero-extends it, and tests the sign; if negative, sets bit `0x40` in IVECT1 and jumps to the epilogue.
- Otherwise, at `0x05D940`, extends `r12` to 16 bits, calls `sub_5D2AC` twice with `r5 = r15` and `r4 = r12`, reads a word at `r15` into `r14` and `r2`, zero-extends both, and compares them.
- If the values match, clears bit `0x80` in IVECT1 and jumps to the epilogue. Otherwise increments `r13` and loops while the IVECT1 byte is below the count.
- Epilogue at `0x05D974`: adds 4 to `r15`, restores `gbr`, `pr`, `r14`, `r13`, and `r12`, then `RTS 0x05D980`.
- The `r11` restore at `0x05D982` is unreachable; `r11`/SP balance is unresolved. Do not call the routine balanced.
- Call sites in the listing include `0x0317EE`, `0x03649A`, `0x05EF30`/`0x05EF36`, `0x0ACAE8`, `0x0AE4E8`/`0x0AE4FE`/`0x0AE516`/`0x0AE52E`, and `0x0BC40A`.
- Uses the shared offset table `0x05D9F0-0x05D9FB`.

### `0x05D982-0x05D983`

- Two-byte `6B F6` (`mov.l @r15+, r11`) after `RTS 0x05D980`.
- Unreachable; no direct reference found.
- Not an entry; precedes `0x05D984`.

### `0x05D984-0x05D9EB`

- Entry: `0x05D984`.
- Saves `r10-r14`, `pr`, and `gbr` with push stores.
- Sets `gbr` from `off_5D9F0` (`0xFFFF3628`).
- Allocates 4 bytes with `add #-4, r15`.
- Loads `off_5D9F4` (`0x00008B95`) into `r10`, sets `r12 = r4`, and loads `off_5D9F8` (`0x0005D460`) into `r11`.
- Reads the byte at `r10`, zero-extends it, and tests the sign; if negative, sets bit `0x40` in IVECT1 and jumps to the epilogue.
- Otherwise, at `0x05D9A8`, extends `r12` to 16 bits, calls `sub_5D460` through `r11`, reads a byte at `r15` into `r14`, calls `sub_5D460` again through `r11`, and compares the two bytes.
- If the bytes match, clears bit `0x80` in IVECT1 and jumps to the epilogue. Otherwise increments `r13` and loops while the IVECT1 byte is below the count.
- Epilogue at `0x05D9DC`: adds 4 to `r15`, restores `gbr`, `pr`, `r14`, `r13`, `r12`, and `r11`, then `RTS 0x05D9EA`.
- The `r10` restore at `0x05D9EC` is unreachable; `r10`/SP balance is unresolved. Do not call the routine balanced.
- Call sites in the listing include `0x0239A2`, `0x023AFC`, `0x023B68`, `0x0240DE`, `0x0240F2`, `0x02A2B8`, `0x02A43A`, `0x02A450`, `0x02A96C`, `0x02A9CA`, and `0x09B9AA`.
- Uses the shared offset table `0x05D9F0-0x05D9FB`.

### `0x05D9EC-0x05D9ED`

- Two-byte `6A F6` (`mov.l @r15+, r10`) after `RTS 0x05D9EA`.
- Unreachable; no direct reference found.
- Not an entry; precedes `0x05D9EE`.

### `0x05D9EE-0x05D9EF`

- Two-byte `00 00` alignment padding before the offset table.
- Not executable.

## Offset table and data

| Range | Role |
|---|---|
| `0x05D9EE-0x05D9EF` | Two-byte alignment padding before the offset table |
| `0x05D9F0-0x05D9FB` | Shared offset table for `0x05D920` and `0x05D984`: `off_5D9F0` (`0xFFFF3628`), `off_5D9F4` (`0x00008B95`), and `off_5D9F8` (`0x0005D460`) |

## Confidence and open items

- High confidence: entry/`RTS` boundaries for `0x05D920` and `0x05D984`; the unreachable trailing restore rows; the two-byte padding; the offset values; and `0x05D9FC` as the next entry.
- Provisional: the exact IVECT1 state semantics, the roles of bits `0x40` and `0x80`, and whether either handler is reached only through an indirect function pointer.
- Open: `r11`/SP imbalance in `sub_5D920`; `r10`/SP imbalance in `sub_5D984`; semantic labels for the two IVECT1 handlers; and reconciliation with the Z11 neighborhood census and R11/R12 object census.

## Next steps

1. Use the companion TSV as the boundary register; do not enter `0x05D982` or `0x05D9EC` as entries, and treat the offset table as data.
2. Map `0x05D9FC` and continue through the next SCI/control cluster.
3. Reconcile `0x05D920-0x05D9FB` with the Z11 neighborhood census and the R11/R12 object census.

**Change control:** evidence only; no ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.