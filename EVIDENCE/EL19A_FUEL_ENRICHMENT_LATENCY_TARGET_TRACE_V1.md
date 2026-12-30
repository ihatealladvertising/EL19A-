# EL19A fuel-enrichment and injector-latency target trace — V1

**Date:** 2026-12-24  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / 1 MiB  
**ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Pinned annotated listing SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Scope:** target-side reader, arithmetic, RAM def-use and injector-timer contribution for 0x09B1E, 0x0A652, 0x0EBC8, 0x0EBD8, 0x0EBE8, 0x08578 and 0x08E64. Read-only; no ROM/XML/scaling edits.

## Executive result

The requested fuel enrichments are not independent final quantities. They form two correction branches that join at FFFF1C9E, are converted into the runtime factor FFFF1C9A, and enter sub_5425C. That routine calculates a channel quantity, stores a baseline at FFFF15C8+2*ch, and stores the signed difference at FFFF119C+2*ch. The latter is consumed by sub_4A784 on the path to FFFF1276+2*ch and the ATUII DCNT8x compare bank.

The injector-latency candidates 0x8578 and 0x8E64 generate an additive U16 correction at FFFF1D6E. sub_4A784 adds that correction after its other channel-dependent calculation. The result is still in an internal timer/duration count domain; no milliseconds or physical timer period are established.

## 1. High-ECT weight: 0x09B1E, with companion curve 0x0EA90

**Storage and reader:** 0x09B1E is a 16-byte 4×4 UBYTE step-selected table. The reader is the routine beginning at 0x4DDF6. 0x0EA90 is an 8-point UBYTE curve read through sub_22DF8.

**ECT query:** U8[FFFF84B8] is transformed to q = 4 × max(0, ECTraw − 0xC0). The fixed-grid helper clamps q at 0xE0 (224), corresponding to eight samples on a 0,32,…,224 grid. The curve output is staged at U8[FFFF1054+0x2A9] (FFFF12FD).

**Weight query:** two raw byte domains are binned without interpolation:
- U8[FFFF85A4] against axis 0xE062, raw points 0x20, 0x38, 0x50, 0x68;
- U8[FFFF849A] against axis 0xE066, raw points 0x20, 0x40, 0x60, 0x80.

The reader advances each 1-based bin index while the query exceeds the next threshold, thereby clamping to the first/last bin. Its cell offset is 4×idx(E062) + idx(E066) − 5. The selected UBYTE weight is staged at FFFF12FC.

**Combination:** P = UBYTE[0x09B1E bin] × UBYTE[0x0EA90(ECT query)]. This is a weight multiplied by an ECT curve result, not an enrichment quantity by itself.

**Operating gate and update:** the ECT/weight path is selected when FFFF860B.bit3 is set and FFFF1DF0.bit0 is clear. When that gate fails, the routine stages 0xFF80 at FFFF12FA instead. On the active path, the product is compared with prior U16[FFFF12FA]. sub_22494 computes the absolute delta. Unless FFFF1054+0x58.bit6 bypasses the limiter, the stored value moves toward P by at most U16[0x9272] per update, with direction recorded in FFFF1D99+0x39.bit6. The resulting U16 is stored at FFFF12FA. It is a step/slew limit, not a direct physical cap on enrichment.

## 2. Warm-fuel multiplier: 0x0A652

**Storage and reader:** 4×4 UBYTE table read in sub_4DAB0 using sub_22B44. The helper performs two axis searches through sub_233CC and a two-dimensional interpolation through loc_231F8.

**Queries:**
- query 1: U8[FFFF85A4], passed directly;
- query 2: min(2 × U8[FFFF849A], 255), with the doubling and saturation performed before the helper call.

The axes are the four-point ROM vectors at 0xE2A1 and 0xE0A2. Their raw values are not converted to physical units in this call path.

**Gate:** the lookup branch is reached when either FFFF1D7C.bit3 or FFFF1D99+0x39.bit1 is set, while FFFF1D99+0x5D.bit6 is clear and U16[FFFF1C9C] > 0x4000.

**Use:** let W be the interpolated UBYTE result. A separate state ratio Q is computed by sub_21AC0 from the ROM byte at 0x88C2 and the state bytes FFFF1054+0x22 and FFFF1054+0x2D6. The active warm term is:

