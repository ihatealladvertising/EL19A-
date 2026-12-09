# EL19A V18 Evidence — Actions A–C Target Lineage Closures & 22-Axis Consolidation

**Date:** 2026-12-09  
**Target ROM:** `VERSA f501.bin` (`1 MiB`, SH7058, big-endian, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)  
**Pinned LST:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip` -> `..._16_ALL_PENDING_ANNOTATIONS(1).lst`  
**Output Definition:** `CALIBRATIONS/EL19A_SH7058_tunable_v18.xml` + `CALIBRATIONS/EL19A_SH7058_tunable_v18_reader_source.json`

## 1. Action C — Complete `sub_3470C` / `sub_20DCE` Engine Speed & Load Lineage

Direct SH-2 disassembly on `VERSA f501.bin` establishes the exact arithmetic and snapshot mirrors from crank-period RPM `U16[FFFF8596]` (`0.1953125 RPM/LSB`; proven by OBD PID `0x0C` at `0xB905E..0xB906C` evaluating `U16[FFFF85DA] * 50` in `0.25 RPM/LSB`, where `U16[FFFF85DA] = U16[FFFF8596] >> 6 = 12.5 RPM/LSB`):

1. **`U16[FFFF85CE]` (`sub_3470C@0x3472C`, `GBR = 0xFFFF8594`):** `U16[FFFF8596] >> 3` = `1.5625 RPM/LSB`.
2. **`U8[FFFF85D0]` -> `U8[FFFF85A8]` (`sub_34680@0x34680..0x346CA` -> `sub_21FFC@0x20F08`):** `min(U16[FFFF85CE] >> 3, 255) = min(U16[FFFF8596] >> 6, 255)` = **`12.5 RPM/LSB`** (`0..3187.5 RPM`). This corrects the historical `PROJECT_STATE.md` statement equating `FFFF85A8` to `>> 7` (`25 RPM/LSB`).
3. **`U8[FFFF85D1]` -> `U8[FFFF85A9]` (`sub_346E0@0x346E0..0x346F8` -> `sub_21FFC@0x20F08`):** `min(U16[FFFF85CE] >> 4, 255) = min(U16[FFFF8596] >> 7, 255)` = **`25 RPM/LSB`** (`0..6375 RPM`).
4. **`U8[FFFF85CC]` -> `U8[FFFF85A4]` (`0x34780..0x34798` `mov.b r0, @(0x38, gbr)` -> `sub_21FFC@0x20F08`):** `min(U16[FFFF85CE] >> 5, 255) = min(U16[FFFF8596] >> 8, 255)` = **`50 RPM/LSB`** (`0..12,750 RPM`), unconditionally written on every `sub_3470C` pass. (`WO90245` missed `0x34798` because it relied on literal `FFFF85CC` searches rather than `GBR = 0xFFFF8594` + `0x38`.)
5. **`sub_20DCE` Load/Flow Mirrors (`0x20E1E..0x20E38`):** Copies `U16[FFFF8494] -> U16[FFFF8498]`, `U16[FFFF8496] -> U16[FFFF8494]` (`sub_292B2` writes `U16[FFFF8496]`), and `FFFF84A4` (10 bytes) -> `FFFF849A` (`U16[FFFF84A8] -> U16[FFFF849E]`).

## 2. Action A (`WO90233`) — MAF / PID `0x10` / PID `0x04` & Fueling Boundaries

- **CAN PID `0x10` MAF (`0.01 g/s`) Closed (`0xB918E..0xB91B8`):** Directly evaluates `(U16[FFFF84A8] * U8[0x08438]) >> 8` (where `U8[0x08438]` is the target MAF multiplier scalar and `U16[FFFF84A8]` mirrors into `U16[FFFF849E]`).
- **CAN PID `0x04` Calculated Engine Load (`0x75C3A`, `0xB8EE4`):** Evaluates `0x1033C(U8[FFFF85A9] << 8)` against `U16[FFFF8494]` (`U16[FFFF8496]` snapshot via `0x20E34`), confirming `0x1033C` Y-grid `0x0000..0xF000` is `0..6000 RPM` (`25 RPM / 256` per U16 count).
- **Reciprocal Pair `0x0F712` / `0x10F8A` (`sub_22FAC`):** Evaluated along `0x37390 -> FFFF993C -> 0x38B4A -> U16[FFFF9992]`.
- **Open Computed-Pointer Boundary:** No direct/indexed/callback-slot-62 writer to `FFFF119C..11A3` is established; computed-pointer/remaining callback dispatch remains the explicit `WO90233` open boundary.

## 3. Action B (`WO90234`) — Spark Path Terminal Timing & Reader Source Synchronization

- **Terminal Spark Path (`sub_470CC`, `sub_27720`, `0x27AC6`):** Maps `0x09B2E`/`0x09C2E`/`0x09DAE` (`-> FFFF1D13`) and `0x0A0E2`/`0x0A272` (`-> FFFF1D3B` via `sub_44054`/`sub_4410E`) flow into `0x44E8A`/`0x59F46` (`-0x40` bias -> `FFFF14BC`/`FFFF1D36`), feeding terminal `sub_470CC` (writing OBD PID `0x0E` `U8[FFFF85CB]` and reading `U8[FFFF841D]`) and `sub_27720` (`0x4718C..0x471C8 -> 0x27AC6` `service_ATU11_timer_compare_and_state` driving `ATUII TCNT11`).
- **Four `8x8` UWORDs (`0x0B422`/`0x0B4A2`/`0x0B522`/`0x0B5A2` at `0x96C10..0x96C7E`):** Added complete `axis2_address: "0x0FEA0"` and `axis_order: ["0x0FD9C", "0x0FEA0"]` in `CALIBRATIONS/EL19A_SH7058_tunable_v18_reader_source.json`.

## 4. V18 XML Consolidation Summary (`24` Roots, `+22` Physical Axes)

- **11 `Axis_RPM_x50` (`U8[FFFF85A4]`):** `0x0A0E2` (`0x0E006`), `0x0A452` (`0x0F57E`), `0x0AC62`/`0x0ACA2`/`0x0ACE2`/`0x0AD22` (`0x0F22E`, incorporating `WO90246` ROM-resident proof on `0x0F226`/`0x0F22E`), `0x0ADF2` (`0x0F4CA` linked from static), `0x0AFF2` (`0x0E5CC`, with `X=0x0E5C8` renamed to eliminate `duplicate_axis_name`), and `0x0B012`/`0x0B112`/`0x0B212` (`0x0E0BE`).
- **9 Static RPM Grid Axes (`uint16`):** `Axis_RPM_x25_Static` (`0x0A0F2`, `0x0E424`), `Axis_RPM_x25_plus400_Static` (`0x0E9FC`, `0x0ECEE` reclassified as `[P] Engine-Speed-Indexed Zone Threshold Curve`), `Axis_RPM_u16_shll8` (`0x100DE`, `0x1033C`, `0x12A2E`), and `Axis_RPM_x12p5` (`0x0E848`, `0x0E858`).
- **2 Static AN27 ECT Axes:** `Axis_Temp_C_from_AN27_ECT_x0p625_minus40` (`0x0EDA0`, `0x0F10E`).
- **Audit Cleanups:** Linked `0x0ADF2` (`0x0F4CA`/`0x0F4AE`) and `0x10BC8` (`0x10BD8`), and moved `0x0F0B2` (with `WO90228` V22 lower-side polarity caveat) + all audited static-grid entries into `static_grid_observations` in `_v18_reader_source.json` -> `errors=0`, `swapped=0`, `unresolved=0`, `duplicate_axis_name=0`, `consistent=139`, `valid=True`.
