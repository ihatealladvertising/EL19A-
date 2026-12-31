# EL19A 0x0EDF0 ECT-indexed idle target curve — V1

**Date:** 2026-12-31  
**Disposition:** Selected UpRev item 14 review; existing target traces reconciled. RECORD_ONLY.  
**Target:** stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned annotated listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## 1. Finding

ROM `0x0EDF0` is a 16×1 UBYTE curve used as an **ECT-indexed idle-speed target**. The target query is `U8[FFFF84B8]`, a filtered/rescaled snapshot of the AN27 NTC coolant-temperature signal. Its established conversion is:

`ECT_C = U8[FFFF84B8] × 0.625 − 40`

The lookup result is stored at `U8[FFFF138C]` and represents an internal target in 12.5-RPM/count units. A separate correction byte `U8[FFFF1387]` scales that target through `sub_223FC`, producing `U8[FFFF1386]`. These two values have distinct downstream readers; do not collapse them into one field.

## 2. Table payload and implicit query grid

The target payload at `0x0EDF0–0x0EDFF` is:

| Query byte | ECT °C | Raw UBYTE | Target representation |
|---:|---:|---:|---:|
| 0 | -40 | 100 | 1250 RPM |
| 16 | -30 | 100 | 1250 RPM |
| 32 | -20 | 99 | 1237.5 RPM |
| 48 | -10 | 99 | 1237.5 RPM |
| 64 | 0 | 98 | 1225 RPM |
| 80 | 10 | 97 | 1212.5 RPM |
| 96 | 20 | 97 | 1212.5 RPM |
| 112 | 30 | 96 | 1200 RPM |
| 128 | 40 | 82 | 1025 RPM |
| 144 | 50 | 80 | 1000 RPM |
| 160 | 60 | 68 | 850 RPM |
| 176 | 70 | 56 | 700 RPM |
| 192 | 80 | 56 | 700 RPM |
| 208 | 90 | 56 | 700 RPM |
| 224 | 100 | 56 | 700 RPM |
| 240 | 110 | 60 | 750 RPM |

The implicit query grid is `0,16,…,240`; the physical temperature coverage is therefore -40°C to +110°C in 10°C increments. This is a 16-point curve, not an 8-point curve. The 40°C knot is a pronounced downward step (82 counts), and the final 110°C knot rises from 56 to 60. Preserve the actual payload shape; do not smooth or reinterpret it.

## 3. Target lookup and result staging

At the target callsite:
- `0x3C76E` reads `U8[FFFF84B8]` into the query argument.
- `0x3C770` loads table pointer `0x0EDF0`.
- `0x3C776` calls `sub_22E10`.
- `0x3C778` zero-extends the returned byte.
- `0x3C780` stores the result to `U8[FFFF1054+0x338]` = `U8[FFFF138C]`.

Immediately afterward, the routine multiplies the result by `U8[FFFF1387]`, calls `sub_223FC`, and stages the corrected value at `U8[FFFF1054+0x332]` = `U8[FFFF1386]`. The multiplier's physical meaning is not assigned here; it is a separate correction input, not a second axis of `0x0EDF0`.

## 4. Downstream readers

The reconciled target-reader set on base `FFFF1054` is:

| PC | Read field | Interpretation |
|---:|---|---|
| `0x3CAD0` | `FFFF1386` (+0x332) | Adjusted/scaled idle-target byte |
| `0x3DBD8` | `FFFF138C` (+0x338) | Base curve result |
| `0x3F420` | `FFFF138C` (+0x338) | Base curve result |
| `0x4C214` | `FFFF138C` (+0x338) | Base curve result |

Do not confuse same numeric displacement `+0x332` at `0x5D7C4/0x5D7E4` using base `FFFF2F00` with the `FFFF1054+0x332` field.

The target evidence establishes that the curve contributes to idle-speed/torque/spark control calculations. It does not establish a final idle-air actuator, throttle-blade command, ignition actuator endpoint, physical output pin, or the complete closed-loop idle controller law.

## 5. Query provenance and axis correction

`FFFF84B8` is not the raw AN27 ADC byte and is not the direct OBD PID 0x05 source cell. The target acquisition/conditioning chain:
1. acquires AN27 through ADC channel `0x1B);
2. forms the direct NTC curve byte and stores it in the `FFFF84C1` history/conditioning state;
3. filters, slew-limits and fail-safe manages that byte;
4. rescales the bounded interval into `FFFF84BF`;
5. copies the seven-byte window `FFFF84BB..FFFF84C1` to `FFFF84B4..FFFF84BA`, making `FFFF84B8` the snapshot of `FFFF84BF`.

The established `FFFF84BF/FFFF84B8` display conversion is `°C = byte × 0.625 − 40`. The direct NTC curve byte mirrored at `FFFF84BA` is a different representation (`°C = byte − 50)); do not use that conversion for this table.

**Axis correction:** an older V15 summary grouped `0x0EDF0` with 8-point AN27 curves. The target geometry and catalogue establish 16×1 UBYTE with fixed grid `0,16,…,240`. Use the 16-point range above for this item.

## 6. Label and confidence

**Recommended functional label:** `[P] Idle-Speed Target vs AN27 ECT (0x0EDF0)`.

- **High confidence:** 16-byte UBYTE payload; lookup callsite and query cell; `FFFF84B8` as rescaled AN27 ECT snapshot; 0.625°C/count with -40°C offset; result store to `FFFF138C`; second multiplier stage to `FFFF1386`; four direct target-base reader sites.
- **High confidence, internal representation:** raw table values are 12.5-RPM/count target values.
- **Unresolved:** correction-factor meaning of `FFFF1387`; exact control law at each downstream reader; final actuator, hardware/pin mapping, and dynamic idle response.

The recommended title is a software-role label, not a claim that the raw map value is the final measured engine speed under all conditions.

## 7. Source reconciliation

Primary target-side evidence reused:
- `CONTROL/WO90175.md` and `EVIDENCE/EL19A_WO90175_TRACE_V1.md` — table bytes, callsite, query register and result store.
- `CONTROL/WO65110.md` / `CONTROL/WO65239.md` — 16-point fixed query grid and UBYTE geometry.
- `EVIDENCE/EL19A_WO90228_43_ROOT_RECONCILIATION_V30.md` — corrected immediate consumer and output-stage join.
- `EVIDENCE/EL19A_V15_AXIS_AND_TEMP_COMPLETION_V1.md`, `CONTROL/WO65724.md`, and `EVIDENCE/EL19A_MR18_MR20_NTC_SIGNAL_PATH_V1.md` — AN27 query-variable identity and rescaled temperature conversion.
- `EVIDENCE/EL19A_MAF_TP_LOAD_FUEL_TORQUE_15SURFACES_RECONCILIATION_2026-12-29.md` — downstream direct reader PCs.

No new broad scan was performed. Earlier resolver `is_target_proof=false` metadata is treated as navigation only; conclusions above rely on the pinned target call/operand evidence and later target-side reconciliations.

**Disposition:** item 14's target software-role review is complete at the current evidence boundary. Physical actuator and complete idle-controller closure remain outside this selected-item review. RECORD_ONLY; no ROM, calibration values, XML/XDF, axes/scalings, tooling, ECU state, or hardware were changed.
