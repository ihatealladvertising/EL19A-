# EL19A SH7058 Tunable V18 — Action A–C Lineage Closures & 22-Axis Consolidation

**Build status:** XML, reader source, exporter regression (`26` tests), and work-order registry validated  
**Policy profile:** `dec5-shift` (`CONTROL/DEFINITION_PROGRESS_POLICY.md` §§9–9.5)  
**Date:** 2026-12-09  
**Target:** Nissan Versa EL19A / MR18DE / SH7058 / FID `8CMCKRN5` / 1 MiB / big-endian  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Source and output identity

- Source XML: `CALIBRATIONS/EL19A_SH7058_tunable_v17.xml` (SHA-256 `a81b091f8724b0bc5f005ad6ac1b3dc6c088d4a694d2665c1d94a060e488aaf7`)
- Source reader source: `CALIBRATIONS/EL19A_SH7058_tunable_v17_reader_source.json` (SHA-256 `cdf907b9a54ed6f290c2bdcaea7e4d785cc4f8e780375977133ec66bbdf77921`)
- Output XML: `CALIBRATIONS/EL19A_SH7058_tunable_v18.xml` (SHA-256 `fa16717d4beb71c4771bae4f1e5e7ace5d084107a9d0488dc065377563e0310b`)
- Output reader source: `CALIBRATIONS/EL19A_SH7058_tunable_v18_reader_source.json` (SHA-256 `3ea0da3c203a1f6c996964cbee635a5e18cfdca5e0d0dc09c1fce0bdfbd1d41a`)
- Output manifests: `CALIBRATIONS/EL19A_SH7058_tunable_v18_manifest.md/.json`
- Primary evidence: `EVIDENCE/EL19A_V18_ACTION_A_TO_C_AND_AXIS_CONSOLIDATION_V1.md`

## Inventory and delta (`V17 -> V18`)

| Measure | V17 (actual XML) | V18 |
|---|---:|---:|
| Top-level calibration roots | 356 | 356 |
| Child axes | 365 | 365 |
| Inline scaling elements (`356 + 365`) | 721 | 721 |
| Raw-scaled roots | 329 | 329 |
| Non-raw-scaled roots | 27 | 27 |
| Raw axes (`Raw_UBYTE`/`Raw_UWORD`/`Axis_Raw`) | 309 | 287 |
| Physical-domain axes | 56 | 78 |
| `xml-audit` orientation `consistent` | 137 | 139 |
| `xml-audit` orientation `swapped` | 0 | 0 |
| `xml-audit` orientation `unresolved` | 3 | 0 |
| `xml-audit` `duplicate_axis_name` warnings | 1 | 0 |
| `xml-audit` total warnings | 159 | 158 |
| Updated roots | 0 | 24 |
| Untouched roots preserved byte-for-byte | 356 | 332 |

