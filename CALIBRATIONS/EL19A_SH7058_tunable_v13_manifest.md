# EL19A SH7058 Tunable V13 — Dec-5-Shift Practical Tunable Restoration & OBD/Sink-Verified Scalars

**Build status:** XML, EXPORTER, AND GLOBAL REGISTRY VALIDATED  
**Policy profile:** `dec5-shift` (`CONTROL/DEFINITION_PROGRESS_POLICY.md` §9 & §9.5; conservative target-proof track `EL19A_release1_conservative_v17.xml` unchanged)  
**Date:** 2026-12-07  
**Target:** Nissan Versa EL19A / MR18DE / SH7058 / FID `8CMCKRN5` / 1 MiB / big-endian  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Source and output identity

- Source XML: `CALIBRATIONS/EL19A_SH7058_tunable_v12.xml`
- Source manifests: `CALIBRATIONS/EL19A_SH7058_tunable_v12_manifest.md/.json`
- Output XML: `CALIBRATIONS/EL19A_SH7058_tunable_v13.xml`, SHA-256 `95c7c20de2e0309e1ae6f29317756a63acac6512717b02edee82dee6d4a70070`
- Output manifests: `CALIBRATIONS/EL19A_SH7058_tunable_v13_manifest.md/.json`
- Supporting WOs/Evidence: `CONTROL/WO90094.md` (CLOSED), `CONTROL/WO90228.md` (Checkpoint V8), `EVIDENCE/EL19A_V8_IGNITION_P_DEGREE_PROMOTION_V1.md`, `CONTROL/DEFINITION_PROGRESS_POLICY.md` §§9–9.5

## Inventory and delta

| Measure | V12 | V13 |
|---|---:|---:|
| Top-level roots | 346 | 349 |
| Child axes | 364 | 364 |
| Inline scaling elements | 710 | 713 |
| Raw-scaled roots | 328 | 327 |
| Non-raw roots | 18 | 22 |

Additive changes from V12:
1. **Restored `[P]` / `[SH7058-CONSENSUS]` Ignition Degrees display (`DEC5-SHIFT` §9.5):**
   - `0x09B2E`, `0x09C2E`, `0x09DAE` restored from `Raw_UBYTE` to `[P] Ignition Degrees Candidate Family (9B2E/9C2E/9DAE; bit7 unresolved)` (`category="Ignition Timing//Ignition Degrees Candidate (SH7058 Consensus; Provisional)"`, scaling `P_Ign_Degrees_RawMinus64_Bit7Preserving`, `expression="x-64"`, `to_byte="x+64"`, `units="deg (P; bit7 retained)"`).
   - Preserves `is_target_proof=false`, V6/Juke A2L (`COMP_0245`) + `CF48D` consensus provenance (`EVIDENCE/EL19A_V8_IGNITION_P_DEGREE_PROMOTION_V1.md`), and the explicit `WO90063` / `sub_4410E` caveat (intermediate selector/correction staging; bit 7 unresolved and retained bijectively; OBD PID `0x0E` `U8[FFFF85CB]` <- `U8[FFFF1992]` at `0x470CE..0x4716C` has no proven link from `sub_4410E`).
2. **Upgraded `0x0A552` Y Axis (`0x0E291`) to target-verified `Axis_RPM_x50` (`[400..6400] RPM`):**
   - Upgraded from `Raw Query Coordinate ×4` (`Axis_Raw_Query_x4`) to `Engine Speed (RPM) [SH7058-TARGET]` (`Axis_RPM_x50`).
   - Target proof: OBD PID `0x0C` (`0xB905E..0xB906C`) computes `U16[FFFF85DA] × 50` in SAE `0.25 RPM/LSB` (`12.5 RPM/LSB`), and `0x2918C` passes `U16[FFFF85DA]` (`0xFFFF85C4+0x16`) into `sub_22C78 -> sub_2344C`, where `0x23452` executes `shll2 r1` (`×4` -> `50 RPM/LSB`) on the `0x0E291` breakpoint bytes.
3. **Added 3 newly target-verified 1D scalars:**
   - `0x08438` (`uint8`, `0x5C = 92`): `MAF Flow Rate Multiplier Scalar (PID 0x10 / U16[FFFF84A8]) [SH7058-TARGET]` (`Raw_UBYTE`, `Airflow//Main`) — multiplied against `U16[FFFF84A8]` in CAN PID `0x10` (`0xB918E..0xB91B2`), K-line PID `0x10` (`0x32304..0x32324`), and `0x730A0..0x730B2`.
   - `0x08570` (`uint8`, `0xFF = 255` -> `510 km/h` disabled): `Vehicle Speed Threshold Scalar (2 km/h/LSB; U8[FFFF8531]) [SH7058-TARGET]` (`VSS_kmh_x2`, `units="km/h"`, `x*2`, `Speed & RPM Limiters//Vehicle Speed Thresholds`) — PID `0x0D` (`0xB90AA..0xB90DE`) proves `U8[FFFF8591]` (and snapshot `U8[FFFF8531]` via `0x20EF0`) = `2 km/h/LSB`; compared at `0x48894` & `0x5A394` to latch `FFFF1D80.bit6`/`FFFF1D82.bit6`.
   - `0x08B98` (`uint8`, `0x29 = 41`): `Injector-Cut Routine Control Scalar [SH7058-TARGET]` (`Raw_UBYTE`, `Fuel Delivery//Fuel Cut//Control Thresholds`) — read at `0x34BD4` immediately above `0x34BFC` (which reads hardware ATU injector-cut bitmask `U8[FFFF1C70] <- 0x47C5C -> sub_28794 DCNT8x`), plus `0x48D4E` & `0x5A590`.

## Validation (2026-12-07)

- `xml-audit` on `CALIBRATIONS/EL19A_SH7058_tunable_v13.xml` against pinned `VERSA f501.bin` (`bfe037e8...64fd6a`) and `EL19A_SH7058_tunable_v8_reader_source.json`: **349 tables, 364 axes, errors=0, swapped=0, warnings=153, unavailable=0, valid=True**.
- Preserved all 346 V12 roots intact; no ROM, LST, A2L, or immutable baseline XML files modified.
