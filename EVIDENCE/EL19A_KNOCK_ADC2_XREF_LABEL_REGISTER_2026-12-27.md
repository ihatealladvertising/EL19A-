# EL19A A/D2 / knock / misfire cross-reference label register — 2026-12-27

## Status and decision

**RECORD_ONLY; external and donor cross-reference reconciliation.** The SH7058 target trace proves an A/D2 / DMAC2 acquisition path sampling the MCU's AN24/AN25 result pair. MR18DE service literature independently proves a knock-sensor signal circuit at ECM terminal 37 and a separate sensor shield/ground circuit at terminal 40. No board-level schematic, PCB net trace, or MCU-pin cross-reference has been found that connects ECM terminal 37 to AN24 or AN25.

Accordingly, the physical knock-sensor identity of either ADC lane is **NOT MAPPED**. The association is a plausible subsystem hypothesis, not a target-proven pin assignment. This note assigns precise software/hardware labels where justified and records the remaining semantic gap. It does not reopen the closed bounded static scope of WO90278.

**Protected-file boundary:** no ROM, LST, A2L, XDF, calibration XML, calibration values, axes, scalings, workbook, tool, CI or test file was changed. The current V23 XML/XDF pair remains under its separate V24 release-integration gate. The labels below are an evidence register, not an instruction to bypass that gate.

## Label vocabulary

| Tag | Use |
|---|---|
| **TARGET-PROVEN** | Directly established by the pinned f501 target ROM/listing and SH7058 register decode. |
| **VEHICLE-XREF** | Established by MR18DE service documentation at the engine/ECM connector level; not an MCU die-pin assignment. |
| **DONOR-ONLY** | A2L/XDF symbol, address, geometry, or description from another Nissan ECU/application; not an EL19A RAM alias. |
| **ARCHITECTURE-CONTEXT** | Patent or tuning-document description useful for distinguishing subsystem stages; not proof of EL19A implementation. |
| **HYPOTHESIS** | Plausible cross-source interpretation without the required target-side or board-level bridge. |
| **UNRESOLVED / NOT-MAPPED** | The evidence does not establish the identity or relationship. |

## 1. Target-proven A/D2 / DMAC2 objects and recommended labels

