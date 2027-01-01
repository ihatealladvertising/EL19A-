# EL19A Z11 Follow-On Cartography — 2027-01-01 Pass 8

**Scope:** Read-only static cartography of the ROM zone `0x05C870–0x05CBEB`, continuing the `2027-01-01` pass. This increment maps three routines and one tail dispatcher, plus their trailing bytes, literal pools, and a final RTS/nop terminator. No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

**Disposition:** RECORD_ONLY.

## Evidence basis and pins

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- `RTS` on SH-2 has no delay slot. Instructions after `RTS` are unreachable unless a branch or literal reference targets them.
- Companion register: `EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01_PASS8.tsv`.

## Executive summary

`0x05C870–0x05CBEB` contains three routines and one tail dispatcher:

- `0x05C870–0x05C916`: state/feature update helper: reads `0x8C5D` and `FFFF1F9A+0x87`, writes `0x8C5C`/`0x8C5D` and `FFFF38DF+0xA2`, manipulates bit0x02 of a value loaded from `0x3526`, and returns it in `r5`; RTS `0x05C916`; unreachable trailing store `0x05C918`.
- `0x05C91A–0x05CA6E`: state update/scale helper: reads `FFFF3526` via GBR, scales `FFFF84AC` through `FFFF84D4+0x3C` and `FFFF2150+0x72E`, writes `FFFF2150+0x72E`, manipulates GBR-relative `FFFF3515`, and returns; RTS `0x05CA6E`; unreachable trailing `r14` restore `0x05CA70`.
- `0x05CAAC–0x05CBA4`: state update/SCI status helper: tests `FFFF34B0`/`34BD`/`34B6` and `FFFF33E6`, calls `sub_22E60` with `0x10C28`/`0x10C32`, clamps/scales, writes `FFFF2150+0x85E` and `FFFF3454+0x2A`; RTS `0x05CBA4`.
- `0x05CBA6–0x05CBB3`: tail dispatcher that calls `sub_5C870` and `sub_5C91A`, then branches to `0x05CAAC`; unreachable stray `lds.l @r15+,pr` `0x05CBB4`; word pool/alignment `0x05CBB6–0x05CBBB`; far literal pool `0x05CBBC–0x05CBE7`; RTS/nop terminator `0x05CBE8–0x05CBEB`.

The next confirmed entry after this region is `0x05CBEC` (`sub_5CBEC`), a large SCI write-control/poll routine that saves registers, calls `sub_5D79E`, then manipulates `PCIOR`/`SMR2`/`IVECT1` and SCI registers; it extends beyond `0x05CBEB` and is not included here.

## Literal pools

| Range | Role |
|---|---|
| `0x05CA72–0x05CA77` | Word pool for `0x05C91A`; includes `0x859C`, `0x72E`, `0x84D4` |
| `0x05CA78–0x05CAAB` | Far literal pool for `0x05C870` and `0x05C91A`; includes `FFFF33E6`, `FFFF34C1`, `0x8C5C`, `FFFF1F9A`, `FFFF38DF`, `0x8CD3`, `dword_8564+3`, `dword_972C+2`, `FFFF34B3`, `0x87C8`, `dword_10BA4+0xA`, `FFFF2150`, `dword_9728+2` |
| `0x05CBB6–0x05CBBB` | Word pool / alignment for `0x05CAAC`; includes `0x85E`, `0x84AE`; `0x05CBBA` is alignment |
| `0x05CBBC–0x05CBE7` | Far literal pool for `0x05CAAC`; includes `FFFF34C1`, `FFFF34B0`, `FFFF33E6`, `dword_10C18+0x10`, `sub_22E60`, `0x87C8`, `FFFF1D12`, `FFFF2150`, `0x8C5D+1`, `FFFF38DF`, `FFFF3454` |

## Confidence and open items

- High confidence: entry/`RTS` boundaries, trailing store/restore bytes, pool extents, alignment, and the `0x05CBE8–0x05CBEB` RTS/nop terminator.
- Provisional: exact branch conditions and the physical meaning of the `FFFF34B0`/`34BD`/`34B6`, `FFFF33E6`, `FFFF1D12+0x34`, `FFFF2150+0x85E`, `FFFF38DF+0xA3`, `FFFF3454+0x2A`, `0x10C28`, `0x10BAE`, `0x972A`, `0x84AC`, `0x84D4`, `0x859C`, `0x85E`, and `0x84AE` fields; the helper at `0x05C91A` returns through `r5`/`r0` but its semantic labels are not established.
- Open: `0x05C918` may be a misplaced/duplicate trailing store; `0x05CBB4` may be a stray `lds.l` restore; whether `0x05CBE8–0x05CBEB` is an intentional terminator or padding; and semantic labels for the GBR-relative `FFFF3526`/`FFFF3515` accesses and the `sub_22E60` staging in `0x05CAAC`.

## Next steps

1. Use the companion TSV as the boundary register; do not re-enter trailing restores, stores, pools, or the terminator as entries.
2. Map `0x05CBEC` and continue through the SCI/write-control cluster.
3. Reconcile `0x05C870–0x05CBEB` with the Z11 neighborhood census and the R11/R12 object census.

**Change control:** evidence only; no ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.