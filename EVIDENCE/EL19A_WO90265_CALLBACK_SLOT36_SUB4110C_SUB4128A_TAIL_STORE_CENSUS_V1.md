# WO90265 — V17 slot-36 `sub_4110C` / `sub_4128A` / tail-store census (expanded-schema companion)

**Status:** Published as an additive, expanded-schema companion to the already-published compact V17 ledger. It records the same 54 unique store PCs and effective spans, with fuller callsite, instruction, base/offset, guard/delay-slot and provenance fields. It does not add store-PC coverage or change the path-local disposition.

## Scope

Target: VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian. Listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

This continuation addresses the remaining direct slot-36 paths:

- `0x3C4C4 → sub_4110C`, which calls `sub_40F18` (`0x4110E`), `sub_40C84` (`0x41112`) and `sub_40790` (`0x41116`), then branches to `loc_41016` at `0x4111A`.
- `0x3C4CA → sub_4128A`, which calls `sub_411FC` at `0x4128C`, then branches to `loc_4122C` at `0x41290`.
- `0x3C4D0 → loc_411E4 → loc_41180` (tail path).

## Exact external-store census

The TSV contains **54 unique external store PCs** with exact width and effective byte span:

| Path | Store PCs | Rows |
|---|---:|---:|
| `sub_40790` | 29 direct stores | 29 |
| Nested `sub_21AC0` from `0x40AAA` | conditional `0x21B78 → FFFF983C–FFFF983F` | 1 |
| `sub_40C84` | 8 stores | 8 |
| `sub_40F18` | 7 stores | 7 |
| `loc_41016` tail block | 3 stores | 3 |
| `loc_41180` tail target | 1 store | 1 |
| `sub_411FC` | 1 store | 1 |
| `loc_4122C` continuation | 4 stores | 4 |
| **Total** |  | **54** |

### Helper and effective-address derivations

- `sub_40790`: fixed bases R11=`FFFF1D99`, R10=`FFFF1054`, R5=`FFFF1F9A`, R7=`FFFF1000`; every recorded indexed offset is literal or directly literal-derived. The 29 resulting spans include `FFFF1DEB`, `FFFF1DDD`, `FFFF1FBC`, `FFFF1422–1423`, `FFFF1292–1293`, `FFFF128E–128F`, `FFFF1478–1479`, `FFFF101E`, `FFFF147C–147D`, `FFFF15B7`, `FFFF2056`, `FFFF1DE0`, `FFFF1626–1627`, and `FFFF147A–147B`.
- The `sub_21AC0` invocation at `0x40A86` receives R0=`0x19`; its zero-input marker path is not taken. The `sub_21BE4` invocation at `0x40A6A` receives R0=`0x0C80`; its zero-input marker path is not taken. A second `sub_21AC0` invocation at `0x40AAA` receives zero-extended `U16[FFFF859C+0x10]` (`FFFF85AC`); if that runtime value is zero, helper PC `0x21B78` writes U32 marker `0x0000044E` to `FFFF983C–FFFF983F`. This conditional helper-side effect is retained as a separate row, not presumed to execute.
- `sub_40C84`: R13=`FFFF1054`; GBR=`FFFF1D7C`. Its eight stores resolve to `FFFF16D8`, `FFFF1D9E` (three update sites), `FFFF1E16` (three update sites), and UWORD `FFFF1166–FFFF1167`.
- `sub_40F18`: seven fixed writes resolve to byte `FFFF2740` (two alternative PCs), byte `FFFF2741` (two alternative PCs), status byte `FFFF3517` (two alternative PCs), and byte `FFFF167C`.
- `loc_41016`: UWORD stores at `FFFF13DC–FFFF13DD`, `FFFF1D44–FFFF1D45`, and `FFFF1014–FFFF1015`.
- `loc_41180`: UWORD store at `FFFF2742–FFFF2743`.
- `sub_411FC`: UWORD store at `FFFF10CA–FFFF10CB`.
- `loc_4122C`: UWORD stores at `FFFF1878–FFFF1879`, `FFFF109E–FFFF109F`, `FFFF109C–FFFF109D`, and `FFFF10CC–FFFF10CD`.

