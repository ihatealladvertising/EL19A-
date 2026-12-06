# EL19A V8 — Closed Tier-A trace intake register V1

**Date:** 2026-12-06
**Target:** EL19A / MR18DE MT / SH7058 / FID `8CMCKRN5`
**ROM:** `VERSA f501.bin`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**Disposition:** RECORD_ONLY evidence ingestion. No Tier-A work-order status, owner or assignment was changed.

## Scope

The initial V8 bridge contained 16 closed Tier-A traces: WO90147, WO90154, WO90155–WO90167, and WO90182. A later live read through the latest verified main snapshot before this increment, `fa7817c2bd99e961bd49a177fe3952d94cb83bce`, found 18 additional CLOSED Tier-A WOs with final trace reports: WO90151–WO90153 and WO90205–WO90219. All 34 closed report/WO pairs were read back from `main`. WO90216 is included only from its final CLOSED report blob; its earlier IN_PROGRESS draft was superseded. Reports attached to still-IN_PROGRESS WOs are not ingested. No Tier-A lifecycle or owner fields were changed.

## Intake matrix

| WO | Root | Target reader / caller | Query or caller condition | Result / first recorded destination | Remaining boundary |
|---|---|---|---|---|---|
| WO90147 | `0x083B8` | direct U8 read, PC `0x09BF4C` | raw byte `0x14` | threshold value | upstream gate, first meaningful consumer and unit |
| WO90154 | `0x0E590` | `sub_22DF8` | U8 RAM `FFFF84B8` | eight-entry U8 response vector | physical query domain, result consumer and unit |
| WO90155 | `0x0E700` | `sub_22DF8`, PC `0x452DA`; companion `0x0E708`, PC `0x452EE` | U8 inputs `GBR+0x164` and `GBR+0x168` | `GBR+0x4A2`, `GBR+0x165`, then `GBR+0x169` | table and consumer semantics |
| WO90156 | `0x0E748` | `sub_22DF8`, PC `0x5F4C8` | computed U8 query; associated reads include `FFFF1E55`, `FFFF8494` | U8 `FFFF19C2` at PC `0x5F508` | physical role and units |
| WO90157 | `0x0E7D8` | `sub_22DF8`, PC `0x43E6A` | U8 `FFFF84B8+4` / `FFFF84BF` alias | U8 `FFFF1208` | physical role and units |
| WO90158 | `0x0E7E0` | `sub_22DF8`, PC `0x50014` | U8 `FFFF84B8` | U8 `FFFF120E`; later `FFFF1E71` write | physical role, units and complete consumer behavior |
| WO90159 | `0x0E828` | `sub_22DF8`, PC `0x4B16C` | clamped U8 derived from `FFFF849A` | combined with U8 `FFFF1054+0x1DE` at PC `0x4B176` | physical role, units and downstream sink |
| WO90160 | `0x0E848` | `sub_22DF8`, PC `0x44268` | conditional path; U8 query from `FFFF859C+0x0C`; alternate table pointer `0x0E840` | no catalog sink established | branch-complete consumer and units |
| WO90161 | `0x0E858` | `sub_22DF8`, PC `0x44268` | branch requires `FFFF1C78+0x20 >= 0x4000` and bit 0 at `0x87C7` set; query `FFFF859C+0x0C` | constant eight-byte payload `0x40` | physical role, units and consumer |
| WO90162 | `0x0E984` | `sub_22DF8`, PC `0x28C40` | U8 `FFFF84BB+4` | UWORD `FFFF1000+0x1A` at PC `0x28C4A` | physical role, units and downstream sink |
| WO90163 | `0x0E9C4` | `sub_22EFC`, PC `0x40F96` | branch: U16 `FFFF961A < FFFF3517+0x14`; R5=`0x0E8DC` | downstream use via `FFFF2150` | physical role, units and helper behavior |
| WO90164 | `0x0E9DC` | `sub_22DF8`, PC `0x402F2` | U8 `FFFF84B4+5` | caller-relative stores `+0x260`, `+0x262`, `+0x265` | exact RAM base, physical role and units |
| WO90165 | `0x0E9EC` | `sub_22DF8`, PC `0x40FD0` | conditional on `GBR+0x56.bit0`; query U8 `FFFF84D4+0x4A` | U8 `FFFF2150+0x5F1` at PC `0x40FDC` | physical role and units |
| WO90166 | `0x0E9FC` | `sub_22E10`, PC `0x7688A` | clamped U8 `FFFF859C+0x0D - 0x10`; gate `0x00..0xEF` | U8 `FFFF1054+0x26C` at PC `0x76894` | physical role and units |
| WO90167 | `0x0EA4C` | `sub_22DF8`, PC `0x96570` | computed/clamped U8 query | U8 `FFFF2150+0x608` at PC `0x9657A` | physical role and units |
| WO90182 | `0x0F256` | `sub_22E10` within `sub_A8736`, PC `0xA8AC4` | U8 `FFFF84BA+6` scaled by four | U8 `FFFF2150+0x970 = FFFF2AC0` at PC `0xA8ACE`; secondary `FFFF2ABC` store conditional on `FFFF860B.bit7` | no downstream reader found; physical role and units |

