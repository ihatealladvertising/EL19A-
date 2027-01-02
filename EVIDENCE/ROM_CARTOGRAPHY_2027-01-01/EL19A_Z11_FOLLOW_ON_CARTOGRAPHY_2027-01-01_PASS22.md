# EL19A Z11 Follow-On Cartography - 2027-01-01 Pass 22

**Scope:** Read-only static cartography of the ROM zone `0x05FA70-0x0644B1`, continuing the `2027-01-01` pass. This increment maps the large `sub_5FA70` routine, its trailing `r8` restore, and the single following entry `0x0644B2`. No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

**Disposition:** RECORD_ONLY.

## Evidence basis and pins

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- `RTS` on SH-2 has no delay slot. Instructions after `RTS` are unreachable unless a branch or literal reference targets them.
- Companion register: `EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01_PASS22.tsv`.
- Reference check: `sub_5FA70` is called by `bsr sub_5FA70` at `0x05FA28`; the routine ends with `RTS 0x0644AE`; `0x0644B0-0x0644B1` is the trailing `r8` restore; and `0x0644B2` is the next entry. The check is static and limited to the supplied listing.

## Executive summary

`0x05FA70-0x0644B1` contains one entry: `sub_5FA70`. It is a large routine with no internal `RTS` or `RTE`, so the entire code range `0x05FA70-0x0644AF` is one routine. The region also includes a trailing `r8` restore at `0x0644B0-0x0644B1`. The next confirmed entry is `0x0644B2`.

- `0x05FA70-0x0644AF`: `sub_5FA70`, called from `0x05FA28`, with `RTS 0x0644AE`.
- `0x0644B0-0x0644B1`: trailing `r8` restore after `RTS 0x0644AE`; unreachable; not an entry.

The routine contains 916 embedded `DATA`/`BSS` listing lines throughout its range. These are literal/data constants and alignment material, not separate entries. They are not individually itemized as TSV rows because none is an entry point or reachable instruction boundary; the listing remains the authority for their locations.