*(Note: historical V16/V17 manifests listed `722` inline scalings and `310/55` raw/physical axes; exact inspection of `EL19A_SH7058_tunable_v17.xml` shows `721` inline scalings (`356 + 365`) and `309` raw vs `56` physical axes before V18's `+22` promotions to `287/78`.)*

## V18 target-verified changes (24 roots)

1. **`U8[FFFF85A4]` `50 RPM/LSB` promotions -> `Axis_RPM_x50` (`11` axes):**
   Action C proves `sub_3470C` (`GBR = 0xFFFF8594`) writes `U8[FFFF85CC] = min(U16[FFFF8596] >> 8, 255) = 50 RPM/LSB` at `0x34798` (`mov.b r0, @(0x38, gbr)`), unconditionally copied by `sub_21FFC@0x20F08` into `U8[FFFF85A4]`. Promoted:
   - `0x0A0E2` (`Y=0x0E006`, `800..6000 RPM`, root updated to `Engine Load vs Coarse RPM Map A (4x4) [SH7058-TARGET] (0A0E2)`)
   - `0x0A452` (`X=0x0F57E`, `3250..7750 RPM`; `[P]` title/category & `Raw_UBYTE` cells preserved)
   - `0x0AC62`, `0x0ACA2`, `0x0ACE2`, `0x0AD22` (`X=0x0F22E`, `1200..6000 RPM`; notes `WO90246` ROM-resident proof on `0x0F226`/`0x0F22E`)
   - `0x0ADF2` (`X=0x0F4CA` `1250..6000 RPM`, `Y=0x0F4AE` raw query; replaces static `0..7` grids)
   - `0x0AFF2` (`Y=0x0E5CC`, `700..6800 RPM`; renames `X=0x0E5C8` to `Raw Mode/Selector Index (0..3) @ 0x0E5C8`, eliminating `duplicate_axis_name`)
   - `0x0B012`, `0x0B112`, `0x0B212` (`Y=0x0E0BE`, `400..6000 RPM`; clarifies `X=0x0E0E2` query caption)
2. **Static grid RPM & AN27 ECT promotions (`11` axes):**
   - `Axis_RPM_x25_Static` (`uint16`, `x*25`): `0x0A0F2` (`U8[FFFF85D1]`, `0..5600 RPM`) and `0x0E424` (`U8[FFFF85A9]`, `0..6000 RPM`).
   - `Axis_RPM_x25_plus400_Static` (`uint16`, `x*25+400`): `0x0E9FC` (`max(0, U8[FFFF85A9]-16)`, `400..6400 RPM`) and `0x0ECEE` (`min(max(U8[FFFF85A4]-8,0)<<1,255)`, `400..6400 RPM`). `0x0ECEE` is reclassified from unsupported `"Idle Coolant Compensation Curve Fall A"` to `[P] Engine-Speed-Indexed Zone Threshold Curve (0x0ECEE)`.
   - `Axis_RPM_u16_shll8` (`uint16`, `x*25/256`): `0x100DE`, `0x1033C`, `0x12A2E` (`U8[FFFF85A9]<<8`, `0..6000 RPM`).
   - `Axis_RPM_x12p5` (`uint16`, `x*12.5`): `0x0E848`, `0x0E858` (`U8[FFFF85A8] = min(U16[FFFF8596]>>6, 255) = 12.5 RPM/LSB`, `0..2800 RPM`; corrects legacy `>> 7` note).
   - `Axis_Temp_C_from_AN27_ECT_x0p625_minus40` (`uint16`, `x*0.625-40`): `0x0EDA0`, `0x0F10E` (`U8[FFFF84B8]`, `-40..+110 °C`).
3. **Orientation & polarity cleanups (`2` roots):**
   - `0x10BC8`: linked `Y Axis` to dual-role ROM axis `0x10BD8` (`Raw_UWORD`), resolving `0x10BC8` orientation to `consistent`.
   - `0x0F0B2`: added `WO90228` V22 lower-side polarity provenance (`0x4969C..0x4969E -> 0x47BB4/0x47BBC -> FFFF1C70/FFFF100E -> ATUII DCNT8A..D`); moved into `static_grid_observations` in `_v18_reader_source.json`.

## Preservation and validation

- Immutable baselines unchanged: `VERSA f501.bin`, `v1..v17.xml`, `v8/v15/v16/v17_reader_source.json`, conservative releases, and closed child WOs (plus untouched active `CONTROL/WO90247.md`).
- Verified locally:
  - `python3 tools/nissan_sh705x_workbench.py xml-audit --xml CALIBRATIONS/EL19A_SH7058_tunable_v18.xml --rom "VERSA f501.bin" --reader-source CALIBRATIONS/EL19A_SH7058_tunable_v18_reader_source.json` -> `errors=0`, `swapped=0`, `unresolved=0`, `consistent=139`, `duplicate_axis_name=0`, `valid=True`.
  - `python3 -m unittest tools/test_romraider_xml_export.py` -> all `26` tests PASS.
