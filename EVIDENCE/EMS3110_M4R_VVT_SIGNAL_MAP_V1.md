# EMS3110 / M4R VVT Position, Control and Ignition-Selector Signal Map V1

**Date:** 2026-12-16  
**Related WOs:** WO90323, WO90325, WO90326, WO90329  
**Evidence class:** DIRECT_A2L_DECLARATION; no runtime function execution order asserted.

## 1. Main result

Both M4R A2Ls expose a detailed intake-VVT control chain:
1. Camshaft signal acquisition and synchronization.
2. Intake camshaft position adaptation and validity.
3. VVT requested-angle generation (nominal, target, transient and warm-up targets).
4. Closed-loop VVT position feedback and target.
5. Solenoid-valve PWM control observable.

Separately, the ignition optimal-advance function reports a raw advance explicitly described as dependent on engine speed, air load and VVT intake angle, and emits off-angle/on-angle/warm-engine reference advances plus a selected/combined optimal advance.

This makes the measured intake-VVT angle and validity signals the leading candidates for the VVT-dependent ignition map selector. The A2L does **not** explicitly list the measured VVT angle as an IN_MEASUREMENT of `CbIgnOpt_Optigxx`, so the exact dataflow remains unresolved until executable code is traced.

## 2. A2L source identities

- M4R-712: `RD96C000_INV.A2L`, SHA-256 `46d3b72236c23df8b49da74d399d0c75e52abb7f9c4ae57e66d4073262dedb8c`, EPK RD96C0.
- M4R-746: `RD9A0200_INV.A2L`, SHA-256 `bc75cb58146b52508ddad08726b5007975713df193877a338553af391ce3833d`, EPK RD9A02.

Addresses are source-specific. Do not treat these variants as independent implementations or merge addresses.

## 3. Intake camshaft position acquisition and validity

The M4R A2L function `InAsiAei_Ivvtpsn` declares cam-position adaptation/position outputs. Its supporting lower-level function `Acq_of_camshaft_signal__200J` declares edge/timing and synchronization outputs. `Cam_adapt_and_pos_output__402S` declares learned/adapted position outputs.

Representative same-source measurement declarations:

| Measurement | Meaning | M4R-712 RAM | M4R-746 RAM |
|---|---|---:|---:|
| `PSN_CAM_IN_1` | Actual intake camshaft position relative to adapted passive position | `0xD00017F4` | `0xD0002418` |
| `PSN_AD_CAM_IN_1` | Adapted intake camshaft position relative to designed passive position | `0xD00017F8` | `0xD000241C` |
| `LV_VLD_PSN_CAM_IN_1` | Intake camshaft position measurement valid | `0xD00017DA` | `0xD00023FE` |
| `LV_SYN_CAM_IN_1` | Intake camshaft synchronized | `0xD00017DB` | `0xD00023FF` |
| `Vxx_in_cam_angl_redg` | Angular position of active edge of camshaft wheel, obtained from engine position | `0xD0002CDC` | `0xD0004164` |

The position-adaptation validity/synchronization flags are important gating candidates. They are not, by themselves, the VVT phaser feedback value used by the closed-loop actuator controller.

## 4. VVT actuator position feedback and validity

The `InAsiAei_Ivvtpsn` / VVT control declarations expose:

| Measurement | Description | M4R-712 RAM | M4R-746 RAM |
|---|---|---:|---:|
| `Vxx_in_vvtc_angl_mes` | Angular position of intake VVTC system for closed-loop control | `0xD0002CF6` | `0xD000417E` |
| `Vxx_in_vvtc_angl_fil` | Filtered measured VVTC angular position | `0xD0002CF2` | `0xD000417A` |
| `Vxx_in_vvtc_angl_raw` | Raw measured angular position of VVTC actuator | `0xD0002CFA` | `0xD0004182` |
| `Vsx_in_vvtc_angl_vld` | Intake VVTC angle validity status | `0xD000414F` | `0xD0006AB5` |
| `Vbx_in_vvtc_angl_mes_nok` | Measured VVTC angle invalid/out of range | `0xD000414A` | `0xD0006AB0` |

The descriptions make `Vxx_in_vvtc_angl_mes` and its filtered counterpart the leading measured phaser-angle candidates for the ignition selector. `PSN_CAM_IN_1` is a related camshaft-position estimate/learned datum, but should not be conflated with the closed-loop actuator-angle observable.

The A2L display conversions differ between M4R-712 and M4R-746; retain each source's COMPU_METHOD and do not copy numeric scaling from one version to the other.

## 5. Requested angle and closed-loop target

`AsAerVvt_Inspxxx` declares intake VVT target-generation calibrations and outputs. The following measurements are declared:

| Measurement | Meaning | M4R-712 RAM | M4R-746 RAM |
|---|---|---:|---:|
| `Vxx_vvtc_in_angl_sp_nom` | Nominal intake-VVT relative-angle setpoint | `0xD0002FB4` | `0xD0003DB2` |
| `Vxx_vvtc_in_angl_sp_tgt` | Intake-VVT relative-angle target setpoint | `0xD0002FB6` | `0xD0003DB4` |
| `Vxx_vvtc_in_angl_sp_trs` | Transient intake-VVT angle setpoint | `0xD0002FB8` | `0xD0003DB6` |
| `Vxx_vvtc_in_angl_sp_wup` | Warm-up intake-VVT angle target | `0xD0002FBA` | `0xD0003DB8` |
| `Vxx_vvtc_in_angl_sp_wup_raw` | Raw warm-up intake-VVT angle target | `0xD0002FBC` | `0xD0003DBA` |

The downstream controller `OuAsoAeo_Ivvtctl` declares:

