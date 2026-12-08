# WO90228 V17 — 0x0EA54 VSS-Conditioned Correction Chain and Effective-Address Errata

**Date:** 2026-12-08  
**Work order:** WO90228 (IN_PROGRESS; bounded checkpoint, not a closeout)  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## Executive result

The target VSS-indexed lookup at ROM `0x0EA54` is not an isolated table result. Its byte result is consumed by a local fixed-point blending routine, updates an internal UWORD accumulator, contributes to a second blended correction and is then conditionally published to another internal state byte.

This proves a VSS-conditioned internal correction/qualification path. It does **not** prove a road-speed limiter, an engine cut, or a direct physical actuator relationship. Keep `0x0EA54` raw-scaled; retain the V15 physical VSS axis and the exact provisional query/consumer context.

The direct listing also resolves an effective-address arithmetic error in WO65488: its `FFFF2B58/FFFF2B59` attributions for the `FFFF2150 + h'608/h'609` accesses are incorrect. The actual addresses are `FFFF2758/FFFF2759`, matching the independently traced `0x0EA4C/0x0EA54` result stores.

## 1. Target query and result for 0x0EA54

- WO90168 establishes the target call at `0xAC73C` from `sub_AC6F8`, using helper `sub_22DF8` and the 8-entry UBYTE table at `0x0EA54`.
- The caller reads `U8[FFFF8531]` and `U8[FFFF85A9]`; the latter is compared against the ROM threshold byte at `0x89E4`. The lookup path uses the VSS-related query input and the branch/clamp logic documented by WO90168.
- The lookup result is stored at `0xAC746` to `U8[FFFF2150+0x609] = U8[FFFF2759]`.
- V15 independently promotes the table's axis to the target-supported VSS domain. The data cells remain `Raw_UBYTE`; the V15 axis promotion does not establish a physical unit or function for the table values.

## 2. Downstream local arithmetic and accumulator path

The target listing shows the following sequence within the `sub_ACA76` correction dispatch:

