# EL19A Z11 Follow-On Cartography — 2027-01-01 Pass 4

**Scope:** Read-only static cartography of the ROM zone `0x05BA8A–0x05BF68`, continuing the `2027-01-01` pass. This increment maps four confirmed routines and their trailing restores/literal pools. No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

**Disposition:** RECORD_ONLY.

## Evidence basis and pins

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- `RTS` on SH-2 has no delay slot. Instructions after `RTS` are unreachable unless a branch or literal reference targets them.
- Companion register: `EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01_PASS4.tsv`.

## Executive summary

`0x05BA8A–0x05BF68` contains four confirmed routines:

- `0x05BA8A–0x05BCCA`: status-gated update with GBR `FFFF1D12`; trailing restore `0x05BCCC`.
- `0x05BCCE–0x05BD78`: smaller GBR `FFFF1054`/`FFFF34C1` update path; trailing `nop` at `0x05BD7A`.
- `0x05BD7C–0x05BE4E`: GBR `FFFF34C1` update path; trailing restore `0x05BE50`.
- `0x05BE56–0x05BF68`: dispatcher/caller path setting GBR `8CCC`, calling `sub_5B5AC`, `sub_5A020`, `sub_5A066`, `sub_5A0BE`, `sub_5A160`, `sub_5BD7C`, `sub_5AFF2`, `sub_5B124`, `sub_5B1F4`, `sub_5B29C`, `sub_5B336`, `sub_5B772`, `sub_5BA8A`, `sub_5BCCE`, and the `0x05A270`–`0x05AD68` cluster; trailing `nop` at `0x05BF6A`.

The next confirmed entry after this region is `0x05BFC8`.

## Literal pools

| Range | Role |
|---|---|
| `0x05BB50–0x05BB56` | Word pool for `0x05BA8A` |
| `0x05BB58–0x05BB8C` | Far literal pool for `0x05BA8A` |
| `0x05BDA6–0x05BDB8` | Word pool for `0x05BCCE` |
| `0x05BDBC–0x05BDE0` | Far literal pool for `0x05BCCE` |
| `0x05BE52–0x05BE54` | Word pool for `0x05BD7C` |
| `0x05BF6C–0x05BFC4` | Far literal pool for `0x05BE56` |

## Confidence and open items

- High confidence: entry/`RTS` boundaries, trailing restore/nop bytes, and pool extents.
- Provisional: exact branch conditions and physical meaning of all status-bit updates.
- Open: semantic labels for `byte_87C8`, `byte_8CCC`, `FFFF1D12`, `FFFF1D80`, `FFFF1D83`, `FFFF1D8E`, `FFFF33E6`, `FFFF34C1`, `FFFF3628`, `FFFF38DF`, and the `FFFF1054+0x494`/`0x496`/`0x498`/`0x49A`/`0x49C`/`0x49E`/`0x4A0` state words.

## Next steps

1. Use the companion TSV as the boundary register; do not re-enter trailing restores as entries.
2. Map `0x05BFC8` and continue through the following cluster.
3. Reconcile `0x05BA8A–0x05BF68` with the Z11 neighborhood census.

**Change control:** evidence only; no ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.
