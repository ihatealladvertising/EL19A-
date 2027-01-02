# EL19A Z11 Follow-On Cartography - 2027-01-01 Pass 24

**Scope:** Read-only static cartography of the ROM zone `0x064750-0x0648A5`, continuing the `2027-01-01` pass. This increment maps `sub_64750`, `sub_647A4`, `sub_6480E`, and `sub_6485C`, their trailing stores/MACL restore, and the `0x064894-0x0648A5` word-constant block. The next confirmed entry is `0x0648A6`. No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

**Disposition:** RECORD_ONLY.

## Evidence basis and pins

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- `RTS` on SH-2 has no delay slot. Instructions after `RTS` are unreachable unless a branch or literal reference targets them.
- Companion register: `EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01_PASS24.tsv`.
- Reference check: `sub_64750` ends `RTS 0x0647A0`; `sub_647A4` ends `RTS 0x06480A`; `sub_6480E` ends `RTS 0x064858`; `sub_6485C` ends `RTS 0x064890`; `0x0647A2-0x0647A3`, `0x06480C-0x06480D`, `0x06485A-0x06485B`, and `0x064892-0x064893` are unreachable trailing blocks; `0x064894-0x0648A5` is data; and `0x0648A6` is the next entry. Direct callers are `0x064AEA` -> `sub_64750`, `0x064AEE` -> `sub_647A4`, `0x064AF2` -> `sub_6480E`, `0x064B02` -> `sub_6485C`, and `0x064B06` -> `sub_648A6`. The check is static and limited to the supplied listing.

## Executive summary

`0x064750-0x0648A5` contains four routines: `sub_64750`, `sub_647A4`, `sub_6480E`, and `sub_6485C`. The region also contains three unreachable trailing stores, a MACL restore, and a nine-word data block. The next confirmed entry is `0x0648A6`.

- `0x064750-0x0647A1` / `0x0647A2-0x0647A3`: `sub_64750` with trailing store.
- `0x0647A4-0x06480B` / `0x06480C-0x06480D`: `sub_647A4` with trailing store.
- `0x06480E-0x064859` / `0x06485A-0x06485B`: `sub_6480E` with trailing store.
- `0x06485C-0x064891` / `0x064892-0x064893`: `sub_6485C` with MACL restore.
- `0x064894-0x0648A5`: word constants `0x85FF`, `0x0338`, `0x033C`, `0x0335`, `0x84B4`, `0x03DF`, `0x859C`, `0x05C3`, and `0x04E2`.
