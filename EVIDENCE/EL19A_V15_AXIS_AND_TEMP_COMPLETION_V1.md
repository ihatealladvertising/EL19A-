# EL19A V15 Axis Orientation Reconciliation & Physical-Domain Completion Evidence

**Date:** 2026-12-08  
**Target ROM:** `VERSA f501.bin` (`EL19A` / `MR18DE` / `SH705822N` / FID `8CMCKRN5` / 1,048,576 bytes / big-endian / SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)  
**Policy:** `CONTROL/DEFINITION_PROGRESS_POLICY.md` (`dec5-shift`)  
**Outputs:** `CALIBRATIONS/EL19A_SH7058_tunable_v15.xml`, `CALIBRATIONS/EL19A_SH7058_tunable_v15_reader_source.json`

## 1. SH-2 Lookup Helper Register Convention

Direct inspection of `VERSA f501.bin` lookup helpers establishes one uniform 3D map convention:
- `r4`: 3D table payload descriptor / base pointer (`table` in ROM; row-major `row * col_count + col`)
- **`r5`**: **Y Axis (Row index / slow outer stride)**
- **`r6`**: **X Axis (Col index / fast inner stride)**

Verified across `sub_22AB8`, `sub_22B44`, `sub_22C00`, `sub_22C38`, `sub_22CF8`, `sub_22D30`, `sub_22DA8`, `sub_23078`, `sub_230B0`, and `sub_2344C`. Specifically, `sub_2344C` wraps `sub_22C38` and shifts each `r5` (Y-axis) `uint8` breakpoint left by 2 bits (`shll2 r1`), converting `50 RPM/LSB` axis bytes (`0x08..0x80` = `400..6400 RPM`) to the `12.5 RPM/LSB` query register `U16[0xFFFF85DA]`.

## 2. Swapped 3D Maps Reconciled (12 Maps + `0x0C0D6` Labels)

Although `v8_reader_source.json` recorded `"X(col)=R6 and Y(row)=R5"` in `inherited_helper_convention`, 12 legacy V2-crosswalk 3D entries had `X` bound to `r5` and `Y` bound to `r6`. All 12 are fixed in `EL19A_SH7058_tunable_v15_reader_source.json` and `EL19A_SH7058_tunable_v15.xml`:

| Table | Callsite | Helper | X Axis (`r6`, Cols) | Y Axis (`r5`, Rows) | V15 Action |
|---|---|---|---|---|---|
| `0x0A342` | `0x37BF8` | `sub_2344C` | `0x0DFFA` (`U8[FFFF857A]`) | `0x0DFF2` (`U16[FFFF85DA]`, `x50 RPM`) | Swapped X/Y + promoted Y to `Axis_RPM_x50` |
| `0x0B756` | `0xA8C84` | `sub_22C38` | `0x0FD3C` (`U16[FFFF8494]`) | `0x0FCFC` (`U16[FFFF85B2]`, `x12.5 RPM`) | Swapped X/Y |
| `0x0B956` | `0xA923A` | `sub_22C38` | `0x0FDAC` (`U16[FFFF85B2]`, `x12.5 RPM`) | `0x10994` (`U16[FFFF8494]`) | Swapped X/Y |
| `0x0C3D6` | `0x6F6DC` | `sub_22C38` | `0x0FE10` | `0x0FE20` (`r5 = r6 + 16`; `U16[FFFF84EA]`) | Swapped X/Y (`xml-audit` matches twin `0x11944`) |
| `0x0C756` | `0xA7DC0` | `sub_22C38` | `0x0FCDC` | `0x0FCBC` | Swapped X/Y |
| `0x0C956` | `0xA7C32` | `sub_22C38` | `0x0FCDC` | `0x0FCBC` | Swapped X/Y |
| `0x0D456` | `0x99DF8` | `sub_22C38` | `0x1133A` | `0x0F6F2` | Swapped X/Y |
| `0x0D656` | `0x99FA0` | `sub_22C38` | `0x1133A` | `0x0F6F2` | Swapped X/Y |
| `0x119C4` | `0x45DA8` | `sub_22C38` | `0x129AE` | `0x1298E` | Swapped X/Y |
| `0x11BC4` | `0x45DC0` | `sub_22C38` | `0x129AE` | `0x1298E` | Swapped X/Y |
| `0x121C4` | `0x434BE` | `sub_22C38` | `0x12E18` | `0x128DE` | Swapped X/Y |
| `0x123C4` | `0x43518` | `sub_22C38` | `0x12E18` | `0x128DE` | Swapped X/Y |

In addition, `0x0C0D6` already had correct XML `type="X Axis"` (`0x0FBF0`) and `type="Y Axis"` (`0x0FB02`) attributes, but inverted `name=` strings (`"X Axis Raw @ 0x0FB02"` / `"Y Axis Raw @ 0x0FBF0"`); both labels are corrected in V15.

## 3. Target-Verified 3D & 2D Physical Axis Promotions