## XML ingestion

The 14 newly closed roots `0x0E700`, `0x0E748`, `0x0E7D8`, `0x0E7E0`, `0x0E828`, `0x0E848`, `0x0E858`, `0x0E984`, `0x0E9C4`, `0x0E9DC`, `0x0E9EC`, `0x0E9FC`, `0x0EA4C`, and `0x0F256` are already present in V8 and now carry adjacent comments referencing the corresponding WO and summarizing its reader/query/store evidence. The two earlier closed roots `0x083B8` and `0x0E590` retain their WO90147 / WO90154 comments.

No cell scaling, axis value, geometry, category or functional label was changed for these trace roots. All remain raw and unresolved. The local-worker RECORD_ONLY / no-XML disposition remains intact; Tier-B integration folds only observed facts into adjacent comments, not speculative semantics.

## New trace report pins

| Work order | Evidence report | Git blob SHA |
|---|---|---|
| WO90155 | `EVIDENCE/EL19A_WO90155_TRACE_V1.md` | `893fb40cb7188395e932eedb8a7f52b27c550d0f` |
| WO90156 | `EVIDENCE/EL19A_WO90156_TRACE_V1.md` | `7efdf50b28b9f204cb96b4b7e92efa8a743c2982` |
| WO90157 | `EVIDENCE/EL19A_WO90157_TRACE_V1.md` | `78143547144194acdb94abdbe1eea5feef3e2faf` |
| WO90158 | `EVIDENCE/EL19A_WO90158_TRACE_V1.md` | `21c6084904d95c3ff943f68651c06e0bdb8d79fb` |
| WO90159 | `EVIDENCE/EL19A_WO90159_TRACE_V1.md` | `a4e1752d951a4171ecc44c235ee16898fcd371c5` |
| WO90160 | `EVIDENCE/EL19A_WO90160_TRACE_V1.md` | `56f17dfbf52f17ee2461ff4bd4e3fc145520009e` |
| WO90161 | `EVIDENCE/EL19A_WO90161_TRACE_V1.md` | `287f598c133801d9d73916b58a0429f3b26c8149` |
| WO90162 | `EVIDENCE/EL19A_WO90162_TRACE_V1.md` | `c549b8f72d6a1d74395e067371b6aff4f221c727` |
| WO90163 | `EVIDENCE/EL19A_WO90163_TRACE_V1.md` | `fab0a93d86052159b1a97bd2a7dbafa760d06342` |
| WO90164 | `EVIDENCE/EL19A_WO90164_TRACE_V1.md` | `a61d76e9b7e4dddb68dd0c73b0891033f2694622` |
| WO90165 | `EVIDENCE/EL19A_WO90165_TRACE_V1.md` | `5ecaec0fe6ceedbae037cd76a7f7500eea19d07d` |
| WO90166 | `EVIDENCE/EL19A_WO90166_TRACE_V1.md` | `4fc0674922f9f4afd06a35b52187dafe4f58b226` |
| WO90167 | `EVIDENCE/EL19A_WO90167_TRACE_V1.md` | `3b7d9e81d90285e01bb7f74f185e48f949104c9c` |
| WO90182 | `EVIDENCE/EL19A_WO90182_TRACE_V1.md` | `b22963ea123aab52bd81c385d84b4ed43919f2ab` |

All listed evidence blobs and closed WO statuses were read back from `main`. The work-order files, evidence reports and local-worker lifecycle fields were not modified by this intake.

## Additional closed Tier-A trace intake — latest main snapshot

**Verified source head before integration:** `fa7817c2bd99e961bd49a177fe3952d94cb83bce`  
**Closed report count:** 34 total (16 previously ingested + 18 additional reports below).  
**Disposition:** RECORD_ONLY. These notes add reader/caller/paired-table facts only. No local Tier-A agent edited XML, and no engineering units or physical semantics are assigned by this intake.

