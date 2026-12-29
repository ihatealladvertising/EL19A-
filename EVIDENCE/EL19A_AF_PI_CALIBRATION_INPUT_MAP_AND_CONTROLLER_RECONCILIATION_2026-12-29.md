# EL19A closed-loop A/F PI calibration-input map and controller reconciliation

**Date:** 2026-12-29  
**Disposition:** Additive RECORD_ONLY target evidence integration. Gemini operating findings are the controlling working baseline.  
**Target:** Stock Nissan VERSA f501.bin, FID 8CMCKRN5, SH7058/SH705822N, 1 MiB, big-endian.  
**ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Pinned annotated LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**V23 XML blob SHA-1 at review:** 0b1d71772b3afe63f6f91035ee4206c828225538

## 1. Executive result

The December 29 Gemini operating notes identify sub_56B3C as the EL19A closed-loop O2/A/F proportional-integral controller. Carry that as the working target interpretation. This note maps the calibration and state objects that can now be placed around that controller without merging them with the separate QH0 PI-like loop or the donor Nissan servo PI candidates.

The strongest direct calibration pair inside the sub_56B3C callback is:

- 0x10A54 — Bank 1 integral-rate scheduling curve.
- 0x10A64 — Bank 2 integral-rate scheduling curve.

Both are eight-point UWORD_BE curves called through sub_22F54 using the shared axis base 0x0FB22. Both stock payloads contain the same eight values: [10, 10, 17, 25, 27, 25, 24, 22]. The two ROM extents are separate and contiguous: 0x10A54–0x10A63 and 0x10A64–0x10A73.

The callback also contains a bounded two-channel output path associated with FFFF2118/FFFF211A. Each channel has a ROM-selected divisor/bound pair, a 0x6400 unity numerator/reference, and 75%–125% output limits. This supports the Gemini interpretation of FFFF2118 as an A/F feedback correction/integrator output state. It is not the QH0 accumulator at FFFF1054+0x606.

The proportional side of the controller is present in the Gemini-identified PI routine, but the reviewed calibration-address trace has not yet isolated a dedicated ROM P-gain scalar/map and tied its exact arithmetic operand to the final FFFF2118/FFFF211A output. Do not invent a separate P-gain address from proximity or from the unrelated seven donor servo labels. The immediate next trace is the remaining P-term operand and its ROM source within the already identified sub_56B3C controller.

## 2. Integral-rate curves inside sub_56B3C

### 2.1 Target storage and callsites

The pinned target trace EVIDENCE/EL19A_WO90201_TRACE_V1.md establishes:

| Item | Bank 1 | Bank 2 |
|---|---:|---:|
| ROM root | 0x10A54 | 0x10A64 |
| Extent | 0x10A54–0x10A63 | 0x10A64–0x10A73 |
| Storage | 8 × UWORD_BE | 8 × UWORD_BE |
| Target callsite | 0x56D34 | 0x56D48 |
| Lookup helper | sub_22F54 | sub_22F54 |
| Shared axis base | 0x0FB22 | 0x0FB22 |
| Result staging | FFFF8BDC at 0x56D3C | FFFF8BDA at 0x56D52 |

Both target payloads are:

[10, 10, 17, 25, 27, 25, 24, 22]

The map values are intentionally kept Raw_UWORD. The target trace verifies lookup calls and result stores, but the exact physical unit for the axis/query and the controller's normalized time/rate unit are not assigned here.

### 2.2 Query construction and lookup

For the 0x10A54 call, the function reads U16[FFFF8494] and U16[FFFF85B2]. The traced arithmetic combines those values, applies a right shift, multiplies by ROM byte 0x8A0A and by 0x186A (6250), and passes through sub_21BE4 before the query enters sub_22F54. The query is clamped earlier in the same function against 0x4E20 (20000). This is an engine-operating-point-derived input, not a direct physical airflow measurement with an established engineering scale.

At 0x56D34 the lookup call supplies root 0x10A54, axis 0x0FB22 and the computed query. The returned UWORD is stored at FFFF8BDC.

At 0x56D48 the second call supplies root 0x10A64 with the same axis base. Its query is carried into the call in R6 from the incoming R2 value at the call delay slot. The returned UWORD is stored at FFFF8BDA. The preceding trace does not fully reconstruct the upstream producer of that second query register; retain the separate bank-2 call and result as target facts without fabricating its query equation.

The routine also clamps the resulting byte values into FFFF13E3 and FFFF13E4. Those are distinct from the UWORD result staging words and from the main two-channel correction output pair.

### 2.3 Interpretation

The ROM labels and donor-family correspondence identify these as integral-rate-versus-airflow maps, and their target readers are inside the Gemini-identified A/F PI controller. Keep that working identity. Their identical stock payloads do not mean the two callsites or banks are interchangeable: separate ROM roots, queries and result destinations are present.

The next instruction-level discriminator is not another table census. It is to continue through the same callback's arithmetic and identify exactly where the two scheduled integral-rate results affect the bank-specific P/I state update. In particular, keep FFFF8BDC and FFFF8BDA distinct from FFFF2118 and FFFF211A until the exact register/data dependency is recorded.

