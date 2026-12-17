# EMS3110 M4R sensor-linearization graph — RD96/RD9A

**Scope:** A2L-declared sensor conversion relationships for the naturally aspirated M4R EMS3110 references. This is calibration/signal architecture evidence only. It is not an executable runtime trace and does not identify any EL19A symbol.

## Source pins

| Variant | A2L | A2L SHA-256 | Paired S19 calibration image | Source image SHA-256 |
|---|---|---|---|---|
| M4R-712 / RD96 | `EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L` | `46d3b72236c23df8b49da74d399d0c75e52abb7f9c4ae57e66d4073262dedb8c` | `D96C002553_B_ED_BMS.s19` | `112c4c296319eaed4feaf98ba242f04dd460b90819ee9bbf4fc4faaf0fe93e7d` |
| M4R-746 / RD9A | `EVIDENCE/renault new/m4r/RD9A0200_INV.A2L` | `bc75cb58146b52508ddad08726b5007975713df193877a338553af391ce3833d` | `D9A0201653_DOSMOT.S19` | `2283cc8efc3d290fdf85eca0f1b2c05ec7d5cd41cb5c4fe8bfc305f59a24fa22` |

## Declared sensor paths

### Intake-air temperature

`ip_tia_mes` is described as “Intake temperature linear table”.

- RD96 address: `0xA002D10C`; RD9A address: `0xA0024588`.
- Data geometry/layout: 16×1 UBYTE `CURVE`, record layout `_REC_A1CUR_20_u1_u2`.
- Both S19 images contain the same 16-byte curve: `FE FA FA E6 CE B9 A4 90 7C 68 56 36 26 18 0B 00`.
- Payload SHA-256: `633f2250ba5c70aaae1c3afcb4ef9345f9bf4f6dd0276391d7b2bdba6e563f79`.
- `AXIS_PTS_REF ldpm_vp_tia_1_airt`; axis measurement `vp_tia[0]`; axis addresses RD96 `0xA002C33C`, RD9A `0xA0023838`.
- Axis geometry/layout: 16-point UWORD axis, `_REC_A2AXS_20_u2`, declared physical range 0–4.999847 V. Axis COMPU_METHOD RD96 `_CNV_A_R_LINEAR_____16_CM`, RD9A `_CNV_A_R_LINEAR_____14_CM`; both declare unit V and coefficients `0 6553.599999999993 0. 0 0 1`.
- Curve output COMPU_METHOD RD96 `_CNV_A_R_LINEAR_____42_CM`, RD9A `_CNV_A_R_LINEAR_____41_CM`; both declare unit °C, coefficients `0 1.333333333333333 64. 0 0 1`, and characteristic output limits −48 to 142.5.
- Function: `BiAsiIat`. DEF_CHARACTERISTIC includes `ldpm_vp_tia_1_airt` and `ip_tia_mes`. OUT_MEASUREMENT includes `tia_mes[0]`, `vp_tia[0]`, `Vxx_raw_sens_mat`, `Vxx_sens_mat_v`, diagnostic and validity signals.
- No COMPU_TAB is used by this curve.

### Coolant temperature

`ip_tco_mes` is described as “Linearization of the coolant temperature sensor voltage for temperature acquisition”.

- RD96 address: `0xA002D0DC`; RD9A address: `0xA0024578`.
- Data geometry/layout: 16×1 UBYTE `CURVE`, record layout `_REC_A1CUR_20_u1_u2`.
- RD96 data: `FE E2 D4 C3 B1 9F 8C 75 65 52 43 36 2A 1C 0F 00`; payload SHA-256 `adcbcbf0e315a5fdba35ec897b7cab7c60fb36f3d1eadd7ff8a2da0bfb25eb43`.
- RD9A data: `FE F8 F3 E0 CC BA A6 93 7C 5F 48 37 26 16 0B 00`; payload SHA-256 `ba6763251f2475c5e6978587ac5541199f8fab892dfd103c5708b3de75537a21`.
- `AXIS_PTS_REF ldp_vp_tco_ip_tco_mes`; axis measurement `vp_tco[0]`; axis addresses RD96 `0xA002C2FC`, RD9A `0xA0023804`.
- Axis geometry/layout: 16-point UWORD axis, `_REC_A2AXS_20_u2`, declared physical range 0–4.999847 V; axis COMPU_METHOD RD96 `_CNV_A_R_LINEAR_____16_CM`, RD9A `_CNV_A_R_LINEAR_____14_CM`, unit V.
- Curve output COMPU_METHOD RD96 `_CNV_A_R_LINEAR_____42_CM`, RD9A `_CNV_A_R_LINEAR_____41_CM`, unit °C, coefficients `0 1.333333333333333 64. 0 0 1`, output limits −48 to 142.5.
- Function: `BiCliCoi`. DEF_CHARACTERISTIC includes `ldp_vp_tco_ip_tco_mes` and `ip_tco_mes`. OUT_MEASUREMENT includes `Vxx_raw_sens_tco`, `Vxx_sens_tco_v`, `Vxx_sfty_sens_tco_v`, `lv_err_tco) and diagnostic/validity signals.
- No COMPU_TAB is used by this curve.

## Additional coolant-sensor safety curve

Both A2Ls declare `Ctp_sfty_sens_tco`, description “coolant sensor map (safety)”, as a 16×1 UBYTE curve with record layout `_REC_A1CUR_20_u1_u2`. RD96 address is `0xA0021F9C`; RD9A address is `0xA00224DC`. Its axis is `Ctb_sfty_sens_tco_v`, but the characteristic's AXIS_DESCR says `NO_INPUT_QUANTITY`; therefore this is not evidence of a direct sensor-voltage input. Its function association and exact physical conversion were not resolved in this bounded extraction. Retain it as a safety-curve lead only.

## Architecture interpretation

The A2L relationships establish a reusable pattern:

- Sensor-voltage measurement (`vp_tia[0]` or `vp_tco[0])).
- A 16-point UWORD voltage axis (`AXIS_PTS_REF`).
- A 16-point UBYTE response curve (`ip_tia_mes` or `ip_tco_mes`).
- A declared °C output conversion.
- Function-group outputs exposing raw sensor voltage, processed voltage, converted temperature and diagnostics.

This is precisely the sort of sensor-to-calibration-to-measurement relationship that can be used as a comparative pattern when investigating SH7058. It does not establish that EL19A has the same curves, names, scales, axis encoding or runtime sequence. In particular, an EL19A curve shape correlation to these M4R tables is only a donor lead until its own query source and result consumers are identified.

**Runtime boundary:** A2L FUNCTION and measurement declarations are logical descriptions. This artifact does not prove the EMS3110 executable call path, ADC channel configuration, scheduler order, or final hardware read/write instructions. Those remain with WO90326 after the MCU and TriCore disassembly prerequisites are met.
