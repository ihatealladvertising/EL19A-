# EMS3110 / M4R Direct A2L Function-to-Signal Map V1

**Date:** 2026-12-16  
**Work order:** WO90325 (IN_PROGRESS)  
**Evidence class:** DIRECT_A2L_DECLARATION — not executable call-flow proof  
**Purpose:** Use the actual M4R-712 and M4R-746 A2Ls to identify engine-control function groupings, associated calibration objects, measurement variables, and the inputs/outputs worth tracing in a code-bearing EMS3110 image.

## 1. Scope and source identity

| Application | A2L | SHA-256 | Software / EPK evidence |
|---|---|---|---|
| M4R-712 | `EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L` | `46d3b72236c23df8b49da74d399d0c75e52abb7f9c4ae57e66d4073262dedb8c` | EPK `RD96C0`; `ADDR_EPK 0xA0020008` |
| M4R-746 | `EVIDENCE/renault new/m4r/RD9A0200_INV.A2L` | `bc75cb58146b52508ddad08726b5007975713df193877a338553af391ce3833d` | EPK `RD9A02`; `ADDR_EPK 0xA0020008` |

These are related M4R applications/calibrations but remain distinct source identities. Shared symbol names or similar address layouts must not be collapsed into one calibration or code identity. The A2Ls do not specify CPU_TYPE; the TC1766/TriCore platform remains a family-level hypothesis pending hardware/image confirmation.

## 2. What the A2L function model actually gives us

The A2Ls contain explicit `FUNCTION` objects with `SUB_FUNCTION`, `DEF_CHARACTERISTIC`, `REF_CHARACTERISTIC`, `IN_MEASUREMENT` and `OUT_MEASUREMENT` sections. These are documented calibration/measurement associations. They provide a much stronger starting point than guessing from a table name or shape.

They do **not** prove:
- that every declared characteristic is read in every operating mode;
- the order in which functions execute;
- that function names are executable symbols or map one-to-one to machine-code functions;
- that an `OUT_MEASUREMENT` is the final hardware-driver write;
- that the M4R-712 and M4R-746 versions have identical algorithms.

A useful interpretation is:

`A2L calibration/function association → candidate calibration reader`

`A2L OUT_MEASUREMENT → named internal observable / declared output variable`

`Executable PC/dataflow → proof of actual reader, writer, scheduling and hardware boundary`

Only the third level can establish runtime flow and an injector/coil/actuator peripheral sink.

## 3. Direct function-domain inventory

Counts below are the declarations in each source A2L. DEF = declared calibration characteristics; REF = declared axis/reference objects; OUT = declared output measurements; SUB = declared subfunction entries. A function with no DEF or OUT may still group another function or record references.

