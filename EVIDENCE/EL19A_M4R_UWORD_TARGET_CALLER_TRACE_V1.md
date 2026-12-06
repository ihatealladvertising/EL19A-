# EL19A M4R-Quarantined UWORD Curves — Target Caller / Consumer Trace V1

**Date:** 2026-12-06  
**Parent:** WO90043  
**Disposition:** TARGET-TRACE / SEMANTICS-UNRESOLVED. No M4R semantic transfer and no V8 scaling change.

## 1. Scope

This report extends the same-architecture exact-payload screen in `EL19A_M4R_SH7058_UWORD_EXACT_PAYLOAD_SCREEN_V1.md`. It traces the target call sites for four selected 16-point UWORD roots:

- `0x1109A` and `0x12D98`, both carrying the donor-only M4R candidate name `ip_tia_mes`
- `0x10AF4` and `0x10B14`, which are exact target payload twins, both carrying donor-only candidate name `Ctp_tco_dec_sta_fim`

Evidence is from the target annotated SH7058 listing `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, with the raw target bytes pinned by the prior screen. A caller trace proves how the ECU queries and consumes a table; it does not by itself identify the physical quantity represented by the cells.

## 2. Results

### 2.1 `0x1109A` — query construction, table helper, result consumers

At caller PC `0x6AF50`, the target passes `r4=0x1109A` and `r5=query` to `sub_22E7C`. The query is not a direct literal or direct RPM input:

1. The routine reads `U16[FFFF13D8]` and requires a positive value for its calculated path.
2. It reads `U16[FFFF8502]` and `U16[FFFF1288]`, chooses the lower of the two, and combines that selected value with the `0x19` multiplier and the input from `FFFF13D8`.
3. The pair is passed through the shared unsigned-division helper `sub_21BE4`; its result is saturated to UWORD and stored as an intermediate at `FFFF147E`.
4. That intermediate is multiplied by the target ROM UWORD at `0x93F4`, saturated to UWORD, and passed in `r5` to the table helper.

`sub_22E7C` accepts a UWORD query, branches to its interpolation routine when the query is below `0xF000`, and returns the UWORD at table offset `+0x1E` when the query is at/above that threshold. The in-range path is the target's implicit-index UWORD interpolation path; no separately declared physical axis is passed by this caller. The returned word is stored at `FFFF1624` (`FFFF1054+0x5D0`).

The returned word is subsequently read by both `sub_6A85C` and `sub_6B058`, each combining it with further runtime words and helper arithmetic. This proves that the lookup result is live and consumed beyond the immediate reader. It does not establish that it is injector time, injection efficiency, or any other physical quantity. Keep `ip_tia_mes` quarantined as donor metadata.

### 2.2 `0x12D98` — distinct query path and downstream arithmetic

At caller PC `0x6A0A0`, the target passes `r4=0x12D98` and a separately constructed `r5=query` to `sub_23128`:

1. The input begins at `U16[FFFF196C]` and is tested against the invalid/sentinel path.
2. The caller reads `U16[FFFF8502]` and `U16[FFFF1288]`, selects the lower value, and uses the `0x19` multiplier plus `sub_21BE4` to form the query coordinate.
3. The normalized intermediate is stored at `FFFF1748`, multiplied by the target ROM UWORD at `0x1170A`, and saturated to UWORD before the table call. The final query is also staged at `FFFF1738`.

`sub_23128` has the same `0xF000` upper-bound / table-`+0x1E` terminal path pattern, but dispatches its in-range interpolation through a different helper path from `sub_22E7C`. The returned UWORD is stored at `FFFF1782` (`FFFF1054+0x72E`).

`sub_6A0D4` immediately consumes `FFFF1782` together with another UWORD from the same `FFFF1054` block. The product is passed through `sub_223FE`, multiplied by another block member and the ROM UWORD at `0x11722`, then passed through `sub_21AC0`, clamped, and written at `FFFF1764`. This establishes a live arithmetic contribution, not its physical engineering unit. The matching M4R symbol `ip_tia_mes` remains unproven for EL19A.

### 2.3 `0x10AF4` / `0x10B14` — two target curves, four distinct queries

The target function `sub_8D510` builds and uses a runtime structure based at `FFFF2150`; its GBR base is `FFFF92A8`. It constructs four UWORD query members through `sub_21BE4` from adjacent structure-member pairs:

| Query member | Numerator input | Denominator input | Target curve use |
|---|---|---|---|
| `FFFF2150+0x15A` (`FFFF22AA`) | `U16[FFFF2150+0x228]` | `U32[FFFF2150+0x7CC]` | `0x10AF4`, second call |
| `FFFF2150+0x15C` (`FFFF22AC`) | `U16[FFFF2150+0x22A]` | `U32[FFFF2150+0x7D0]` | `0x10B14`, second call |
| `FFFF2150+0x15E` (`FFFF22AE`) | `U16[FFFF2150+0x22C]` | `U32[FFFF2150+0x7D4]` | `0x10AF4`, first call |
| `FFFF2150+0x160` (`FFFF22B0`) | `U16[FFFF2150+0x22E]` | `U32[FFFF2150+0x7D8]` | `0x10B14`, first call |

Zero/validity branches can substitute fallback words or `0xFFFF`; therefore these query slots are path-dependent computed coordinates, not literal physical sensor values.

All four uses call `sub_22F80` with explicit axis pointer `0xFC10` and the selected UWORD query:

| Table data | Caller PC | Query member | UWORD coefficient | Final output member |
|---|---:|---|---|---|
| `0x10AF4` | `0x8E112` | `FFFF2150+0x15E` | `U16[FFFF2150+0x82C]` | `FFFF2150+0x5CA` |
| `0x10B14` | `0x8E17C` | `FFFF2150+0x160` | `U16[FFFF2150+0x82E]` | `FFFF2150+0x5CC` |
| `0x10AF4` | `0x8E24E` | `FFFF2150+0x15A` | `U16[FFFF2150+0x656]` | `FFFF2150+0x5BA` |
| `0x10B14` | `0x8E2B4` | `FFFF2150+0x15C` | `U16[FFFF2150+0x658]` | `FFFF2150+0x5BC` |

For each call, the interpolated UWORD is multiplied by the associated UWORD coefficient. The 32-bit product is staged in `GBR+0x374` (`FFFF961C`). If it exceeds `0x7FFF80`, the result member is set to `0xFFFF`; otherwise the stored value is the product shifted right by seven (division by 128). The final result slots are distinct: `FFFF271A`, `FFFF271C`, `FFFF270A`, and `FFFF270C` respectively.

`sub_22F80` uses `r4` as the data-vector pointer, `r5` as the explicit axis pointer, and `r6` as the query; it delegates axis bracketing to `sub_2340C` and interpolates adjacent UWORD data entries through `sub_231C8`. This confirms conventional axis-based one-dimensional lookup behavior. The axis and query engineering units are still unresolved.

The two 16-word data vectors at `0x10AF4` and `0x10B14` are byte-identical in the target, but they are not interchangeable call-site identities: each is queried twice with different query members and coefficient members, and each writes to two separate result slots. Keep both addresses and all four calls separate in evidence and XML.

The shared scratch word `FFFF961C` is only the intermediate product cell in these four paths; it is overwritten between calls. Do not treat it as a persistent single downstream output or as evidence of a common physical function.

## 3. Cross-reference disposition

- The same-architecture V6 SH7058 exact-payload screen found no corresponding A2L UWORD `CURVE` or `AXIS_PTS` declarations for these roots.
- The matching M4R symbol names are not independently corroborated by the EL19A target code. No `ip_tia_mes` injector-time/efficiency label and no `Ctp_tco_dec_sta_fim` function label is promoted.
- The confirmed target result paths and arithmetic support retaining the objects as meaningful raw UWORD candidates; they do not support assigning °C, ms, RPM, mg/stroke, percent, or any other physical scale.
- No axis scale, physical conversion, category change, alias merge, table deletion, XML change or release-version increment is authorized by this trace.

## 4. Next bounded evidence boundary

The next useful trace is the physical producer/unit provenance of the FFFF2150 query-source pairs and the consumers of result members `FFFF271A/271C/270A/270C`. That is narrower than reopening reset, interrupt or serial-parser research. For `0x1109A` / `0x12D98`, only pursue upstream source semantics where a named physical unit or output consumer can be established; do not infer them from the M4R name.

No work-order lifecycle metadata or active owner was changed by this report.