WarmTerm = (U8[0x88AF] × U8[FFFF1054+0x2C4] × Q × W) >> 13.

Thus 0x0A652 is a multiplicative input to one additive enrichment term. It is not the enrichment quantity itself. Its placement in the fuel-enrichment routine supports a fuel correction role; exact physical axis labels and the narrower “warm-fuel” interpretation remain provisional.

## 3. Cold-enrichment companion lookups: 0x0EBC8, 0x0EBD8, 0x0EBE8

All three are 8-point UBYTE curves in sub_4DAB0.

| Object | Query | Reader / axis |
|---|---|---|
| 0x0EBC8 | U8[FFFF84B8] | sub_22DF8; fixed 0,32,…,224 grid |
| 0x0EBD8 | U8[FFFF849A] | sub_22EFC; explicit axis 0xE092 |
| 0x0EBE8 | U8[FFFF85A9] | sub_22EFC; explicit axis 0xE09A |

sub_22EFC uses sub_233CC to locate the interval and sub_231C8 to interpolate between adjacent UBYTE values. The explicit raw axes are eight points: 0xE092 = 0,16,…,112; 0xE09A = 0,32,…,224. The 0xEBD8 target payload begins 00 00 15 2A 40 40 40 40; the 0xEBE8 payload begins 40 40 40 40 20 00. Do not infer physical units from these raw values.

Let C, L and R be the respective lookup outputs. On the active three-lookup branch:

ColdTerm = ((((C × L) >> 6) × R) >> 6) × U8[FFFF84ED].

The EBC8 lookup is performed before the branch. The EBD8/EBE8 pair is selected only when ROM[0x8CCB].bit4 is set or U8[FFFF101F] is nonzero. The bypass path is distinct; the three-factor equation must not be applied unconditionally.

## 4. Join into the runtime fuel factor

sub_4DAB0 adds the active warm term to the cold term and stores the U16 result at FFFF1C8C. sub_4E034 then forms:

FFFF1C9E = clamp_U16(0x4000 + U32[FFFF1054+0x2BC] + U16[FFFF1C8C] + U16[FFFF1054+0x2A6]),

if the intermediate is negative, the routine substitutes the I VECT1 sentinel (0xFF80) before writing; positive overflow saturates to 0xFFFF. Do not reinterpret that sentinel as zero. FFFF1054+0x2A6 is the slew-limited 0x09B1E×0x0EA90 branch output.

sub_4E144 adds U16[FFFF1054+0x4F4] to FFFF1C9E, multiplies by U16[FFFF1C9C], shifts right 14, applies the flag-selected 0x83DC correction/limits, and stores U16[FFFF1C9A]. This is a runtime calculation result, not a direct ROM calibration value.

## 5. Contribution to sub_5425C and the timer sink

sub_5425C receives channel index ch and reads U16[FFFF1C9A]. It multiplies that value by U8[FFFF1471], calls sub_223FC (six arithmetic-right shifts, ASR6), multiplies by U16[FFFF8494] when FFFF8615.bit0 is set or U16[FFFF1024] otherwise, and shifts the result right 15. It clamps/stages the channel U16 at FFFF1D66+2*ch.

The routine conditionally refreshes the U16 baseline at FFFF15C8+2*ch. It then subtracts that baseline from the current channel value, clamps the signed difference to [-0x8000,+0x7FFF], and writes S16[FFFF119C+2*ch]. The exact producer edge is documented in EVIDENCE/WO90366_OPEN_EDGE_RESOLUTION_V1.md; it supersedes the earlier claim that sub_5425C did not write FFFF119C.

sub_4A784 consumes S16[FFFF119C+2*ch] in its channel calculation. When the channel bit in FFFF100E and FFFF8618.bit4 permit the normal branch, it adds U16[FFFF1D6E] after the other scaled correction, clamps to U16, and calls sub_543CC with ROM parameters at 0x93DA–0x93E1. The result is stored at FFFF1276+2*ch. sub_28794 converts that value into the ATUII DCNT8A..D compare bank at FFFFF640+2*ch. This establishes a software path to the timer compare sink, not a physical milliseconds or injector-flow equation.

## 6. Injector-latency correction operands: 0x08578 and 0x08E64