| WO | Root(s) covered by the published report | Target-side result / reader relationship | Remaining boundary |
|---|---|---|---|
| WO90151 | `0x0E434`, `0x0E43C` | `sub_449C2`: `0x0E434` through `sub_22DF8`, query from `FFFF8494 >> 7` with saturation; companion `0x0E43C` through `sub_22E10`, query `FFFF859C+0x0D`. Results stored at `FFFF105E/FFFF105F`, feed product and `FFFF1C78/FFFF1D99.bit6` logic | Physical function and units unresolved; `0x0E43C` remains CONST quarantined |
| WO90152 | `0x0E4CC` | `sub_4F6DE` reads via `sub_22DF8` using `FFFF859C+0x0D`; result at `FFFF1090` participates in `FFFF1D99+0x07.bit7` gate path | Physical meaning and units unresolved |
| WO90153 | `0x0E520`, `0x0EEDE` | Both passed to `sub_22EFC`; query/base pointers `0x0E032` and `0x0E04A`; results flow to later lookup or `FFFF2150+0x798` compare/branch | Physical meaning and query units unresolved |
| WO90205 | `0x10BC8`, `0x10BD8` | `sub_22F54` uses `0x10BC8` as r4 and `0x10BD8` as r5 breakpoint vector at `0x6C050`; alternate call at `0xC07C4`; reported breakpoints are 100..1600 ascending | Output semantics / physical unit unresolved; `0x10BD8` title corrected from NON-MONOTONIC to MONOTONIC BREAKPOINT VECTOR |
| WO90206 | `0x10BE8` | Passed with `0x0FB68` to `sub_22F80` at `0xA3E6C` and `0xA4944`; query includes `FFFF247E` and a computed/clamped alternate | Report lists eight UWORDs / 16 bytes while V8 declares 16 points; full extent and physical domain unresolved |
| WO90207 | `0x10D6A` (paired `0x10BB8`) | `sub_22F54` at `0x6C24E`, `r4=0x10D6A`, `r5=0x10BB8`, query UWORD `FFFF1444`; result stored to `FFFF14C0` | Physical units unresolved |
| WO90208 | `0x10ECA` (paired `0x105DC`) | `sub_22F80` at `0x7006C`; query UWORD `FFFF854A`; result temp is blended with sibling `0x10EAA` into `FFFF2922/24` | Report lists 8 UWORD / 16-byte excerpt while V8 declares 16 points; full extent unresolved |
| WO90209 | `0x10EEA` | Four `sub_22FAC` callsites (`0x68F40`, `0x69046`, `0x6B19A`, `0x6FBBE`) with r4/r5 role varying; direct UWORD reads at +`0x3E` | Report title also names `0x10F2A`, but its final trace report establishes `0x10EEA` only; 8-value payload excerpt vs 32-point V8 object, full extent unresolved |
| WO90210 | `0x10F6A` (paired `0x112EA`) | `sub_22F54` at `0x591E4`, `r4=0x10F6A`, `r5=0x112EA`; query computed via multiply/shift; result at GBR+`0x7A` | Physical function and units unresolved |
| WO90211 | `0x10FFA` | `sub_22E60` at `0xA8A36`; byte query shifted left eight; result stored at `FFFF2B4C` and compared with `FFFF149C` | Physical function and units unresolved |
| WO90212 | `0x1100A` | Main-table argument r4 to `sub_22FAC` at `0x68AA8`, `0x6B19E`, `0x6FBBE`; paired with `0x10EEA` in two paths; direct reads at +`0x3E` | Eight UWORD / 16-byte excerpt vs 32-point V8 object; extent and semantics unresolved |
| WO90213 | `0x128FE` | Seven callsites to `sub_2319C`, plus direct indexed read; final WO90216 confirms paired use with `0x12D58` in the same seven-call family | Eight UWORD / 16-byte excerpt vs 32-point V8 object; no axis orientation or physical units assigned; grouped WO title's `0x12C7E/0x12CBE` not established by this report |
| WO90214 | `0x12A2E` | All-zero first 8 UWORDs (16 bytes) passed as r4 to `sub_23128` at `0x680A2`; byte query shifted left eight; result at `FFFF1728` | Current V8 object declares 16 points; report covers first 8 only; physical role / full extent unresolved |
| WO90215 | `0x12B5E` (paired `0x12B7E`) | `sub_23170` at `0x701AC`, `r4=0x12B5E`, `r5=0x12B7E`, query UWORD `FFFF84D4+0x16`; 12B5E bytes match 10ECA and 12B7E bytes match 105DC | Alias vs separate copy unresolved; report lists 8 UWORD / 16-byte excerpt vs 16-point V8 object |
| WO90216 | `0x12D58` (paired `0x128FE`) | Final CLOSED report confirms seven `sub_2319C` callsites; r4/r5 roles swap across paths | Report describes eight UWORDs / 16-byte prefix while V8 declares 32 points; main/breakpoint role, query producers, downstream meaning and units unresolved |
| WO90217 | `0x14EE2` | `sub_22EFC` at `0x55546`; input query UWORD `FFFF85B2` shifted right one; output stored at `FFFF8ACA`, consumed by `sub_55518` | Physical function and query domain unresolved |
| WO90218 | `0x154D0` | UBYTE vector [34,47,60,120,160,160,160,160] read through `sub_22DF8` at `0x98586`; output drives branch comparison, no post-call RAM write | Axis/function unresolved; resolver OBD joins not target proof |
| WO90219 | `0x154D8` | UBYTE vector [22,28,35,60,80,80,80,80] read through `sub_22DF8` at `0x98948`; output feeds compare/bit tests, no post-call RAM write | Axis/function unresolved; OBD PID 0x11/0x47 joins are resolver-only, not target proof |

