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

The corrected target attribution is `loc_252A0 -> sub_2AA64(selector 0x04) -> ADC0 ADDR4 (FFFFF808) -> >>6 -> U16[FFFF17B6]` at `0x252B4`. That sample is staged at `FFFF848E), then copied by the 10-byte `sub_20DCE` snapshot from source `FFFF848A` to destination `FFFF8480`, mapping `FFFF848E` to `FFFF8484`. P0102 (`sub_76448` / `sub_7652C`) and P0103 (`sub_7631A`) directly test `U16[FFFF8484]` on opposite low/high sides using ROM-indirect thresholds. The earlier `sub_253C0` / ADCR2_B attribution is incorrect for this selector-4 path; that helper's traced selectors 0x1B and 0x1F belong to the separate AN27/AN31 temperature paths. The ECU connector / PCB net to MCU AN4 remains a physical-hardware question.

### The 64-point EL19A object `0x0FEE0` is a conditional MAF-source control-conversion candidate

- Geometry: 64×1 UWORD BE, extent `0x0FEE0–0x0FF5F`.
- Query: `q = U16[FFFF184C] << 4` into `sub_22E98(0x0FEE0)`; the helper's index is `floor(q/256) = floor(FFFF184C/16)`, giving effective FFFF184C breakpoints `0,16,…,1008`. At q >= `0x3F00` (FFFF184C >= 1008), the helper returns element 63.
- The result stages through `FFFF84A6`, clamps into `FFFF1840), and enters the first-order filter at `FFFF1810`.
- The same transformed output is consumed in the ETC target/feedback comparison path. That consumer is established, but `FFFF1820` is only proven as the comparison operand; its physical signal identity is not established.
- P0102/P0103 independently diagnose the ADC4 sample: the snapshot maps `FFFF848E` to `FFFF8484`; `sub_76448`/`sub_7652C` (P0102) use low-side comparisons, and `sub_7631A` (P0103) uses a high-side comparison on that same UWORD. This strongly supports an ECU MAF-circuit diagnostic input while not proving the connector/PCB net from F11-45 to MCU AN4.
- This makes `0x0FEE0` a strong *conditional MAF-source control-conversion candidate*, not a proven standalone sensor-voltage-to-g/s curve. Output units, exact physical voltage scaling and direct airflow units remain unresolved.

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

The 2007 Nissan Versa MR18DE service manual identifies ECM connector terminal **F11-45** as the MAF sensor signal. This is same-platform evidence around the target 2008 Versa, not a direct 2008 target-harness continuity test. A separate later Versa connector reference associates sensor connector F31-4 with ECM F11-45, but its engine-variant applicability to this MR18DE target is not established here.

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
- sub_36E02 compares filtered FFFF1810 with FFFF1820 in the ETC loop. This proves an ETC target/feedback comparison consumer; FFFF1820's physical signal identity remains unresolved.

The ETC consumer does **not**, by itself, identify the physical source on ADC0 channel 4. If F11-45 really reaches AN4, the same conversion path is MAF-sourced and is a strong candidate for a MAF-related control/air-quantity conditioning function. It is not yet proven to be a direct voltage-to-g/s sensor transfer: the output is used in the ETC target-vs-feedback comparison, FFFF1820's physical identity and the table's engineering unit are unknown, and FFFF848E has an additional source/copy precedence question.

The separate reported-MAF result FFFF84A8 is calculated by the active target branch as Q=floor((A+D+X)/2), where A=FFFF1840, D=FFFF1CD4 and X=FFFF1822. A conditional +1 is applied when Q==X and A+D>Q; the result is UWORD-saturated, then ROM[0x96A0]=0 is subtracted with a zero floor. PID 0x10 serialization applies the byte read at ROM address 0x8438 (0x5C). The units of D and X and the physical meaning of the resulting internal value remain unresolved, so this is not proof of a direct table g/s scale.

The P0101 monitor sub_76736 remains a separate branch using FFFF9888, FFFF84FA, FFFF10BC and its own lookup family; it does not directly read 0x0FEE0 or FFFF84A8.

**Current 0x0FEE0 disposition:** strong *conditional* MAF-input / MAF-related conditioning candidate if F11-45→AN4 is confirmed; the effective software query grid is now established, but the physical source bridge, voltage axis / AVref, output unit and direct g/s meaning remain unverified. Do not promote a MAF g/s title, scaling or physical voltage axis in V23 on this evidence alone.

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
2. Reconcile remaining writers/timing for FFFF848E and FFFF184C, including the FFFF35C6.bit7 alternate branch; the selector-4 acquisition and P0102/P0103 diagnostic bridge are now traced.
3. The software breakpoint grid for 0x0FEE0 is closed at effective FFFF184C knots 0,16,…,1008. The physical input voltage scale and table output units remain open.
4. Trace any proposed join from this MAF-related path to FFFF8494/FFFF1024 at the target instructions; otherwise keep the reporting/ETC and normal-fuel branches separate.
5. Continue global-K identification from the actual airflow × coefficient ÷ RPM calculation and its load consumer, not from donor names, address matches or a runtime injector operand.

No ROM, LST, A2L, XML, V22/V23 calibration, workbook, scanner/tool, or work-order lifecycle status was changed by this reassessment. This section supersedes the earlier blanket statement that the 0x0FEE0 MAF hypothesis was rejected; it does **not** supersede the established ETC target/feedback consumer or promote a physical MAF transfer.