| Domain | M4R A2L function(s) | M4R-712 declaration | M4R-746 declaration | Investigation value |
|---|---|---|---|---|
| Fuel / pre-injection | `CbFfwTsp_Pinjxxx` | 10 DEF / 11 OUT | 10 DEF / 11 OUT | Strong seed for pre-injection fuel mass, authorization and per-cylinder closure-angle setpoints |
| Knock detection | `KNCK_Detection` | 40 DEF / 2 REF / 39 OUT | 40 DEF / 2 REF / 39 OUT | Maps knock-window axes and per-cylinder noise/gain/threshold observables |
| Knock control | `KNCK_Control` | 4 DEF / 12 OUT | 4 DEF / 12 OUT | Enable/disable and adaptation-state variables |
| Knock activation conditions | `KNCK_Activation_cond` | 17 DEF / 1 REF / 9 OUT | 17 DEF / 1 REF / 9 OUT | Operating-condition and enable gating |
| Air / engine load | `InAsiIaf_Airwhxx` | 4 DEF / 14 OUT | 4 DEF / 14 OUT | Engine air load, predicted load, trapped air and pumped/filtered air |
| Intake-air temperature | `BiAsiIat` | 4 DEF / 11 OUT | 4 DEF / 11 OUT | Sensor-voltage linearization and raw/filtered intake-temperature signals |
| Coolant temperature | `BiCliCoi` | 5 DEF / 8 OUT | 5 DEF / 8 OUT | Sensor-voltage linearization, raw coolant signals and fault state |
| Ignition setpoint | `CbIgnSpt` | 3 SUB | 3 SUB | Groups final advance, starting advance and alcohol/fuel-specific starting advance |
| Ignition setpoint — main subfunction | `CbIgnSpt_Igfinxx` | 10 DEF / 3 OUT | 28 DEF / 10 OUT | Declares applied, predicted and nominal ignition advance; M4R variants differ materially |
| Ignition setpoint — start | `CbIgnSpt_Igstaxx` | 1 DEF / 1 OUT | 1 DEF / 1 OUT | Starting advance map and start-advance observable |
| Ignition limits | `CbIgnLim` | 6 SUB | 11 SUB | Groups maximum/minimum timing, knock/preventive correction and additional variant-specific limit strategies |
| Dwell time | `IGRE_Dwell_time_control` | 3 DEF / 1 OUT | 3 DEF / 1 OUT | Dwell control calibration and derived dwell-time observable |
| Dwell corrections | `IGRE_Dwell_time_factor_calc` | 3 DEF / 3 OUT | 3 DEF / 3 OUT | Voltage/start/temperature dwell correction factors |
| Multiple spark | `IGRE_Ignition_multiple_spark` | 25 DEF / 4 OUT | 25 DEF / 4 OUT | Number of sparks, multiple-spark dwell and dwell interruption |
| Dwell/coil output preparation | `IGRE_Spark_Adv_and_Dwell_Output`, `OuCboIgn_Dwellxx` | 6 DEF / 4 OUT; 6 DEF / 7 OUT | same declared counts | Dwell readiness, inhibition, transition/boost state; not yet the final timer/coil write |
| Ignition cut / diagnosis | `OuCboIgn_Igncutx`, `IGRE_Ignition_diagnosis` | 2 DEF / 9 OUT; 7 DEF / 43 OUT | present | Per-cylinder ignition-cut requests and ignition-coil fault monitoring |

The M4R-712 `CbIgnLim` subfunction list includes `CbIgnLim_Kigacxx`; the M4R-746 list instead contains additional subfunctions such as `CbIgnLim_Mplkxxx`, `CbIgnLim_Sglkzon`, `CbIgnLim_Kigaccs`, `CbIgnLim_Mpsgcsx`, `CbIgnLim_Fskigac` and `CbIgnLim_Slkigac`. Do not assume these variants share identical knock/timing-limit implementation.

## 4. Ignition: an important distinction about the apparent “base map”

### 4.1 The clearly labelled main-setpoint function

Both A2Ls contain `CbIgnSpt_Igfinxx`, with output measurements:
- `Vxx_iga_appl`: applied ignition advance after knock correction;
- `Vxx_iga_pred`: predicted/applied advance for the next TDC (wording differs by A2L version);
- `Vxx_nom_iga`: M4R-746 explicitly describes this as applied advance before knock correction; M4R-712 carries the older/ambiguous shared description “applied ignition advance after knock correction”.

M4R-712 RAM addresses:
- `Vxx_iga_appl` = `0xD0004F93`
- `Vxx_iga_pred` = `0xD0004F94`
- `Vxx_nom_iga` = `0xD0004F95`

M4R-746 RAM addresses:
- `Vxx_iga_appl` = `0xD00066A4`
- `Vxx_iga_pred` = `0xD00066A5`
- `Vxx_nom_iga` = `0xD00066A9`

These are internal RAM measurements, not coil timer registers or physical spark events.

### 4.2 The visible map is explicitly bench-only

The calibration `Cmp_n_map_cart_iga_bch` is labelled **“ignition advance map (bench mode only) function of engine speed and manifold pressure”**. It is not evidence of the ordinary running base spark table.

