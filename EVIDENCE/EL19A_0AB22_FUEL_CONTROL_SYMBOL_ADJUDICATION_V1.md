# EL19A 0x0AB22 — fuel-control role and XDF/M4R symbol adjudication V1

> **Superseded in part by V2 (2026-12-23):** The provisional direct-AFR / varying fuel-correction interpretation and the asserted numerical link from 0x0AB22 into the normal per-channel injector-pulse path are withdrawn. The pinned target instructions and binary show that the 0x0EBB0 multiplier vector is all 128, the 129/130 hysteresis neutralizes every non-neutral current map cell, and FFFF1302 is 128 for all 64 cells. See EVIDENCE/EL19A_0AB22_MODE_FLAG_ARITHMETIC_ADJUDICATION_V2.md. V1's XDF/M4R no-match results remain valid; the broader state/flag semantics remain unresolved.

**Date:** 2026-12-23  
**Disposition:** Additive evidence record and bounded V23 XML label update. No donor symbol or donor scaling promoted.  
**Target:** VERSA f501.bin, FID 8CMCKRN5, SH7058/SH705822N, big-endian, 1 MiB  
**Target ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a

## Result

The target-side evidence now supports describing 0x0AB22 as a **provisional RPM × engine-load fuel-control correction surface**. The result contributes to the normal per-channel fuel/timer calculation path, but the map is not itself a direct injector pulse-width schedule and its exact sub-role and physical output units remain unresolved.

Neither comparison source supplies an EL19A symbol equivalence:

- The 19BE2A XDF bridge has no anchor for 0x0AB22. Its main fuel-compensation anchor is a different target object, 0x0A552, paired with XDF 0xA2D1.
- The M4R-712/M4R-746 cross-reference has no ranked M4R symbol row for 0x0AB22. Cmp_n_eal_ti_p_cor is the closest functional analogue, not an address, payload, axis or scaling match.
- Cmp_n_eal_ti_ofs2 is a weaker alternative. Neither donor symbol should be copied into the target XML name.

The XML therefore receives a descriptive target-side provisional label, retains Raw_UBYTE scaling, and remains in its existing Unknown-Use & Unconfirmed Candidates category.

## Target object and cell context

The target object is an 8 × 8 UBYTE surface at ROM address 0x0AB22 (64 cells). The axes already declared in V23 are supported as follows:

| Axis | ROM address | Target scaling | Raw breakpoints | Displayed breakpoints |
|---|---:|---|---|---|
| Engine speed (Y) | 0x0E24D | x50 RPM | 40, 48, 64, 80, 88, 96, 112, 120 | 2000, 2400, 3200, 4000, 4400, 4800, 5600, 6000 RPM |
| Engine load (X) | 0x0E022 | x0.78125% | 64, 80, 88, 96, 104, 112, 128, 136 | 50, 62.5, 68.75, 75, 81.25, 87.5, 100, 106.25% |

The raw cell payload, in row order, is:

| RPM row | Eight raw cells |
|---:|---|
| 2000 | 128, 128, 128, 128, 128, 128, 128, 149 |
| 2400 | 128, 128, 128, 128, 128, 128, 128, 153 |
| 3200 | 128, 128, 128, 128, 128, 128, 128, 153 |
| 4000 | 128, 128, 128, 128, 138, 153, 153, 153 |
| 4400 | 128, 128, 128, 138, 142, 153, 153, 153 |
| 4800 | 128, 128, 143, 147, 150, 158, 158, 158 |
| 5600 | 128, 147, 151, 158, 158, 158, 158, 158 |
| 6000 | 128, 147, 150, 158, 158, 158, 158, 158 |

These remain raw target bytes. This record does not assign a percentage, lambda, AFR, timing or pulse-width unit to the payload.

## Target consumer path

The target trace establishes this sequence:

1. The lookup in sub_4E24C queries 0x0AB22 using the declared RPM and engine-load axes. The result, or the 0x80 fallback, is staged at FFFF1302.
2. sub_4F6DE processes the staged value and forwards its contribution into FFFF1C9C.
3. Downstream target processing uses FFFF1C9C to derive FFFF12FA and FFFF1C9E, then contributes to runtime UWORD FFFF1C9A. FFFF1C9A is a Q14 multiplicative operand in the observed per-channel calculation; its physical normalization or interpretation as lambda/AFR is not established.
4. sub_5425C consumes FFFF1C9A in the four-channel path and produces the signed per-channel delta array FFFF119C + 2*channel.
5. That array is consumed by sub_4A784, sub_4A912 and sub_4B498. The timer-building path continues through sub_543CC and sub_28794 to the ATUII DCNT8 compare bank.

This is enough to promote the **broad fuel-control contribution** over a generic unknown table. It is not enough to call 0x0AB22 an injector pulse-width map, an AFR/lambda target, a direct enrichment percentage, a MAF calibration, or a physical duration table. The final timer compare is a scheduling sink; physical injector pin, channel-to-cylinder mapping and timer timebase are separate questions.

