# EL19A MAF transfer and K-multiplier reconnaissance — 2026-12-23

**Disposition:** RECORD_ONLY; priority gap clarification and donor-pattern comparison. No XML promotion, no work-order status changes, and no new scanner/tool work.  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, big-endian, 1 MiB.  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.


> **Current interpretation update — 2026-12-23:** The earlier categorical exclusion of 0x0FEE0 from the MAF candidate set is superseded by the conditional pin/ADC reassessment below. The target ETC target-vs-actual-TPS consumer remains established; the physical input signal and table output units do not. Keep the object raw/provisional pending the ECM-connector-to-MCU net proof.

## 1. Executive result

The target MAF sensor voltage/frequency-to-airflow transfer curve and a global airflow-to-load K scalar are **not yet identified**. This note separates four different things that have previously been easy to conflate:

1. A physical MAF sensor transfer curve (sensor signal → airflow).
2. A global airflow-to-load K gain (airflow and RPM → calculated load).
3. A main fuel-compensation map that scales calculated load/base fuel.
4. Injector-timer coefficients and diagnostic AFM/P0101 operands.

The best existing EL19A fuel-compensation candidate is `0x0A552`; it is not proven to be the global MAF K scalar. `FFFF134E` is another K-like coefficient because it directly enters injector timer construction, but its physical role/units remain open.

## 2. New same-processor donor reference: `19BE2A.xdf`

The repository's `19BE2A.xdf` identifies a separate VQ40DE SH7058 application. It provides useful *structural examples*, not direct EL19A definitions:

### MAF transfer example

- Donor table: `0xFD42`, 64×1 UWORD.
- X-axis: 64 voltage points from 0.00 to 4.92 V (approximately 0.078 V steps).
- Z conversion: raw UWORD / 175 = g/s.
- Description identifies it as the donor's master MAF voltage-to-airflow curve.

This confirms that a 64-point UWORD voltage-indexed MAF curve is a real SH7058 calibration form. It does **not** prove that the EL19A has the same table, address, voltage step, multiplier or g/s values.

### Airflow-to-load K example

- Donor `0x9382`: UWORD “Load calculation - airflow-to-load constant (K)”; donor formula is `load = K × airflow / RPM`.
- Donor `0x8A73`: separate UBYTE multiplier in the airflow-to-load step.
- Donor `0x8936`: intake strokes/revolution divisor input (donor describes 3 for its six-cylinder VQ40 application).

These are separate source-local donor definitions. Their values, addresses, stroke factor and arithmetic must not be transplanted to the MR18DE EL19A.

### Main fuel compensation example

The same donor XDF defines a separate 16×16 UBYTE main fuel-compensation map at `0xA2D1`: rows RPM, columns throttle-load estimate, with `raw / 128 × 100%` and 100% neutral. This is a map applied to calculated load/base fuel, not the scalar K above.

Source: `19BE2A.xdf` (repository root).

## 3. EL19A MAF path — what is actually established

### Reported PID 0x10

- `FFFF84A8` is the software value serialized as OBD Mode 01 PID 0x10.
- The serializer multiplies it by ROM byte `0x8438 = 0x5C` before formatting the PID response.
- That `0x5C` is a diagnostic-response formatting factor. It is **not** the sensor transfer multiplier, a g/s conversion proven for the upstream table, or the global K scalar.

The acquisition/input identity behind the software MAF report remains open. Current artifacts describe `FFFF17B6` as ADC-derived, but disagree on the exact acquisition instruction/peripheral path: the WO90355 scratch trace records `sub_2AA64` / ADC0 `FFFFF808`, while a later endpoint-path register row lists `sub_253C0` / ADCR2_B `FFFFF859`. Keep the source/pin identity unresolved until the writer set and hardware channel mapping are reconciled.

### The 64-point EL19A object `0x0FEE0) is not presently a MAF transfer promotion

- Geometry: 64×1 UWORD BE.
- Target lookup: `FFFF184C << 4` → `sub_22E98(0x0FEE0)` → `FFFF84A6` → `FFFF1840` → first-order lag `FFFF1810`.
- The target ETC batch evidence places this path in the throttle target/feedback loop: `FFFF1810) is the filtered target-side state consumed by `sub_36E02` against `FFFF1820). It is therefore **not safe to label `0x0FEE0` as the MAF voltage-to-g/s transfer curve** merely because it shares the donor's 64×1 UWORD geometry and sits in the reported-MAF software path.
- The physical source identity of the ADC-derived query and the units of the curve remain unresolved. The target ETC role is strong enough to keep this object out of the MAF-transfer slot absent new contradictory target evidence.

