# EL19A WO90228 — Last-channel injector-cut / efficiency dead-zone reconciliation

**Date:** 2026-12-25  
**Disposition:** bounded target-side reconciliation; no calibration semantic promotion.

## Pinned sources

- Target: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Annotated disassembly: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- M4R index: `CALIBRATIONS/EL19A_M4R_master_symbol_tree_index.tsv`.
- Target raw definition: `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xdf` and `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml`.
- Existing crosswalk caution: `EVIDENCE/EL19A_V23_M4R_XDF_CELL_CROSSWALK_V1.md`.

## 1. Corrected disposition of 0x1501C / Ctd_inj_efy_dz

The donor index describes `Ctd_inj_efy_dz` as a UWORD curve under `TqMdlFsp > TqMdlFsp_Injctxx`, with conversion `x*1024`, range 0–4, and semantics “dead zone to authorize the activation of one injector (efficiency is function of number of cut cylinder).” It lists `0x1501C` as an EL19A candidate, but the existing crosswalk correctly cautions that the donor axis is cylinder count 0–7 while the target currently has an implicit raw UWORD grid.

The newly resolved target input lineage makes the semantic conflict stronger:

- `sub_67070` at `0x67070–0x6708C` reads `U16[FFFF1054+0x474]`.
- It calls `sub_22FAC` using target table `0x10F8A` and vector `0x0F712`, then stores `U16(result >> 2)` at `FFFF33E6+6 = FFFF33EC`.
- The curated target XDF identifies `0x10F8A` as `mTTGTVO` — target throttle opening versus opening area — and `0x0F712` as its paired `mATGTVO` opening-area vector. These remain target-side throttle-conversion objects; donor physical units are not imported.
- `sub_65B3A` at `0x65B3A–0x65B66` reads `U16[FFFF33EC]`, multiplies it by 32 with UWORD saturation, and queries `0x1501C` through `sub_22E60`. The result is stored at `U16[FFFF2150+0x54E] = U16[FFFF269E]`.
- `sub_65B68` then adds that result to `U16[FFFF2150+0x2F2]`, saturates the sum, and stores it at `U16[FFFF2150+0x64A]`.

Therefore the target query to `0x1501C` is derived from the throttle-target-opening conversion path, not from an established cylinder-count / number-of-cut-cylinders signal. The A2L shape match is not sufficient to override that target query mismatch.

**Decision:** keep `0x1501C` as the existing raw UWORD 8×1 provisional curve with its raw index grid `0x0000..0xE000` in `0x2000` steps. Retain `Ctd_inj_efy_dz` only as a donor value-shape hypothesis with `semantic_equivalence_asserted=false`; do not promote the symbol, donor scaling, or cylinder-count axis.

## 2. Cxx_cut_efy_dz — no target scalar found in the traced last-channel path

M4R `Cxx_cut_efy_dz` is a UWORD VALUE under `TqMdlFsp > TqMdlFsp_Injctxx`, conversion `x*1024`, range 0–4, described as a dead zone authorizing the cut of one injector, applied only to the last cylinder. The master symbol index marks it `UNMAPPED_IN_EL19A`.

The target paths inspected for last-channel / cut-count handling do not supply a convincing ROM scalar counterpart:

- `sub_4951C` (`0x4951C–0x4954C`) combines runtime `U8[FFFF1C78+5] = U8[FFFF1C7D]` with runtime `U8[FFFF2150+0x55A]`, takes the lower count, clamps at four, then indexes the ROM constant prefix-mask sequence at `0xDF4C` (`01,03,07,0F`). This is a count-to-channel-mask operation, not an efficiency dead-zone comparison.
- `sub_5C5E2` (`0x5C5E2–0x5C626`) also reads `FFFF1C70`, `FFFF1C7D`, and `FFFF2150+0x55A`. With the full `0x0F` mask it returns four; in its alternate mode it selects a bounded count from the runtime operands, with a minimum of two for the `FFFF1C70 == 6` case. It does not read a candidate ROM dead-zone scalar.
- `sub_491BC` (`0x491BC–0x494xx`) separately implements event-relative channel rotation. Its rotation branch is gated by `FFFF1D81.bit7`; it is independent of the count-to-prefix-mask calculation.
- The per-channel final fire/skip gate remains `sub_4A912`: it evaluates the channel's request bit, signed channel delta/threshold and a separate veto bit. No `Cxx_cut_efy_dz` ROM operand was identified in this arbitration.

**Decision:** leave `Cxx_cut_efy_dz` unmapped. In particular, do not relabel `0x1501C` as this scalar or as the donor activation curve based only on the M4R name/value shape.

## 3. Possible runtime symbol mappings to keep separate

- `FFFF1C7D`: `[P] Injector-Cut Requested-Count Byte` — a runtime operand used in count selection; it is not a located ROM calibration address.
- `FFFF2150+0x55A`: `[P] Injector-Cut Count-Cap Byte` — a second runtime operand used by count selection; source/initialization remain outside this bounded trace.
- `0xDF4C`: constant count-to-prefix-mask sequence `[1,3,7,15]`; not a tunable table.
- `FFFF1D81.bit7`: retain as a possible runtime mapping for the sequential channel-rotation gate only. Do not promote any ROM calibration address for `Cbx_inj_cut_seq`.
- `FFFF9A08.bit1`: possible scheduler-selection state set from record-dispatch conditions; downstream selector at `FFFF1197` is 0 or 4. Keep distinct from the sequence-rotation gate.
- `FFFF361C.bit2`: possible cleanup-retention inhibit for the `FFFF9A04` record/state cleanup family; no positive producer established in this pass.

The runtime count operands are the better possible analogy for the M4R sibling `Cxx_lih_inj_cut_nr` (UWORD VALUE, 0–12, no description), but that is not a direct A2L-to-ROM address mapping and does not identify `Cxx_cut_efy_dz`.

## 4. Bounded conclusion

The target has a clear count-to-prefix-mask path and a separate sequence-rotation path, but this investigation did not identify a target ROM scalar implementing M4R `Cxx_cut_efy_dz`'s last-injector dead-zone. The `0x1501C` reader/producer chain is now understood well enough to reject its proposed cylinder-count semantics while preserving the raw target curve.

No physical-cylinder ordering, per-cylinder hardware wiring, or actual dynamic vehicle execution is claimed. The sequence selector remains runtime-only; no ROM calibration address for `Cbx_inj_cut_seq` is promoted.

**Changes:** evidence-only. No ROM, LST, A2L, XML/XDF definition, workbook, scanner/tool, calibration value, or vehicle state was changed.
