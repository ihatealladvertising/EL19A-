# EL19A Z11 Follow-On Cartography - 2027-01-01 Pass 25

**Scope:** Read-only static cartography of the ROM zone `0x0648A6-0x064B5B`, continuing the `2027-01-01` pass. This increment maps `sub_648A6`, `sub_6493E`, `sub_649C4`, `sub_649EC`, `sub_64A1C`, `sub_64A72`, `loc_64ACC`, and `loc_64AE8`, their trailing blocks, the `0x06496E-0x0649C3`, `0x064AE4-0x064AE7`, and `0x064B2C-0x064B53` data blocks, and the standalone `RTS`/`NOP` padding at `0x064B54-0x064B5B`. The next confirmed entry is `0x064B5C`. No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

**Disposition:** RECORD_ONLY.

## Evidence basis and pins

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- `RTS` on SH-2 has no delay slot. Instructions after `RTS` are unreachable unless a branch or literal reference targets them.
- Companion register: `EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01_PASS25.tsv`.
- Reference check: `sub_648A6` ends `RTS 0x06493A`; `sub_6493E` ends `RTS 0x06496A`; `sub_649C4` ends `RTS 0x0649E8`; `sub_649EC` ends `RTS 0x064A18`; `sub_64A1C` ends `RTS 0x064A6E`; `sub_64A72` ends `RTS 0x064AC8`; `loc_64ACC` ends `RTS 0x064AE0`; `loc_64AE8` ends `RTS 0x064B28`; `0x064B54-0x064B5B` contains standalone `RTS`/`NOP` pairs with no direct references; and `0x064B5C` is the next entry. Direct callers are `0x064B06` -> `sub_648A6`, `0x064B0A` -> `sub_6493E`, `0x064B0E` -> `sub_649C4`, `0x064B12` -> `sub_649EC`, `0x064B16` -> `sub_64A1C`, `0x064AF6` -> `sub_64A72`, and `0x064B22` -> `loc_64ACC`. `loc_64AE8` is referenced by the 32-bit table at `0x0219C0`, and the next entry `0x064B5C` is referenced by `0x024216` and `0x02890A`. The check is static and limited to the supplied listing.

## Executive summary

`0x0648A6-0x064B5B` contains eight entries: `sub_648A6`, `sub_6493E`, `sub_649C4`, `sub_649EC`, `sub_64A1C`, `sub_64A72`, `loc_64ACC`, and `loc_64AE8`. The region also contains three trailing stores, two GBR restores, four NOP/padding blocks, three data blocks, and standalone `RTS`/`NOP` padding. The next confirmed entry is `0x064B5C`.

- `0x0648A6-0x06493B` / `0x06493C-0x06493D`: `sub_648A6` with NOP padding.
- `0x06493E-0x06496B` / `0x06496C-0x06496D`: `sub_6493E` with trailing store.
- `0x06496E-0x0649C3`: literal data for the preceding helpers.
- `0x0649C4-0x0649E9` / `0x0649EA-0x0649EB`: `sub_649C4` with GBR restore.
- `0x0649EC-0x064A19` / `0x064A1A-0x064A1B`: `sub_649EC` with GBR restore.
- `0x064A1C-0x064A6F` / `0x064A70-0x064A71`: `sub_64A1C` with trailing store.
- `0x064A72-0x064AC9` / `0x064ACA-0x064ACB`: `sub_64A72` with NOP padding.
- `0x064ACC-0x064AE1` / `0x064AE2-0x064AE3`: `loc_64ACC` with trailing store.
- `0x064AE4-0x064AE7`: `word_64AE4`/`word_64AE6`.
- `0x064AE8-0x064B29` / `0x064B2A-0x064B2B`: `loc_64AE8` dispatcher with NOP padding.
- `0x064B2C-0x064B53`: `off_64B2C`-`off_64B50`.
- `0x064B54-0x064B5B`: standalone `RTS`/`NOP` padding.
