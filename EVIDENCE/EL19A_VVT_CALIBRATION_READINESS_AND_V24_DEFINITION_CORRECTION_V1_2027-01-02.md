# EL19A VVT calibration readiness and V24 definition correction V1

**Date:** 2027-01-02  
**Work order:** WO90395  
**Disposition:** V24 preview definition correction and readiness record only. No ROM bytes or calibration cell values changed. V23 remains the canonical working definition; V24 remains `NONCANONICAL_PREVIEW_NOT_APPROVED`.

## 1. Target and source pins

- Target: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N, 1 MiB.
- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Pinned Stage-16 annotated listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- Input V24 preview XML blob before this correction: `f31bb8d4a1d0c9a4728ec7acaaf53e5026f0d8f8`.
- Input V24 572-entry register blob: `2b0a3e2620ecd0d07af61b8d1b4a42fceff7ab1b`.
- Controlling static analysis: `EL19A_WO90375_FULL_CHAIN_SYMBOL_AND_CALC_XREF_V1_2027-01-01.md`, `EL19A_WO90375_AF72_OPERATIONAL_MODEL_AND_ONE_SHOT_READINESS_V1_2027-01-01.md`, and `EL19A_WO90375_PHASE_AND_AF72_TUNING_READINESS_RECONCILIATION_V1_2027-01-01.md`.

## 2. Result in one paragraph

The software command path is now adequately reconstructed to the SH7058 PB5/TO7B Channel-7B PWM output. The calibrated objects in that path are not all the same kind of surface: `0x0AF72` is a temperature-gated feed-forward request/correction surface with raw query and Z units; `0x0ADF2` is its all-`0x80` neutral companion; `0x0A452` contributes a centered-request P-term coefficient through a divide-by-100 calculation; `0x0EA5C` is a secondary request-difference term whose eight stock cells are all zero, so that contribution is neutral; and `0x0F48E` is a coolant-indexed output-conditioning curve with a strong Nissan neutral/base-duty function analogue. The actual cam-phase feedback input, physical solenoid connection, electrical/hydraulic transfer and torque-optimal phase schedule remain unproven. A software route to PB5 is not enough to calculate safe tune values.

## 3. Corrected V24 definition roles

| Address | Corrected definition role | Stock state / interpretation | Tuning disposition |
|---|---|---|---|
| `0x0AF72` | Channel-7B feed-forward request/correction surface B | 8×8 UBYTE. Y is the stock diagnostic-RPM query; X is `U16[FFFF8494] >> 8` or the `0xFF` clamp-to-final-column branch. Z remains raw; no degrees or duty conversion. Neutral companion is `0x0ADF2`; selected pair blends over 60–70°C under state gates. | Highest-priority request-schedule candidate, but HOLD before any cell edit: raw X meaning, raw-Z-to-phase direction/magnitude and active operating envelope are unresolved. |
| `0x0ADF2` | Channel-7B feed-forward neutral companion | 8×8 UBYTE; all 64 stock cells are `0x80`. It is the neutral endpoint for the paired lookup, not a proven cold-cam target. | Keep stock. Do not treat it as an adjustable target surface. |
| `0x0A452` | Channel-7B feed-forward request-conditioning coefficient surface; P-gain function analogue | 8×8 UBYTE. Target multiplies the centered request delta `FFFF1012 - 0x80` by the lookup result and divides by 100 before P-term staging at `FFFF16FC`. All eight RPM rows repeat, so the stock effect is effectively ECT-dependent. V6 RFCC `mMKPVTCL/mMKPVTC` is a strong P-gain function/calculation analogue, not exact symbol identity or unit transfer. | Hold before flash. No proven measured-phase error input; do not call this a verified closed-loop phase gain. |
| `0x0EA5C` | Secondary request-difference correction curve | 8×1 UBYTE, eight stock data cells `[0,0,0,0,0,0,0,0]`. It multiplies a request-difference term and offsets the result by neutral `0x80`; the zero lookup makes the contribution neutral in the stock ROM. It is not a 128-valued curve or active I-gain map. | Keep stock / no tuning authority in the current stock calibration. Do not activate by analogy. |
| `0x0F48E` | Channel-7B output-conditioning curve indexed by AN27 ECT | 8-point UBYTE on the target AN27 ECT grid, −40 to +100°C in 20°C steps. Target compare arithmetic is approximately 0.3900% per command count and uses 12-V-referenced battery normalization. V6 RFCC `mTVTBASE/mTVTBASEL` is a strong neutral-position duty-ratio function/calculation analogue; donor cells are not transferable. | Keep values stock pending physical output polarity, driver/coil transfer, neutral duty and phaser response. |
| `0x8F09/0x8F0A` | Paired-surface coolant blend thresholds | Values 120/110 on `FFFF84BA`, corresponding to 70/60°C in the AN27 raw-minus-50 representation. | Do not alter until thermal/oil-readiness behavior and branch/mode envelope are established. |

### 3.1 Axis handling

Preserve the target ROM axes and their current stock interpretations. The AF72/ADF2 Y query uses the stock diagnostic representation of 50 RPM/count on the established producer/PID path; AF72/ADF2 has a final 5,200-RPM knot and an all-neutral last row. The `0x0A452` Y axis is a separate stock RPM query extending to its own final knot. Do not project the planned Stage-1 RPM rescaling or a future redline back into stock definitions. Stage-1 RPM-axis rescaling remains a separate calibration operation.

