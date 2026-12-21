# WO90354 — EL19A DTC Monitor-to-Scalar & Signal/Actuator Endpoint Trace (V1)

**Target:** `VERSA f501.bin` (`8CMCKRN5`, 1,048,576 bytes, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`, MD5 `46991697c502052752a2cabcb84c9e27`)  
**Listing Identity:** `EL19A_NEXT6_16.lst (sha256:148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549)`  
**DTC Provider (`WO90353`):** 198 verified slots (`ROM_BYTE_VERIFIED`)  
**WO90352 Corpus Linkage:** `UNAVAILABLE_WO90352_OPEN` — WO90352 is currently OPEN and DTC_THRESHOLD_CORPUS_V1.json has not yet been built; no manual criteria numbers are attributed as ROM thresholds.  
**Non-Calibration Policy:** `RESEARCH_EVIDENCE_ONLY_DO_NOT_PROMOTE_TO_XML` (no ROM, calibration, or XML changes)  

---

## 1. Pilot & Multi-Monitor Summary

- **Endpoint rows emitted:** 26 across **7** monitor families (`CAM_CRANK_SYNCHRONIZATION, COOLANT_TEMP_PLAUSIBILITY, EVAP, FUEL_TRIM_CONTROL, IGNITION_MISFIRE, MAF_AIR_METERING, TRANSMISSION_SPEED_INPUT`)
- **Populations kept separate:** {"CROSS_MONITOR_SHARED": 9, "MONITOR_SPECIFIC_DIAGNOSTIC": 11, "NEGATIVE_CONTROL": 2, "POTENTIAL_GENERAL_ENGINE_CONTROL": 4}

### Key Pilot Revalidations & Corrections

1. **P0456 (slot 161, `sub_A4664` -> `sub_A6E1C(0xA1)` / `sub_71F74(0xA1)`):**
   - **Correction vs `WO65566`:** Live `VERSA f501.bin` read of `0x09266` via `0xA475A`/`0xA475E (mov.w @r6,r2)` is `0x00C8` (**200 U16_BE**), NOT `0x0000`. Consequently `0xA4770 tst r2,r2; bt 0xA480A` is **not taken** on `VERSA f501.bin`.
   - **Branch isolation (`0xA46A0–0xA4746`):** Decoded `0xA46F6 jsr sub_71F74` delay slot `0xA46F8 mov #40,r4` (`0x28` = **slot 40 `P0455`**), NOT `0xA1` (`161 = P0456`). Constant `0x09352` (`0x0006`) is therefore isolated to the `P0455` arm.
   - Verified P0456 path operands: `0x08AC5` (`0`), `0x08EFD` (`6`), `0x08607` (`50`), `0x08604` (`82`) -> `0xA4A5C sub_A6E1C(0xA1)`; and `0x0866B` (`50`), `0x0866A` (`110`), `0x0868C` (`50`), `0x0868B` (`150`), `0x08670` (`50`) -> `0xA4B42 sub_71F74(0xA1)`.

2. **P0101 (slot 132, `sub_7625E -> sub_76736 -> sub_762C6`):**
   - **Complete return-to-slot proof:** `0x7625E` calls `sub_76736`, `0x76262` moves `r0 -> r7`, `0x76268` calls `sub_762C6`, `0x762D0` moves `r7 -> r12`, `0x762F8` tests `r12`, and `0x76300` trips **`sub_71F74(0x84 = 132 = P0101)`** (sibling return args map to `0x86=134`, `0x85=133`, `0x87=135`).
   - Verified operands & readers: `0x08307` (`179`), `0x08308` (`80`), `0x08309` (`160`), `0x0914C` (`727`), option byte `0x08F69` (`0x1A`), plus split lookup `0x10AA4`/`0x10A84` via `sub_22E7C` (`0x767AE`/`0x7681C`, shared with normal `sub_3723C` @ `0x372A8`) and `0x0E4D4` via `sub_22DE0` (`0x7694A`).
   - **Negative control (`0x092CA`):** `U16_BE 2000` at `0x092CA` is referenced solely at `0x4858E` and `0x4870E` with zero path from `sub_76736`/`sub_762C6`.

---

## 2. Priority Destination Chains (MAF, Injector, Ignition)

| Path | Domain | Grade | DTC Roots | Normal Control Chain | Hardware / MMIO Endpoint | Unresolved Boundary |
|---|---|---|---|---|---|---|
| `DEST_MAF_01` | `MAF_INPUT_AND_AIRFLOW` | `MAF_SIGNAL_CONSUMER_VERIFIED` | P0101(slot 132: sub_76736 -> r0 -> sub_762C6 -> sub_71F74@0x76300) | sub_369F8 -> sub_36A26 -> sub_371AA -> sub_3723C | `Upstream sensor-to-control bus (no direct actuator MMIO)` | Exact physical g/s transfer equation for 0x0FEE0 vs 0x10AA4 remains unpromoted per WO90366 |
| `DEST_INJ_02` | `INJECTOR_FUEL_DELIVERY` | `INJECTOR_COMMAND_ENDPOINT_VERIFIED` | P0171(slot 152)/P0172(slot 151) sub_7C55C -> sub_7C9EC -> sub_71F74; O2 readers sub_5293C/sub_543CC | 0x4ACC0 coord -> sub_5425C(@0x4ACFA) + sub_4A912(@0x4AD16) -> sub_28400 -> sub_28794(@0x2860E) & sub_52B6E | `ATUII_DCNT8A_W..DCNT8D_W (FFFFF640..FFFFF646) + ATUII_DCNT8O_W (FFFFF65C) + ATUII_DSTR_W (FFFFF666)` | Upstream writer of FFFF119C+2*ch consumed by sub_4A912/sub_4A784/sub_4B498 remains unmapped per WO90366 |
| `DEST_IGN_03` | `IGNITION_COIL_COMMAND` | `IGNITION_COIL_COMMAND_ENDPOINT_VERIFIED` | P0300/P0301(slots 10/9: sub_79776/sub_5F5A8->FFFFF4AB) + P0335/P0340(slots 59/56: sub_84FB2..sub_8531E) | 0x467E0 coord -> sub_4410E(@0x46802) -> sub_470CC(@0x47288) -> sub_27720(@0x4717E) | `ATUII_GR5A_W(FFFFF4E2) / ATUII_GR5B_W(FFFFF4E4) / ATUII_GR11A_W(FFFFF5C2) / ATUII_GR11B_W(FFFFF5C4)` | Physical spark-degree scaling (raw vs x-64 degBTDC) of 0x09B2E/0x09C2E/0x09DAE remains unpromoted per WO90366 |

---

## 3. Shared-Helper Caller Convergence

| Helper | EA | Role | Total ROM Refs | Diagnostic Refs | Normal Control Refs | Unresolved Refs |
|---|---|---|---:|---:|---:|---:|
| `sub_22E7C` | `0x22E7C` | 2D UWORD BE split/range interpolator | 16 | 5 | 1 | 10 |
| `sub_22E10` | `0x22E10` | 16-pt UBYTE axis-0..15 interpolator | 57 | 8 | 2 | 47 |
| `sub_22DF8` | `0x22DF8` | 8-pt UBYTE interpolator | 76 | 14 | 15 | 47 |
| `sub_22DE0` | `0x22DE0` | 4-pt UBYTE interpolator | 6 | 1 | 3 | 2 |
| `sub_22C00` | `0x22C00` | 8x8 UBYTE 3D map lookup | 7 | 6 | 0 | 1 |
| `sub_21AC0` | `0x21AC0` | Shared fixed/signed clamp-scale arithmetic helper | 259 | 58 | 6 | 195 |
| `sub_71F74` | `0x71F74` | Primary DTC fault-trip slot writer (base FFFFA074 + 3*slot) | 249 | 249 | 0 | 0 |
| `sub_802BE` | `0x802BE` | DTC status byte-1 bitmask setter helper | 9 | 9 | 0 | 0 |
| `sub_80334` | `0x80334` | DTC status byte-1 bit7 clear / pass-reset helper | 29 | 29 | 0 | 0 |
| `sub_72A2A` | `0x72A2A` | DTC slot byte-2 readiness/bit0 RMW helper | 10 | 10 | 0 | 0 |
| `sub_A6E1C` | `0xA6E1C` | EVAP/multi-slot DTC group status clear helper | 22 | 22 | 0 | 0 |

---

## 4. Verified Endpoint Ledger Summary

| ID | Population | DTC (Slot) | ROM EA | Decoded | Evidence | Class |
|---|---|---|---|---:|---|---|
| `EP_P0456_0x9266` | `MONITOR_SPECIFIC_DIAGNOSTIC` | `P0456 (161)` | `0x09266` | `200` (`16-bit`) | `NUMERIC_CONSUMER_VERIFIED` | `enable/inhibit condition` |
| `EP_P0456_0x8AC5` | `MONITOR_SPECIFIC_DIAGNOSTIC` | `P0456 (161)` | `0x08AC5` | `0` (`8-bit`) | `NUMERIC_CONSUMER_VERIFIED` | `conversion coefficient` |
| `EP_P0456_0x8EFD` | `CROSS_MONITOR_SHARED` | `P0456 (161)` | `0x08EFD` | `6` (`8-bit`) | `NUMERIC_CONSUMER_VERIFIED` | `enable/inhibit condition` |
| `EP_P0456_0x8607` | `CROSS_MONITOR_SHARED` | `P0456 (161)` | `0x08607` | `50` (`8-bit`) | `NUMERIC_CONSUMER_VERIFIED` | `enable/inhibit condition` |
| `EP_P0456_0x8604` | `CROSS_MONITOR_SHARED` | `P0456 (161)` | `0x08604` | `82` (`8-bit`) | `NUMERIC_CONSUMER_VERIFIED` | `enable/inhibit condition` |
| `EP_P0456_0x866B` | `CROSS_MONITOR_SHARED` | `P0456 (161)` | `0x0866B` | `50` (`8-bit`) | `NUMERIC_CONSUMER_VERIFIED` | `enable/inhibit condition` |
| `EP_P0456_0x866A` | `CROSS_MONITOR_SHARED` | `P0456 (161)` | `0x0866A` | `110` (`8-bit`) | `NUMERIC_CONSUMER_VERIFIED` | `enable/inhibit condition` |
| `EP_P0456_0x868C` | `CROSS_MONITOR_SHARED` | `P0456 (161)` | `0x0868C` | `50` (`8-bit`) | `NUMERIC_CONSUMER_VERIFIED` | `enable/inhibit condition` |
| `EP_P0456_0x868B` | `CROSS_MONITOR_SHARED` | `P0456 (161)` | `0x0868B` | `150` (`8-bit`) | `NUMERIC_CONSUMER_VERIFIED` | `enable/inhibit condition` |
| `EP_P0456_0x8670` | `CROSS_MONITOR_SHARED` | `P0456 (161)` | `0x08670` | `50` (`8-bit`) | `NUMERIC_CONSUMER_VERIFIED` | `enable/inhibit condition` |
| `EP_P0455_ARM_0x9352` | `NEGATIVE_CONTROL` | `P0455 (40)` | `0x09352` | `1536` (`16-bit`) | `NUMERIC_CONSUMER_VERIFIED` | `threshold` |
| `EP_P0101_0x08307` | `MONITOR_SPECIFIC_DIAGNOSTIC` | `P0101 (132)` | `0x08307` | `179` (`8-bit`) | `NUMERIC_CONSUMER_VERIFIED` | `conversion coefficient` |
| `EP_P0101_0x08309` | `MONITOR_SPECIFIC_DIAGNOSTIC` | `P0101 (132)` | `0x08309` | `160` (`8-bit`) | `NUMERIC_CONSUMER_VERIFIED` | `enable/inhibit condition` |
| `EP_P0101_0x0914C` | `MONITOR_SPECIFIC_DIAGNOSTIC` | `P0101 (132)` | `0x0914C` | `727` (`16-bit`) | `NUMERIC_CONSUMER_VERIFIED` | `enable/inhibit condition` |
| `EP_P0101_0x08308` | `MONITOR_SPECIFIC_DIAGNOSTIC` | `P0101 (132)` | `0x08308` | `80` (`8-bit`) | `NUMERIC_CONSUMER_VERIFIED` | `threshold` |
| `EP_P0101_0x08F69` | `POTENTIAL_GENERAL_ENGINE_CONTROL` | `P0101 (132)` | `0x08F69` | `26` (`8-bit`) | `NUMERIC_CONSUMER_VERIFIED` | `enable/inhibit condition` |
| `EP_P0101_TABLE_0x10AA4` | `POTENTIAL_GENERAL_ENGINE_CONTROL` | `P0101 (132)` | `0x10AA4` | `1279` (`16x1 UWORD`) | `NUMERIC_CONSUMER_VERIFIED` | `conversion coefficient` |
| `EP_P0101_TABLE_0x0E4D4` | `POTENTIAL_GENERAL_ENGINE_CONTROL` | `P0101 (132)` | `0x0E4D4` | `255` (`4x1 UBYTE`) | `NUMERIC_CONSUMER_VERIFIED` | `conversion coefficient` |
| `EP_NEG_0x92CA_CTL` | `NEGATIVE_CONTROL` | `P0101 (132)` | `0x092CA` | `2000` (`16-bit`) | `NUMERIC_CONSUMER_VERIFIED` | `service-test-only` |
| `EP_P0125_0x08EE4` | `MONITOR_SPECIFIC_DIAGNOSTIC` | `P0125 (14)` | `0x08EE4` | `60` (`8-bit`) | `NUMERIC_CONSUMER_VERIFIED` | `threshold` |
| `EP_P0117_IMM_0x02` | `MONITOR_SPECIFIC_DIAGNOSTIC` | `P0117 (137)` | `-` | `2` (`8-bit`) | `NUMERIC_CONSUMER_VERIFIED` | `threshold` |
| `EP_P0118_IMM_0xF2` | `MONITOR_SPECIFIC_DIAGNOSTIC` | `P0118 (138)` | `-` | `242` (`8-bit`) | `NUMERIC_CONSUMER_VERIFIED` | `threshold` |
| `EP_P0171_0x08DF6` | `CROSS_MONITOR_SHARED` | `P0171 (152)` | `0x08DF6` | `30` (`8-bit`) | `NUMERIC_CONSUMER_VERIFIED` | `threshold` |
| `EP_P0300_IMM_0x0A` | `MONITOR_SPECIFIC_DIAGNOSTIC` | `P0300 (10)` | `-` | `10` (`8-bit`) | `CALLSITE_ARGUMENT_VERIFIED` | `status mask` |
| `EP_P0340_0x08F1D` | `MONITOR_SPECIFIC_DIAGNOSTIC` | `P0340 (56)` | `0x08F1D` | `131` (`8-bit`) | `NUMERIC_CONSUMER_VERIFIED` | `threshold` |
| `EP_P1715_0x09296_ANCHOR` | `POTENTIAL_GENERAL_ENGINE_CONTROL` | `P1715 (90)` | `0x09296` | `600` (`16-bit`) | `ROM_BYTE_VERIFIED` | `threshold` |
