# EL19A FFFF1D46 — producer, snapshot inputs and qualification consumers V1

**Date:** 2026-12-29  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / SH705822N / big-endian / 1 MiB  
**Target SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Pinned annotated LST:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst  
**Pinned LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Disposition:** BOUNDED PRODUCER / CONSUMER TRACE — physical units and actuator endpoint unresolved.

## 1. Object and question

The RAM word at **FFFF1D46** is UWORD field +0x34 of the state structure based at FFFF1D12. It is not a ROM map or direct sensor register. It has an initialization value, callback-side update paths, and multiple later qualification readers.

The current best description is:

**[P] Shared bounded qualification ratio / internal threshold state (RAM FFFF1D46).**

The evidence establishes its initialization, one target-active update family, a target-disabled alternate writer, and two important consumer families. It does not establish a physical unit or final actuator.

## 2. Target writers

The corrected direct RAM xref identifies five store PCs:

| Store PC | Routine | Value/path | Target disposition |
|---|---|---|---|
| 0x299F6 | loc_28C5A | ROM UWORD[0x095A6] = 4007 | startup/initial seed |
| 0x6AD3A | sub_6ABAA, called by loc_6AD44 | interpolated and scaled result | alternate writer; disabled on pinned f501 by ROM[0x87C8].bit7=0 |
| 0x6AE6A | loc_6AD44 fallback | computed candidate after lower/upper bounding | target-reachable fallback writer |
| 0x6AE86 | loc_6AD44 fallback | upper seed value in the degenerate/sentinel branch | target-reachable fallback writer |
| 0x6AE8E | loc_6AD44 fallback | upper seed value when the intermediate is zero | target-reachable fallback writer |

### 2.1 Startup seed

At 0x299EA–0x299F6, loc_28C5A loads pointer 0x095A6, dereferences it at 0x299F0, and stores the resulting UWORD at 0x299F6 to FFFF1D12+0x34 = FFFF1D46.

The target ROM word is:

- U16_BE[0x095A6] = 0x0FA7 = 4007.

The same seed is copied by this initialization block to neighbouring state words FFFF1CDC, FFFF9994 and FFFF2958. The callers are the sub_24F42 trampoline paths at 0x24E5C and 0x2506E. The ROM value is an initialization baseline; its physical unit is not identified.

### 2.2 Callback writer and target gate polarity

loc_6AD44 is present in the 122-entry callback table at ROM slot 0x218A4. It sets GBR to 0x095A6 and tests two ROM bytes:

- At 0x6AD56–0x6AD5A, bit 7 of ROM[0x87C8] is tested. If clear, execution branches directly to loc_6AD76.
- Only if that first bit is set does execution test bit 7 of ROM[0x8CD3] at 0x6AD5C–0x6AD60. If clear, execution also branches to loc_6AD76.
- Only when both bits are set does it call sub_6AACC, sub_6AB16, sub_6AB6C and sub_6ABAA. The latter contains the alternate 0x6AD3A write to FFFF1D46.

Pinned target constants are ROM[0x87C8]=0x00 and ROM[0x8CD3]=0x80. Therefore **the first gate alone disables the sub_6ABAA / 0x6AD3A writer on f501**. The second gate is not reached on this target. Do not describe the alternate writer as active on the pinned ROM.

### 2.3 Target fallback path and its inputs

The target takes loc_6AD76. This path prepares the following values:

| Effective RAM word | Source relationship | Role in the inspected callback path |
|---|---|---|
| FFFF8504 | snapshot of FFFF8564 | first comparison input |
| FFFF8512 | snapshot of FFFF8572 | selected query/candidate input |
| FFFF851C | snapshot of FFFF857C | alternate upper comparison input |
| FFFF84FE | snapshot of FFFF855E | additional range/validity input |
| FFFF128A | FFFF1054+0x236 | callback-local threshold input |

The 96-byte snapshot sub_20DCE copies FFFF8534 to FFFF84D4 before the callback-table dispatch. The above aliases are offsets within that copied structure:

- FFFF84FE = FFFF84D4+0x2A, corresponding to FFFF855E.
- FFFF8504 = FFFF84D4+0x30, corresponding to FFFF8564.
- FFFF8512 = FFFF84D4+0x3E, corresponding to FFFF8572.
- FFFF851C = FFFF84D4+0x48, corresponding to FFFF857C.