| Source | Address | Type | Axes |
|---|---:|---|---|
| M4R-712 | `0xA0023120` | 20×17 MAP | engine speed `Ctb_n`; manifold pressure `Ctb_prs` |
| M4R-746 | `0xA0027918` | 20×17 MAP | engine speed `Ctb_n`; manifold pressure `Ctb_prs` |

The main-setpoint function also declares bench-mode enables and per-cylinder bench offsets. This is consistent with the description and should not be mistaken for normal spark calibration.

**Investigation implication:** the ordinary ignition advance path is not yet explained simply by finding a conventional RPM/load base table. The A2L exposes `Vxx_nom_iga` / `Vxx_iga_appl`, but its main-setpoint function’s obvious map is bench-only. We must investigate the declared input/internal measurements, additional function relationships, and executable path before concluding whether the normal advance is assembled from other calibrations, software logic, or an incompletely documented object.

### 4.3 Starting advance and limit/correction maps

| Symbol | Function | Description | M4R-712 address | M4R-746 address | Axes |
|---|---|---|---:|---:|---|
| `Cmp_n_tco_sta_iga` | `CbIgnSpt_Igstaxx` | Starting advance vs coolant temperature and engine speed | `0xA0026AFC` | `0xA0027ADC` | `Ctb_sta_tco`, `Ctb_sta_n` |
| `Cmp_n_tco_sta_iga_alco` | `CbIgnSpt_Alcoxxx` | Flex-fuel starting advance vs coolant temperature and speed | `0xA002EBB0` | `0xA00278C4` | `Ctb_sta_tco`, `Ctb_sta_n` |
| `Cmp_eal_n_min_iga_cor` | `CbIgnLim_Minigxx` | Temporary advance correction to static minimum | `0xA002FD74` | `0xA0026D3C` | `Ctb_eal2`, `Ctb_n2` |
| `Cmp_iga_tco_cor` | `CbIgnLim_Minigxx` | Minimum-advance correction vs coolant temperature | `0xA002FDC8` | `0xA0026D90` | `Ctb_eal2`, `Ctb_tco` |
| `Cmp_iga_tq_min` | `CbIgnLim_Minigxx` | Minimum advance vs engine speed and air load | `0xA002FE58` | `0xA0026E20` | `Ctb_eal2`, `Ctb_n2` |
| `Cmp_tco_slow_comb_iga_cor` | `CbIgnLim_Slcbcxx` | Advance correction for slow combustion at low temperature | `0xA002FF18` | `0xA00272B8` | `Ctb_tco`, `Ctb_eal` |

M4R-712 additionally declares VVT-related maximum-advance maps:
- `Cmp_n_eal_vvtc_iga` at `0xA002DC0C`: maximum advance for warm-engine valve timings;
- `Cmp_n_eal_vvtc_off_iga` at `0xA002DD4C`: maximum advance at minimum VVT reference angle;
- `Cmp_n_eal_vvtc_on_iga` at `0xA002DE8C`: basic advance at nominal valve timing.

These exact symbol names were not found in M4R-746; do not transfer their semantics or addresses to M4R-746. The M4R-746 has its own differently named/structured additional ignition-limit subfunctions.

M4R-746 exposes the preventive knock map `Cmp_n_eal_ol_knk_iga_cor` at `0xA0026EC0` (“preventive knock correction function of engine speed and engine air load”) and `Cmp_n_eal_ol_knk_mat_ref` at `0xA0027000`. M4R-712 uses different knock-limit object names in this area; treat that as a real variant difference.

## 5. Injection: declared pre-injection path

`CbFfwTsp_Pinjxxx` has 10 calibration definitions and 11 declared output measurements in both M4R A2Ls. The core curve is:

| Source | Symbol | Address | Type | Description | Axis |
|---|---|---:|---|---|---|
| M4R-712 | `Ctp_tco_pinj_fim` | `0xA0025AA4` | CURVE | Pre-injection fuel-mass setpoint vs coolant temperature | `Ctb_sta_tco` |
| M4R-746 | `Ctp_tco_pinj_fim` | `0xA0025E44` | CURVE | Same declared description | `Ctb_sta_tco` |

