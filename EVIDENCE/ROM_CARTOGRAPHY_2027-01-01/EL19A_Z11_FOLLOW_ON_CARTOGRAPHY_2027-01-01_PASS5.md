# EL19A Z11 Follow-On Cartography — 2027-01-01 Pass 5

**Scope:** Read-only static cartography of the ROM zone `0x05BFC8–0x05C1EA`, continuing the `2027-01-01` pass. This increment maps five confirmed routines, their trailing restores/nops, and shared literal pools. No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

**Disposition:** RECORD_ONLY.

## Evidence basis and pins

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- `RTS` on SH-2 has no delay slot. Instructions after `RTS` are unreachable unless a branch or literal reference targets them.
- Companion register: `EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01_PASS5.tsv`.

## Executive summary

`0x05BFC8–0x05C1EA` contains five confirmed routines:

- `0x05BFC8–0x05C09C`: status/computation routine with GBR `FFFF1054`; trailing restore `0x05C09E`.
- `0x05C0A0–0x05C0EE`: related helper updating `FFFF1054+0x32B`/`+0x502`; trailing `nop` at `0x05C0F0`.
- `0x05C0F2–0x05C136`: related helper mixing `FFFF1054+0x502`/`+0x504` with `FFFF1D12+0x42`; trailing restore `0x05C138`.
- `0x05C148–0x05C1B2`: helper reading `FFFF1C6C` and `FFFF2150` status bytes and calling `sub_21AC0`; trailing restore `0x05C1B4`.
- `0x05C1B6–0x05C1EA`: caller that invokes `sub_5BFC8`, `sub_5C0A0`, and `sub_5C0F2`, then clamps a `FFFF1D12+0x42`/`FFFF1054+0x504` delta into `FFFF1D12+0x40`; trailing store `0x05C1EC`.

The next confirmed entry after this region is `0x05C220`.

## Literal pools

| Range | Role |
|---|---|
| `0x05C13A–0x05C146` | Shared word pool for `0x05BFC8`–`0x05C0F2` |
| `0x05C1F8–0x05C21C` | Shared far literal pool for `0x05BFC8`–`0x05C1B6` |

## Confidence and open items

- High confidence: entry/`RTS` boundaries, trailing restore/nop/store bytes, and pool extents.
- Provisional: exact branch conditions and physical meaning of the `FFFF1054`, `FFFF1C6C`, `FFFF1D12`, and `FFFF2150` updates.
- Open: semantic labels for `FFFF1054+0x2AD`, `+0x32B`, `+0x4F8`, `+0x502`, and `+0x504`; and whether `0x05C1EC` is a compiler artifact or intentional unreachable store.

## Next steps

1. Use the companion TSV as the boundary register; do not re-enter trailing restores/nops/stores as entries.
2. Map `0x05C220` and continue through the following cluster.
3. Reconcile `0x05BFC8–0x05C1EA` with the Z11 neighborhood census.

**Change control:** evidence only; no ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.