## Blocker-window join

**0/54** effective spans intersect any of:

- `FFFF84EA`
- `FFFF8494`
- `FFFF119C–FFFF11A3`
- `FFFF1D3E–FFFF1D3F`

The closest listed store to `FFFF119C–FFFF11A3` on these paths is `FFFF1166–FFFF1167`, which remains below and outside that window. The `FFFF1D44–FFFF1D45` word from `loc_41016` is above `FFFF1D3E–FFFF1D3F`; it does not overlap the tracked two-byte interval.

## Helper-side-effect and CFG boundaries

- `sub_22918` / `sub_228F0` predicate calls retain the previously verified WO70130 V29 effect boundary (register-only persistent effects; no additional RAM stores).
- `sub_22DF8`, `sub_22E10`, `sub_22EFC`, `sub_22E7C`, `sub_223FE` and the bounded `loc_234EC → loc_2353C → sub_231C8` lookup/arithmetic path add no external RAM store PCs within these invocation paths.
- `sub_224EC` performs predicate checks; no additional external store was found.
- SH-2 delay-slot effects are represented as separate PCs, including `0x407D4`, `0x40B94`, `0x40FA6` and `0x40FDC`. Alternate-branch stores are preserved even when they write the same byte.
- Stack-frame stores are excluded from this external-RAM ledger; absolute SP-relative aliasing is not inferred without a proven absolute SP/high-water bound. Both conditional outcomes are statically included; runtime guard feasibility is not proven.

## Disposition

This completes the previously open slot-36 direct paths `sub_4110C`, `sub_4128A` and the `loc_411E4` tail target for explicit external stores. It is **not** a global computed-destination exclusion and does not, by itself, close WO90265. The remaining global callback/sink inventory, possible stack-to-RAM aliasing boundary, hardware/state sink coverage and the Population A/B extent reconciliation remain governed by the parent WO. Population B remains 158; the prior one exact extent witness and 157/158 residual are unchanged. No XML, ROM, LST, A2L, tools, Findings, WO90258/WO90233 or denominator changes.

## Reproducibility and publication

- Expanded ledger: `EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_SUB4110C_SUB4128A_TAIL_STORE_CENSUS_V1.tsv` — 54 data rows. Source root-upload Git blob: `d987b5569c556033714c9216b9a1b6c4e158a633`; canonical EVIDENCE copy is written from the exact fetched source text and is verified by readback.
- Existing compact V17 mirror: `EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_FINAL_HELPER_STORE_CENSUS_V1.tsv.gz.b64` — retained unchanged (blob `9bd25d314e22c74fa7f7a609d8ecd8b2a8ddbaa6`). This remains the previously published compact mirror, not a compressed copy of the expanded-schema companion.
- The expanded TSV provides the row-level callsite, callee/block, instruction, width, base register/value, offset/address, effective span, path condition/delay-slot, provenance note and blocker-intersection columns.
- Pinned listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## Publication and disposition

The expanded ledger and this report are published under `EVIDENCE/` as additive companion artifacts. The original root uploads are preserved unchanged. The earlier compact V17 ledger and the prior V17 section in the structural report are not overwritten. This expansion is a schema and provenance enrichment only: the same 54 store PCs, widths and destination spans are represented; no new store PC or destination is claimed.

WO90265 remains **IN_PROGRESS**. The evidence is limited to the three final slot-36 direct paths through `sub_4110C`, `sub_4128A` and `loc_411E4`. The slot-wide callback reconciliation, stack-to-absolute-RAM alias boundary, global computed-destination census, hardware/state sink coverage and Population A/B extent reconciliation remain open. Population B remains 158 with one exact witness and 157/158 residual. No ROM, LST, A2L, XML, tools, Findings, other work orders or denominator changes are made.