The M4R-712 `Ctb_sta_tco` axis is an eight-point coolant-temperature breakpoint axis spanning -40 to 200 °C. This is a **pre-injection** quantity; it is not evidence that this curve alone determines main injection duration.

Representative M4R-712 A2L output/measurement declarations:
- `Vxx_pinj_fim` @ `0xD0003868` (UWORD): pre-injection fuel-mass setpoint, cylinder-independent.
- `Vxx_vld_tco` @ `0xD000386A` (UWORD): engine coolant temperature used in this context.
- `Vbx_pinj` @ `0xD00047C5` (UBYTE): pre-injection authorization.
- `Vbx_pinj_seq_cfm` @ `0xD00047C6` (UBYTE): sequential pre-injection configuration.
- `Vxx_inj1_pinj_clos_angl` through `Vxx_inj4_pinj_clos_angl` @ `0xD00047C7–0xD00047CA` (UBYTE): per-injector pre-injection closure-angle setpoints.

M4R-746 equivalents:
- `Vxx_pinj_fim` @ `0xD0003F5E`;
- `Vxx_vld_tco` @ `0xD0003F60`;
- authorization/configuration @ `0xD000662C–0xD000662D`;
- injector 1–4 closure-angle setpoints @ `0xD000662E–0xD0006631`.

This is a valuable signal chain seed: coolant temperature → pre-injection mass calibration → pre-injection authorization/configuration → cylinder-specific closure-angle setpoints. It still stops at A2L-declared RAM observables; it does not prove injector timer/peripheral writes.

## 6. Sensor conditioning, air charge and knock observables

### Intake-air and coolant-temperature calibration

| Calibration | Source | Address | Description | A2L input axis |
|---|---|---:|---|---|
| `ip_tia_mes` | M4R-712 | `0xA002D10C` | Intake-temperature linearization | `ldpm_vp_tia_1_airt` |
| `ip_tia_mes` | M4R-746 | `0xA0024588` | Intake-temperature linearization | `ldpm_vp_tia_1_airt` |
| `ip_tco_mes` | M4R-712 | `0xA002D0DC` | Coolant-sensor voltage linearization to temperature | `ldp_vp_tco_ip_tco_mes` |
| `ip_tco_mes` | M4R-746 | `0xA0024578` | Coolant-sensor voltage linearization to temperature | `ldp_vp_tco_ip_tco_mes` |

For M4R-712, the IAT axis is a 16-point sensor-voltage axis spanning approximately 0–5 V; the ECT linearization similarly uses a 16-point voltage axis. The A2L declares the corresponding voltage measurements `vp_tia[0]` and `vp_tco[0]`. These curves make sensor conversion a directly inspectable calibration path rather than a guessed ADC formula.

Selected M4R-712 RAM measurement addresses:
- IAT raw acquisition voltage `vp_tia[0]` @ `0xD00033F2`; filtered voltage `vp_tia_mmv[0]` @ `0xD00033F8`; raw measured temperature `tia_mes[0]` @ `0xD0004629`.
- ECT raw voltage `vp_tco[0]` @ `0xD0005984`; raw temperature `Vxx_raw_sens_tco` @ `0xD0002F60`; sensor-voltage observable `Vxx_sens_tco_v` @ `0xD0002F62`; global ECT error flag `lv_err_tco` @ `0xD0004BD8`.

M4R-746 has the same symbol family at distinct RAM addresses; for example `vp_tia[0]` @ `0xD0003EC6`, `tia_mes[0]` @ `0xD00064D2`, `vp_tco[0]` @ `0xD00050E0`, and `lv_err_tco` @ `0xD00064F5`.

### Air/load and predicted charge

`InAsiIaf_Airwhxx` directly associates `Ctb_eal` and three further calibrations with 14 declared measurements. M4R-712 observables include:
- `Vxx_eal` @ `0xD0002ED2`: engine air load.
- `Vxx_pred_air_wht_frh` @ `0xD0002ED8`: air mass trapped in the cylinder for the next ignition.
- `Vxx_pred_eal` @ `0xD0002EDA`: engine air load using predicted pressure.
- `Vxx_pump_maf` @ `0xD0002EDC` and `Vxx_pump_maf_fil` @ `0xD0002EDE`: pumped and filtered air amount.