### Evidence blob pins for the additional 18 reports

| WO | Report | Git blob SHA |
|---|---|---|
| WO90151 | `EVIDENCE/EL19A_WO90151_TRACE_V1.md` | `dc73d098c83903da51353543abf4c1f616ae4bdc` |
| WO90152 | `EVIDENCE/EL19A_WO90152_TRACE_V1.md` | `6b663415d6058282b43396c1173112bd745c3d7f` |
| WO90153 | `EVIDENCE/EL19A_WO90153_TRACE_V1.md` | `56533d101fa0a8548b01af8c4e6904d80bd761c3` |
| WO90205 | `EVIDENCE/EL19A_WO90205_TRACE_V1.md` | `b10fca1a854130103fa189a17e77612602452591` |
| WO90206 | `EVIDENCE/EL19A_WO90206_TRACE_V1.md` | `269949cf748ddee7fb0430671a9333caa9d7f87e` |
| WO90207 | `EVIDENCE/EL19A_WO90207_TRACE_V1.md` | `89285e86698f6b54478e15d79aa8d3cf3c216bdd` |
| WO90208 | `EVIDENCE/EL19A_WO90208_TRACE_V1.md` | `254b6a0cb87cdb6fe19b56f19a31c0adb2e57892` |
| WO90209 | `EVIDENCE/EL19A_WO90209_TRACE_V1.md` | `c8f1e26a7ed69b9c6be0fb4f536088390d165240` |
| WO90210 | `EVIDENCE/EL19A_WO90210_TRACE_V1.md` | `2b8f92c0581aa78213ec480704ff35f732836001` |
| WO90211 | `EVIDENCE/EL19A_WO90211_TRACE_V1.md` | `52a2eb9443e01a01aaa1b8c505cf46562033d85b` |
| WO90212 | `EVIDENCE/EL19A_WO90212_TRACE_V1.md` | `54798743fd0c13d50d8a3337079bfd1541f5712d` |
| WO90213 | `EVIDENCE/EL19A_WO90213_TRACE_V1.md` | `5533cc80b2fba2fa718a35539f34af54a46c02a0` |
| WO90214 | `EVIDENCE/EL19A_WO90214_TRACE_V1.md` | `1d93cd150a1f5264c8ca464fc2427d2a213e2928` |
| WO90215 | `EVIDENCE/EL19A_WO90215_TRACE_V1.md` | `1c2ddacdb734530f30f621a2755b342d0e9b0e86` |
| WO90216 | `EVIDENCE/EL19A_WO90216_TRACE_V1.md` | `de53891883053fcbf35dbf53647d8df73aabbc82` |
| WO90217 | `EVIDENCE/EL19A_WO90217_TRACE_V1.md` | `88370affb02d452422944d9b813ccdef23a1488b` |
| WO90218 | `EVIDENCE/EL19A_WO90218_TRACE_V1.md` | `e30a834f380a990481086c01e1950972d2519847` |
| WO90219 | `EVIDENCE/EL19A_WO90219_TRACE_V1.md` | `d2e9560be651fa04f24b68829425f7d3bf9a3584` |