**Raw storage:** UBYTE[0x8578] = 0x5C (92); UBYTE[0x8E64] = 0x4B (75). Both are read directly by sub_50088 at 0x50088–0x500CC.

Let x = U8[FFFF852A], read as byte FFFF84D4+0x56. sub_223FC consists of six SHAR instructions, so the exact calculation is:

D = max(0, ASR6((0xAF − x) × 0x5C) + 0x4B).

The result is zero-extended/clamped to U16 and stored at FFFF1D6E. This corrects the shorthand in the earlier WO90366 report: the operation is ASR6 (division by 64 with signed arithmetic-shift rounding), not division by 75. The constants' tunability is not established.

At 0x4A83A, sub_4A784 reads U16[FFFF1D6E] and adds it to the already-computed channel correction before the U16 clamp and sub_543CC. This is an additive duration-domain correction on the normal channel path. The routine's channel/mode gates can bypass that calculation and use its sentinel path.

The input remains a raw byte. Although FFFF852A is in the copied sensor snapshot, its physical sensor identity is not established here. Neither the input nor the output can be labelled battery volts or milliseconds on this evidence. The physical timer timebase is still unresolved.

## 7. Confidence and remaining boundaries

| Claim | Confidence |
|---|---|
| 0x09B1E reader, 4×4 bin selection, product with 0x0EA90 | High |
| 0x09B1E product slew/step limiter and FFFF12FA output | High |
| 0x0A652 reader, 2D interpolation, multiplicative term | High |
| 0x0EBC8/BD8/BE8 reader inputs and combined cold term | High on active branch |
| Warm/cold enrichment functional naming | Medium |
| Full path through FFFF1C9A, sub_5425C, FFFF119C and timer compare | High |
| 0x8578/8E64 arithmetic and FFFF1D6E consumer | High |
| Physical sensor identity of FFFF852A, timebase and milliseconds | Unresolved |
| Physical units of 0x09B1E/0x0A652 axes and tunability of all objects | Unresolved |

**Do not edit XML scaling or units from this trace alone.** Preserve raw UBYTE/UWORD representation until the physical axes and timer conversion are independently established.

## Source anchors

- Pinned annotated listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 above.
- CONTROL/WO90233.md — established sub_4A784 → sub_28794 → ATUII DCNT8x sink and FFFF1D6E consumer summary.
- CONTROL/WO90366.md — bounded final-consumer backslice and prior operand disposition.
- EVIDENCE/WO90366_OPEN_EDGE_RESOLUTION_V1.md — exact sub_5425C writes to both FFFF15C8 and signed FFFF119C delta.
- EVIDENCE/EL19A_WO90233_FUEL_TIMER_SINK_TRACE_V1.md — hardware timer compare endpoint.
- EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md — earlier provisional operand statement, superseded for the corrections recorded in REC-000095.


## 2026-12-24 follow-up: exact latency shift, ADC0 provenance and timer shaping

### Correction to the first V1 equation

The pinned listing at 0x223FC–0x2240A contains **seven** arithmetic-right shifts, not six: one at 0x223FC, five at 0x223FE–0x22406, and the RTS delay-slot shift at 0x2240A. Therefore the exact callback expression is:

D = max(0, 0x4B + ASR7((0xAF − U8[FFFF852A]) × 0x5C)).

The result is clamped to U16 and stored at FFFF1D6E. The earlier ASR6 expression in this report and its prior publication is superseded. This is an instruction-count correction, not an inference from an assumed divisor.

### Input provenance

WO90228 V11 and the WO90252 source reconciliation document the target software chain:

U16[FFFFF800 / ADC0 ADDR0] >> 5 -> U16[FFFF17BA];
then >> 2 and truncate -> U8[FFFF858A];
the 0x60-byte snapshot copy from FFFF8534 to FFFF84D4 maps FFFF858A to U8[FFFF852A];
loc_50088 consumes that snapshot.

Combined, the sample staging is U8[FFFF858A] = U8(U16[FFFFF800] >> 7). The actual external board net, sensor identity, voltage conversion and physical units are not identified. ADC0 is confirmed as the peripheral channel, not a named physical sensor.

### Shared FFFF1D6E use and historical conflict

