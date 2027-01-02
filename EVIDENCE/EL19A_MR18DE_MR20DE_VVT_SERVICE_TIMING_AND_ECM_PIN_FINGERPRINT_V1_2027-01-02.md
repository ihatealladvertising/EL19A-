# EL19A VVT — MR18DE/MR20DE service timing and ECM pin fingerprint V1

**Date:** 2027-01-02  
**Target ECU:** Nissan Versa f501.bin / FID 8CMCKRN5 / SH7058-SH705822N  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned annotated listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Disposition:** strong physical system fingerprint match; use as a mechanical envelope and external-interface constraint. No raw ROM table has been assigned degrees/count, duty or position units from the service chart.

## 1. Executive result

The user's timing table matches Nissan service data for both the MR18DE and MR20DE families. The closest direct corroboration is the 2009 Versa MR18DE service specification (revision October 2008), with a matching 2009 Sentra MR20DE table and earlier MR18DE documentation using the same timing diagram family. The fingerprint is:

- Intake opening shifts from 8° ATDC at minimum position to 32° BTDC with VVT on.
- Intake closing shifts from 52° ABDC at minimum position to 12° ABDC with VVT on.
- The intake events both move 40° earlier in crankshaft coordinates.
- Intake duration remains 224° crank in both states.
- Exhaust opening (25° BBDC) and closing (7° ATDC) remain fixed; exhaust duration is 212° crank.

Thus the stock MR18/MR20 IVT phaser is a **single intake-cam phaser** with a nominal documented valve-event shift of 40 crank degrees, equivalent to 20 camshaft degrees of sprocket/cam rotation. It changes phase, not lobe duration. This is a physical constraint on the request path, not proof that a calibration table's raw Z values cover the full mechanical range.

## 2. Service-manual source confirmation

### 2.1 MR18DE — 2009 Versa

Nissan 2009 Versa MR18DE Engine Mechanical, Service Data and Specifications, page EM-227 / Valve Timing:

| Event | VVT minimum position | VVT control ON |
|---|---:|---:|
| Intake opens | 8° ATDC | 32° BTDC |
| Intake closes | 52° ABDC | 12° ABDC |
| Exhaust opens | 25° BBDC | 25° BBDC |
| Exhaust closes | 7° ATDC | 7° ATDC |

The source table encodes intake opening as `-8 (32)` and intake closing as `52 (12)`, with the parentheses denoting valve-timing-control ON. Read alongside the PBIC4542E timing diagram, that is the same physical timing pair shown above.

The 2007 Tiida MR18DE service chart shows the same 212°/224° duration pattern and the corresponding 8° ATDC to 32° BTDC and 52° ABDC to 12° ABDC endpoint notation. The 2009 Versa manual is the closest model-family reference for the user's Versa target.

### 2.2 MR20DE cross-family confirmation

The Nissan MR20DE service timing page uses the same PBIC4542E event diagram and the same six values: 212, 224, −8 (32), 52 (12), 7 and 25. This confirms the shared MR18/MR20 mechanical timing fingerprint in the cited service applications. It does not by itself establish identical ECM firmware, phaser oil flow, sprocket travel or calibration values across vehicles.

### 2.3 Derived geometry

Intake opening:
```
+8° ATDC  ->  -32° BTDC  = 40° crank advance
```

Intake closing:
```
52° ABDC  ->  12° ABDC   = 40° crank advance
```

Intake duration, using standard crank-angle event geometry:
```
minimum: 180° - 8° + 52° = 224° crank
VVT ON:  180° + 32° + 12° = 224° crank
```

Exhaust duration:
```
180° + 25° + 7° = 212° crank
```

These calculations agree with Nissan's explicit `b=224°` intake-duration and `a=212°` exhaust-duration fields. The intake opening and closing event movements independently establish the same 40° crank phase shift. Camshaft rotation is half crankshaft rotation, so 40° crank corresponds to 20° camshaft rotation.

Exhaust duration remains 212° by the service chart and its events are fixed. There is no exhaust-cam phaser represented in this fingerprint.

## 3. External ECM signal contract

