# EL19A — sub_49558 runtime qualification and P2135/P2138 pair (V1)

**Date:** 2026-12-27  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / SH705822N  
**ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Pinned annotated LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Disposition:** additive evidence record; no ROM, XML, XDF, or calibration bytes changed.

## 1. Result

The present evidence does not support a persistent state in which FFFF1E6F.bit6 and FFFF1E77.bit7 are both set after the paired callback evaluator completes. Both bits can be asserted in succession inside that callback if both underlying mismatch paths qualify, but the following combined-state check rejects the both-set combination and clears both bits before returning, under the same prerequisite state.

Consequences for 0x0F0B2:

- The pair is not established as a normally-on condition that keeps the 0x0F0B2 low-side return dormant.
- A transient both-set interval can exist between the second producer and the combined validator; whether sub_49558 can execute during that interval is not established.
- The paired callback is in the Path-B service sweep at slot 113 after ten eligible ATU31 handler invocations. This is an event-count cadence, not a millisecond interval.
- sub_49558 has other independent return contributors. The pair suppresses only the 0x0F0B2-specific return setter, not the entire local return or shared cut-request aggregate.

The ordinary-driving state of the other return predicates remains unresolved. This record does not establish that the ECU causes a real low-speed/low-RPM injector intervention during normal healthy operation.

## 2. sub_49558 — active return contributors

### 2.1 Initial local-return seed

At 0x4956A–0x4957E, the routine reads bit 5 of U8[FFFF3551], converts it to a boolean, and stores it in the local stack return slot:

local_return := U8[FFFF3551].bit5

The source byte is part of an internal multi-state status structure also written/read in the 0x74C88–0x74E38 routine family. Existing bounded evidence does not assign a physical meaning to this bit or establish its ordinary-running value. Retain it as an independent raw-state contribution.

### 2.2 The FFFF849C threshold block is unreachable in this ROM call context

At 0x4957A–0x4958C, both calls to sub_224EC pass 0xFFFFFFFF. The helper compares that selector to 0xFFFFFFFF and returns IVECT1; the vector label resolves to zero. Each call therefore returns zero.

Consequences:
- The first branch at 0x49582 is not taken.
- The second branch at 0x4958C is taken to loc_495C2.
- The block at 0x4958E–0x495C0, including the apparent FFFF849C comparison against ROM 0x30BC/0x3852, is not executed through this call path. Its stack-return setters at 0x495A2 and 0x495BE are not active contributors.

### 2.3 Timer-derived raw threshold state

At 0x495C2–0x495F4, the routine reads U8[FFFF85A9] and updates FFFF1DDD.bit1:

- If the previous FFFF1DDD.bit1 is clear, it compares the raw query directly against 0x48 (72).
- If the previous bit is set, it adds 8 to the query before comparing against 72.
- The state bit is set when the adjusted query is at least 72; otherwise it is cleared.

This is an 8-count hold band: entry at raw 72, remaining set down to raw 64, and clearing below raw 64. The local return is set at 0x495F2 only when the updated state bit is clear and both additional inhibits are clear:

- FFFF8615.bit4 = 0
- FFFF860B.bit3 = 0
- FFFF1DDD.bit1 = 0

The source chain is target-proven as a timer/capture-derived reciprocal quantity: FFFF85A9 = min(U16[FFFF85CE] >> 4, 255), with FFFF85CE derived from FFFF8596. A separate target/PID trace establishes FFFF85DA = floor(U16[FFFF8596] / 64) and FFFF85A9 = min(floor(U16[FFFF8596] / 128), 255) = min(floor(FFFF85DA / 2), 255). The PID 0x0C path encodes FFFF85DA at 12.5 RPM per count, so FFFF85A9 has an approximate software-equivalent scale of 25 RPM per count on the valid, unsaturated path. Thus 0x48 (72) is approximately 1,800 RPM for entry; the +8 hold adjustment gives an approximately 1,600 RPM release threshold. This is a target software/diagnostic encoding correspondence, not an independent calibration of the timer capture's physical accuracy or clock.

In the documented Path-B startup, FFFF860B.bit3 and FFFF8615.bit4 are both zero-filled. FFFF860B is subsequently copied from FFFF860D; the bounded producer audit found no independent in-ROM writer of FFFF860D.bit3. FFFF8615 is also zero-filled at startup, but its later producer and operating-state meaning remain unresolved. Therefore the local-return inhibition condition is initially permissive after that startup path unless a later writer changes FFFF8615.bit4.