At 0x6AD7C–0x6AD8C, the code selects the lower of U16[FFFF8504] and U16[FFFF128A]. At 0x6AD90–0x6ADAE, FFFF3628+0x0E.bit1 selects either U16[FFFF8512] directly or the lower of U16[FFFF8512] and U16[FFFF851C]. The callback then checks the selected value and the additional range inputs derived from FFFF84FE and ROM bytes 0x8BFD/0x8BFE.

If the selected value is nonpositive, or either subsequent range comparison fails, control reaches loc_6AE1A. That fallback starts with the ROM value 0x095A6 (=4007) and the IVE CT1 constant (0x8000), performs the local fixed-point interpolation/bounding calculation, and stores the result at FFFF1D46.

The result is bounded by the two ROM endpoint values:
- **Upper cap:** ROM[0x095A6] = 4007.
- **Lower floor:** ROM[0x095B4] = 789.

For the ordinary fallback result, the code applies the upper cap at 0x6AE52–0x6AE56 and the lower floor at 0x6AE58–0x6AE60, then stores to FFFF1D46 in the delay slot at 0x6AE6A. Degenerate zero / maximum-UWORD cases store the 4007 seed through the alternative writers at 0x6AE86 or 0x6AE8E.

Important boundary: the callback's normal interpolation route (0x6ADD4–0x6AE18) stores its outputs to FFFF2150+0x808 and FFFF1054+0x41A; it does not itself write FFFF1D46. The FFFF1D46 updates described here belong to the loc_6AE1A fallback/exception path.

The exact physical domains of FFFF8564, FFFF8572, FFFF857C, FFFF855E and FFFF128A remain unresolved or only partially traced. In particular, FFFF128A is a callback-local threshold whose own upstream source state has not been closed. These aliases establish dataflow, not sensor names or engineering units.

## 3. Qualification consumers

### 3.1 sub_6758C — two threshold-controlled state bits

sub_6758C establishes GBR=FFFF1D12 and reads FFFF1D46 at PCs 0x675E6 and 0x67616. The comparison constant at ROM 0x96CA is 2813.

The two comparisons are unsigned cmp/hs operations against the sign-extended UWORD read from FFFF1D46. When the branch reaches the comparison and FFFF1D46 is at least 2813:

- the first comparison sets bit 1 in UBYTE FFFF1DC1;
- the second comparison sets bit 5 in UBYTE FFFF1DE1.

The comparisons are conditional on the surrounding mode/state gates (including the 8CC9, FFFF3628+6, and callback-state branches). With pinned ROM[0x8CD3]=0x80, the function's saved 0x80 mode byte selects the comparison route rather than its zero-mode bypass, subject to those other gates.

This establishes FFFF1D46 as a threshold input to internal qualification flags. It does not show that either flag is a direct actuator command.

### 3.2 sub_40790 — conditional zero-state test

sub_40790 reads FFFF1D46 at 0x4085C, after its preceding mode/status checks. The instruction is mov.w into a register without extu.w, followed by an unsigned cmp/hi against ROM UWORD[0x974C] = 0. The SH-2 word load is sign-extending. In this gated path, a positive FFFF1D46 value takes bt loc_4088A; only zero falls through to the later qualification gates. The ordinary callback fallback interval 789–4007 is positive, so it takes the branch.

This is a state/qualification check, not evidence of a physical measurement.

### 3.3 Other readers

The corrected RAM xref also records readers in sub_5C91A, sub_661D6, sub_69D1C, sub_6A85C, sub_6B058, sub_70620 and sub_BF34C. Their effective-address references are confirmed, but their physical or feature semantics are not all closed here. This report does not infer that those reads share one physical purpose merely because they consume the same state word.

## 4. Bounded conclusion

- **High confidence:** FFFF1D46 is seeded from ROM 0x095A6; the five direct writer PCs and their effective destination are confirmed; loc_6AD44 is the callback context; the sub_6ABAA writer is disabled by ROM[0x87C8].bit7=0 on pinned f501; the target fallback path uses copied state inputs and bounds its result to the 789–4007 interval; sub_6758C and sub_40790 contain real qualification reads.
- **Medium confidence:** the best descriptive role is a shared, bounded qualification ratio / internal threshold state. Its value is reused by multiple state managers and appears to be a derived control quantity.
- **Unresolved:** physical units; sensor/control identity of the snapshot inputs; precise semantic meaning of the state bits written by sub_6758C; and the ultimate feature or actuator endpoint.

Do not label FFFF1D46 as RPM, vehicle speed, load, coolant temperature, injector pulsewidth, throttle command, ignition advance, timer count, or a hard speed limiter without a separate unit/sink proof.

No ROM, XML/XDF definition, axes/scaling, or calibration payload was modified.