loc_50088 is the verified software writer of FFFF1D6E in the cited listing. sub_4A784 reads that shared word and adds it after its channel correction/multiply path. The same word is copied by the 0x6A-byte FFFF1D12 -> FFFF1CA8 block copy into FFFF1D04, where sub_28794 uses it as a timer threshold/offset operand. Earlier records that called FFFF1D6E simply an ADC0 offset were describing its source chain and mirror consumer; they did not establish a different direct producer. No second direct writer to FFFF1D6E is established in the current bounded evidence. Keep the shared roles explicit: ADC0-derived software correction word; additive in sub_4A784; mirrored as FFFF1D04 for the sub_28794 threshold path. Do not assert battery-voltage dead time or milliseconds.

### Exact sub_543CC output transform

The target listing at 0x543CC–0x54462 and ROM words gives:
A=U16[0x93DA]=0x3614; B=U16[0x93DE]=0x0F7A; C=U16[0x93DC]=0x2B8E; D=U16[0x93E0]=0x1D46.
For input x=U16(R4), the routine forms:
F1 = min(0xFFFF, floor((x*A + B*100) / 2^14));
F2 = min(0xFFFF, floor((x*C + D*100) / 2^14));
and returns max(x, F1, F2) as U16.
The products are accumulated in MACL and reduced by SHLR8 plus three SHLR2 instructions (14 bits total). The comparisons at 0x543FA–0x54400 and 0x54432–0x54448 saturate the respective candidates; the final comparisons at 0x5444A–0x54458 select the maximum of the input and both candidates. This is a floor/raise transform, not the previously loose “minimum selection” wording. The local DCNT conversion remains downstream and still has mode/status/threshold qualifications.

### Timer timebase

The separately published V4 reconciliation proves PSCR1=0x01 and TCR8=0x55, hence DCNT8A–H clock = EXTAL/32. sub_28794 converts an accepted FFFF1276 value v to floor(v*0x0320/256)=floor(25v/8) counts, then adds it to the channel down-counter. Nominal added time is therefore 100v/EXTAL seconds. Actual board EXTAL frequency is not established, and the resulting timer compare is not proven equal to electrical injector-on duration at the pin.

### Confidence update

- ADC0 ADDR0 -> FFFF17BA -> FFFF858A -> FFFF852A -> loc_50088: high confidence in the static software path; external signal identity/units unresolved.
- 0x8578/0x8E64 arithmetic: high confidence after correcting to ASR7.
- FFFF1D6E shared additive/threshold roles: high confidence in the documented software consumers; physical semantic label remains provisional.
- sub_543CC exact ROM-parameterized max transform: high confidence.
- DCNT8 clock and local conversion: high confidence; actual EXTAL and pin-level pulse duration unresolved.

## 2026-12-30 follow-up — PID 0x42 input-voltage scale and ASR7 correction boundary

The initial §6 text above contains a stale ASR6 calculation and should not be used. The existing 2026-12-24 follow-up later in this report already corrected it to ASR7 by counting six SHAR operations in sub_223FC plus the SHAR in the RTS delay slot at 0x2240A. The exact expression is:

    D = max(0, 75 + ASR7((175 - U8[FFFF852A]) * 92))

The 2026-12-24 follow-up also traced U8[FFFF852A] to AN0/ADDR0 through FFFF17BA and FFFF858A and the FFFF8534→FFFF84D4 snapshot. The voltage domain is now resolved by the OBD Mode 01 PID 0x42 serializer: the same byte is represented at 0.08 V/count. Therefore 175 counts = 14.00 V.

The corrected conclusion is not that FFFF1D6E is measured in volts or milliseconds. Its **input** is a control-module-voltage representation; 0x08578 is a voltage-dependent slope coefficient and 0x08E64 is the base correction at the 14 V pivot. FFFF1D6E remains an internal additive timer/duration correction. Its downstream DCNT clock is EXTAL/32, but board EXTAL frequency and pin-level injector-on time are not established. Keep both constants Raw_UBYTE and do not apply ms/us scaling.

See EVIDENCE/NISSAN_SH7058_SYNTHESIZED_XML_EXTRACTION_METHOD_V1.md (PID 0x42 / ASR7 reconciliation), EVIDENCE/EL19A_TARGET_METROLOGY_REASSESSMENT_V2_2026-12-30.md, and REFERENCE_POOL/target_metrology_register_v2.tsv.