**Lifecycle protection:** all 34 listed closed work orders were read back as CLOSED. WO90146/WO90148/WO90149 remain IN_PROGRESS despite their report files; WO90216 is included only from its final CLOSED report. No Tier-A work-order status, owner, assignment, or local RECORD_ONLY/no-XML instruction was edited.


## Additional closed Tier-A trace intake — current-main reconciliation (2026-12-06)

**Verified source main HEAD:** `faa7b5d3b0a67fbd80bbd21d8ac670181d21d173`  
**New CLOSED work-order/report pairs:** 11 (WO90150 and WO90183–WO90192).  
**Updated cumulative intake:** **45 CLOSED WO/report pairs** (the prior 34 plus these 11). Each WO metadata record and its matching final report was independently fetched from this exact main snapshot. No Tier-A status, owner, assignment, or local RECORD_ONLY/no-XML instruction was changed.

| WO | Root(s) | Target-side reader / result | Remaining boundary |
|---|---|---|---|
| WO90150 | `0x0DE6E / 0x0E2ED` | Eight `sub_22F28` calls across four routines; reciprocal R4/R5 roles, reversing at `0x5B26A`; routine outputs FFFF10CE / FFFF1554 / FFFF154E | Query producers and `sub_5AACA` first result consumer; no physical table semantics |
| WO90183 | `0x0F2A6 / 0x0F39E` | `sub_36A80` / `sub_22EFC`; results stored at FFFF2EDA / FFFF2EDB with guarded/branch-dependent state | 16-byte report excerpts versus current V8 8-point declarations; physical meaning |
| WO90184 | `0x0F4C2` | `sub_464BE` / `sub_22EFC`, query UBYTE FFFF859C+8; result FFFF16F6 | 16-byte report excerpt versus current V8 8-point declaration; physical meaning |
| WO90185 | `0x0F536` (alternate base `0x0F52E`) | `sub_973EC` selects base from RAM/ROM comparison; `sub_22DF8` result at FFFF2BF5 | Overlapping 16-byte windows / 8-byte row halves and alternate base; no separate 0x0F52E root inferred |
| WO90186 | `0x0F6D2` | `sub_58F16` / `sub_22F80`; stack-derived query, reachable index 0..4; UWORD result FFFF8D94 | Physical meaning and units |
| WO90187 | `0x0F8BE / 0x14FDC / 0x14FFC` | `sub_5FA7E` / `sub_22F54`; results FFFF1170, FFFF90F3 and FFFF9175, including the 0x63F4C delay-slot store | Query domains and physical functions; resolver post-write omissions corrected in the report |
| WO90188 | `0x0FC90` | `sub_969C2` / `sub_22F54`; query UBYTE FFFF84BA shifted left eight; result FFFF27DC | 16-byte report excerpt versus current V8 8-point declaration; physical meaning |
| WO90189 | `0x0FEE0` | 64-entry UWORD_BE vector via `sub_369D0` / `sub_22E98`; query index times 16 from FFFF184C; result FFFF84A6 | Physical meaning and units |
| WO90190 | `0x1007E / 0x1008E` | Four selector-gated `sub_22F54` paths; query FFFF2294; result staging FFFF96BC/BE and FFFF96B8/BA, then clamp/difference path | Selector meaning; second-lane consumer and physical units |
| WO90191 | `0x100DE` | `sub_4122C` / `sub_22E7C`; UBYTE FFFF85A9 shifted left eight; result FFFF109E contributes to capped sum/min ending FFFF10CC | Query and physical identity |
| WO90192 | `0x10266 / 0x10D42` | `sub_66CDC` / `sub_22E7C`; saturated U16[FFFF1000]×0x51; bit1 gate; results FFFF10F6 and FFFF1486 | Physical function/units; trailing 0x10D42 bytes beyond reachable index 15 are not consumed |

### New final report blob pins

