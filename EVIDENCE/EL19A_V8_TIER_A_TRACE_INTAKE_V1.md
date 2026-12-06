# EL19A V8 — Closed Tier-A trace intake register V1

**Date:** 2026-12-06
**Target:** EL19A / MR18DE MT / SH7058 / FID `8CMCKRN5`
**ROM:** `VERSA f501.bin`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**Disposition:** RECORD_ONLY evidence ingestion. No Tier-A work-order status, owner or assignment was changed.

## Scope

A fresh read of `CONTROL/WO90146.md` through `CONTROL/WO90219.md` identified 16 closed Tier-A traces at intake time: WO90147, WO90154, WO90155–WO90167, and WO90182. Their trace reports were read back from `main`. Fourteen reports newly closed after the initial V8 bridge (WO90155–WO90167 and WO90182) were added as comments at their corresponding existing V8 raw roots. WO90147 and WO90154 were already represented by V8 comments. Open and in-progress records remain unchanged and were not used as blockers.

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