# EL19A Z11 Follow-On Cartography — 2027-01-01 Pass 6

**Scope:** Read-only static cartography of the ROM zone `0x05C220–0x05C46C`, continuing the `2027-01-01` pass. This increment maps two confirmed routines and their trailing restores. No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

**Disposition:** RECORD_ONLY.

## Evidence basis and pins

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- `RTS` on SH-2 has no delay slot. Instructions after `RTS` are unreachable unless a branch or literal reference targets them.
- Companion register: `EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01_PASS6.tsv`.

## Executive summary

`0x05C220–0x05C46C` contains two confirmed routines:

- `0x05C220–0x05C2A0`: helper that scales `FFFF8494` through `sub_21AC0`, combines it with `FFFF859C+0x10`, clamps to `0x8000`, and stores `FFFF1054+0x296`/`+0x4F6`; trailing restore `0x05C2A2`.
- `0x05C2A4–0x05C394`: helper that multiplies `FFFF1054+0x514` by `byte_88B7`, calls `sub_223FC`, combines with `FFFF1D12+0x3C` and `FFFF1054+0x4F6`, and stores a clamped result at `FFFF1054+0x4F8`; trailing restore `0x05C396`.
- `0x05C398–0x05C46C`: a second `sub_22F28`/`sub_21AC0` helper closely mirroring `0x05BFC8`, but storing `FFFF1054+0x4FA`; trailing restore `0x05C46E`.

The next confirmed entry after this region is `0x05C470`.

## Literal pools

| Range | Role |
|---|---|
| `0x05C34C–0x05C358` | Word pool for `0x05C220`/`0x05C2A4` |
| `0x05C4A6–0x05C4AE` | Word pool for `0x05C398` |
| `0x05C4B4–0x05C4F0` | Shared far literal pool for `0x05C220`–`0x05C398` |

## Confidence and open items

- High confidence: entry/`RTS` boundaries, trailing restore bytes, and pool extents.
- Provisional: exact branch conditions and physical meaning of the `FFFF1054+0x296`/`+0x4F6`/`+0x4F8`/`+0x4FA` updates.
- Open: semantic labels for `dword_97F4`, `byte_88B7`, `FFFF8494`, and `FFFF1D12+0x3C`; and whether `0x05C2A2`/`0x05C396`/`0x05C46E` are compiler artifacts or intentional padding.

## Next steps

1. Use the companion TSV as the boundary register; do not re-enter trailing restores as entries.
2. Map `0x05C470` and continue through the following cluster.
3. Reconcile `0x05C220–0x05C46C` with the Z11 neighborhood census.

**Change control:** evidence only; no ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.