### 7.6 2026-12-23 follow-up — P0102/P0103 bridge, exact 0x0FEE0 grid and PID-10 equation

The selector-4 ADC path now has a direct diagnostic bridge in addition to the target MAF-reporting path:

- `loc_37E18` copies the ADC4-normalized word from `FFFF17B6` to `FFFF848E`.
- The 10-byte `sub_20DCE` copy uses source `FFFF848A` and destination `FFFF8480`; the byte/word at source offset +4 (`FFFF848E`) becomes destination `FFFF8484`.
- P0102 slot 133 is evaluated by `sub_76448` and `sub_7652C`. Both read `U16[FFFF8484]` and take low-side paths against ROM UWORD thresholds at `0x914E) and `0x9150`.
- P0103 slot 134 is evaluated by `sub_7631A), which reads the same `U16[FFFF8484]` and takes its high-side path against ROM UWORD threshold at `0x9146).
- Other status, presence, enable, debounce and operating-state conditions remain part of these monitor decisions. The values of the three ROM-indirect thresholds are not stated here.
- P0101's `sub_76736` monitor is separate; it does not directly read `0x0FEE0` or `FFFF84A8).

For the active PID-10 calculation path, the target ROM contains `ROM[0x8B60] = 1` and `U16[0x96A0] = 0). At `loc_3709C`, with A=`U16[FFFF1840]`, D=`U16[FFFF1CD4]` and X=`U16[FFFF1822]`, the two `sub_220C0` lookups return 2 for this branch and `sub_21BE4` divides by 2:

`Q = floor((A + D + X) / 2)`.

The code increments Q by one only when Q equals X and A+D is greater than Q, then UWORD-saturates it. It subtracts the zero floor at `0x96A0` and writes the final value to `FFFF84A8). The Mode 01 PID 0x10 serializer multiplies that value by the byte read at `0x8438` (0x5C) before emitting the PID payload. This does not make the `0x0FEE0` ordinates directly g/s: D, X and the internal output units remain unresolved.

**Current disposition:** ADC4 is the target software input used by the P0102/P0103 MAF-circuit diagnostic pair. Its same-family connector identity remains conditional on the unverified F11-45 → PCB net → MCU AN4 bridge. The 0x0FEE0 effective query grid is now closed, but the physical voltage axis, Z engineering unit and normal-fuel join remain OPEN. Keep the object raw/provisional; no voltage or g/s XML scaling is justified.

### 7.7 2026-12-23 donor MAF-curve comparison — `mQTBL` and EL19A `0x0FEE0`

This adds donor comparison to the conditional target-side evidence in §§7.1–7.6.

**Pinned A2L declaration facts (WO70008):**

- V6 A2L `64811000p2_m.a2l`: `mQTBL` at `0x0E36C`, description “Inhalation air quantity conversion table”, `CURVE`, `REC_UWORD_C`, 64-point `FIX_AXIS`, MSB-first UWORD storage.
- Juke A2L `RFCC_2XHK19BDF1.a2l`: `mQTBL` at `0x13984`, equivalent 64-point UWORD / fixed-axis declaration and intake-air-quantity description.
- Both A2Ls use a fixed voltage axis converted as raw × 0.08 V, spanning 0.00–5.04 V. Their ordinate conversion is identity; do **not** read the A2L declaration as a g/s scale.

**Payload-shape corroboration:**

- WO70008 independently verifies that the Juke declaration maps to the S19 payload at `0x13984–0x14003`: 128 bytes / 64 BE UWORDs, monotonic nondecreasing, 59 distinct values, first 0, last 61,939.
- EL19A `0x0FEE0–0x0FF5F` is likewise 128 bytes / 64 BE UWORDs, monotonic nondecreasing, 59 distinct values, first 0, last 62,195.
- `JUKE_1TV1B_DAMOS_CROSS_INDEX_V1.md` records Pearson `r=0.999932` for Juke `mQTBL` versus EL19A `0x0FEE0`. This is a near-identical normalized shape report, not byte identity. The raw pair calculation is not reproduced in that cross-index file.
- The V6 declaration is useful independent documentation of the same symbol/axis design, but its A2L↔HEX payload pairing remains NOT VERIFIED. The function-level dual-donor matcher result remains unreproduced at raw-pair level (WO70008).

**Comparison to the EL19A target path:**

The target has a proven 64-entry lookup and effective software index knots `FFFF184C=0,16,…,1008`. This is compatible with a 64-point indexed conversion curve. It is also numerically suggestive of the donors' 0.08 V spacing if the target query can be shown to represent ADC counts with a matching reference conversion. That last condition is not proven: the full writer/update precedence of `FFFF184C`, its alternate `FFFF35C6.bit7` branch and the physical ADC reference remain open. Do not assign 0.08 V per 16 target query units yet.

Combined with the selector-4 ADC0/ADDR4 acquisition and P0102/P0103 use of the same ADC4-derived sample, this donor comparison makes `0x0FEE0` the **strongest current EL19A MAF-related 64-point conversion/conditioning candidate**. It still does not establish a direct sensor-voltage-to-g/s transfer: the physical F11-45→AN4 board connection, target Z units, complete source precedence and normal-fueling join remain unresolved. The established ETC target/feedback comparison remains part of the target-side evidence and is not withdrawn.

**Disposition:** retain `mQTBL` as a donor comparison hypothesis only. No V23 XML name, physical voltage axis, g/s conversion, ROM change or work-order lifecycle change. Keep `0x0FEE0` raw/provisional pending target-side physical/input/output closure.