| Measurement | Meaning | M4R-712 RAM | M4R-746 RAM |
|---|---|---:|---:|
| `Vxx_in_vvtc_angl_sp` | Angular position setpoint of intake VVTC system | `0xD0003164` | `0xD0003DA4` |
| `Vxx_in_vvtc_tgt_sp` | Target setpoint for closed-loop VVTC angle control | `0xD0003954` | `0xD000456C` |
| `Vxx_in_vvtc_tgt_sp_cho` | Chosen target setpoint for closed-loop VVTC angle control | `0xD000395A` | `0xD0004572` |
| `Vbx_in_vvtc_ena_run` | VVTC operating; setpoint is applied | `0xD000482F` | `0xD0006455` |

This provides explicit requested-angle, chosen-target and operating-state observables. The control function has a number of activation/inhibition/diagnostic calibrations, so a commanded setpoint does not necessarily imply the cam phaser is actively tracking it.

## 6. Actuator-command observable

The same VVT control function declares:

| Measurement | Meaning | M4R-712 RAM | M4R-746 RAM |
|---|---|---:|---:|
| `Vxx_in_vvtc_pcmd` | Feedforward control value | `0xD0003942` | `0xD000455A` |
| `Vxx_in_vvtc_pwm` | PWM control applied to driver of VVTC solenoid valve | `0xD0003948` | `0xD0004560` |

This is stronger than a generic internal command name: the A2L description explicitly identifies the PWM as applied to the driver of the VVTC solenoid valve. It is still a RAM measurement/observable of the driver command, not proof of the final peripheral register write or electrical waveform at the pin. That last boundary needs code and peripheral-map tracing.

## 7. Connection to ignition optimal advance

The A2L-defined ignition outputs are:

| Measurement | Meaning | M4R-712 RAM | M4R-746 RAM |
|---|---|---:|---:|
| `Vsx_otl_iga_vld` | Optimal advance validity status | `0xD0004C21` | `0xD0006695` |
| `Vxx_otl_iga` | Selected/combined optimal advance | `0xD0004C22` | `0xD0006696` |
| `Vxx_raw_otl_iga` | Raw optimal advance depending on engine speed, air load and VVT intake angle | `0xD0004C23` | `0xD0006697` |
| `Vxx_vvtc_off_otl_iga` | Optimal advance reference for VVT minimum angle | `0xD0004C24` | `0xD0006698` |
| `Vxx_vvtc_on_otl_iga` | Optimal advance reference for VVT maximum angle | `0xD0004C25` | `0xD0006699` |
| `Vxx_vvtc_otl_iga` | Optimal advance for warm-engine valve timing | `0xD0004C26` | `0xD000669A` |

The most plausible interpretation is that the selector/interpolator uses actual intake-VVT angle (candidate: `Vxx_in_vvtc_angl_mes` or `Vxx_in_vvtc_angl_fil`), along with speed, load and validity state, to choose/interpolate among the VVT reference advance maps. The names and output structure support this hypothesis, but the actual interpolation law, clamping, fallback and validity gates are not declared in the `CbIgnOpt_Optigxx` `IN_MEASUREMENT` list. It remains a candidate path, not an established runtime calculation.

## 8. Proven vs unresolved edges

| Relationship | Evidence status |
|---|---|
| Camshaft sensor edge acquisition → synchronization/position-adaptation variables | DIRECT_A2L_FUNCTION/MEASUREMENT_DECLARATION |
| Camshaft position estimate and validity → VVT position measurement subsystem | A2L function grouping; exact dataflow unresolved |
| Nominal/target/transient/warm-up requested angle variables | DIRECT_A2L_DECLARATION |
| Measured VVT actuator angle + validity variables | DIRECT_A2L_DECLARATION |
| Target angle → closed-loop controller state | A2L function/output grouping; runtime hand-off unresolved |
| Controller state → `Vxx_in_vvtc_pwm` | DIRECT_A2L_DECLARATION; PWM described as applied to solenoid driver |
| Measured VVT angle → `CbIgnOpt_Optigxx` three-map selector/interpolator | STRONG FUNCTIONAL CANDIDATE; no explicit A2L input edge or executable trace |
| Optimal advance → nominal ignition setpoint → knock-corrected applied advance | Separate A2L function outputs; runtime hand-off unresolved |
| PWM RAM observable → final timer/compare/peripheral register/pin | UNRESOLVED pending executable code and peripheral mapping |

## 9. Why this is useful for EL19A

The donor study now supplies a richer fingerprint than a single “VVT table” or RPM/load ignition surface:
- a camshaft position acquisition/validity subsystem;
- a measured phaser angle, filtered and raw angle values;
- validity and setpoint-applied flags;
- target angle and selected target;
- PWM applied to a solenoid driver;
- three RPM×air-load optimal-advance reference maps with off/on/warm VVT labels;
- a raw optimal advance variable explicitly dependent on VVT intake angle.

Use this structure to search EL19A's existing RAM read/write traces and candidate map consumers. Matching only table dimensions or a signal name is insufficient. Any donor-derived EL19A hypothesis remains Blue-sky/non-tunable with `is_target_proof=false` and `semantic_equivalence_asserted=false`.

## 10. Next proof step

When WO90328 establishes an official Ghidra TC176x import and the exact MCU derivative is confirmed:
1. locate writers/readers for the VVT feedback/angle variables;
2. locate readers of the three ignition maps and writers of `Vxx_raw_otl_iga`, `Vxx_otl_iga`, `Vxx_nom_iga` and `Vxx_iga_appl`;
3. determine whether the map blend is keyed to `Vxx_in_vvtc_angl_mes`, `Vxx_in_vvtc_angl_fil`, `PSN_CAM_IN_1` or another variable;
4. trace `Vxx_in_vvtc_pwm` to the actual TriCore peripheral write and scheduler.
