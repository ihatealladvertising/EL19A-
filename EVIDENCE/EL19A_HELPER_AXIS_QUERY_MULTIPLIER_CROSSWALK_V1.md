# EL19A Helper Axis / Query Multiplier Crosswalk V1

**Work order:** WO90090  
**Target ROM:** `VERSA f501.bin`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Reader register:** blob `1830cf391e0757a5686b7fe1185c7827dccfed57`  
**Axis register:** blob `130715f65b523a1d507d0c1c037d1de2b39b637d`  
**Axis vectors:** blob `d41a80061e1e127495b667d9dde51b43bd183181`  
**Corrected snapshot/query-domain JSON:** blob `7a197c884f05e64fa5bd30c174e1ea701ebca530`  
**Disposition:** READ-ONLY CROSSWALK; no XML or code changed.

## 1. Purpose

This crosswalk joins helper axis multipliers to exact map × dimension × callsite rows, then joins the exact query RAM operand to the corrected RAM-domain registry. It separates stored ROM breakpoint values, helper arithmetic, caller query transform, RAM source domain and final physical display formula. A helper multiplier is a **query-coordinate transform**, not automatically an engineering unit.

## 2. Coverage

- Reader-register rows: **180**.
- X/Y rows: **90 / 90**.
- Target candidates + target supplemental: **120**.
- Helper profile present: **108/120**.
- Numeric dimension multiplier present: **105/120**.
- Target/supplemental multiplier distribution: **{"x1":83,"x4":9,"UNRESOLVED":15,"x16":13}**.
- Exact query RAM domain + numeric multiplier composed into supported engineering/diagnostic display candidates: **15** (`%`: 7, diagnostic RPM display: 8).
- ×4 rows: **9** across maps `0x9B2E, 0x9C2E, 0xA272, 0xA342, 0xA552, 0xAB22`.
- ×16 rows: **13** across maps `0xCD56, 0x11FC4`.

### Disposition counts (all 180 source rows)

- `QUERY_MULTIPLIER_AND_PHYSICAL_DOMAIN_COMPOSED_CANDIDATE`: 16
- `QUERY_MULTIPLIER_KNOWN_RAW_QUERY_DOMAIN`: 80
- `QUERY_MULTIPLIER_KNOWN_FIXED_OR_RAW_DOMAIN`: 7
- `QUERY_MULTIPLIER_KNOWN_PHYSICAL_SCALE_CONDITIONAL`: 2
- `PROFILE_DIMENSION_UNRESOLVED`: 3
- `NO_EXACT_HELPER_PROFILE`: 12
- `NON_TARGET_SOURCE_REFERENCE_ONLY`: 36
- `EXCLUDED_OVERLAY_NO_INDEPENDENT_PROMOTION`: 24

### Physical display composition counts by RAM domain

- `rpm`: 9
- `%`: 7
- `degC`: 0
- `% / raw`: 0
- `raw`: 0

## 3. Helper multiplier interpretation

The exact-ROM profile uses:
- `X_shift` for X/column;
- `Y_shift` for Y/row;
- special `sub_22D68` / `sub_230E8` orientation: R5 is X and R6 is Y, giving X×16 and Y×1;
- `Y_shift=4` for `sub_2344C(u8*4)`;
- `Y_shift=16` for `sub_23494(u8*16)`;
- `1` for the listed `sub_233CC(u8*1)`, `sub_2340C(u16*1)` and fixed-grid paths.

A null or absent dimension field is **not** treated as ×1. For example, `sub_22DA8` has a profiled Y ×1 path but no X multiplier in this contract; `sub_22F28` has an X mode label but no numeric X_shift. Those X rows remain unresolved.

## 4. Physical-domain composition

- `FFFF85DA` / exact mirror `FFFF85B2`: PID 0x0C serializer and SAE decode support a **diagnostic RPM display** of 12.5 RPM/count; a ×4 breakpoint helper yields `axis * 50 diagnostic RPM`. The physical timer/capture calibration remains unresolved.
- `FFFF85AC`: where the exact query source is established as 3.125 RPM/count, ×16 yields `axis * 50 RPM`.
- `FFFF84A4` / snapshot mirror `FFFF849A`: PID 0x43 display is approximately `raw * 200/255 %`; compose only when the exact reader consumes that byte and no caller transform changes it.
- `FFFF85A4`: fixed-query-255 candidate after WO90089; never RPM.\n- `FFFF85AC` / `FFFF85D4`: timer-rate-derived (`U16[FFFF8596] >> 4`) and mirrored by snapshot; hardware timebase/event identity and RPM conversion are unresolved. Do not label these 3.125 RPM/count.
- `FFFF84B8`: AN27 NTC-derived/rescaled query. The target acquisition path is known, but the exact physical °C conversion remains conditional on board reference voltage and NTC curve semantics; no automatic °C promotion.
- Unknown RAM operands and `FFFF8494 >> 8` remain raw query coordinates.