| Target object | Recommended evidence label | Status and basis |
|---|---|---|
| `sub_43964` / rearm at `loc_43B30` | **A/D2 two-lane DMA acquisition setup** | **TARGET-PROVEN.** Programs SAR2=`FFFFF840`, DAR2=`FFFF885C + 0x80 × U8[FFFF1A6C]`, DMATCR2=`0x80`, CHCR2=`0x010D110D`; global DMA enable is set through `sub_246EC → sub_25898` / DMAOR `FFFFECB0`. |
| `ADCSR2=0x59`, `ADCR2_B=0x3F` | **SH7058 A/D2 continuous scan configuration** | **TARGET-PROVEN** firmware values; decoded using the SH7058 hardware manual. ADM=`01`; CH=`001` selects AN24 and AN25 in the documented A/D2 channel-selection table. |
| `FFFFF840–FFFFF841` / ADDR24 | **AN24 A/D2 result word** | **TARGET-PROVEN** as the silicon result register for input AN24. Physical sensor source is **NOT MAPPED**. |
| `FFFFF842–FFFFF843` / ADDR25 | **AN25 A/D2 result word** | **TARGET-PROVEN** as the silicon result register for input AN25. Physical sensor source is **NOT MAPPED**. |
| `FFFF8971` | **AN24/AN25 consumed-lane selector** | **TARGET-PROVEN.** Set by `U8[FFFF8971] = (U8[FFFF85D1] >= 0x50)`. In `sub_425B0`, 1 selects the ADDR24/AN24 word at byte offset 0; 0 selects ADDR25/AN25 at byte offset 2. This proves a software lane choice, not the physical identity of either lane. |
| `FFFF885C..FFFF88DB` | **A/D2 DMA capture bank A (0x80 bytes)** | **TARGET-PROVEN.** First ping-pong destination. |
| `FFFF88DC..FFFF895B` | **A/D2 DMA capture bank B (0x80 bytes)** | **TARGET-PROVEN.** Alternate ping-pong destination. |
| `FFFF1A6C` | **A/D2 capture-bank index / ping-pong selector** | **TARGET-PROVEN.** Selects the destination bank and toggles on the completed-bank handoff path. |
| `sub_425B0` | **Selected-lane capture-bank reader / staging routine** | **TARGET-PROVEN structure.** Reads the selected 16-bit word from each four-byte A/D2 group in the completed bank. Do not assign sensor, frequency, cylinder, or knock meaning. |
| `FFFF19E0..FFFF1A1F` | **16-entry U32 capture-processing staging array A** | **TARGET-PROVEN structure.** First work array at `FFFF1990+0x50`. |
| `FFFF1A20..FFFF1A5F` | **16-entry U32 capture-processing staging array B** | **TARGET-PROVEN structure.** Second work array at `FFFF1990+0x90`. |
| `sub_42838` / `sub_4269C` | **Capture-bank transform / weighted output processing** | **TARGET-PROVEN structure.** Pairwise sum/difference work and ROM-table-weighted processing produce the eight-word result block. No transform-family name (FFT, bandpass, demodulator, etc.) is assigned. |
| `FFFF895C..FFFF896B` | **Eight UWORD capture-derived outputs** | **TARGET-PROVEN structure only.** Values are written and consumed by indexed code. Physical unit, sensor identity, frequency band, cylinder, RPM/load or calibration meaning is **UNRESOLVED**. |
| `sub_43B6C` / `FFFF1ADA` | **DMATCR2-derived capture-progress accumulator** | **TARGET-PROVEN.** Computes `(0x80 - DMATCR2_remaining) >> 2`, adds the completed four-byte request-group progress to `FFFF1ADA`, and clamps at `0x100`; another bank-toggle path adds `0x20`. It is **not an elapsed-time or timer measurement** in this path. |
| `INT_DMAC2_DEI2` / `FFFF1ADC` | **DMA bank-handoff event/state counter byte** | **TARGET-PROVEN update behavior.** The interrupt-side path increments `U8[FFFF1ADC]` as part of bank processing. Do not substitute the different `FFFF1ACE` byte. |

### Acquisition geometry

CHCR2 decodes as an A/D2 on-chip request, byte transfer, source/destination increment, burst mode, source reload after four transfer units, completion interrupt and channel enable. Thus each four-byte request group copies the two result words (ADDR24 and ADDR25) as four bytes, reloads SAR2 to `FFFFF840`, and advances the RAM destination. `0x80 / 4 = 32` repeated groups fill each 0x80-byte bank. This is **not** a 128-byte walk across a run of ADC result registers.

The hardware trace therefore warrants the neutral labels **A/D2**, **AN24**, **AN25**, **capture bank A/B**, **selected-lane staging**, **eight capture-derived outputs**, and **DMA-progress accumulator**. It does not warrant calling the data a knock waveform, knock level, frequency bin, cylinder value, crank-speed fluctuation or misfire metric.

## 2. Vehicle-level knock-sensor circuit cross-reference

MR18DE service literature identifies a conventional analog knock-sensor circuit:
- Knock sensor terminal 1 is connected to ECM terminal 37 (signal).
- Knock sensor terminal 2 is connected to ECM terminal 40 (sensor ground/shield).
- The 2010 MR18DE service reference lists terminal 37 as the knock-sensor input (white wire; approximately 2.5 V at warm idle) and terminal 40 as knock-sensor ground (approximately 0 V at warm idle).
- The diagnostic procedure describes the sensor as a piezoelectric device whose vibration signal is converted to a voltage and sent to the ECM.

**VEHICLE-XREF conclusion:** this MR18DE platform has an analog knock-sensor signal entering the ECM at terminal 37 and a distinct shield/ground return at terminal 40. Terminal 40 is not evidence of a second analog measurement channel.

**Missing bridge:** no source presently maps ECM connector terminal 37 through the ECU PCB/analog front-end to MCU AN24 or AN25. Nor does the available service material identify the physical source connected to the other A/D2 lane. Therefore:
- Do not title AN24 or AN25 “Knock Sensor” yet.
- Do not call both lanes knock inputs.
- Do not map ECM terminal 40 to the unselected ADC lane.
- The most that can currently be recorded is **“one of AN24/AN25 may be the knock-sensor signal input; lane identity and board path unverified”** (**HYPOTHESIS**).

