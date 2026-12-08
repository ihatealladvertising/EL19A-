# EL19A SH7058 Tunable V14 — Hard Rev Limiter, Ignition PID-0E/ATU Corrections, AN27 ECT & Fueling Shaping

**Build status:** XML, EXPORTER, AND GLOBAL REGISTRY VALIDATED  
**Policy profile:** `dec5-shift` (`CONTROL/DEFINITION_PROGRESS_POLICY.md` §9 & §9.5; conservative target-proof track `EL19A_release1_conservative_v17.xml` unchanged)  
**Date:** 2026-12-07  
**Target:** Nissan Versa EL19A / MR18DE / SH7058 / FID `8CMCKRN5` / 1 MiB / big-endian  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Source and output identity

- Source XML: `CALIBRATIONS/EL19A_SH7058_tunable_v13.xml`
- Source manifests: `CALIBRATIONS/EL19A_SH7058_tunable_v13_manifest.md/.json`
- Output XML: `CALIBRATIONS/EL19A_SH7058_tunable_v14.xml`, SHA-256 `86f9670d6f716050ab5a96eab66c3bf84ad31910660bda40dcf5e020a1960a3b`
- Output manifests: `CALIBRATIONS/EL19A_SH7058_tunable_v14_manifest.md/.json`
- Supporting WOs/Evidence: `CONTROL/WO90228.md` (Checkpoint V14, `IN_PROGRESS`), `EVIDENCE/EL19A_WO90228_REV_LIMIT_IGNITION_FUEL_V14.md`

## Inventory and delta

| Measure | V13 | V14 |
|---|---:|---:|
| Top-level roots | 349 | 356 |
| Child axes | 364 | 365 |
| Inline scaling elements | 713 | 721 |
| Raw-scaled roots | 327 | 330 |
| Non-raw roots | 22 | 26 |

Additive updates and corrections from V13:
1. **Closed Hard Rev Limiter -> Hardware `DCNT8A..D` Injector Cut (`[SH7058-TARGET]`):**
   - Added `0x095D6` (`6,550.0 RPM` entry), `0x095DE` (`6,250.0 RPM` recovery), alternate gate thresholds `0x095DC`/`0x095E4` (`0xFFFE`), and delay `0x08E1E` (`0x00`) under `Speed & RPM Limiters//Rev Limiters` using `RPM_x12_5` (`x*12.5` RPM), backed by `sub_48024 -> sub_47B54 -> sub_48876 (0x0F) -> U8[FFFF1C70] -> sub_4A912 -> U8[FFFF100E] -> sub_4A876 -> sub_28794 DCNT8A..D`.
2. **Corrected Ignition Timing & V13 ETC Mis-Filings + Added Ceiling `0x086F1`:**
   - Moved `0x08435` (`0x16`), `0x08E5B` (`0x0A`), and `0x08A9B` (`0xB4`) out of `Electronic Throttle Control//Main` into `Ignition Timing//Advance & Output Limits`, and added `0x086F1` (`0x58`) in the same category, proving all four plus `0x0841D` via `sub_470CC` (OBD PID `0x0E` `U8[FFFF85CB]`) and `sub_27720` (`ATUII 0xFFFFF5C0`).
3. **Resolved `AN27` ECT, IAT `PID 0x0F`, `0x0F406`, and `PID 0x04` Load Curve `0x1033C`:**
   - Upgraded `0x0F406` to `[SH7058-TARGET]` (`NTC Temperature Linearization Curve (ECT AN27 & IAT PID 0x0F; x-50 degC)`) after proving `AN27` -> `0x0F406` `- 10` -> `U8[FFFF349E]` -> `0x21248` -> `U8[FFFF3442]` (CAN PID `0x05` ECT) and `U16[FFFF17B0]` -> `0x0F406` `- 10` -> `U8[FFFF99A4]` (PID `0x0F` IAT).
   - Upgraded `0x1033C` (`16x1` UWORD) to `Calculated Engine Load (PID 0x04) Normalization Curve vs RPM Proxy [SH7058-TARGET] (0x1033C)` (`Engine Control//Load & OBD Scaling`).
4. **Added Fueling Pulsewidth Piecewise Shaping Vector `0x093DA` & Fixed V9 `0x08B98` Erratum:**
   - Added `0x093DA` (`4x1` UWORD, `Fuel Delivery//Pulsewidth Shaping`) used by `sub_543CC` (`sub_4A784 -> U16[FFFF1276+2*ch] -> sub_4A876 -> sub_28794`).
   - Withdrew V13's unsupported `"Injector-Cut Routine Control Scalar [SH7058-TARGET]"` title/category on `0x08B98` per `WO90228` Checkpoint V9, reclassifying it under `Unassigned//Scalars`.

## Validation (2026-12-07)

- `xml-audit` on `CALIBRATIONS/EL19A_SH7058_tunable_v14.xml` against pinned `VERSA f501.bin` (`bfe037e8...64fd6a`) and `EL19A_SH7058_tunable_v8_reader_source.json`: **356 tables, 365 axes, errors=0, swapped=0, warnings=159, unavailable=0, valid=True**.
- Preserved all 349 V13 roots (updating 7 in place, removing 0, adding 7); no ROM, LST, A2L, or immutable baseline XML files modified.