The P0101/AFM monitor uses a separate branch with `0x10A84/0x10AA4`, `0x0F712/0x10F8A`, `0x0E9FC`, `0x0F12E` and `0x0EE96`. Its shared normal-control counterpart updates `FFFF857A`; those curves are not established as the physical MAF transfer either.

**MAF disposition:** no EL19A table currently has verified sensor input voltage/frequency, g/s output and downstream engine-load/fuel use together. Preserve the donor 64×1 UWORD shape as a candidate search template only.

## 4. EL19A K-multiplier and fuel-multiplier candidates

### A. Global airflow-to-load K

No EL19A scalar with a verified reader and the donor meaning `load = K × airflow / RPM` has been identified.

- The VQ40 donor's `0x9382` and `0x8A73` are not EL19A matches based on address alone.
- The earlier donor `mKAPPA` candidate at `0x883A` is rejected as a fuel K: target evidence shows it is a weight in a VSS-conditioned correction blend, producing `FFFF2A6E` / `FFFF2876`.
- `0x8438` is a PID 0x10 serializer scale, not K.
- `0x8578/0x8E64` participate in an ADC0/battery-dependent timer-offset path, not an airflow-to-load gain.
- `FFFF1471` is dynamic runtime state, not a ROM K calibration.

**Disposition:** global EL19A airflow-to-load K remains NOT LOCATED.

### B. Main fuel-compensation map — strongest EL19A candidate

`0x0A552` is the best currently supported EL19A candidate for the *main fuel compensation* concept:

- Geometry: 16×16 UBYTE.
- Payload range: 112–138; raw 128 is the neutral 100% point.
- Current V23 display: `Data_Pct_x0p78125` (raw × 0.78125%).
- Y axis `0x0E291): target RPM scale ×50.
- X axis `0x0E339): raw query, supplied from a target-derived runtime state; physical load/throttle meaning is not fully closed.
- Target lookup result contributes to `FFFF8496` in `loc_28C5A`; `sub_20DCE` mirrors that word to `FFFF8494`, which is subsequently used by the per-cylinder fuel computation path `sub_5425C`.

The 16×16 shape, RPM/throttle-load-style axes, values centred on 128, and 100%-neutral conversion closely resemble the donor's `0xA2D1` main fuel-compensation map. This is a **strong functional analogue**, not proof that it is the global airflow-to-load K scalar, and the full final physical effect of `FFFF8496/FFFF8494` is not completely named.

### C. Injector timer coefficient — separate K-like lead

`FFFF134E` is assembled from the `0x0F072/0x0F082` callback/lookup path and is directly multiplied in the injector timer-building routine `sub_4A784`, with the result contributing to per-channel timer values. It is therefore a high-value coefficient to understand, but its units and semantic role are unresolved; the same coefficient also appears in separate correction paths. Do not title it global K without a stronger formula/consumer match.

### D. AFM / P0101 operands

- `0x8307 = 0xB3` is consumed in the P0101/AFM monitor branch after several lookups and contributes to `FFFF1094`.
- `0x830B = 0x2D` scales a difference involving `FFFF1810) and unresolved `FFFF1820) in the AFM/load-level monitor.
- Neither operand is a verified sensor transfer point or global K scalar; both remain raw provisional monitor coefficients.

## 5. Ranked next evidence targets

1. **Resolve the actual writer/channel for `FFFF17B6` and its physical pin/signal.** Reconcile the two documented ADC acquisition routes and identify whether the channel is the MAF sensor, throttle feedback, or another analog input. This is the decisive prerequisite for a voltage-indexed transfer.
2. **Backtrace the target PID 0x10 path and the normal load/fuel path independently.** Identify where actual airflow enters the engine-load calculation, rather than assuming the diagnostic serializer's input is the same variable used by normal fueling.
3. **Search for the global K by arithmetic role, not donor address/name.** Find the target multiplier(s) in the airflow × coefficient ÷ RPM (and any per-intake-stroke normalization) calculation. Verify both the source airflow variable and the final load consumer.
4. **Close the `0x0A552` and `FFFF134E` semantic boundary.** Establish the exact query domain and downstream physical quantity for the former, and the role/unit of the latter in injector timer calculation.

Reuse the existing WO90233 / WO90272 / WO90366 evidence. Do not repeat their completed bounded work, change their lifecycle, or create a broad scanner task. The V23 XML is unchanged by this note.

## 6. Evidence references