The AF72/ADF2 X coordinate is the high byte of an A552-corrected TP-like internal state. It is not yet a proven load, airflow, throttle-angle or injector-time quantity. The forced `0xFF` query clamps to the final X column; it does not disable the table.

### 3.2 Request selection and temperature blending

The normal paired path blends the all-`0x80` `0x0ADF2` endpoint with `0x0AF72` over 60–70°C using `FFFF84BA` and ROM thresholds `0x8F0A=110` and `0x8F09=120`. This occurs only under the relevant selector/status gates. Alternate request sources, a neutral sentinel and a no-write/hold path can replace or retain the shared request state. A map lookup being evaluated does not by itself prove that a fresh command calculation was accepted.

## 4. Corrected control interpretation

The bounded target path is:

```
0x0ADF2 / 0x0AF72
    -> FFFF1708 / FFFF1707
    -> temperature selection / state gates
    -> FFFF1CA5 -> FFFF1012
    -> 0x0A452 P-term composition -> FFFF16FC
    -> sub_AEF70 -> FFFF1700
    -> sub_AF014 + 0x0F48E + battery normalization
    -> FFFF16E0 -> sub_AF17A -> FFFF1D74
    -> post-sweep FFFF1D0A
    -> ATUII_BFR7B_W / Channel 7B buffer
    -> PB5 / TO7B MCU output
```

Important distinctions:

- `FFFF103C` is initialized to neutral `0x80`; it is not established as measured cam phase.
- `0x0EA5C` is all zero in the stock image; the secondary correction is inactive/neutral.
- `FFFF16F0` accumulates a request delta under gates. It has not been shown to accumulate measured-cam-minus-target error.
- The strong `mMKPVTCL` and `mTVTBASE` donor matches establish useful function/calculation vocabulary, not transferable cell values or exact symbol identity.
- The target software output is PB5/TO7B. The path through the fitted ECU PCB driver to connector terminal 73 and the IVT solenoid is not yet established.

This is therefore a well-supported **feed-forward VTC-like command-generation path**, but a conventional closed-loop position controller has not been demonstrated.

## 5. Remaining calibration-readiness gaps

These are the gates between static ROM understanding and defensible one-shot calibration values.

1. **Actual cam-phase input:** trace ECM terminal 65 through the actual F501 PCB to an MCU input and identify the cam-edge timing/measurement consumer. The active ICI0A capture route is a crank/POS candidate, not the proven PHASE receive route.
2. **Physical output join:** identify the fitted board revision and trace PB5/TO7B through the driver to terminal 73 / the intake IVT solenoid. Establish output polarity, electrical idle state, current limiting and coil response.
3. **Command-to-phaser transfer:** establish which command direction produces advance/retard and the magnitude and time response versus RPM, oil temperature, oil pressure, supply voltage and operating state. Timer compare is not physical coil duty or cam angle.
4. **AF72 query meaning:** resolve the `FFFF8494 >> 8` TP-like coordinate and all alternate request/mode gates. Do not substitute calculated load or a donor RPM×load definition without an operand-level target conversion.
5. **Neutral and thermal readiness:** distinguish the AN27 temperature used for request blending and the ECT-indexed base curve from actual oil temperature / hydraulic readiness. Verify how base/neutral duty behaves across the engine's real thermal envelope.
6. **Engine-specific target optimization:** obtain a validated engine-specific cam-position/torque/airflow schedule or characterize the engine's optimum schedule independently. No A2L, XDF, XML donor or patent can determine the optimum cells for this engine.
7. **Operating-range coverage:** only after the independent Stage-1 RPM-axis change is specified, verify the VVT request and conditioning surfaces have valid coverage throughout the intended range. The present AF72 final row is neutral at/above its stock final knot; that stock behavior must not be confused with the future regridded surface.

## 6. One-shot readiness decision

**Not ready for numeric VVT cell changes.** The software calculation chain and the function classes of the strongest calibration objects are now sufficiently clear to make the V24 definition honest and useful. They do not establish the physical transfer needed to predict a cell's cam-angle, torque or solenoid effect. Given the one-shot/no-iterative-flash constraint, preserve the current stock data and wait for the missing transfer/measurement evidence rather than make a blind change.

The highest-value next discriminator is not another broad map scan. It is a reliable command-to-phase relationship from existing validated measurement data, a part-matched ECU hardware source, or a separately characterized actuator/engine dataset.

## 7. V24 definition changes and preservation

This WO corrects V24 preview labels/descriptions for the request surface, neutral companion, P-term coefficient and zero secondary term. It does not change any calibration data bytes, storage addresses, geometry, axes, axis values, scaling formulas or target ROM contents. The V24 preview remains noncanonical and unapproved; V23 remains the canonical working XML/XDF pair.

The V24-specific workflow is responsible for regenerating the companion XDF and manifest after the XML update. Workflow pass/fail, final XML/XDF hashes and readback are recorded in the WO closeout. GUI loading is not inferred from automated validation.

No ROM, ECU, hardware, vehicle or flash operation was performed.
