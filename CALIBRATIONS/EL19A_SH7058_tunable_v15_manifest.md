# EL19A SH7058 Tunable V15 — 3D Orientation Reconciliation & Axis Physical-Domain Completion

**Build status:** XML, READER SOURCE, EXPORTER, AND GLOBAL REGISTRY VALIDATED  
**Policy profile:** `dec5-shift` (`CONTROL/DEFINITION_PROGRESS_POLICY.md` §9 & §9.5; conservative target-proof track `EL19A_release1_conservative_v17.xml` unchanged)  
**Date:** 2026-12-08  
**Target:** Nissan Versa EL19A / MR18DE / SH7058 / FID `8CMCKRN5` / 1 MiB / big-endian  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Source and output identity

- Source XML: `CALIBRATIONS/EL19A_SH7058_tunable_v14.xml`
- Source manifests: `CALIBRATIONS/EL19A_SH7058_tunable_v14_manifest.md/.json`
- Source reader map: `CALIBRATIONS/EL19A_SH7058_tunable_v8_reader_source.json` (unchanged)
- Output XML: `CALIBRATIONS/EL19A_SH7058_tunable_v15.xml`, SHA-256 `9f7d1fd713e9299e12396bbbbd981ef19873c3cebb6c6d29f42120b739d14ad8`
- Output reader map: `CALIBRATIONS/EL19A_SH7058_tunable_v15_reader_source.json`, SHA-256 `6492d15fd991636c9aab3a1746d4d49472b11d7036df2ba8c94ed30422d423de`
- Output manifests: `CALIBRATIONS/EL19A_SH7058_tunable_v15_manifest.md/.json`
- Supporting WOs/Evidence: `CONTROL/WO90228.md` (Checkpoint V15, `IN_PROGRESS`), `EVIDENCE/EL19A_V15_AXIS_AND_TEMP_COMPLETION_V1.md`

## Inventory and delta

| Measure | V14 | V15 |
|---|---:|---:|
| Top-level roots | 356 | 356 |
| Child axes | 365 | 365 |
| Inline scaling elements | 721 | 721 |
| Raw-scaled roots | 330 | 330 |
| Non-raw roots | 26 | 26 |
| Raw axes (`Axis_Raw` / `Raw_*`) | 344 | 311 |
| Non-raw physical-domain axes | 21 | 54 |
| Updated roots | 7 | 52 |

Additive updates and corrections from V14:
1. **Corrected All 12 Swapped 3D Maps (`X=r6`, `Y=r5`) & `0x0C0D6` Child Axis Names (`v15_reader_source.json` + `v15.xml`):**
   - Verified SH-2 lookup helper register mapping (`r5` = Y Row Axis, `r6` = X Col Axis) directly in `VERSA f501.bin` across `sub_22AB8`, `sub_22C38`, `sub_22D30`, `sub_230B0`, and `sub_2344C`.
   - Fixed the 12 remaining swapped 3D tables (`0x0A342`, `0x0B756`, `0x0B956`, `0x0C3D6`, `0x0C756`, `0x0C956`, `0x0D456`, `0x0D656`, `0x119C4`, `0x11BC4`, `0x121C4`, `0x123C4`) in both `v15.xml` and additive `EL19A_SH7058_tunable_v15_reader_source.json`, plus un-inverted child axis `name=` attributes on `0x0C0D6` (`X=0x0FBF0`, `Y=0x0FB02`).
   - On `0x0A342` (`0x37BF8`, `sub_2344C`), fixed swapped X/Y (`X=0x0DFFA` `U8[FFFF857A]`, `Y=0x0DFF2` `U16[FFFF85DA]`) and promoted `Y=0x0DFF2` to `Axis_RPM_x50` (`400..6400 RPM`, accounting for `shll2 r1` in `sub_2344C`).
2. **Promoted 33 Raw Axes to SH-2 Callsite-Verified Physical Domains (`311` raw -> `54` physical axes):**
   - **RPM (`3`):** `0x0A342` (`0x0DFF2`, `Axis_RPM_x50`), `0x10984` (`0x0FBC8`, `Axis_RPM_x12p5`), `0x14EE2` (`0x14EDA`, `Axis_RPM_x25` via `U16[FFFF85B2] >> 1`).
   - **Engine Load (`5`):** `0x0AB22` (`0x0E022`, `Axis_Load_Pct_0p78125`), `0x0E634` (`Axis_Load_Pct_0p78125_Static`), `0x0A652` & `0x0AC12` (`0x0E0A2`, `Axis_Load_Pct_x0p390625_U8_P`), `0x0E828` (`Axis_Load_Pct_x0p390625_P`).
   - **Vehicle Speed `km/h` (`4`):** `0x0EA4C`, `0x0EA54`, `0x0F0B2`, `0x0F256` (`Axis_VSS_Kmh_x0p5`, `U8[FFFF8531]`, `2 km/h/count`, 32-step `0..224 -> 0..112 km/h`).
   - **`AN27` ECT `°C` (`19` new + `2` refined):** `15` direct 8-point curves (`0x0E590`, `0x0E7D8`, `0x0E7E0`, `0x0E898`, `0x0E984`, `0x0EA2C`, `0x0ED64` `[SH7058-TARGET]`, `0x0EDF0`, `0x0EE68`, `0x0EFFC`, `0x0F01C`, `0x0F0FE`, `0x0F33E`, `0x0F426` `[SH7058-TARGET]`, `0x0F48E` -> `Axis_Temp_C_from_AN27_ECT_x0p625_minus40`), `1` zoomed curve (`0x0EA90`: `(AN27-192)<<2`, `Axis_Temp_C_from_AN27_ECT_x0p15625_plus80`, `+80..+115 °C`), `3` shifted `U16` curves (`0x100BE`, `0x10FEA`, `0x12A0E` -> `Axis_Temp_C_from_AN27_ECT_u16_shll8`), plus domain refinement on `0x0A412` and `0x0A8A2` Static Y Axes.
   - **`AN31` NTC2 (`2`):** Non-flat step curves `0x0E924` & `0x0E954` -> `Axis_Temp_C_from_AN31_NTC2_x0p625_minus40_P`.
   - **Honest Non-Promotions & Raw Coordinate Captions (`5`):** Left `0x10FFA` (`@0xA8A36`, conditional clamped computed query) unpromoted, left flat `[CONST]` curves `0x1037C`/`0x0E46C` quarantined, and annotated exact query registers on `0x0E9EC` (`U8[FFFF851E]`), `0x0E9FC`/`0x100DE`/`0x12A2E` (`U8[FFFF85A9] << 8`), and `0x0E9C4` (`U16[FFFFA338] >> 8`).

## Validation (2026-12-08)

- `xml-audit` on `CALIBRATIONS/EL19A_SH7058_tunable_v15.xml` against pinned `VERSA f501.bin` (`bfe037e8...64fd6a`) and `CALIBRATIONS/EL19A_SH7058_tunable_v15_reader_source.json`: **356 tables, 365 axes, errors=0, swapped=0, consistent=137, unresolved=2, unverified=217, warnings=159, unavailable=0, valid=True**.
- Preserved all 356 V14 roots (removing 0, adding 0, updating 52); all `<scaling>` names have globally unique `storagetype` / formula pairs; no ROM, LST, A2L, `v8_reader_source.json`, `v1..v14.xml`, or `EL19A_release1_conservative_v*.xml` modified.