- `19BE2A.xdf` and `19BE2A_tuning_guide.html` — donor examples for MAF transfer, main fuel compensation and load K.
- `WO90355_scratch/WO90355_MAF_TRACE.md` — EL19A ADC/reporting path and boundaries.
- `EVIDENCE/EL19A_0x65XXX_0x6FXXX_ETC_BATCH_SOLVE_V1.md` — target ETC / throttle target loop and `0x0FEE0` placement.
- `EVIDENCE/EL19A_DTC_SIGNAL_ACTUATOR_ENDPOINT_PATHS_V1.tsv` and `EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md` — reported-MAF and P0101/AFM branch boundaries.
- `EVIDENCE/EL19A_CID1208_FFFF8496_MODE22_AXIS_DEPENDENCY_AUDIT_V1.md` — `0x0A552` → `FFFF8496` → `FFFF8494` relationship.
- `EVIDENCE/EL19A_WO90228_0F072_0F082_SINK_FOLLOWTHROUGH_V21.md` — `FFFF134E` coefficient path.
- `EVIDENCE/EL19A_WO90228_0EA54_VSS_CORRECTION_CHAIN_V17.md` — `0x883A` VSS-weight disposition.
- `EVIDENCE/EL19A_WO90228_INJECTOR_OFFSET_PRODUCER_V11.md` — battery-dependent injector timer offset path.
- `CONTROL/WO65297.md` — earlier bounded MAF/K no-match, retained as historical context but superseded by the more recent target consumer evidence where explicitly corrected.


## 7. 2026-12-23 conditional pin / ADC reassessment — supersedes the earlier MAF exclusion

### 7.1 Physical connector evidence and the exact assumption

The 2007 and 2010 Nissan Versa C11 MR18DE service-manual material checked for this review identifies ECM connector terminal **F11-45** as the MAF sensor signal. The 2010 wiring path also identifies sensor connector F31-4 to ECM F11-45. These are same-platform / same-engine-family references around the target 2008 Versa; they are corroborating documentation, not a direct 2008 target-harness continuity test.

The current hypothesis is therefore explicitly conditional:

> **If target ECM terminal F11-45 is wired to SH7058 ADC0 channel AN4, the selector-4 ADC path below is MAF-sourced.**

Do not conflate ECM connector terminal F11-45 with an SH7058 package pin numbered 45. AN4 is the MCU's ADC channel designation; the documented SH7058 FP-256H package pin for AN4 is package pin 90. The required board-level bridge is F11-45 → ECU PCB net → MCU AN4. That bridge has not yet been physically demonstrated.

### 7.2 Correct target-side ADC acquisition attribution

The better-supported EL19A software acquisition is:

- loc_252A0 calls sub_2AA64 with selector 0x04 (call at 0x252A4, delay-slot selector setup at 0x252A6).
- sub_2AA64(4) selects ADC0 and reads ADDR4 at FFFFF808.
- The caller executes three SHLR2 operations at 0x252AC..0x252B2; each shifts right by two, giving a net >>6.
- The normalized word is stored at U16[FFFF17B6] at 0x252B4, then copied through the FFFF848E staging path.

This corrects the conflicting row in EVIDENCE/EL19A_DTC_SIGNAL_ACTUATOR_ENDPOINT_PATHS_V1.tsv that attributes FFFF17B6 to sub_253C0 / ADCR2_B. The bounded direct-callsite evidence for sub_253C0 instead places selectors 0x1B and 0x1F on AN27/AN31 temperature-input paths. Keep the selector-4 / ADC0 / ADDR4 attribution; do not merge it with those NTC paths.

There is also an independently documented copy/snapshot relationship involving FFFF848E from FFFF8484. The complete writer set and update precedence for FFFF848E, and the alternate query adjustment under FFFF35C6.bit7, remain open. Therefore the ADC4-to-query path is target-traced, but a single-writer claim is not made.

### 7.3 What 0x0FEE0 demonstrably does — and what that does not settle

Target structure and mechanics:

- ROM span: 0x0FEE0–0x0FF5F, 64×1 big-endian UWORD (128 bytes).
- Payload SHA-256: 71cf0268e20b79013e347f52ee20ee2c15839c0ffbb8f045e30327ad7fe87be7.
- The 64 values are monotonic nondecreasing (59 distinct values), from 0 to 62,195.
- Query path: U16[FFFF184C] << 4 → sub_22E98(0x0FEE0) → FFFF84A6 → clamp into FFFF1840 → first-order lag into FFFF1810.
- sub_22E98 uses the bounded table helper contract, including a 0x3F00 threshold and a saturated endpoint read at the last UWORD. Do not publish a physical voltage axis or exact breakpoint grid: the complete interpolation-grid derivation remains unresolved.
- sub_36E02 compares filtered FFFF1810 with FFFF1820, the actual-TPS feedback value, in the ETC loop. That proves an ETC target/feedback consumer for the transformed output.

