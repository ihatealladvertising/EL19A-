# EL19A SH7058 Tunable V19 — 12-Axis Target-Verified RPM Sweep

**Build status:** XML, reader source, exporter regression, and work-order registry validated  
**Policy profile:** `dec5-shift` (`CONTROL/DEFINITION_PROGRESS_POLICY.md` §§9–9.5)  
**Date:** 2026-12-09  
**Target:** Nissan Versa EL19A / MR18DE / SH7058 / FID `8CMCKRN5` / 1 MiB / big-endian  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Source and output identity

- Source XML: `CALIBRATIONS/EL19A_SH7058_tunable_v18.xml` (SHA-256 `fa16717d4beb71c4771bae4f1e5e7ace5d084107a9d0488dc065377563e0310b`)
- Source reader source: `CALIBRATIONS/EL19A_SH7058_tunable_v18_reader_source.json` (SHA-256 `3ea0da3c203a1f6c996964cbee635a5e18cfdca5e0d0dc09c1fce0bdfbd1d41a`)
- Output XML: `CALIBRATIONS/EL19A_SH7058_tunable_v19.xml` (SHA-256 `166e68c12a70e247a2641f30f54dd470e8d406c5dd43282a63222db76e9b1d24`)
- Output reader source: `CALIBRATIONS/EL19A_SH7058_tunable_v19_reader_source.json` (SHA-256 `c8b2ab0f80680c88c6cbab8536781bf376ff9217fc1436b442a3b5349a304c82`)
- Output manifests: `CALIBRATIONS/EL19A_SH7058_tunable_v19_manifest.md/.json`
- Primary evidence: `EVIDENCE/EL19A_V19_RPM_AXIS_BATCH_V1.md`

## Inventory and delta (`V18 -> V19`)

| Measure | V18 | V19 |
|---|---:|---:|
| Top-level calibration roots | 356 | 356 |
| Child axes | 365 | 365 |
| Inline scaling elements (`356 + 365`) | 721 | 721 |
| Raw-scaled roots | 329 | 329 |
| Non-raw-scaled roots | 27 | 27 |
| Raw axes (`Raw_UBYTE`/`Raw_UWORD`/`Axis_Raw`) | 287 | 275 |
| Physical-domain axes | 78 | 90 |
| Remaining active (non-`[CONST]`) raw axes | 170 | 158 |
| `xml-audit` orientation `consistent` | 139 | 139 |
| `xml-audit` orientation `swapped` | 0 | 0 |
| `xml-audit` orientation `unresolved` | 0 | 0 |
| `xml-audit` `duplicate_axis_name` warnings | 0 | 0 |
| Updated roots | 24 | 12 |
| Untouched roots preserved byte-for-byte vs V18 | — | 344 |

## V19 target-verified RPM axis promotions (`12` roots, `+12` axes)

1. **`U8[FFFF85A4]` `50 RPM/LSB` -> `Axis_RPM_x50` (`5` ROM axes):**
   - `0x0A652` & `0x0AC12` (*Idle Speed Correction Maps 2 & 1*, `Y=0x0E2A1` `[16, 24, 56, 64]` -> `800, 1200, 2800, 3200 RPM` via `sub_22B44`, paired with Load `%` X `0x0E0A2`)
   - `0x0AB62` & `0x0AB72` (`Y=0x0F54E` `[0, 44, 70, 80]` -> `0, 2200, 3500, 4000 RPM` via `sub_22B7C`)
   - `0x0F4C2` (`Y=0x0F49E` `[24, 40, 56, 64, 72, 80, 88, 104]` -> `1200..5200 RPM` via `sub_22EFC@0x4652A`)
2. **`U8[FFFF85A9]` `25 RPM/LSB` -> `Axis_RPM_x25` (`2` ROM axes):**
   - `0x0F3D6` (*TVO Upper Limit Main - mTTVOULM*, `Y=0x0F3C6`) & `0x0F3DE` (*TVO Upper Limit Secondary - mTTVOULMS*, `Y=0x0F3CE`) `[0, 1, 2, 28, 88, 104, 112, 128]` -> `0, 25, 50, 700, 2200, 2600, 2800, 3200 RPM` (reconciles `WO65181`)
3. **Static grid RPM promotions (`5` axes):**
   - `0x0E840` (`U8[FFFF85A8]` -> `Axis_RPM_x12p5`, `0..2800 RPM step 400`, paired branch with `0x0E848`)
   - `0x0E4CC` (`U8[FFFF85A9]` -> `Axis_RPM_x25_Static`, `0..5600 RPM step 800`)
   - `0x0F082` (`U8[FFFF85A9]` -> `Axis_RPM_x25_Static`, `0..6000 RPM step 400`)
   - `0x0E974` (`min(U16[FFFF85D6/85AE] >> 1, 255)` across `0x3BB16`, `0x3C03E`, `0x4130A` -> `Axis_RPM_x25_Static`, `0..6000 RPM step 400`)
   - `0x108B4` (`U8[FFFF85A9] << 8` -> `Axis_RPM_u16_shll8`, `0..6000 RPM step 400`)