| WO | Report | Git blob SHA |
|---|---|---|
| WO90150 | `EVIDENCE/EL19A_WO90150_TRACE_V1.md` | `904377ea653efb25fc393a566dcf682909663b02` |
| WO90183 | `EVIDENCE/EL19A_WO90183_TRACE_V1.md` | `8003cd0b1a10f3341e541e55b915cdf9551180c8` |
| WO90184 | `EVIDENCE/EL19A_WO90184_TRACE_V1.md` | `e5659e6d75a47e12d46ea515f3849418031f838a` |
| WO90185 | `EVIDENCE/EL19A_WO90185_TRACE_V1.md` | `77e608c6e774e494002fc9531e337389a4423381` |
| WO90186 | `EVIDENCE/EL19A_WO90186_TRACE_V1.md` | `518046edf8cdfec29384839e85788712815ac264` |
| WO90187 | `EVIDENCE/EL19A_WO90187_TRACE_V1.md` | `7abe6a9b2b654d4f0336b75c963e13ee3dcb9e33` |
| WO90188 | `EVIDENCE/EL19A_WO90188_TRACE_V1.md` | `72033d33c3b82ecf04eb7a9d033e29e8eaba168a` |
| WO90189 | `EVIDENCE/EL19A_WO90189_TRACE_V1.md` | `b8b46a8fa389b41822636f004528ecb87d21b8e8` |
| WO90190 | `EVIDENCE/EL19A_WO90190_TRACE_V1.md` | `af3c8e2243bba6c6fae20907a18d2857018a8b0f` |
| WO90191 | `EVIDENCE/EL19A_WO90191_TRACE_V1.md` | `bc44d48b18393e0b9ef16dd2a50ef5b7a905a4e9` |
| WO90192 | `EVIDENCE/EL19A_WO90192_TRACE_V1.md` | `800685421a6c418e60ce24ebf8b96824ef6a39c8` |

### Tier-A lifecycle cross-check

The current-main closed census grows from 34 to 45 report/WO pairs. WO90146, WO90148 and WO90149 remain **IN_PROGRESS** in structured metadata despite inconsistent body status text; their reports are excluded. WO90193–WO90204 remain **IN_PROGRESS** and are not ingested. No local agent assignments or work-order lifecycle fields were changed.

### XML ingestion disposition

The 17 existing V8 roots listed above receive adjacent evidence comments only. Existing Raw_UBYTE / Raw_UWORD cell and axis scalings, root geometry, data bytes, axes, categories and table names are otherwise preserved. In particular, the payload-excerpt/size discrepancy at 0x0F2A6, 0x0F39E, 0x0F4C2 and 0x0FC90 is explicitly recorded; the alternate pointer base 0x0F52E is not promoted to a new XML object. No donor semantics, physical units or COMPU_METHOD conversions are inferred.


## Additional closed Tier-A trace intake — WO90193 live-main refresh (2026-12-06)

**Verified source main HEAD:** `d37bb0df55869a7b9628b5392c7cb9a6332ec5b9`  
**New CLOSED work-order/report pair:** WO90193, report blob `8d6203bde2659cb9b0d2eba5856adf7faa1873f8`.  
**Updated cumulative closed census:** **46 CLOSED WO/report pairs** (45 prior + WO90193). The structured work order and its final report were both read back from this source head. No other Tier-A assignment or lifecycle field was changed.

| WO | Root | Target-side reader / result | Remaining boundary |
|---|---|---|---|
| WO90193 | `0x102FC` | 16-entry ascending UWORD_BE ramp 5000..30000; `sub_39FB8` invokes `sub_22F80` at `0x3A07E` and `0x3A090`, querying words FFFF86E8 / FFFF86EA; results stored as longs at FFFF86D4 / FFFF86D8 and folded into clamped outputs FFFF3456 / FFFF3458 | Query-2 writer, high byte of query 1, gate-byte producer, physical role/units and downstream meaning remain unresolved; word 0x1031C is beyond the 16-entry extent and cannot influence the result because top-index fraction is zero |

### Report pin

| WO | Report | Git blob SHA |
|---|---|---|
| WO90193 | `EVIDENCE/EL19A_WO90193_TRACE_V1.md` | `8d6203bde2659cb9b0d2eba5856adf7faa1873f8` |

**Disposition:** RECORD_ONLY, comment/provenance only. The 16-entry target geometry is retained; no extension to include 0x1031C, no axis/scaling/category change, and no physical semantic inference.


## Additional closed Tier-A trace intake — WO90194 live-main refresh (2026-12-06)

**Verified source main HEAD:** `12901bfd01c88a3ff809859667f51c656fb22bd2`  
**New CLOSED pair:** WO90194, report blob `317b644e2ba23e7e510743b03b088689a9f771b5`.  
**Cumulative closed census:** **47 CLOSED WO/report pairs** (46 prior + WO90194). Structured WO and final report were read back; no Tier-A status, owner or assignment was changed.

| WO | Root | Target-side reader / result | Remaining boundary |
|---|---|---|---|
| WO90194 | `0x1033C` | 16-entry non-monotone UWORD_BE vector via `sub_75BF8/sub_22E7C`; U8 FFFF85A9 query; adjacent-pair interpolation, division by U16 FFFF8494, optional U8 FFFF2998 rescale, clamp/store FFFF3478 and periodic-block shadow FFFF341C | Query/divisor/rescale producers, first external consumer and physical units unresolved |

