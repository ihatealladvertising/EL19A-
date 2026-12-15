# WO90258 Population B V21 - Targeted SWEEP_ONLY query-register resolutions

**Status:** additive, bounded RECORD_ONLY extension. Population B remains its fixed **158-axis** V19 cohort. This is not a closure of WO90258 and does not imply Population A completeness.

**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.  
**Baseline source:** `EVIDENCE/EL19A_WO90258_V19_AXIS_CALLSITE_CENSUS_V1.tsv`, fixed 158-row Pop-B census.

## Result

This pass resolves the previously incomplete query-register origins for seven SWEEP_ONLY tables across nine reader callsites. It keeps the reader-sweep classification intact and adds the callsite's actual query-value lineage. In particular, a register that carries an axis pointer (e.g. R5 at `0x59008`) is no longer mistaken for the numeric query; the `sub_22F80` helper consumes R6 as the query at that site.

| Table | Reader PCs | Query origin resolved |
|---|---|---|
| `0x0E700` | `0x452DA` | U8[`FFFF11B8`] = U8[`FFFF1054+0x164`] |
| `0x0E708` | `0x452EE` | U8[`FFFF11BC`] = U8[`FFFF1054+0x168`] |
| `0x0EA14` | `0x4605A` | Output byte from preceding `0x0EA0C` lookup, staged through stack `var_1C`; the prior lookup's own query is bounded from signed U8[`FFFF1D3B`] |
| `0x0EE28` | `0x3BEB8`, `0x3BED6`, `0x3F3C8` | Three distinct paths: doubled/saturated U8[`FFFF1C71`]; chained result from `0x0EE08` with immediate `0x80`; and conditional `0xEE08/0xEE28` selection with doubled/saturated U8[`FFFF1C71`] |
| `0x0EF9C` | `0xA8CA0` | Stack `var_28` derived from U8[`FFFF98F0`] through guards and `sub_21AC0`; boundary paths produce 0 or 0xFF |
| `0x0F6D2` | `0x59008` | U8[`FFFF84B7`] passed from caller `0x58D78` via delay slot `0x58D7E`; R5=`0x1128A` is the axis pointer, R6 is the query |
| `0x1109A` | `0x6AF50` | Computed U16 from the `loc_6AEC8` callback: U16[`FFFF13D8`], U16[`FFFF8502`], U16[`FFFF1288`], `sub_21BE4`, and ROM U16[`0x93F4`] |

Exact operand, addressing, stack and branch notes are in the companion TSV.

## Instruction-level details

### 0x0E700 / 0x0E708

The reader routine loads GBR/base register R11 with `FFFF1054` at `0x451F0`. At `0x452D2–0x452D8`, R0 is `0x59<<2=0x164`, then the byte at `R11+R0` is loaded into R5 for the `0x0E700` call. The next call uses `0x5A<<2=0x168` and loads the query into R2 at `0x452EC`; the `0x452F0` delay slot zero-extends R2 into R5. Thus the query EAs are `FFFF11B8` and `FFFF11BC`. These are query bytes in a shared base region, not proof that the base is a homogeneous sensor array.

### 0x0EA14

At `0x4600A`, the routine reads U8[`FFFF1D3B`] (GBR base `FFFF1D12` + `0x29`). A negative signed byte gives query 0; a value above `0x3F` gives `0xFF`; otherwise the signed value is multiplied by four. That byte is passed to `0x0EA0C` via `sub_22DF8` at `0x4604A`. Its result is staged in `var_1C` at the JSR delay slot `0x4604C`, then reloaded at `0x46056` and passed as R5 to the `0x0EA14` reader at `0x4605A`. The query is therefore a lookup-result chain, not a missing direct RAM load.

### 0x0EE28

At `0x3BE92`, the GBR-relative alias resolves to U8[`FFFF1C71`] (GBR `FFFF1C6C` +5). The code doubles the byte and saturates it to U8 before calls `0x3BEB8` and, through a conditional pointer, `0x3F3C8`. At `0x3F3C2`, `tst #0x40` plus `bt` selects `0xEE08` when `FFFF85FF.bit6` is clear; when set, it leaves `0xEE28` selected. A separate call at `0x3BED6` uses a stack byte from the preceding `0xEE08` lookup at `0x3BEC6`, whose query is the immediate `0x80`. These paths must not be collapsed into one global query formula.

### 0x0EF9C

The stack byte `var_28` is written at `0xA8A28`. Its source starts with U8[`FFFF98F0`] at `0xA89B4`, after which surrounding ROM/RAM guards are applied. If the value is at or below `0x1E`, R0 becomes 0; if at or above `0x64`, R0 becomes `0xFF`; otherwise `sub_21AC0` at `0xA8A10` is called with R0=`0x0A` and R1=(value-`0x1E`)*32. The byte staged at `0xA8A28` is consumed as the U8 query at `0xA8CA0`. Do not assign a physical unit to this derived coordinate.

### 0x0F6D2

The `sub_22F80` helper's contract is table pointer in R4, axis pointer in R5, numeric query in R6. The caller at `0x58D78` reads U8[`FFFF84B4+3`] = U8[`FFFF84B7`] into R0 and passes it as R6 in the JSR delay slot at `0x58D7E`. Inside `sub_58F16`, that byte is zero-extended into R12 and restored into R6 at `0x59004`. R5=`0x1128A` is the axis pointer. The earlier query-census uncertainty was a register-role/provenance gap, not proof of no reader.

### 0x1109A

The reader is the callback body at `loc_6AEC8` (callback pointer recorded at `0x218AC`). It reads U16[`FFFF13D8`], U16[`FFFF8502`], and U16[`FFFF1288`], selects the smaller of the latter two, then performs the multiply/shift and `sub_21BE4` sequence. The bounded U16 intermediate is staged at `FFFF147E`. The callback then multiplies that staged U16 by ROM U16[`0x93F4`], applies the `shll/subc/xtrct` fixed-point extraction, saturates to U16 and passes R5 to `sub_22E7C` at `0x6AF50`. This resolves the immediate numeric query chain; upstream producers and physical meanings of the source words remain open.

## Population-B disposition after V21

- The fixed denominator remains 158.
- 24 prior NO_READER_FOUND rows have the separate V20 direct-reader reclassification; do not relabel them as 24 physical axes.
- The 40 SWEEP_ONLY rows retain their source-side coverage class. This V21 supplement resolves seven tables / nine callsites where the query value was previously left in a computed, stack, or register-origin gap. It does not complete all upstream state producers or assign physical units.
- 94 OBS_READER_SOURCE rows remain unchanged.
- Population A remains partial (14 identified sink roots, 169 dependency rows, 37 reachable ROM/literal sources; 195-row A/B join). The 157 B-axis residuals in that partial Population-A envelope are not evidence that those axes are unused.
- No XML, reader-source JSON, ROM, LST, A2L, calibration baseline, tool or Findings record was changed.