## 3. Bounded A/F correction output and clamp family

The older target-side consumer trace for the same callback documents the two-channel calculation that produces FFFF2118 and FFFF211A:

- 0x14EF4 and 0x14EF8 form the upper/lower bound pair for the first channel.
- 0x14EF6 and 0x14EFA form the corresponding pair for the second channel.
- The selected bound participates in a 0x6400-scaled quotient calculation. A zero divisor selects the 0xFFFF sentinel.
- The outputs are capped/floored by 0x0917E and 0x09180 before being written as UWORD values to FFFF2118 and FFFF211A.
- 0x0917E is 32000 (0x7D00), or 125% in the established AF_Alpha_Percent scale.
- 0x09180 is 19200 (0x4B00), or 75%.
- 0x6400 is the unity reference (100%) in this factor domain.

The 28-byte state block headed at FFFF2118 is copied to FFFF2134 before the 122-entry callback sweep. The callback compares the prior FFFF2134/FFFF2136 channel values against the same bounds and writes channel status bytes FFFF8C14/FFFF8C15. The first channel's status is read later within the handler and controls a subsequent selection. Keep this previous-state snapshot separate from the current FFFF2118/FFFF211A output.

This is a more informative description than calling FFFF2118 a generic RAM word: it is a bounded, unity-centered two-channel A/F correction state participating in the Gemini-identified feedback controller. Do not rename it as a QH0 state or merge it with FFFF1054+0x606.

## 4. Related A/F/STFT arbitration calibration

0x14EE2 is an eight-point UBYTE RPM-indexed curve used by sub_55518. Its stock payload is [20, 10, 5, 3, 3, 2, 2, 1], queried from U16[FFFF85B2] >> 1 through the axis at 0x14EDA and written to FFFF8ACA.

Use Gemini's newer interpretation: this result belongs to the A/F/STFT open-loop/closed-loop arbitration path. Do not continue to classify it as an ignition or knock threshold simply because of the older donor vocabulary. Its precise use inside the arbiter is distinct from the direct integral-rate maps at 0x10A54/0x10A64; do not promote it to a P-gain or I-gain without the multiplication/branch operand that proves that role.

The arbitration model also includes the Gemini findings for sub_553B8 and sub_55F20, with FFFF8A44/FFFF8A45 carried into the arbiter state. When FFFF8A44 is nonzero, the notes identify the forced-unity path setting FFFF33CC to 0x6400. Retain that as the working open-loop trim override. The exact code/operand provenance should be copied from the source notes when the broader controller ledger is integrated; do not reopen the outcome only because the earlier pre-Gemini permission audit had not yet recorded it.

## 5. Adjacent O2/AFR correction-factor maps: keep their branch distinct

V23 contains an additional group of O2/AFR-labeled factor curves in the sub_4A4C8 / sub_4A580 / sub_4B498 fuel-correction and per-channel timer-preparation branch:

| ROM object | Target reader / query | Target result or role |
|---|---|---|
| 0x0E860 | 0x4A4E4 and 0x4A5B2; U8[FFFF84B4+4] | Constant-64 UBYTE multiplier used in the FFFF124C preparation |
| 0x0E898 | 0x4A4DA; U8[FFFF84B8] | ECT-indexed base factor participating in FFFF124C preparation |
| 0x0E880 | 0x4A534; U8[FFFF859C+0x0D] | RPM-factor result staged at FFFF1249 |
| 0x0E888 | 0x4A602; U8[FFFF85A9] | Factor result staged at FFFF124A |
| 0x0E878 | 0x4A654; U8[FFFF85A9] | Factor result staged at FFFF1248 |

These roots are currently Raw_UBYTE in V23. The direct target reads are recorded in the catalog/WO90233 traces. Their combined FFFF124C/FFFF1247 inputs feed sub_4A784, then FFFF126E+2*channel → sub_543CC → FFFF1276+2*channel → sub_28794 / ATUII_DCNT8x.

Treat this as a connected A/F correction-support and injector-timer branch in the larger fuel architecture. Do not claim that these five tables are the direct P gain of sub_56B3C: the established target chain puts them in the separate FFFF124C/per-channel timer-preparation calculation. Their factors may shape the fuel correction delivered to the timer builder, but the exact bridge from these maps to the banked PI output state has not been established in this note.

## 6. STFT / LTFT RAM state and long-term adaptation

Carry the Gemini bank crosswalk forward:

| RAM word | Working identity | OBD PID |
|---|---|---|
| FFFF1C6C | STFT Bank 1 | Mode 01 PID 0x06 |
| FFFF1C6E | STFT Bank 2 | Mode 01 PID 0x08 |
| FFFF1C82 | LTFT Bank 1 | Mode 01 PID 0x07 |
| FFFF1C84 | LTFT Bank 2 | Mode 01 PID 0x09 |