## 5. High-value results and boundaries

1. 180 rows are not 180 independent maps: the register contains repeated callsites, XML/source-only references, supplemental findings and overlay views. The TSV preserves every row and its source class.
2. A known ×4/×16 axis can be emitted as `x*4` / `x*16` raw query counts when its source unit is unresolved. It cannot be labelled RPM without a supported RAM-domain chain.
3. Shared ROM axis storage is not a physical-domain key. `0x0E006` is RPM for `0x0A272 Y` (query `FFFF85DA`) but fixed-query candidate for `0x0A0E2 Y` (query `FFFF85A4`).
4. `0x0A552 Y` is a ×4 raw-query-coordinate candidate; no physical unit is implied.
5. `sub_22D68` / `sub_230E8` ×16 X paths are high-value candidates. At `0x6B6E0`, the exact X query is `FFFF85AC` (3.125 RPM/count), so X×16 yields `x*50 RPM`; other callsites and the Y stack query still require tracing.
6. `sub_22AB8` fixed-grid paths can be represented as the actual 0,32,…,224 query grid; they must not be exported as arbitrary 0..7 sample-index axes.
7. `FFFF84B8` is NTC-derived but the physical °C scale remains conditional; keep the provisional label and no sensor identity.

## 6. Integration recommendation

Use this crosswalk as a deterministic input to WO90043/v7. Implement query-coordinate multipliers first; apply physical display scaling only where the exact RAM-domain record and caller transform support composition. Keep null profile dimensions unresolved, overlay views excluded and all physical/fixed/raw statuses distinct.

The current exporter does not consume this crosswalk automatically. This is an evidence bridge, not an assertion that the software pipeline is already integrated.


## Addendum — helper-axis role correction (2026-12-05)

The first crosswalk draft incorrectly trusted the earlier profile's X/Y labels for `sub_22D68`. Direct LST inspection resolves the role by both helper call and target caller pointer:
- `sub_22D68`: R5 → `sub_23494` (UBYTE ×16); R6 → `sub_2340C` (UWORD ×1). Target callers load `0x0E2C9` (map X, UBYTE) into R5 and `0x0FEC0` (map Y, UWORD) into R6.
- `sub_230E8`: R5 → `sub_2364C` (UBYTE ×16); R6 → `sub_2360C` (UWORD ×1). Target callers load `0x128AE` (map X, UBYTE) and `0x129EE` (map Y, UWORD).

The exact helper contracts in the snapshot JSON have been corrected accordingly. The resulting target/supplemental distribution is **x1=83, x4=9, x16=13, unresolved=15**. The ×16 rows now cover both `0x0CD56` and `0x11FC4`, not just the former.

One concrete physical composition is now established: at `0x6B6E0`, `R7=U16[FFFF859C+0x10]=U16[FFFF85AC]`; the corrected snapshot-domain register gives 3.125 RPM/count. With X ×16, that callsite's X axis is `axis*50 RPM`. The Y query is still the helper's stack `arg_0` and remains unresolved. WO90091 traces the remaining callsites and branch alternatives.

**Source evidence:** annotated LST lines 26269–26295, 26847–26864, 27649–27680, 27690–27720; WO65131; WO65293; REC-000021; WO90089.


## Addendum — FFFF85AC timer-rate domain correction (2026-12-05)

The `0x6B6E0` query source is exact, but its physical unit is not RPM. WO65099 proves `FFFF85D4=U16[FFFF8596]>>4` and the snapshot copy maps that word to `FFFF85AC`. WO65092/WO65181 establish `FFFF8596` as reciprocal timer/counter-derived from `FFFF85E4`; the hardware timebase/event identity and RPM conversion are unresolved. The earlier `3.125 RPM/count` assumption is withdrawn. The X axis of `0x0CD56` remains helper ×16 in raw timer-rate query units only.
