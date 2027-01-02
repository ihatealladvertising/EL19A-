# EL19A Z11 Follow-On Cartography - 2027-01-01 Pass 23

**Scope:** Read-only static cartography of the ROM zone `0x0644B2-0x06474E`, continuing the `2027-01-01` pass. This increment maps `sub_644B2`, `sub_644FE`, `sub_64522`, `sub_64594`, their trailing restores, the `0x064530-0x06456B` and `0x06472A-0x064743` pools, and the standalone `RTS`/`NOP` padding at `0x064744-0x06474E`. The next confirmed entry is `0x064750`. No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

**Disposition:** RECORD_ONLY.

## Evidence basis and pins

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- `RTS` on SH-2 has no delay slot. Instructions after `RTS` are unreachable unless a branch or literal reference targets them.
- Companion register: `EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01_PASS23.tsv`.
- Reference check: `sub_644B2` ends `RTS 0x0644FA`; `sub_644FE` ends `RTS 0x06451E`; `sub_64522` ends `RTS 0x064590`; `sub_64594` ends `RTS 0x064726`; `0x064744-0x06474E` contains standalone `RTS`/`NOP` pairs with no direct references; and `0x064750` is the next entry. The check is static and limited to the supplied listing.

## Executive summary

`0x0644B2-0x06474E` contains four entries: `sub_644B2`, `sub_644FE`, `sub_64522`, and `sub_64594`. The region also includes a GBR restore, NOP padding, an embedded pool, a far pool, and standalone `RTS`/`NOP` padding. The next confirmed entry is `0x064750`.

- `0x0644B2-0x0644FB` / `0x0644FC-0x0644FD`: `sub_644B2` with trailing GBR restore.
- `0x0644FE-0x06451F` / `0x064520-0x064521`: `sub_644FE` with NOP padding.
- `0x064522-0x064591` / `0x064592-0x064593`: `sub_64522` with NOP padding; embedded pool `0x064530-0x06456B`.
- `0x064594-0x064727` / `0x064728-0x064729`: `sub_64594` with trailing GBR restore; far pool `0x06472A-0x064743`.
- `0x064744-0x06474E`: standalone `RTS`/`NOP` padding; no direct references; not entries.
