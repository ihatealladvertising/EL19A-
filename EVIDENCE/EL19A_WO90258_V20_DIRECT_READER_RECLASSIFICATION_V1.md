# WO90258 Population B V20 - Direct-reader reclassification of the 24 NO_READER_FOUND rows

**Status:** bounded evidence extension; Population B denominator remains 158. This does not close WO90258 or establish Population A completeness.

**Pinned target:** `VERSA f501.bin`, FID `8CMCKRN5`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.  
**Baseline:** `CALIBRATIONS/EL19A_SH7058_tunable_v19.xml` / V19 Population B; no XML or reader-source edits.

## Finding

The `NO_READER_FOUND` label was an inventory-search result, not a semantic disposition. The V20 pass inspected all 24 rows against the pinned LST and identified concrete direct, custom, helper-mediated, state-selected, or record-offset access paths for them. Several are **not physical axes at all**: they are selector bytes, scalar comparison thresholds, state-selected threshold banks, and direct-index vectors.

The most important correction is to stop treating all 24 as unresolved axis-reader gaps. The companion TSV gives each row its exact consumer PC(s), read form, known query/selector source, disposition, and residual. This is a reader-discovery correction only; it does not upgrade physical units or calibration-axis meaning.

## Representative exact paths

- **Two-query interpolation:** `0x0A8A2` is passed to `sub_22AB8` at `0x4AD72`; the first coordinate is U8[`FFFF84B8`] (read at `0x4AD64`) and the second is U8[`FFFF851A`] (read at `0x4AD6E`). The table's physical interpretation remains unassigned.
- **32-point UBYTE curve:** `0x0F406` is passed to `sub_22E28` at multiple callsites, including `0x28B38`, `0x354AE`, `0x3572C`, `0x35906`, `0x38C42`, `0x38D6C`, and `0x75C9A`. Each caller supplies its own query; one target path uses U8[`FFFF8588`].
- **64-point UWORD curve:** `0x0FEE0` is passed to `sub_22E98` at `0x369EA), using R5=U16[`FFFF184C`] shifted left four. Its helper threshold is `0x3F00`.
- **Selected query vectors:** `0x0F1CA`..`0x0F1F2` are six 8-byte UBYTE vectors selected through U8[`FFFF84CA`] and state/flag branches; one branch forms `0x0F1F2` as `0x0F1EA+8`. The selected pointer is passed to `sub_22DF8` at `0x5AFDA`. These are selected data curves, not proof of physical breakpoint vectors.
- **Custom reader:** `sub_543CC` at `0x543CC` sets GBR=`0x93DA` and reads four UWORD fields at offsets `+0,+2,+4,+6` in an interleaved order. It uses caller coordinates in R4/R7 and fixed-point multiply/shift/clamp logic; this is outside the standard helper family.
- **Record-offset exception:** the `0x11714` row is not confirmed as a direct UWORD read at its base. A pointer to `0x11714` is loaded at `0x69DD4`, but the observed read is `U16[0x11720]` (base + `0x0C`) at `0x69DD8`. Do not retain a two-point physical-axis label from that pointer alone.

## Standard helper thresholds confirmed from target code

| Helper | Input width | Guard / upper limit | Grid interpretation from the helper path |
|---|---:|---:|---|
| `sub_22DE0` | U8 | `0xC0` | 4-point UBYTE curve, 64-count interval |
| `sub_22DF8` | U8 | `0xE0` | 8-point UBYTE curve, 32-count interval |
| `sub_22E28` | U8 | `0xF8` | 32-point UBYTE curve, 8-count interval |
| `sub_22E44` | U16 | `0xC000` | 4-point UWORD curve, `0x4000` interval |
| `sub_22E98` | U16 | `0x3F00` | 64-point UWORD curve, `0x100` interval |
| `sub_23128` | U16 | `0xF000` | 16-point UWORD curve, `0x1000` interval |
| `sub_22F54` | U16 | caller-supplied breakpoint vector | Paired breakpoint/value arrays; query transformation remains caller-specific |

The helper threshold establishes a **raw query grid**, not an engineering-unit scale. No units were promoted.

## Remaining Population B work

- The 40 `SWEEP_ONLY` rows remain a separate class. The V19 census already carries 40 sweep callsite records; ten of these contain explicit manual computed/stack/chained/gated query resolutions. This V20 note does not relabel the 40 as OBS or claim the independent source sweep is complete.
- The 94 `OBS_READER_SOURCE` rows remain unchanged.
- The fixed denominator remains 158 active non-`[CONST]` raw axes (excluding 117 `[CONST]` axes and 90 already-physical axes under the V19 definition).
- Population A remains primary and partial: 14 partial sink roots, 169 dependency rows, 37 ROM/literal sources, and a 195-row A/B join (37 A + 158 B) in the previous V7.1 checkpoint. None of those figures is a whole-ECU completeness claim.

**Disposition:** V20 resolves the semantic misclassification of the 24 `NO_READER_FOUND` rows within the bounded LST review. Residual query-input/writer provenance is retained per row in the TSV. WO90258 stays **IN_PROGRESS**; do not close or promote calibration axes from this record alone.
