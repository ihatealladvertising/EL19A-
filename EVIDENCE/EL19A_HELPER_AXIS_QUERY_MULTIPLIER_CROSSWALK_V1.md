# EL19A Helper Axis / Query Multiplier Crosswalk V1

**Work order:** WO90090  
**Target ROM:** `VERSA f501.bin`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Reader register:** blob `1830cf391e0757a5686b7fe1185c7827dccfed57`  
**Axis register:** blob `130715f65b523a1d507d0c1c037d1de2b39b637d`  
**Axis vectors:** blob `d41a80061e1e127495b667d9dde51b43bd183181`  
**Corrected snapshot/query-domain JSON:** blob `993d30692b7d7536120fb47a568ea591ff1f763f`  
**Disposition:** READ-ONLY CROSSWALK; no XML or code changed.

## 1. Purpose

The RAM snapshot resolver and helper registry now provide separate pieces of evidence. This crosswalk joins them per map × dimension × callsite, so a reader's axis multiplier is not guessed from map family or shared axis storage. It explicitly separates:
- stored ROM breakpoint values;
- helper multiplier applied to each breakpoint before query comparison;
- caller's own query transform and RAM operand;
- the query RAM cell's physical/fixed/raw domain;
- resulting physical display formula (only when the two domains can be safely composed).

The helper multiplier is a **query-coordinate transform**, not automatically an engineering unit. A ×4 or ×16 helper can be known while the physical source remains raw, fixed, mixed or unresolved.

## 2. Coverage

- Reader-register rows: **180**.
- X/Y rows: **90 / 90**.
- Target candidates + target supplemental: **120**.
- Other rows are retained as source references or excluded overlays; they are not independent target promotions.
- Helper-profile multiplier distribution across target/supplemental rows: **{"x1":78,"x4":9,"UNRESOLVED":25,"x16":8}**.
- Rows with exact helper profile: **98 / 120**.
- Rows with numeric multiplier: **95 / 120**.
- Rows with unresolved/missing dimension profile: **25**.
- Target/supplemental rows with composed physical display formula: **0**.
- Target/supplemental rows where domain is mixed/conditional or fixed/raw and physical scaling is withheld: **120**.

### Disposition counts (all source rows)

- `QUERY_MULTIPLIER_KNOWN_RAW_QUERY_DOMAIN`: 95
- `PROFILE_DIMENSION_UNRESOLVED`: 3
- `NO_EXACT_HELPER_PROFILE`: 22
- `NON_TARGET_SOURCE_REFERENCE_ONLY`: 36
- `EXCLUDED_OVERLAY_NO_INDEPENDENT_PROMOTION`: 24

## 3. Helper multiplier interpretation

The exact-ROM helper profile uses:
- `X_shift` for the X/column axis;
- `Y_shift` for the Y/row axis;
- `Y_shift=4` for `sub_2344C(u8*4)`;
- `Y_shift=16` for `sub_23494(u8*16)`;
- `1` for the `sub_233CC(u8*1)` / `sub_2340C(u16*1)` paths and the listed fixed-grid helpers.

A null or absent dimension field is deliberately **not** treated as ×1. For example, `sub_22DA8` has a profiled Y ×1 path but no X multiplier in this contract; its X rows remain unresolved. The `sub_22F28` profile has an X mode label but no numeric X_shift, so those X rows also remain unresolved until the target call path proves the multiplier.

## 4. Physical-domain composition rules

- `FFFF85DA` / exact mirror `FFFF85B2`: RPM source is 12.5 RPM/count; a ×4 breakpoint helper yields `axis * 50 RPM`, while ×1 yields `axis * 12.5 RPM`.
- `FFFF85AC`: where the exact query source is established as 3.125 RPM/count, a ×16 breakpoint helper yields `axis * 50 RPM`; do not infer this from helper alone.
- `FFFF84A4` / snapshot mirror `FFFF849A`: PID 0x43 display is approximately `raw * 200/255 %`; only compose when the exact reader consumes this byte and no caller transform changes it.
- `FFFF85A4`: fixed-query-255 candidate after WO90089; never RPM. The known writer is constant 0xFF and the snapshot path/freshness boundary remains explicit.
- `FFFF84B8`: NTC-derived/rescaled query. Its exact ADC/NTC relationship is target-backed, but the board reference voltage and exact physical °C conversion remain conditional; do not automatically emit a °C scaling from helper multiplier alone.
- Unknown RAM query operands and `FFFF8494 >> 8` remain raw query coordinates.

## 5. Important boundaries and findings

1. The 180-row register is not 180 independent target maps. It includes repeated callsites, XML/source-only references, supplemental finding rows and overlay views. The TSV retains each row and marks its source class.
2. A helper multiplier does not prove a physical unit. A known ×4 axis can only be displayed as `x*4 raw query counts` if the query source is still unknown; it cannot be labelled RPM without a supported RAM domain.
3. Shared ROM axis storage is not a physical-domain key. The `0x0E006` example has distinct reader queries: `0x0A272 Y` uses `FFFF85DA` (RPM path), while `0x0A0E2 Y` uses `FFFF85A4` (fixed-query candidate). Keep those XML views separate.
4. `0x0A552 Y` is a useful ×4 raw-query-coordinate promotion candidate; no physical unit is implied.
5. The `sub_22D68` ×16 Y family is a high-value candidate for batch resolution, but every callsite still needs its exact query RAM operand and source domain joined before physical conversion.
6. The current exporter does not consume this crosswalk automatically. The output is a verified evidence bridge for WO90043/v7; automatic code promotion should follow only after tests cover null profiles, query-domain composition, overlays and per-dimension exceptions.

## 6. Recommended v7 use

- Apply per-map/per-dimension query-coordinate multipliers where the exact helper profile is numeric.
- Apply physical scaling only for exact query RAM cells with supported domains and caller transforms.
- Use raw query-coordinate labels for ×4/×16 paths with unknown source units.
- Keep fixed-grid helpers as explicit query grids, not sample-index placeholders.
- Quarantine overlays and non-target references from promotion counts.
- Add regression cases for ×1/×4/×16, missing X profile, shared-axis/different-query maps, fixed FFFF85A4, and NTC-derived FFFF84B8 with AVref unresolved.

## 7. Machine-readable detail

See `EVIDENCE/EL19A_HELPER_AXIS_QUERY_MULTIPLIER_CROSSWALK_V1.tsv` for all 180 rows, including exact call PCs, helper profile, axis vector, query RAM operands, source-domain record, composed formula and unresolved boundary.