Report pin: `EVIDENCE/EL19A_WO90194_TRACE_V1.md`, blob `317b644e2ba23e7e510743b03b088689a9f771b5`.

**Disposition:** RECORD_ONLY; comment/provenance only. Keep the existing 16-point Raw_UWORD object; 0x1035C is outside its extent and unreachable.


## Additional closed Tier-A trace intake — WO90168–WO90181 and WO90195 (2026-12-06)

**Verified source main HEAD:** `c436bffe5a62467dace4fa3e92c0563f3ec57eac`  
**New CLOSED work-order/report pairs:** 15 (WO90168–WO90181 and WO90195).  
**Cumulative closed census:** **62 CLOSED pairs** (47 prior + 15 new). Each WO metadata record and matching final report was read from the source main snapshot. WO90146, WO90148 and WO90149 remain IN_PROGRESS and are excluded. No Tier-A lifecycle status, owner, or assignment was changed.

| WO | Root / object | Target-side trace summary | Remaining boundary |
|---|---|---|---|
| WO90168 | `0x0EA54` | 8-entry UBYTE lookup; sub_22DF8 at 0xAC73C; query/gates use U8[FFFF8531], U8[FFFF85A9], ROM byte 0x89E4; result U8[FFFF2759] at 0xAC746, read by sub_AC428 | Physical query domain and function |
| WO90169 | `0x0EA90` | 8-entry UBYTE lookup; sub_22DF8 at 0x4DED2; state gates at FFFF1DF0/FFFF1DF1/FFFF860B, query U8[FFFF84B8]; result U8[FFFF12FD] at 0x4DEDE | Physical query domain and downstream consumer |
| WO90170 | `0x0EB30` | 16-entry UBYTE lookup; sub_22E10 at 0x48120; gates FFFF8600/FFFF860B, U16[FFFF85B2] index; RMW U16[FFFF1382] at 0x48150 | Physical query domain and downstream consumer |
| WO90171 | `0x0EB78` | 16-entry UBYTE axis; sub_22F28 at 0x5FBB4; outputs U8[FFFF90F0] and U8[FFFF90C0] | Axis domain and downstream consumer |
| WO90172 | `0x0EBC0` | 8-entry UBYTE axis, paired with 0x1040C; sub_22EFC at 0xA960A; result minus 56 stored U16[FFFF28CE] at 0xA961E | Physical axis domain and downstream consumer |
| WO90173 | `0x0EBC8` | 8-entry UBYTE lookup; sub_22DF8 at 0x4DACE, query U8[FFFF84B8]; result stack-local only | Physical query domain and downstream consumer |
| WO90174 | `0x0EBD8` | 8-entry UBYTE axis; sub_22EFC at 0x4DB0C in sub_4DAB8; inputs include U8[FFFF84B8]/U8[FFFF849A]; register-math result | Physical axis/query domain; resolver PC 0x4DB00 pre-read is a code/data mismatch |
| WO90175 | `0x0EDF0` | 16-entry UBYTE lookup; sub_22E10 at 0x3C776, query U8[FFFF84B8]; result U8[FFFF138C] at 0x3C780 | Physical query domain and downstream function |
| WO90176 | `0x0EE96` | 8-entry UBYTE lookup; sub_22DF8 at 0x768B6, query U8[FFFF85A9]; result U8[FFFF13A2] at 0x768C0; later math/store U8[FFFF12EC] | Physical query domain and downstream function |
| WO90177 | `0x0EF9C` | 8-entry UBYTE lookup; sub_22DF8 at 0xA8CA0; result U8[FFFF2ABD] at 0xA8CAA | Physical query domain and downstream function |
| WO90178 | `0x0EFFC` | 8-entry UBYTE lookup via multiple sub_22DF8 callsites; inputs include U8[FFFF84B8] and U8[FFFF8600].bit6; register arithmetic only | Physical query domain and result consumer |
| WO90179 | `0x0F082` | 16-entry UBYTE lookup; sub_22E10 at 0x4BE1C, query U8[FFFF85A9]; result U8[FFFF1469] at 0x4BE26 and further U8[FFFF1468] store at 0x4BE2C | Physical query domain and downstream function |
| WO90180 | `0x0F0DE` | 8-entry UBYTE lookup; sub_22DF8 at 0x96484, query U8[FFFF84B7]; result shifted left 8 and stored U16[FFFF29E4] at 0x96494 | Physical query domain and downstream function |
| WO90181 | `0x0F0E6` | 8-entry UBYTE lookup; sub_22DF8 at 0xAC654, query U8[FFFF84B7]; result shifted left 8 and stored U16[FFFF29E6] at 0xAC664 | Physical query domain and downstream function |
| WO90195 | `0x1040C` + paired axis `0x1046C` | Two separate 8-entry UWORD_BE vectors: value [500,500,700,800,930,1070,1200,1550] and strictly increasing axis [0,2624,5235,7859,8730,9600,10483,12800], consumed by sub_22F54 via sub_A3A88; query U16[FFFF2486]; branch outputs U16[FFFF2C06]/U16[FFFF240A], common U16[FFFF3AAA], later reset in sub_A4664 | Physical quantity, axis units, first external consumer; no RPM identity established |