### 2.4 0x0F0B2 VSS-indexed RPM threshold

The previously established path remains:

- VSS query: U8[FFFF8531], 2 km/h per count.
- Lookup: eight UBYTE values at 0x0F0B2.
- Returned threshold conversion: 25 RPM per stored count.
- The resulting state is compared with U16[FFFF85B2].
- The table-specific local-return setter is reached on the below-threshold side when the comparator state bit is clear, subject to the P2135/P2138 pair gate.
- When both suppressor bits are set, only this table-specific setter is skipped.

The threshold table is not the normal high-side rev limiter. It contributes a below-threshold local-return vote; the separate timer-derived predicate above contributes another low-RPM-side vote. Neither vote alone establishes a physical injector cut.

## 3. P2138-associated and P2135-associated flag producers

### 3.1 FFFF1E6F.bit6 — P2138-associated

sub_670A4 reads U8[FFFF34E1]. If its bits 1 and 0 differ, it sets FFFF1E6F.bit6. Otherwise it consults sub_228F0(0xAA), DTC slot 170 / P2138, and FFFF3605.bit1; that alternate path can set the bit when the helper returns nonzero and FFFF3605.bit1 is clear. Otherwise it clears the bit.

The physical identity of FFFF34E1 and ordinary-running state of FFFF3605.bit1 are not established.

### 3.2 FFFF1E77.bit7 — P2135-associated

sub_67110 reads U8[FFFF34E7]. If bits 6 and 5 differ, it sets FFFF1E77.bit7. Otherwise it consults sub_228F0(0xB0), DTC slot 176 / P2135, then applies additional conditions involving FFFF3605.bit1, both bits 6 and 5 of FFFF34E7, and U16[FFFF3AD0].

FFFF34E7 is a shared multi-bit status byte. Its bit 6 mirrors byte 1 bit 7 of runtime DTC-buffer entry 0xAD; bit 5 mirrors entry 0xAE OR entry 0xAF. It is not itself a direct APP-track sample. The exact meaning of the DTC-buffer bit-7 polarity remains unassigned.

### 3.3 Revalidation prerequisites

The paired evaluator at loc_671A2 first revalidates each side independently:

| Flag revalidated | ROM option | RAM prerequisites | Action if any prerequisite fails |
|---|---|---|---|
| P2138 / FFFF1E6F.bit6 | ROM[0x85F7].bit7 | FFFF362D.bit2, FFFF99F0.bit7 | Clears bit 6 |
| P2135 / FFFF1E77.bit7 | ROM[0x85F7].bit6 | FFFF362E.bit1, FFFF99F0.bit7 | Clears bit 7 |

The target byte is ROM[0x85F7] = 0xC0; both option bits are enabled. Donor A2L metadata associates this byte with ETC/APS/TPS single-trouble limp-home execution flags. That is a useful family clue, not a complete target-side physical definition. The runtime prerequisites FFFF362D.bit2, FFFF362E.bit1, and FFFF99F0.bit7 are not assigned ordinary-driving values.

## 4. Why the pair does not persist after the combined evaluator

After both producers have run, loc_671A2 reads the two flag bytes and masks the relevant bits:

- r13 = FFFF1E6F.bit6 (mask 0x40)
- r14 = FFFF1E77, with bit 7 tested using mask 0x80

The fast-return branch is asymmetric: it is taken only when P2138-associated FFFF1E6F.bit6 is set and P2135-associated FFFF1E77.bit7 is clear. If FFFF1E6F.bit6 is clear, execution enters the shared validator regardless of the P2135 bit; if both bits are set, it also enters the shared validator.

The combined checks reject on:
- FFFF34F7.bit4 set;
- (FFFF34E1 & 0x03) == 0x03;
- (FFFF34E7 & 0x60) == 0x60;
- inconsistent FFFF362B.bit5 / prerequisite combinations.

For the both-set case, the two prerequisite bits were required to be set immediately before their producers were called: FFFF362D.bit2=1 and FFFF362E.bit1=1. The producers do not change those prerequisite bits.