### 3.1 RPM Axes
- `0x0A342` (`Y=0x0DFF2`, `8` UBYTE `[8, 16, 24, 40, 56, 80, 104, 128]`): `@0x37BF8` loads `U16[0xFFFF85DA]` and calls `sub_2344C` (`shll2 r1`) -> `400..6400 RPM` (`Axis_RPM_x50`).
- `0x10984` (`Y=0x0FBC8`, `8` UWORD `[0, 32, ..., 480]`): reads `U16[0xFFFF85DA]` -> `0..6000 RPM` (`Axis_RPM_x12p5`).
- `0x14EE2` (`Y=0x14EDA`, `8` UBYTE `[0, 16, ..., 240]`): shifts `U16[0xFFFF85B2] >> 1` (`12.5 * 2 = 25 RPM/LSB`) -> `0..6000 RPM` (`Axis_RPM_x25`).

### 3.2 Engine Load Axes (`U8[0xFFFF849A]`)
- `0x0AB22` (`X=0x0E022`, `8` UBYTE) & `0x0E634` (8-pt Static Y `0..224`): direct query against `U8[0xFFFF849A]` (`0.78125 %/count`, `x*200/256` mirror of `U8[0xFFFF84A4]`) -> `Axis_Load_Pct_0p78125` (`uint8`) / `Axis_Load_Pct_0p78125_Static` (`uint16`).
- `0x0A652` (`@0x4DAD4`), `0x0AC12` (`@0x4B5E2`), `0x0E828`: compute `min(255, U8[0xFFFF849A] << 1)` (`0.390625 %/count`, `x*100/256`; on `0x0E0A2` = `[0x40, 0x66, 0x99, 0xCD]` = `25.0%, 39.8%, 59.8%, 80.1%`) -> `Axis_Load_Pct_x0p390625_U8_P` (`uint8` on `0x0E0A2`) and `Axis_Load_Pct_x0p390625_P` (`uint16` static grid on `0x0E828`).

### 3.3 Vehicle Speed Axes (`U8[0xFFFF8531]`, `2 km/h/LSB`)
- `0x0EA4C`, `0x0EA54`, `0x0F0B2`, `0x0F256`: 8-point `sub_22DF8` implicit grid (`0..224 step 32`) queried with `U8[0xFFFF8531] << 2` (`2 / 4 = 0.5 km/h per grid count`, spanning `0..112 km/h`) -> `Axis_VSS_Kmh_x0p5`.

### 3.4 `AN27` ECT Coolant Temperature Axes (`-40 + 0.625*q °C`)
Proved in V14 via `0x28B20 -> AN27 -> U16[0xFFFF17B4]>>2 -> U8[0xFFFF8588]` -> `0x0F406` -> PID `0x05`, with `U8[0xFFFF84B8]` and `U8[0xFFFF84BF]` carrying `AN27` snapshot/raw counts:
- **Direct 8-point `AN27` (`0..224` -> `-40..+100 °C`):** `0x0E590`, `0x0E7D8`, `0x0E7E0`, `0x0E898`, `0x0E984`, `0x0EA2C`, `0x0ED64` (strict fuel-cut coolant threshold, `[SH7058-TARGET]`), `0x0EDF0`, `0x0EE68`, `0x0EFFC`, `0x0F01C`, `0x0F0FE`, `0x0F33E`, `0x0F426` (fuel-cut prohibition threshold, `[SH7058-TARGET]`), `0x0F48E` -> `Axis_Temp_C_from_AN27_ECT_x0p625_minus40`; plus domain refinement from `_P` on `0x0A412` and `0x0A8A2`.
- **Zoomed 8-point `AN27` (`0x0EA90`):** `(U8[0xFFFF84B8] - 192) << 2` -> `0.625 / 4 = 0.15625 °C/count`, offset `+80 °C` (`0..224 -> +80.0..+115.0 °C`) -> `Axis_Temp_C_from_AN27_ECT_x0p15625_plus80`.
- **16-point shifted `AN27 << 8` (`U16` grids `0x0000..0xF000 step 0x1000`):** `0x100BE`, `0x10FEA`, `0x12A0E` -> `Axis_Temp_C_from_AN27_ECT_u16_shll8` (`x*0.00244140625 - 40` °C).

### 3.5 `AN31` NTC2 & Unpromoted Guardrails
- `0x0E924` & `0x0E954` query `U8[0xFFFF8521]` (`AN31` second NTC channel; distinct non-flat step payloads `[0x80..0x9E]` and `[0xFF..0xFF]` step vs threshold) -> `Axis_Temp_C_from_AN31_NTC2_x0p625_minus40_P`.
- `0x10FFA` (`@0xA8A36`) receives a conditional clamped computed expression, not direct `AN27`; left `Raw_UWORD`. `0x1037C` and `0x0E46C` are flat `[CONST]` tables; kept quarantined.
- Raw coordinate captions updated with exact callsite RAM registers for `0x0E9EC` (`U8[FFFF851E]`), `0x0E9FC`/`0x100DE`/`0x12A2E` (`U8[FFFF85A9] << 8`, timer-derived `min(U16[FFFF8596]>>7, 255)`), and `0x0E9C4` (`U16[FFFFA338] >> 8`).