### Exact report blob pins

| WO | Git blob SHA |
|---|---|
| WO90168 | `fa852858b64f1edfd1436dc1c014c888183e37b9` |
| WO90169 | `e6cd47f09b981fa80fa1ad217ca73599057fad9b` |
| WO90170 | `1b527ed16e9d0f5a60b76cecf922bd3fe4b8f95f` |
| WO90171 | `19b537232de8b9b91cc1d28ee8eb9948d63fb1f8` |
| WO90172 | `6a02229e5f096be73aa0e364601ab223ff7c1c2b` |
| WO90173 | `1005956d226d78ffde324fa523377c3f2979a0a5` |
| WO90174 | `95df9a49271b32362f612ddba88cb2edbb4ad060` |
| WO90175 | `c015a96e024f209d60ab1a934678474e39513eef` |
| WO90176 | `71a9a32881a6058c2ff0976a4a4ac5c8a037bfe5` |
| WO90177 | `83b466a15bfb49f19e21fd712a76637c8abbbdcd` |
| WO90178 | `6278bea349f7532d11e22afd82e1fb3257b8fd19` |
| WO90179 | `7eb497e04e6f71a4a9c01fd5bf5234c6516a0d4c` |
| WO90180 | `a5eb17ae8e2e454746017f7549d8cb8c054b8a74` |
| WO90181 | `cc00697e16c628701b0d0393270a982f644dcbf7` |
| WO90195 | `e20d8cee5645651de375d7278cc9264f0fdb1a7c` |

**Disposition:** Tier-A RECORD_ONLY intake. V8 comments capture target reader/query/output facts only; all 15 objects retain their raw scaling and current geometry. No physical units, calibration names, or axis conversions are inferred.


## Additional closed Tier-A trace intake — WO90196 live-main refresh (2026-12-06)

**Verified source main HEAD:** `975ab7b74fe8247ef3f14f233af821493cde16cc`  
**New CLOSED pair:** WO90196, final report blob `6a5c7d384b325bdc18d54a835c87fa97dfb82f03`.  
**Updated cumulative closed census:** **63 CLOSED WO/report pairs** (62 prior + WO90196). The structured WO90196 metadata and final trace report were read from this main snapshot. No Tier-A status, owner or assignment was changed.

| WO | Root(s) | Target-side reader / result | Remaining boundary |
|---|---|---|---|
| WO90196 | `0x1061C` value row + `0x0F982` axis row | Two separate 16-entry UWORD_BE rows; sub_22F80 call at 0x623AA. U16[FFFF9076] is set by 0x5FFE0 from max(1, U16[ROM 0x9270]); ROM value 0x0C58 (3160) yields query 0 after target transformations. axis[0]=0 and value[0]=0, so U16[FFFF9072] receives 0 at 0x623B0. Two internal readers at 0x62BA6 and 0x64400 are located. | Physical function/units and invocation ordering between the store and readers; upper table entries are not reached through located writers |

### Report pin

| WO | Report | Git blob SHA |
|---|---|---|
| WO90196 | `EVIDENCE/EL19A_WO90196_TRACE_V1.md` | `6a5c7d384b325bdc18d54a835c87fa97dfb82f03` |

**Disposition:** RECORD_ONLY, comment/provenance only. The `0x1061C` value row and `0x0F982` child axis remain Raw_UWORD. The executed path is query-locked to zero at the pinned ROM; do not label the rows RPM or assign another physical unit. The resolver's secondary post-write to `FFFF8F94` is dead at the pinned ROM and is excluded from the target result path.