1. `sub_AC8BA` loads the prior UWORD accumulator `U16[FFFF2150+0x918] = U16[FFFF2A68]` into `r4`, and the companion word `U16[FFFF2150+0x624] = U16[FFFF2774]` into `r5`. It calls `sub_AC428` at `0xAC8DC`.
2. `sub_AC428` reads `U8[FFFF2150+0x921] = U8[FFFF2A71]` and the `0x0EA54` result `U8[FFFF2150+0x609] = U8[FFFF2759]` (read at `0xAC438)). It multiplies these bytes, weights the product with the caller's UWORD parameter, combines it with the prior accumulator using a complementary 16-bit weight, and applies bounded/saturating arithmetic. This is an internal fixed-point blend/update, not a direct use of the table byte as an actuator command.
3. The returned UWORD is written back to `U16[FFFF2A68]` at `0xAC8FA`. The sibling `sub_AC902` performs the corresponding operation on `U16[FFFF2A6C]`, using companion parameter `U16[FFFF2778]`; it calls the same helper and writes back to `FFFF2A6C`.
4. `sub_AC97C` then reads `FFFF2A68` and `FFFF2A6C`, combines them using a byte weight from ROM `0x883A`, and writes the blended UWORD to `FFFF2150+0x91E = FFFF2A6E`. A separate gate at `U8[FFFF3586].bit0` selects the alternate copy path.
5. `sub_AC9CE`, subject to its `U8[FFFF864A].bit6` gate, consumes `FFFF2A6E` in a further bounded threshold/correction calculation and writes a byte to `FFFF2150+0x99F = FFFF2AEF`.
6. The tail path checks `U8[FFFF856E].bit0`. When clear, the routine reads `U8[FFFF2AEF]` and writes it to `U8[FFFF2150+0x726] = U8[FFFF2876]` at `0xACA62` (the `rts` delay slot). When set, that copy is skipped.
7. A separate short code entry at `0xACA68` reads `U8[FFFF2876]` at `0xACA6C` and writes it to `U8[FFFFA378+0xE9B] = U8[FFFFB213]` at `0xACA74` (the `rts` delay slot). Its call/dispatch reachability and any reader beyond that destination are not established in this checkpoint.

The parent `sub_ACA76` is called from the broader `sub_70620` service-dispatch sequence. That establishes software execution context, not an injector-cut or speed-limiter service.

## 3. Effective-address corrections against earlier reports

All additions below are byte-address arithmetic using the pinned listing's 16-bit offset literals and the directly established `FFFF2150` base:

| Listing site | Literal / base | Correct effective address | Earlier conflicting attribution |
|---|---|---|---|
| `0xAC434/0xAC438` | `h'609 + FFFF2150` | `FFFF2759` | WO65488: `FFFF2B59` |
| `0x96264/0x96268` | `h'608 + FFFF2150` | `FFFF2758` | WO65488: `FFFF2B58` |
| `0xACA5A/0xACA5C` | `h'99F + FFFF2150` | `FFFF2AEF` | WO65131 prose: `FFFF24EF` for this copy path |

The first two corrected addresses are independently confirmed by the closed per-surface reports:
- `0x0EA54` writes `FFFF2759` at `0xAC746` and is read at `0xAC438` (WO90168).
- `0x0EA4C` writes `FFFF2758` at `0x9657A` and is read at `0x96268` (WO90167).

The `FFFF2B58/FFFF2B59` 0-row dispositions in WO65488 must not be attributed to these `h'608/h'609` instructions. This correction is specific to the base-proven callsites above; it does not assert anything about unrelated accesses to those separate addresses.

WO65131 correctly distinguishes `FFFF2876` from the `0x0CD56/0x11FC4` result cells. Its statement that those paired lookups do not feed `FFFF2876` remains intact. For the separate `sub_ACA76` path traced here, however, the bytes at `0xACA5C` and `0xACA62` establish the source as `FFFF2AEF` (`FFFF2150+h'99F`) for this particular conditional copy, not `FFFF24EF`.

## 4. Functional boundary and definition decision

- **Established:** `0x0EA54` is a VSS-query-related 8-entry UBYTE lookup; its result is consumed in a fixed-point weighted blend and contributes to a downstream internal correction-state update.
- **Not established:** a road-speed threshold/limiter, engine RPM cut, fuel cut, injector suppression, or a physical actuator endpoint.
- **Definition disposition:** retain V15's physical VSS axis; keep all `0x0EA54` data cells raw. Do not promote a speed-limiter name/category or data-cell scaling.
- **Remaining boundary:** identify the caller/dispatch context for the short `0xACA68` copy routine and any consequential reader of `FFFFB213`, if a direct tuning-relevant sink can be established. The mirrored `0x0EA4C` branch remains a separate bounded follow-through; do not conflate its placement with `0x0EA54`.

## Pinned evidence and no-repeat inputs

- Target listing identity: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`; extracted from `EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip` (blob `d07ae7727a23b6781cfcae7babcbd448f8429d20`) and independently hash-matched.
- WO90168 / `0x0EA54`: `EVIDENCE/EL19A_WO90168_TRACE_V1.md` (blob `fa852858b64f1edfd1436dc1c014c888183e37b9`).
- WO90167 / `0x0EA4C`: `EVIDENCE/EL19A_WO90167_TRACE_V1.md` (blob `3b7d9e81d90285e01bb7f74f185e48f949104c9c`).
- WO65479 / `FFFF2A71` base and access accounting: `CONTROL/WO65479.md` (blob `44ed0a148a591971fd836e1a68abde875bdd3b30`).
- WO65488 / prior `h'608/h'609` effective-address claims: `CONTROL/WO65488.md` (blob `6d496a18cc2d3965338f2237dfd9e80ec35c1278`).
- WO65131 / separate `FFFF2876` cell: `CONTROL/WO65131.md` (blob `65555d5cd65037aedf8564730f38029ccd762151`).
- V15 physical-axis evidence: `EVIDENCE/EL19A_V15_AXIS_AND_TEMP_COMPLETION_V1.md`; V15 XML remains `CALIBRATIONS/EL19A_SH7058_tunable_v15.xml`.

## Disposition

No calibration XML, ROM, A2L, LST, global RAM xref, Findings index, or other work order changed. WO90228 remains **IN_PROGRESS**. This trace improves the VSS-conditioned correction dataflow and corrects specific inherited effective-address arithmetic; it does not close the 43-root vector cohort or the separate VSL terminal-endpoint investigation.