## XDF comparison

The 19BE2A XDF bridge has seven curated anchors and none for target address 0x0AB22. Its relevant fuel anchor is XDF address 0xA2D1 → EL19A 0x0A552, described as main fuel compensation. That is a separate 16 × 16 UBYTE object, not evidence for 0x0AB22.

The XDF bridge does not include a paired donor calibration binary for full payload-to-payload equivalence. No XDF name or XDF scaling is assigned to 0x0AB22.

## M4R A2L comparison

The M4R master symbol index and M4R-712/M4R-746 A2L lineage do not produce a shape-ranked or direct target mapping for 0x0AB22. The strongest *functional analogy* is:

- **Cmp_n_eal_ti_p_cor** — M4R-746 address 0xA00291B4; UBYTE MAP; function CbRicCtl_Ricclxx; description identifies a proportional term for Vxx_cl_ti_fac as a function of engine speed and engine air load (n, eal). The related symbol is present in the M4R-712 lineage. This fits the broad idea of an RPM/load-dependent fuel-control correction, but the target has no matched payload, A2L characteristic address, conversion, dimensions or proven same algorithm. Keep this as an analogue only.
- **Cmp_n_eal_ti_ofs2** — M4R-746 address 0xA0029094; UWORD MAP; described as an offset applied to richness closed loop while the vehicle is running. This is a weaker possible family analogue because the output role is an offset rather than the proportional term above, and there is no target shape/value equivalence.

The look-alike candidates Cmp_n_tco_sta_iga and Cmp_n_tco_sta_iga_alco are starting-advance maps indexed by coolant temperature × RPM, whereas 0x0AB22 is indexed by engine load × RPM. ip_td_st_fac is a dwell-time factor with battery-voltage × RPM axes. They are false positives, not competing target symbol assignments.

The literal M4R address 0xA002AB22 belongs to diagnostic scalar Ctx_ffm_did_vb_rly[3] (UWORD VALUE). It is an address-space coincidence, not the EL19A ROM address 0x0AB22 and not an 8 × 8 calibration map.

M4R-712 and M4R-746 are related M4R lineage, not independent target confirmations. No M4R scaling, unit or symbol name is imported.

## XML disposition

Updated only the V23 object name and description:

- New name: **[P] RPM × Engine Load Fuel-Control Surface (0x0AB22)**.
- Storage remains 8 × 8, UBYTE, big-endian.
- Cell scaling remains Raw_UBYTE.
- RPM and engine-load axis definitions remain unchanged.
- Category remains Other//Unknown-Use & Unconfirmed Candidates//3D Surfaces until exact control semantics are closed.
- No XDF/M4R symbol is put in the target symbol name.

## Confidence and remaining gaps

| Finding | Status |
|---|---|
| Address, geometry, storage width and axes | Target definition / binary backed |
| Lookup and FFFF1302 → FFFF1C9C path | Target-traced |
| Contribution to runtime Q14 operand and per-channel timer path | Target-traced |
| Broad fuel-control correction role | Provisional, supported |
| Exact control term (P, I, offset, scaling stage or other) | Unresolved |
| Direct injector pulse-width or physical duration units | Not established |
| Lambda / AFR meaning | Not established |
| XDF symbol equivalence | None found |
| M4R symbol equivalence | None found; Cmp_n_eal_ti_p_cor is analogue only |
| Donor conversion / unit transfer | Prohibited by current evidence |

The Stage-3 fields in the older V23 M4R/XDF crosswalk row still say target consumer path unavailable and semantic status unresolved. Those fields predate the later target consumer tracing recorded in the WO90228 / WO90366 fuel-path evidence. This additive record supersedes that row only for the target-side path status; it does not change the crosswalk's no-XDF-anchor / no-ranked-M4R-symbol result.

## Source records

- CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml
- EVIDENCE/EL19A_V23_M4R_XDF_CELL_CROSSWALK_V1.tsv and .md
- out/19be2a_bridge/xdf_el19a_crosswalk.json
- CALIBRATIONS/EL19A_M4R_master_symbol_tree_index.tsv
- EVIDENCE/EL19A_WO90228_MAP_CONSUMER_FOLLOWTHROUGH_V3.md
- EVIDENCE/EL19A_WO90228_RESIDUAL_TRACE_V2.md
- EVIDENCE/EL19A_WO90228_RESIDUAL_ENDPOINTS_V7.md
- EVIDENCE/WO90366_OPEN_EDGE_RESOLUTION_V1.md
- EVIDENCE/EL19A_WO90233_FUEL_TIMER_SINK_TRACE_V1.md
- CONTROL/WO90273.md

No work-order status or scope was changed by this update.