The phrase “for the next ignition” on `Vxx_pred_air_wht_frh` makes it an especially interesting bridge between air-charge estimation and the ignition/fuel calculation timing domain. The actual consumer chain is still to be established in code.

### Knock detection/control

The direct M4R function hierarchy includes:
- `C_6_KNCK` grouping `KNCK_Control_Adapt_AI`, `KNCK_Activation_cond`, `KNCK_Detection` and `KNCK_Control`;
- `KNCK_Detection` referencing the two knock RPM axes `ldpm_n_32_1_knck` and `ldpm_n_32_2_knck`;
- `KNCK_Activation_cond` referencing `ldpm_n_32_1_knck`;
- `KNCK_Control` exposing adaptation and inhibit flags.

Selected M4R-712 RAM measurements:
- `egy_knk` @ `0xD0003232`: common knock energy variable.
- `lv_knk` @ `0xD00041E0`: knock-detection recognition flag.
- `knks_thd[0..3]` @ `0xD0004BF4–0xD0004BF7`: per-cylinder knock thresholds.

M4R-746 examples: `egy_knk` @ `0xD0003D76`, `lv_knk` @ `0xD00063C9`, `knks_thd[0..3]` @ `0xD00063E8–0xD00063EB`.

## 7. What this changes for EL19A

We now have direct M4R A2L references for:
1. voltage-to-temperature sensor conditioning;
2. air-charge/load and predicted trapped air;
3. pre-injection fuel-mass setpoint and per-cylinder pre-injection scheduling variables;
4. knock detection and knock-control state;
5. ignition setpoint, starting advance, timing limits, preventive knock correction, and dwell/multiple-spark preparation.

These are useful signatures to search for in EL19A: not only table shapes, but the combination of input measurement types, calibration axes, internal state variables and output observables. However, use them as **analogy/signature candidates** only. They cannot establish EL19A addresses, units, formulas or calibration semantics by themselves.

The first strong target-side joins should focus on EL19A’s existing RAM query traces for load, temperature, knock and ignition. Then compare the whole dependency shape (inputs → calibration lookups → intermediate states → output writers), not just a single matching name or map size.

## 8. Explicit gaps / negative findings

- No executable instruction-level path has yet been recovered from the M4R-712 extra ULP region.
- No final coil dwell timer write, ignition compare event, injector timer/driver register write, or hardware output sink has been demonstrated.
- The normal-running ignition base-advance map is not identified by the obvious named map in `CbIgnSpt_Igfinxx`; the explicit map there is bench-mode only. This is a priority open question, not evidence that no normal map exists.
- The main spark function's `Vxx_nom_iga`/ `Vxx_iga_appl` observables should be tracked independently; do not infer exact ordering solely from the English descriptions.
- M4R-712 and M4R-746 have significant ignition-limit subfunction differences; treat those differences as evidence, not parser noise.
- All function memberships are A2L declarations; runtime sequence and peripheral sinks require executable code.

## 9. Next steps

1. Complete WO90325’s full same-source characteristic → axis → input measurement → conversion/record-layout graph, including all relevant ignition/fuel/knock/air domains.
2. Continue WO90324’s classification of the extra ULP region at `0xA0040000–0xA00FFC00`; confirm MCU/derivative and obtain a validated TriCore disassembler.
3. Once code availability is verified, trace `Cmp_n_map_cart_iga_bch`, `Cmp_n_tco_sta_iga`, `Cmp_iga_tq_min`, `Cmp_n_eal_ol_knk_iga_cor`, `Ctp_tco_pinj_fim`, `ip_tia_mes` and `ip_tco_mes` from actual readers to their calculation/output boundaries.
4. Compare the same functional fingerprints in EL19A with all donor-origin evidence marked non-target-proof.