## 3. A2L donor cross-reference

The Nissan V6 SH7058 donor A2L `EVIDENCE/64811000p2_m.a2l` contains the following knock vocabulary:
- `vKNKSL` — “Knock slice level”, donor RAM `FFFF20E8`.
- `vKNOCKCYL` — “A label for the monitor by knock judgement cylinder”, donor RAM `FFFF20F4`.
- `vKNSCNT` — “Knock sampling number of times”, donor RAM `FFFF20F6`.

The same donor separately declares crank/cylinder phase and crank-corner variables such as `vCRACNT`, `vCRACNT0` and phase-capture snapshots. This supports the general distinction between knock-signal sampling and crank-angle/cylinder-identification functions in that donor application.

**DONOR-ONLY boundary:** these names and RAM addresses are not EL19A symbols or address aliases. They support the vocabulary **knock slice / knock sample count / knock-cylinder monitor** as Nissan SH7058 donor concepts, but they do not identify `FFFF895C..FFFF896B`, AN24, AN25, `FFFF1ACE`, or any EL19A runtime field.

The M4R and V6 A2L crosswalks remain contextual references. Any M4R `Vxx_mv_knk` “Mean knock noise” or V6 knock variable is a donor lead only unless an EL19A target reader/writer or exact payload/structure correspondence is established.

## 4. XDF / current XML label reconciliation

### 4.1 The 0x0B012 / 0x0B112 / 0x0B212 trio

The VQ40DE donor `19BE2A.xdf` labels the corresponding addresses `0xB191`, `0xB291` and `0xB391` as “Misfire detection threshold (A)”, “(B)” and “(D)”. Their mapped target offsets are:
- `0x0B012` ↔ donor `0xB191` (A)
- `0x0B112` ↔ donor `0xB291` (B)
- `0x0B212` ↔ donor `0xB391` (D)

That donor XDF itself marks the descriptions uncertain. Target code reads the three EL19A tables through `sub_22DA8` at `0x77CAA`, `0x77CC8` and `0x77CE2`, using target RPM-related query state `FFFF85A4 = min(U16[FFFF85DA] >> 5, 255)` and target axis `0x0E0BE`. The XML's displayed 50-RPM/bin axis remains provisional because the complete query conversion is not closed.

**Label conflict to preserve:** the 2026-12-23 V23 XDF/A2L refinement note recorded “Knock Slice Map 1/2/3” as the preferred target-side labels, with donor-XDF misfire names as unresolved alternatives. The current checked-in V23 XML titles have since moved to provisional “Misfire Diagnosis / Rotational-Roughness Threshold Map A/B” and “Misfire Diagnosis Basic / Baseline Map” wording, while their descriptions still state that the target-side Knock Slice reader/axis evidence conflicts with the donor misfire label. Treat this as an unresolved documentation/label reconciliation, not as a settled semantic result.

The current target-side timing-capture / rotational-interval / rolling-event-history evidence supports a separate misfire/rotational-roughness subsystem family. It does **not**, by itself, prove that the three 0x0B tables drive the A/D2 buffers or that those tables are knock thresholds. Likewise, the new A/D2 trace does **not** resolve the 0x0B semantic conflict. Keep the trio tagged **CONFLICT_UNRESOLVED** until their consumers and downstream qualification are joined to a demonstrably identified signal path.

### 4.2 The 0x0DAD6 selector-indexed row bank

The current V23 XML labels `0x0DAD6` as a four-cylinder × 16-RPM knock-detection / knock-slice surface. Target xrefs establish a selector-indexed read using `FFFF85C4`, row addressing from `0x0DAB6 + 0x20 × selector`, and the `sub_22E7C` reader in the `sub_434C4` path. The structural row bank and target lookup are real; the complete selector upper bound and physical event meaning remain caveated. Selector-zero row `0x0DAB6` remains `HOLD_STRUCTURAL_CONFLICT_BANK0`.

This DAD6 row-reader path is a separate code/dataflow path from the A/D2 DMAC2 capture setup at `sub_43964`. No proven dataflow edge currently connects AN24/AN25 capture samples or the eight derived outputs to the DAD6 lookup. Keep the existing **provisional cylinder-indexed knock-slice lookup** label as a candidate based on its own reader and Nissan donor context; do not use the new analog DMA evidence to upgrade it.

