# WO90228 V19 — 0x0F0B2 Vehicle-Speed-Indexed Engine-Speed Threshold

**Date:** 2026-12-08  
**Work order:** WO90228 (IN_PROGRESS; bounded evidence checkpoint)  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## Executive result

Target ROM code uses the eight-entry UBYTE table at `0x0F0B2` to derive an engine-speed threshold from vehicle speed. The result is doubled into U16 engine-speed-register counts and compared against `U16[FFFF85B2]`. The arithmetic supports a direct provisional display conversion of **25 RPM per stored UBYTE count**.

The routine sets or clears `FFFF1E12.bit3` under `GBR=FFFF1D98`, with ROM-word offset `0x973E` applied to measured RPM while that bit is inactive. This is a target-backed speed-indexed RPM-threshold/state path. This checkpoint does **not** establish that the state bit ultimately commands injector suppression, ignition cut, throttle intervention, or a physical road-speed-limiter actuator.

The old V15 M4R-only quarantine label is therefore no longer the most informative working representation. V16 promotes the root to a clearly provisional, target-backed threshold candidate while retaining the actuator caveat and the existing VSS axis.

## 1. Exact target query and cell arithmetic

Pinned listing sequence in `sub_49558`:

| PC | Operation | Result |
|---|---|---|
| `0x495F6` | Load `U8[FFFF84D4+0x5D]` | `U8[FFFF8531]` (VSS query byte) |
| `0x49600–0x49604` | Clamp query byte | `0..63` |
| `0x49606–0x49608` | `r5 = query << 2` | `0..252` in 0.5-km/h axis coordinates |
| `0x4960A–0x4960E` | Call `sub_22DF8(0x0F0B2, query)` | UBYTE lookup result |
| `0x49618` | `shll r2` | UBYTE result multiplied by 2 |
| `0x4961A` | Store at base `FFFF1054` + `0x41E` | `U16[FFFF1472]` |

The target engine-speed source is loaded at `0x4961C` from `U16[FFFF859C+0x16] = U16[FFFF85B2]`. V14's target proof establishes that this register is the snapshot copy of CAN OBD PID 0x0C at 12.5 RPM/LSB.

Thus:

`threshold_register_counts = table_byte × 2`

`threshold_RPM = table_byte × 2 × 12.5 = table_byte × 25`

This is the target cell conversion, not a donor-scale inference.

## 2. VSS axis consistency

V15 already promotes the static breakpoints to `Axis_VSS_Kmh_x0p5`:

`[0, 32, 64, 96, 128, 160, 192, 224]` → `[0, 16, 32, 48, 64, 80, 96, 112] km/h`.

The query is `U8[FFFF8531]` at 2 km/h/count and is multiplied by four before lookup. This produces the same `0.5 km/h` coordinate grid. V16 leaves this axis, its storage representation, and all eight breakpoint values unchanged.

## 3. Entry/recovery state behavior

At `0x49620`, the routine reads `U8[FFFF1D98+0x7A] = U8[FFFF1E12]`, tests bit 3, then compares the threshold in `U16[FFFF1472]` with measured engine speed `U16[FFFF85B2]`.

- If state bit 3 is **inactive**, the routine also adds ROM word `0x973E` to the measured-RPM value before comparison.
- If state bit 3 is **active**, the offset is not added.
- At `0x49636–0x4963E`, the comparison result controls setting or clearing bit 3 at `FFFF1E12`.

This is an entry/recovery distinction in the threshold state. The exact downstream physical consequence of that internal state is not established in this bounded trace. Other code references to GBR offset `+0x7A` use different GBR bases (including `FFFF8E54`, `FFFF9424`, and `FFFFA074`) and must not be conflated with `FFFF1E12`.

## 4. Caller and actuator boundary

`sub_49558` is called at `0x47BB4` within `sub_47B54`, the wider engine-control dispatch routine. The caller continues to combine several other routine results and processes other cylinder-control/cut requests. This establishes engine-control service context, but it does not by itself prove that `FFFF1E12.bit3` feeds the injector-cut mask.

The listing review did not establish a terminal physical cut/actuator path from `FFFF1E12.bit3`. Do not claim a proven road-speed limiter, injector suppression, DCNT8x cut, ignition cut, or throttle intervention.

The strongest defensible definition presentation is a **[P] vehicle-speed-indexed engine-speed threshold candidate**, scaled to RPM and explicitly caveated.

## 5. Definition increment

V16 updates only root `0x0F0B2`:
- Removes the obsolete M4R-only quarantine caption `Ctp_raw_p_d_fac`.
- Adds the provisional target-backed category `Engine Control//Speed-Indexed RPM Thresholds (Provisional)`.
- Applies reversible `P_Engine_RPM_Threshold_x25`: `display = raw × 25 RPM`.
- Retains the eight VSS breakpoints and existing V15 static axis.
- Makes no claim that this table directly produces a physical actuator action.

## Pinned sources

- Target listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`; extracted and hash-matched from `EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip` (blob `d07ae7727a23b6781cfcae7babcbd448f8429d20`).
- V15 axis evidence: `EVIDENCE/EL19A_V15_AXIS_AND_TEMP_COMPLETION_V1.md`.
- WO90228 V14 proof: `EVIDENCE/EL19A_WO90228_REV_LIMIT_IGNITION_FUEL_V14.md` (V14 target proof of `U16[FFFF85B2]` at 12.5 RPM/LSB).
- V15 XML/reader source are immutable inputs; V16 manifest captures their identities and the new output hashes.

## Disposition

The 0x0F0B2 table receives a target-backed provisional RPM-threshold conversion in V16. No VSL terminal actuator claim is made. WO90228 remains **IN_PROGRESS**; remaining vector-cohort and separate physical endpoint work remain open.