The ETC consumer does **not**, by itself, identify the physical source on ADC0 channel 4. If F11-45 really reaches AN4, the same conversion path is MAF-sourced and is a strong candidate for a MAF-related control/air-quantity conditioning function. It is not yet proven to be a direct voltage-to-g/s sensor transfer: the output is used in the ETC target-vs-actual-TPS loop, the table's engineering unit is unknown, and FFFF848E has an additional source/copy issue to reconcile.

The separate reported-MAF result FFFF84A8 is calculated from the FFFF1840 path with further adjustment using FFFF1CD4 and helper arithmetic. PID 0x10 serialization then applies ROM[0x8438] = 0x5C. That serializer factor is not, by itself, a physical table scale. No direct g/s conversion is promoted from it.

The P0101 monitor sub_76736 remains a separate branch using FFFF9888, FFFF84FA, FFFF10BC and its own lookup family; it does not directly read 0x0FEE0 or FFFF84A8.

**Current 0x0FEE0 disposition:** strong *conditional* MAF-input / MAF-related conditioning candidate if F11-45→AN4 is confirmed; ETC output consumer is established; physical source, complete query grid, output unit and direct g/s meaning remain unverified. Do not promote a MAF g/s title, scaling or physical voltage axis in V23 on this evidence alone.

### 7.4 Fuel and K separation

The MAF/ETC/PID path is still not joined to the normal fuel inputs FFFF8494 or FFFF1024. In particular, do not infer that the PID 0x10 or P0101 branch is the airflow input to the main injector calculation.

What is now established on the fuel side:

- FFFF1C9A is a high-confidence **runtime Q14 multiplicative operand** consumed by sub_5425C; it is produced by the runtime calculation around loc_4E144 (store at 0x4E1F8), not a static ROM K scalar.
- sub_5425C selects FFFF8494 or FFFF1024 according to FFFF8613+2.bit0. With the observed auxiliary FFFF1471 = 0x80 (Q7 unity), the nominal multiplicative relation is selected input × FFFF1C9A / 16,384. The physical units of the selected input and the full mode/state semantics remain unresolved.
- The runtime producer combines state-dependent operands including FFFF1C9E, FFFF1548 and FFFF1C9C; the zero-filled 0x10E8A correction path is not evidence for a fixed global K.
- 0x0A552 remains the strongest main fuel-compensation surface: 16×16 UBYTE, raw 112–138, neutral 128; its result contributes to FFFF8496, mirrored to FFFF8494, which is consumed by the injector calculation. Its X-query's physical meaning remains unresolved. It is not a global airflow-to-load K.
- FFFF134E remains a separate timer-builder coefficient reused in temperature-query paths; do not call it global K or injector-flow constant.

**K disposition:** global airflow-to-load K and a calibrated injector-flow constant remain **NOT LOCATED**. FFFF1C9A is a runtime injector-calculation multiplier, not the missing global airflow-to-load K. 0x0A552 is a fuel compensation map, not that scalar.

### 7.5 Remaining bounded proof steps

1. Verify the target harness/PCB net from ECM F11-45 to MCU AN4 (or document a different destination). Connector numbering alone is not the MCU channel map.
2. Reconcile all writers and timing for FFFF17B6, FFFF848E and FFFF184C, including the FFFF35C6.bit7 alternate branch.
3. Close the sub_22E98 breakpoint grid and the physical meaning of the 0x0FEE0 output before any g/s or voltage-axis promotion.
4. Trace any proposed join from this MAF-related path to FFFF8494/FFFF1024 at the target instructions; otherwise keep the reporting/ETC and normal-fuel branches separate.
5. Continue global-K identification from the actual airflow × coefficient ÷ RPM calculation and its load consumer, not from donor names, address matches or a runtime injector operand.

No ROM, LST, A2L, XML, V22/V23 calibration, workbook, scanner/tool, or work-order lifecycle status was changed by this reassessment. This section supersedes the earlier blanket statement that the 0x0FEE0 MAF hypothesis was rejected; it does **not** supersede the established ETC target/feedback consumer or promote a physical MAF transfer.