Gemini identifies sub_915A4 as part of the LTFT update path. Treat this as the working operating model, including the LTFT adaptation relationship to the STFT/fuel correction state. The earlier bounded sub_915A4 investigation also records the 0x1003E lookup and a separate set of threshold/status inputs within that routine; do not reduce sub_915A4 to only that earlier bounded lookup. The next documentation pass should isolate its adaptive update operands, learning gates and bank-specific stores while retaining the already established PID crosswalk.

Keep OBD export words separate from the underlying PI integrator and learned trim stores. A PID read handler does not itself prove the update equation.

## 7. PI-family separation

| Family | Target anchor | Calibration interpretation |
|---|---|---|
| Closed-loop O2/A/F PI | sub_56B3C | Gemini-identified proportional-integral controller. 0x10A54/0x10A64 are the directly traced integral-rate schedule pair; 0x14EF4/0x14EF8 and 0x14EF6/0x14EFA bound the two-channel correction calculation. |
| A/F/STFT arbitration | sub_55518 / sub_553B8 / sub_55F20 | 0x14EE2 RPM-indexed arbitration curve; FFFF8A44/FFFF8A45 state and the 0x6400 unity override; separate from the P/I coefficient question. |
| A/F correction / injector-timer support | sub_4A4C8 / sub_4A580 / sub_4B498 / sub_4A784 | 0x0E860/0E878/0E880/0E888/0E898 factor group and FFFF124C/FFFF1247 per-channel preparation. Do not assert these are the direct P gain. |
| QH0 / operating-torque PI-like loop | sub_6B484, 0x09746–0x09752 | Existing independent I-like accumulation and P-like output law. Not the O2 PI controller. |
| Donor Nissan servo PI candidate group | 0x0906E/0x09070/0x09074/0x094AC/0x094AE/0x09657/0x09659 | Keep provisional donor family; no direct target join to the A/F controller or QH0 controller is established. |

## 8. Remaining focused PI trace

The next target-side step is a bounded continuation of the already identified sub_56B3C handler, not a new scanner:

1. Identify the exact proportional-error operand, arithmetic and any ROM scalar/map directly used for the P component.
2. Continue the 0x10A54/0x10A64 integral-rate results from FFFF8BDC/FFFF8BDA through their in-function use and connect them to the banked accumulator/update state.
3. Record the exact writes and update equations for FFFF2118/FFFF211A and their status/snapshot consumers.
4. Follow the banked PI output through sub_55518 arbitration and the STFT words FFFF1C6C/FFFF1C6E, then the LTFT update relationship via sub_915A4.
5. Keep the adjacent 0x0E860–0x0E898 fuel/timer support branch and the QH0 0x09746 block separate unless an explicit target data edge joins them.

Do not repeat the already completed 0x10A54/0x10A64 byte/geometry/read-callsite trace, the 0x14EE2 → FFFF8ACA read/store trace, the 0x14EF4 bound read, the FFFF2118 snapshot copy or the STFT/LTFT PID handler crosswalk. Reuse their source records and extend the trace only across the open edges above.

## 9. Evidence and provenance

- Gemini working notes: gem 12 29.txt (blob SHA-1 1ae89e333836d49661be8ba78a785f3eb4f4d030); gem 12 29 2.txt (blob SHA-1 c1beab0f7c7ecfc926cba94cde9e4cb981a58094).
- EVIDENCE/EL19A_WO90201_TRACE_V1.md (blob SHA-1 7cd8150d1ede76cfc15525d1594fac24cb52f96b): 0x10A54/0x10A64 target extents, payloads, helper calls, query inputs, result stores and bounds.
- EVIDENCE/EL19A_14EE2_FFFF8ACA_TO_FFFF8566_JOIN_TEST_2026-12-27.md (blob SHA-1 bf8c6371ef3f483d7eb23b0aa69c2cdb7182a3f6): 0x14EE2 query and FFFF8ACA result.
- CONTROL/ARCHIVE/2026-12-06/closed-work-orders/WO90035.md (blob SHA-1 dcd4d1b9213ae5aa9a1e19adc944efdd9f277cd2) and EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/EL19A_SCALAR_CONSUMER_TRACE_V1.md (blob SHA-1 a1471898c9af0508f0f9db69bf1bde2789e82a67): 0x14EF4/0x14EF8 bounds, two-channel calculation and FFFF2118/FFFF211A snapshot.
- CONTROL/WO90233.md (blob SHA-1 6913b963bb4975859dea9e78f2384af5d355b126) and EVIDENCE/EL19A_WO90233_FUEL_INPUT_DEPENDENCY_MATRIX_V12.tsv (blob SHA-1 8a42b8ea663a4a26edf342185bea83193befd1b1): separate FFFF124C → sub_4A784 → ATUII DCNT8x support branch.
- CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml at blob SHA-1 0b1d71772b3afe63f6f91035ee4206c828225538: current Raw_UWORD/Raw_UBYTE definitions, titles and target-reader descriptions for the objects above.

## 10. Change boundary

RECORD_ONLY. No ROM bytes, LST, A2L, XML/XDF, axes, scalings, calibration values, scanner/tooling, live-ECU data or physical test results were changed or introduced.