### 4.3 Separate `FFFF1ACE` / `FFFF1AD8` neighborhood

The primary A/D2/DMAC2 account uses `FFFF1ADA` (DMA progress) and `FFFF1ADC` (interrupt-side handoff/state byte). Do not confuse these with `FFFF1ACE` or `FFFF1AD8`.

The `0x43524` / `sub_435EC` neighborhood has a separate weighted-smoothing operation, including the `224/31) weighted update and ROM coefficient `0x8938 = 0xE0`. Its full call-graph relationship and physical signal semantics remain open. Do not label `FFFF1ACE` as the DMAC2 completion count, and do not import a per-cylinder knock/misfire meaning into `FFFF1AD8` without the complete writer/reader reconciliation.

## 5. Patent and aftermarket-tuning architecture context

These sources help distinguish signal conditioning / event detection from calibration thresholds and final ignition correction. They are **ARCHITECTURE-CONTEXT**, not EL19A code proof.

- Nissan US Patent **5,092,160**, “System and method for detecting engine knock in internal combustion engines”: analog vibration-sensor signal conditioning, band-pass filtering, rectification/integration over a crank-angle window and knock decision. [Google Patents](https://patents.google.com/patent/US5092160A/en)
- Nissan US Patent **5,115,779**, “Engine knock detecting system”: parallel band-pass treatment of engine-vibration signal and engine-speed context. [Google Patents](https://patents.google.com/patent/US5115779A/en)
- [EcuTek 370Z knock control / dynamic advance / octane judgement](https://ecutek.atlassian.net/wiki/spaces/SUPPORT/pages/1653997569/370Z+Knock+Control%2C+dynamic+advance+and+Octane+Judgement) separates knock detection (including background-noise assessment and per-cylinder/per-frequency-band thresholds) from octane estimation and final timing correction. This is a 370Z/GTR/Juke-style strategy reference, not an MR18DE target map crosswalk.
- [UpRev Nissan Tuning Guide, Rev. 8 (Feb. 2022)](https://uprev.com/wp-content/uploads/2023/05/UpRev-Nissan-Tuning-Guide-Rev2.pdf) separately describes knock-listening thresholds, knock correction (timing subtraction indexed by RPM and knock strength), and crank-drag/misfire pulse-width sensitivity. This supports keeping knock detection and crank-roughness misfire diagnostics as distinct functions; it does not prove any EL19A table identity.
- [UpRev supported ECU/ROM list](https://www.uprev.com/support/) lists 2007 MR18DE Versa ROM families and a 2008 HR16DE Versa entry, but does not list the target 2008 MR18DE FID `8CMCKRN5`. [EcuTek's ProECU supported applications](https://www.ecutek.com/proecu-programming-kit-supported-ecus/) lists Nissan GT-R, Juke and 370Z platforms, not Versa. These public lists are support-scope context only; absence from a published list is not proof that no custom support could exist.

## 6. Current label disposition

| Item | Label to use now | Confidence |
|---|---|---|
| A/D2 conversion path | **A/D2 AN24/AN25 capture subsystem** | **TARGET-PROVEN** |
| ADDR24 / AN24 | **AN24 result lane — physical source unmapped** | **TARGET-PROVEN** for MCU channel; **NOT-MAPPED** for sensor |
| ADDR25 / AN25 | **AN25 result lane — physical source unmapped** | **TARGET-PROVEN** for MCU channel; **NOT-MAPPED** for sensor |
| ECM terminal 37 / knock sensor terminal 1 | **Knock-sensor analog signal circuit** | **VEHICLE-XREF** |
| ECM terminal 40 / sensor terminal 2 | **Knock-sensor shield/ground circuit** | **VEHICLE-XREF**; not a second A/D2 measurement lane |
| One of AN24/AN25 is the terminal-37 knock input | **Unmapped knock-input candidate** | **HYPOTHESIS** only |
| `FFFF885C` / `FFFF88DC` | **A/D2 DMA capture banks A/B** | **TARGET-PROVEN** |
| `FFFF19E0` / `FFFF1A20` | **U32 capture-processing staging arrays A/B** | **TARGET-PROVEN** structure |
| `FFFF895C..FFFF896B` | **Eight capture-derived UWORD outputs (units unknown)** | **TARGET-PROVEN** structure; physical semantics unresolved |
| `FFFF1ADA` | **DMA progress/index accumulator; not timer** | **TARGET-PROVEN** |
| `FFFF1ADC` | **DMA interrupt-side handoff/state counter byte** | **TARGET-PROVEN** update behavior |
| `0x0B012/0x0B112/0x0B212` | **RPM-indexed threshold trio — misfire/roughness vs knock-slice conflict** | **CONFLICT_UNRESOLVED** |
| `0x0DAD6` | **Selector-indexed cylinder/RPM knock-slice candidate** | Target reader/geometry supported; physical semantics/upper extent caveated |
| `FFFF1ACE` / `FFFF1AD8` | **Separate smoothing/state neighborhood; keep unmerged with DMAC2 counters** | Structural lead only; semantics open |

## 7. Next useful discriminator

A board-level schematic or traced PCB net from ECM terminal 37 to SH7058 AN24/AN25 would settle the missing pin bridge. Until one is available, the responsible stopping point is the neutral A/D2 lane labels above. Further target-only work can continue on the reader/consumer side, but it cannot honestly manufacture a board-level pin assignment.

## Sources

### Repository target evidence
- `EVIDENCE/EL19A_WO90278_DMAC2_AD2_CAPTURE_HARDWARE_TRACE_V1.md`
- `EVIDENCE/EL19A_WO90278_CORRECTED_EA_INVENTORY_V1.md/.tsv`
- `EVIDENCE/EL19A_GEMINI_FFFF1990_DMA_CAPTURE_AND_INDEXED_STATE_TRACE_V1.md`
- `EVIDENCE/EL19A_V23_XDF_A2L_REFINEMENT_2026-12-23.md`
- `EVIDENCE/EL19A_V23_OTHER_DONOR_CONTEXT_REGISTER_2026-12-26.md`
- `EVIDENCE/EL19A_MISFIRE_B_FAMILY_CLASSIFICATION_2026-12-23.md`
- `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml`
- Donor inputs: `19BE2A.xdf`, `EVIDENCE/64811000p2_m.a2l`, and the M4R A2L crosswalk.

### External vehicle and architecture references
- [2007 Versa MR18DE P0327/P0328 diagnostic procedure](https://lemon-manuals.org.ua/Nissan-Datsun/2007/Versa%20S%2C%204D%20Hatchback%2C%20Automatic/Repair%20and%20Diagnosis%20%28Single%20Page%29/Engine%20Performance/Testing%20%26%20Diagnosis/Engine%20Control%20System%20-%20DTCS%20P0181%20To%20P0500/DTC%20P0327%2C%20P0328%20KS/Diagnostic%20Procedure/) — ECM terminal 37 to knock sensor terminal 1; terminal 40 to sensor terminal 2.
- [2010 Versa/Tiida MR18DE service manual, EC-786](https://www.carmanualsonline.info/nissan-tiida-2010-service-repair-manual/206) — terminal 37 knock-sensor signal and terminal 40 sensor ground reference values.
- [2010 Versa/Tiida MR18DE service manual, EC-792](https://www.carmanualsonline.info/nissan-tiida-2010-service-repair-manual/2057) — terminal 40 to knock-sensor terminal 2 shield-circuit continuity check.
- [2009 Z12 MR18DE Engine Control System Service Manual](https://manualzz.com/doc/36272793/nissan-mr18de-engine-control-system-service-manual) — terminal 37/40 circuit mapping.
- [Renesas SH-2E SH7058 F-ZTAT Hardware Manual](https://www.renesas.com/en/document/mah/sh-2e-sh7058-f-ztat-tm-hardware-manual) — CHCR, DMAOR, A/D2 scan selection and result-register decode.

**Final boundary:** The target confirms that the ECU samples AN24 and AN25. MR18DE service material confirms a knock-sensor signal at ECM terminal 37. Without the intervening board/net mapping, neither ADC lane is assigned as the knock input; the two result lanes, their buffers, and their derived outputs keep neutral structural labels.