The combined validator cannot accept that same both-set state:
- If FFFF362B.bit5 is set, the branch tests the corresponding prerequisite bit; because the prerequisite is set, it takes the reject path.
- If FFFF362B.bit5 is clear, those earlier tests are bypassed, but the terminal validation checks the prerequisite bits; with both still set, the terminal pass condition is not met and the reject path is taken.

The reject block at 0x6727E–0x67290 clears FFFF1E6F.bit6 and FFFF1E77.bit7. Thus, under the same unchanged prerequisites, a both-set pair is not retained when the callback evaluator returns. A brief both-set interval can exist between the second producer and this validator; the current evidence does not prove that sub_49558 executes during that interval.

## 5. Callback timing and ordinary-operation boundary

Path-B startup zero-fills both queried bits. The first established paired evaluation is callback slot 113 (0x21A3C -> 0x671A2) during the callback sweep after the tenth eligible ATU31 handler invocation. The wait/release arrangement repeats in event-count terms, subject to the unresolved later interrupt-priority path. No millisecond cadence is assigned.

This establishes a scheduled diagnostic/operating-state revalidation point, not the state of the flags at every instant of ordinary driving. In particular:
- the persistent both-set suppressor state is rejected at callback completion;
- an intra-callback transient both-set interval is possible if both direct mismatch producers qualify;
- no concurrency/interleaving evidence proves that the engine-control caller observes that transient;
- the normal-running values and schedules of FFFF3551.bit5, FFFF8615.bit4, FFFF860B.bit3, FFFF34E1, FFFF3605.bit1, FFFF362D.bit2, FFFF362E.bit1, and FFFF99F0.bit7 remain incompletely resolved.

## 6. Conclusion for 0x0F0B2

The pair is not a demonstrated steady-state mechanism that normally suppresses the 0x0F0B2 return. The target callback recalculates the two flags and rejects their simultaneous retained state under the same prerequisites. A both-set pair may exist briefly between the two producer calls and the shared validator, but no evidence shows that sub_49558 can execute in that interval. Consequently, the pair does not provide a proven persistent suppressor for the 0x0F0B2 contribution.

The timer-derived return predicate itself is potentially active below approximately 1,800 RPM (with approximately 1,600 RPM release hysteresis) when FFFF8615.bit4 and FFFF860B.bit3 are both clear. Path-B startup initializes both inhibits clear; FFFF860B.bit3 has no independent in-ROM writer in the bounded audit, while the later producer/state of FFFF8615.bit4 remains unresolved. This makes the low-RPM vote a material candidate for ordinary-operation qualification, but does not yet prove its steady-state inhibition or the state of the independent FFFF3551.bit5 seed.

Finally, the downstream aggregate must not be described as a proven injector-firing skip. The V9 erratum establishes that FFFF1C70 selects an alternate per-channel ATU-II compare-arithmetic path; it does not directly skip a channel loop or prove suppression of an injector pulse. The target path reaches ATUII_DCNT compare-register programming, but the physical output/pulse consequence remains unproven. No claim of real low-speed/low-RPM injector intervention is justified, and no calibration change is justified.

## 7. Evidence reused

- EVIDENCE/EL19A_WO90228_0F0B2_CUT_AGGREGATE_PATH_V22.md
- EVIDENCE/EL19A_WO90228_0F0B2_VSS_RPM_THRESHOLD_V19.md
- EVIDENCE/EL19A_FFFF1E6F_BIT6_FFFF1E77_BIT7_PRODUCER_TRACE_V1.md
- EVIDENCE/EL19A_FFFF1E6F_BIT6_FFFF1E77_BIT7_PATH_B_FIRST_PASS_V3.md
- EVIDENCE/EL19A_DTC_SENSOR_ACTUATOR_DEEP_TRACE_2026-12-25.md
- CONTROL/WO65892.md
- CONTROL/WO65904.md
- CONTROL/WO65059.md
- CONTROL/WO65245.md
- EVIDENCE/EL19A_WO90228_INJECTOR_CUT_PRODUCER_V9.md
- CONTROL/ARCHIVE/2026-12-13/WO65452.md
- CONTROL/ARCHIVE/2026-12-13/WO65854.md
- EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip

**Stop boundary:** exact call-sequence predicate reconstruction and paired-flag revalidation. No complete upstream producer audit for every RAM prerequisite, no claim about normal vehicle state, and no ROM/XML/XDF edits.
