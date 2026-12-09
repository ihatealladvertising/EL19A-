# EL19A V19 Evidence — 12-Axis Target-Verified RPM Sweep (SH-2 Assembly Audit)

**Date:** 2026-12-09  
**Target ROM:** `VERSA f501.bin` (`1 MiB`, SH7058, big-endian, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)  
**Pinned LST:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip` -> `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`  
**Output Definition:** `CALIBRATIONS/EL19A_SH7058_tunable_v19.xml` + `CALIBRATIONS/EL19A_SH7058_tunable_v19_reader_source.json`

## 1. Scope & Boundary Discipline

This V19 release applies `12` target-verified RPM axis promotions (`7` ROM-stored axis vectors and `5` static grid axes) derived directly from Action C's `sub_3470C` / `sub_21FFC` RPM bank (`U8[FFFF85A4]=50 RPM/LSB`, `U8[FFFF85A9]=25 RPM/LSB`, `U8[FFFF85A8]=12.5 RPM/LSB`, `U16[FFFF85D6/FFFF85AE]=12.5 RPM/LSB`). Non-RPM/unproven axes remain strictly raw:

- `0x10E6A` (`0x5C552`) adds a dynamic term `r2` to `U8[FFFF85A9] << 8` before lookup and stays raw.
- `0x0FC90` (`0x111EA`, `0x969DE`) reads `U8[FFFF84BA]` (`FFFF84C1` mirror) and is deferred to open `WO90248`.
- `0x0AC62`/`0x0ACA2`/`0x0ACE2`/`0x0AD22` X-axes keep `WO90246` ROM-resident proof, and `0x0AC62` runtime X-axis `WO90247` (`IN_PROGRESS`) remains untouched.

## 2. Verified SH-2 Callsites (`12` Roots, `+12` Physical Axes)

1. **`U8[FFFF85A4]` (`50 RPM/LSB`, `Axis_RPM_x50`, `uint8`, `5` axes):**
   - `0x0A652` (*Idle Speed Correction Map 2*, `4x4`, `sub_22B44@0x4DB7C` callsite `0x4DB74`): `r5=0x0E2A1` (`Y Axis`, `[16, 24, 56, 64]`), `r7=U8[FFFF859C+0x08]=U8[FFFF85A4]`; `sub_22B44@0x22B4A..0x22B50` searches `r5` with `r7` -> `800, 1200, 2800, 3200 RPM`. (`X=0x0E0A2` is already `Axis_Load_Pct_x0p390625_U8_P`.)
   - `0x0AC12` (*Idle Speed Correction Map 1*, `4x4`, `sub_22B44@0x4B60E` callsite `0x4B606`): `r5=0x0E2A1` (`Y Axis`, `[16, 24, 56, 64]`), `r7=U8[FFFF859C+0x08]=U8[FFFF85A4]` -> `800, 1200, 2800, 3200 RPM`.
   - `0x0AB62` (*`[P] 4x4 UBYTE Lookup Surface (0x0AB62)`*, `sub_22B7C@0x6E6FE` callsite `0x6E6F4`): `r5=0x0F54E` (`Y Axis`, `[0, 44, 70, 80]`), `r7=U8[FFFF859C+0x08]=U8[FFFF85A4]`; `sub_22B7C@0x22B82..0x22B88` searches `r5` with `r7` -> `0, 2200, 3500, 4000 RPM`. (`X=0x0F552` stays raw `[0, 23, 40, 45]`.)
   - `0x0AB72` (*`[P] 4x4 UBYTE Lookup Surface (0x0AB72)`*, `sub_22B7C@0x6E6B8` callsite `0x6E6AE`): `r5=0x0F54E` (`Y Axis`, `[0, 44, 70, 80]`), `r7=U8[FFFF859C+0x08]=U8[FFFF85A4]` -> `0, 2200, 3500, 4000 RPM`. (`X=0x0F552` stays raw.)
   - `0x0F4C2` (*`RAW_0x0F4C2_2D_AXIS_uint8_8x1`*, `sub_22EFC@0x46538` callsite `0x4652A`): `r5=0x0F49E` (`Y Axis`, `[24, 40, 56, 64, 72, 80, 88, 104]`), `r6=U8[FFFF859C+0x08]=U8[FFFF85A4]` -> `1200, 2000, 2800, 3200, 3600, 4000, 4400, 5200 RPM`.
2. **`U8[FFFF85A9]` (`25 RPM/LSB`, `Axis_RPM_x25`, `uint8`, `2` axes):**
   - `0x0F3D6` (*`TVO Upper Limit Main - mTTVOULM`*, `sub_22EFC@0x65848` callsite `0x65840`): `r5=0x0F3C6` (`Y Axis`, `[0, 1, 2, 28, 88, 104, 112, 128]`), `r6=U8[FFFF859C+0x0D]=U8[FFFF85A9]` -> `0, 25, 50, 700, 2200, 2600, 2800, 3200 RPM` (reconciles `WO65181`).
   - `0x0F3DE` (*`TVO Upper Limit Secondary - mTTVOULMS`*, `sub_22EFC@0x68238` callsite `0x68230`): `r5=0x0F3CE` (`Y Axis`, `[0, 1, 2, 28, 88, 104, 112, 128]`), `r6=U8[FFFF859C+0x0D]=U8[FFFF85A9]` -> `0, 25, 50, 700, 2200, 2600, 2800, 3200 RPM` (reconciles `WO65181`).
3. **Static Grid RPM Promotions (`5` axes):**
   - `0x0E840` (*`RAW_0x0E840_2D_IMPL_uint8_8x1 [EL13A-DIFF]`*, `sub_22DF8@0x44268` callsite `0x44260`): Static Y `0..224 step 32` queried by `r5=U8[FFFF859C+0x0C]=U8[FFFF85A8]` (`12.5 RPM/LSB`, paired branch with `0x0E848`) -> `Axis_RPM_x12p5` (`0..2800 RPM step 400`).
   - `0x0E4CC` (`sub_22DF8@0x4F6F4` callsite `0x4F6EE`): Static Y `0..224 step 32` queried by `r5=U8[FFFF859C+0x0D]=U8[FFFF85A9]` (`25 RPM/LSB`) -> `Axis_RPM_x25_Static` (`0..5600 RPM step 800`).
   - `0x0F082` (`sub_22E10@0x4BE1C` callsite `0x4BE18`): Static Y `0..240 step 16` queried by `r5=U8[FFFF859C+0x0D]=U8[FFFF85A9]` (`25 RPM/LSB`) -> `Axis_RPM_x25_Static` (`0..6000 RPM step 400`).
   - `0x0E974` (`sub_22E10@0x3BB16`, `0x3C03E`, `0x4130A`): Static Y `0..240 step 16`; all three callsites read `min(U16[FFFF85D6/FFFF85AE] >> 1, 255)` (`FFFF85C4+0x12` at `0x3BB0A`/`0x3C032`, `FFFF859C+0x12` at `0x412FE`) where `U16[FFFF85D6]=U16[FFFF8596]>>6=12.5 RPM/LSB` (`shlr` -> `25 RPM/LSB`) -> `Axis_RPM_x25_Static` (`0..6000 RPM step 400`).
   - `0x108B4` (`sub_22E7C@0x5B5CE` callsite `0x5B5BE`): Static Y `0x0000..0xF000 step 0x1000` queried by `r5=U8[FFFF859C+0x0D]<<8=U8[FFFF85A9]<<8` -> `Axis_RPM_u16_shll8` (`0..6000 RPM step 400`).