The 2009 Z12 MR18DE Engine Control System service manual gives an explicit harness-to-ECM connector cross-reference:

The C11-family MR18DE wiring reference gives the more relevant connector-side sensor split:

| Signal | C11 harness connector | ECM terminal | Function |
|---|---|---:|---|
| Camshaft position sensor PHASE | F21 pin 3 | **65** | Camshaft phase signal input |
| PHASE sensor supply | F21 pin 1 | **78** | 5-V sensor supply |
| PHASE sensor ground | F21 pin 2 | **63** | Sensor ground |
| Crankshaft position sensor POS | F15 pin 3 | **61** | Crank/POS signal input |
| POS sensor supply | F15 pin 1 | **75** | 5-V sensor supply |
| POS sensor ground | F15 pin 2 | **62** | Sensor ground |

The C11 MR18DE ECM terminal inspection table separately identifies terminal **73** as the intake valve timing control solenoid output. A 2007 Versa MR18DE wiring/diagnosis manual independently traces the IVT solenoid output to ECM terminal 73 (connector F23 pin 2 in that manual's harness drawing). A 2009 Z12 MR18DE manual also maps PHASE to terminal 65 and IVT output to terminal 73, but uses different F26/F41 connector names. Those Z12 connector labels must not be transferred to the C11 harness.

The MR18DE system description says the ECM receives crankshaft position, camshaft position, engine speed and coolant-temperature inputs for intake-VVT control. The actuator hydraulically controls cam phase continuously while intake operating duration remains fixed. The solenoid is driven using ON/OFF pulse duty:
- Longer solenoid ON pulse width advances valve angle.
- Shorter ON pulse width retards valve angle.
- Equal ON and OFF pulse widths stop oil flow and hold the present cam position.

This is the most useful physical/control fingerprint for the F501 analysis. It separates the external POS/crank signal (C11 terminal 61) from the external PHASE signal (C11 terminal 65), while identifying terminal 73 as the IVT output. That lets the software input investigation be constrained to the distinct PHASE receiver, rather than misclassifying the known ICI0A crank/POS path.

**Applicability boundary:** these are same-engine C11 MR18DE service references plus a 2007 Versa service reference for terminal 73. The exact 2008 F501 ECM part-number/board net still needs its own harness/pin and PCB confirmation; these manuals do not identify the SH7058 package leads or prove PB5 is wired to terminal 73.

## 4. Correlation with the EL19A target path

The stock F501 target has a complete software command path to an SH7058 MCU PWM output:

```
0x0ADF2 / 0x0AF72
  -> sub_AE8CE paired lookups
  -> temperature and state selection
  -> FFFF1CA5 -> sub_AEC4A -> FFFF1012
  -> sub_AEE10: 0x0A452 request-conditioning P term
  -> FFFF1700
  -> sub_AF014: dynamic base + 0x0F48E coolant curve
  -> FFFF16E0 -> sub_AF17A
  -> FFFF1D74 -> post-sweep FFFF1D0A
  -> loc_AF538 -> ATUII_BFR7B_W (FFFFF592)
  -> SH7058 PB5 / TO7B
```

The match now has multiple independent layers:

| Fingerprint | Service-manual expectation | F501 target evidence | Match assessment |
|---|---|---|---|
| One variable intake cam | Intake events shift; exhaust events remain fixed | Channel-7B VTC-like command path; single-cam engine context | Strong architecture match |
| Phase feedback input exists | PHASE sensor signal expected at ECM terminal 65 | Software PHASE-to-MCU consumer not yet identified; ICI0A route is a crank/POS candidate | External function known; internal pin/path open |
| Solenoid output exists | IVT solenoid command at ECM terminal 73 | PWM buffer write to SH7058 PB5/TO7B | Strong output-function match; PCB net not proven |
| Duty controls phase | More ON time advances; less ON time retards; equal halves hold | Channel-7B timer compare and 0x0F48E output conditioning | Strong command-class match; MCU-to-terminal polarity still open |
| Temperature-dependent neutral behavior | Hydraulic phaser and solenoid response are temperature dependent | 0x0F48E is coolant-indexed; V6 A2L comparator calls mTVTBASE neutral-position duty ratio | Strong function/calculation analogy; physical duty still to be measured |

This strengthens the identification of the software subsystem as MR18DE-style intake IVT control. It does **not** establish that PB5 is wired to ECM terminal 73 on the actual F501 PCB, or that ECM terminal 65 reaches any particular SH7058 package pin.

## 5. What the physical fingerprint does to each calibration candidate

### 5.1 0x0AF72 — phase/request schedule candidate, not a degree map

The manual establishes a real mechanical phase range of 40° crank / 20° camshaft for the service-defined minimum-to-advanced endpoints. That is a valuable upper envelope for eventual interpretation.

F501 `0x0AF72` remains an 8×8 UBYTE temperature-gated request/correction surface:
- Y: the stock RPM query through `U8[FFFF85A4]`.
- X: `U16[FFFF8494] >> 8` under selector gates, otherwise forced `0xFF` (which clamps to the last X column).
- Z: raw, centered around `0x80`, with stock values reaching `0xBC` (188); the last RPM row is all neutral `0x80`.
- Paired with `0x0ADF2`, whose 64 cells are all `0x80`; normal pairing blends over the 60–70°C AN27 thresholds when the relevant state gates select it.

The service timing chart makes the interpretation “intake-phase request/correction” physically credible. It does **not** establish a linear conversion from raw Z to cam degrees, nor prove that any AF72 cell reaches the maximum 40° crank movement. The table is processed by `0x0A452`, dynamic-base arithmetic and `0x0F48E` before PWM generation. The raw AF72 value is not a direct solenoid-duty or cam-angle command.

Do not infer `40° / (188−128)`, a 0.6667° crank/count conversion, or any other raw-to-angle factor. The service timing span is the phaser's mechanical endpoint reference; the AF72 table's used operating range may occupy only a fraction of it.

### 5.2 0x0F48E — neutral/base-duty interpretation strengthened

F501 `0x0F48E` is an eight-point UBYTE curve on the −40 to +100°C AN27 coolant grid, with stock data:

```
[72, 80, 87, 96, 103, 107, 113, 131]
```

The target Channel-7B timer conversion is approximately 0.3900% per command count, with 12-V battery normalization. If shown only as arithmetic equivalents of the curve's own counts, those values correspond to:

```
[28.08, 31.20, 33.93, 37.44, 40.17, 41.73, 44.07, 51.09] %
```

These are **not asserted to be final coil-terminal duty values**: `0x0F48E` is added into the dynamic base/conditioned command before later normalization and output selection. The current target calculation and V6 RFCC `mTVTBASE/mTVTBASEL` declaration strongly support a coolant-indexed neutral-position/base-duty function.

The service manual's explicit “equal ON/OFF widths hold the present cam position” gives this term a useful physical anchor: an eventual complete command model should account for the hold/neutral operating point and its coolant dependence. But the `0x0F48E` contribution alone cannot be equated with 50% hold duty; the full summed command and actual electrical polarity must be recovered first.

### 5.3 0x0A452 — P-term conditioning stays separate

The service manual confirms that a cam-phase input exists in the expected ECM interface and that Nissan's intake VVT system uses cam/crank information. F501 `0x0A452` still only has a proven target calculation that multiplies the centered request delta by the lookup value and divides by 100. We have not traced measured PHASE into this calculation. The service data therefore makes the closed-loop question more important, but does not prove that `0x0A452` is a measured-position-error gain.

### 5.4 0x0ADF2 and 0x0EA5C

- `0x0ADF2`: all `0x80`, neutral companion to the request schedule. Preserve.
- `0x0EA5C`: eight zero cells; its secondary request-difference contribution is neutral in stock. Do not activate it based on the existence of a PHASE sensor or by analogy with other Nissan controllers.

## 6. Revised next discriminators

The service fingerprint narrows the next target-side work; it does not justify a tune-value change.

1. **PHASE receiver:** follow the MR18DE ECM terminal-65 PHASE input through the exact F501 board/net and identify the SH7058 package input, capture/port configuration, edge stream and its consumers. Do not reuse the crank/POS ICI0A path as PHASE without signal-source proof.
2. **IVT output net:** follow SH7058 PB5/TO7B through the F501 board driver to the C11 IVT solenoid connector input served by ECM terminal 73 (do not import the Z12 F41 pin label). Identify any transistor inversion so a higher MCU compare/duty is not automatically assumed to mean a longer ON pulse at the solenoid.
3. **Complete hold-duty calculation:** reconstruct every base, correction, supply-normalization and timer-polarity term through the actual terminal output. Check that the service-described equal ON/OFF hold point is represented by the complete command under the correct operating state.
4. **Physical angle limits:** use 0–40° crank advance (0–20° camshaft rotation) as the service mechanical envelope only after the minimum and advanced reference positions are confirmed for the exact fitted phaser/sprocket. It is not an AF72 raw axis conversion.
5. **Target schedule:** derive the engine's desired phase versus stock/Stage-1 RPM and its true normalized operating coordinate only after those coordinates are mapped. Then determine the required advance within the hardware envelope from valid engine torque/airflow/combustion evidence.

## 7. One-shot calibration consequence

This fingerprint is a major identification improvement, but the current conclusion remains **not ready for numeric VVT cell changes**. It gives us:
- exact engine-family timing fingerprint;
- the mechanical phase range and constant intake duration;
- expected ECU-side PHASE and solenoid connector terminals in the MR18DE service application;
- the actuator's advance/retard sign and the equal-on/off hold behavior.

It does not give us:
- F501 PCB net continuity from MCU PB5 to terminal 73;
- terminal65 to MCU input mapping and target PHASE consumer;
- final physical solenoid ON-duty from the MCU compare word;
- a target-proven conversion from AF72 raw Z to crank degrees;
- the engine-specific optimum cam schedule.

Given the one-shot constraint, retain stock VVT cells and axes until those joins or independently validated actuator/engine data close the missing transfer functions.

## 8. External sources

1. Nissan 2009 Versa MR18DE Engine Mechanical Service Manual, revision October 2008, EM-227 / Valve Timing. The table gives `a=212`, `b=224`, `c=-8 (32)`, `d=52 (12)`, `e=7`, `f=25`; parentheses mean valve-timing control ON.  
   https://manualzilla.com/doc/6016839/em-139---4-8-15-16-23-42
2. Nissan C11 MR18DE service wiring/ECU-diagnosis manual, EC-1005: PHASE F21-3 maps to ECM terminal 65; POS F15-3 maps to ECM terminal 61, with separate 5-V and ground pins. The ECM terminal inspection identifies 73 as the IVT solenoid output.  
   https://www.zinref.ru/avtomobili/Nissan/001_00_00_Nissan_Tiida_C11_Service_Manual_ENGLISH/587.htm
3. Nissan 2007 Versa MR18DE Engine Control System Service Manual, EC-173–175: longer ON pulse advances, shorter pulse retards, equal ON/OFF holds; the IVT solenoid output is ECM terminal 73 (F23 pin 2 in that manual's wiring).  
   https://ww2-secure.justanswer.com/uploads/fixurnissan/2011-06-30_192413_07_versa_p0075_ivt_solenoid.pdf
4. Nissan 2009 Z12 MR18DE Engine Control System Service Manual, EC-78/79 and EC-132–134: independent same-engine corroboration of the control algorithm and terminal 65/73 roles, but with variant-specific F26/F41 connector labels. Do not transfer those connector names to C11.  
   https://www.manualzz.com/doc/36272793/nissan-mr18de-engine-control-system-service-manual
3. Nissan MR20DE service timing data, SM9E-1B16U0 / EM-139 equivalent, same PBIC4542E diagram and values.  
   https://valvulita.com/sites/default/files/manual_de_servicio_nissan_mr20de.pdf
4. Nissan 2007 Tiida MR18DE service-data corroboration, EM-238/239.  
   https://www.carmanualsonline.info/amp/nissan-tiida-2007-service-repair-manual/289

Manuals are source-specific. The exact user's ECM hardware/connector variant still requires a part-number-matched service diagram and internal PCB net evidence. No web-derived values are imported into the ROM calibration.
