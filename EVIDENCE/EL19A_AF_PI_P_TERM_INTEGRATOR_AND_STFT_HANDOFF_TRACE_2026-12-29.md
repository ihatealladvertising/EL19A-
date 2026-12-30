# EL19A closed-loop A/F PI P-term, integrator and STFT handoff trace

**Date:** 2026-12-29  
**Disposition:** Additive RECORD_ONLY target evidence update. Gemini's identification of sub_56B3C as the closed-loop O2/A/F PI controller remains the working interpretation.  
**Target:** Stock Nissan VERSA f501.bin, FID 8CMCKRN5, SH7058/SH705822N, 1 MiB, big-endian.  
**ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Pinned annotated LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

## 1. Executive result

The target listing now supports a substantially more complete software model of the A/F PI controller in sub_56B3C:

- the proportional-side calculations use two signed runtime error words at structure offsets +0x420 and +0x422, ROM smoothing/gain bytes at 0x8C8A, 0x89E2 and 0x89E3, and write two signed P terms at FFFF1054+0x63E/+0x640;
- the integral side uses the two lookup outputs associated with 0x10A54/0x10A64, ROM coefficient bytes 0x8D5F/0x8D60, and per-bank UWORD multipliers at FFFF1054+0x62E/+0x630;
- the two integral accumulators are conditionally advanced and stored as longwords at FFFF1054+0x634/+0x638;
- each accumulator is divided by 200 and added to its respective P term at +0x63E/+0x640, producing combined intermediate words at +0x642/+0x644;
- the combined values pass through the existing two-channel bound and clamp logic and are written to FFFF2118/FFFF211A;
- the arbitration routine sub_55518 consumes this banked correction state, and the subsequent routine beginning at loc_55264 writes the selected/calculated Bank 1 value into FFFF1C6C (STFT Bank 1).

The P calculation is not a clean symmetric pair of independent error/(abs(error)+constant) equations. The actual register flow shows both divisions using the second error's offset denominator, while the first calculation's zero check references the first denominator. This unusual cross-channel dependency is preserved below rather than normalized into a textbook formula.

The exact source of the two signed error words remains open. Bank 2 STFT storage at FFFF1C6E also lacks a matching direct writer in the bounded literal-address review. Gemini's designation of sub_915A4 as the LTFT update path remains the working baseline; the examined body/caller evidence has not yet tied its output pointer stores to a direct FFFF1C82 commit.

## 2. Proportional-side calculations

### 2.1 Signed error inputs and 500-count shaping term

In the later part of sub_56B3C, the routine loads two signed UWORD-domain working values from the runtime structure rooted at FFFF1054:

- e420 = S16[FFFF1054+0x420], loaded into R9 and subsequently restored as a signed value;
- e422 = S16[FFFF1054+0x422], loaded into R8 and subsequently restored as a signed value.

The routine forms their magnitudes and stores the working magnitudes at the local GBR block:

- FFFF8B64+0x40 = FFFF8BA4;
- FFFF8B64+0x42 = FFFF8BA6.

The ROM byte at 0x8C8A is 0x0A (10). The immediate 0x32 (50) is multiplied by that byte, producing a shaping offset of 500. The function adds 500 to both magnitudes:

D420 = abs(e420) + 500
D422 = abs(e422) + 500

The resulting working denominators are carried in R10 and R14 respectively.

### 2.2 Exact divisor and gain flow

The target instructions at 0x577A2–0x577AE load the second magnitude, add 500, and place D422 in R14/R0. Both subsequent calls to sub_21AC0 receive their denominator in R0 and a MACL product copied to R1 in the delay slot.

For the first proportional term:

- numerator: 500 × e420;
- divider R0: D422 (the second error's magnitude plus 500);
- separate branch guard: signed-extended D420 is tested for zero;
- normal result is negated and ultimately stored at FFFF1054+0x63E.

For the second proportional term:

- numerator: 500 × e422;
- divider R0: D422;
- branch guard: signed-extended D422 is tested for zero;
- normal result is negated and ultimately stored at FFFF1054+0x640.

The two final gain bytes are read directly from ROM:

- ROM[0x89E2] = 0x78 = 120;
- ROM[0x89E3] = 0x78 = 120.

Each normalized quotient is multiplied by its corresponding 120 byte and divided by 100 (immediate 0x64) using sub_21AC0. The sign is then negated before storage.

The normal-path equations, preserving the observed common denominator, are therefore:

q420 = trunc0((500 × e420) / D422)
P420 = −trunc0((q420 × 120) / 100)

q422 = trunc0((500 × e422) / D422)
P422 = −trunc0((q422 × 120) / 100)

The first path has a separate D420 == 0 saturation branch; the second has a D422 == 0 saturation branch. Those guards select signed 16-bit endpoint values based on the sign of their corresponding error. Because the normal denominators are formed as magnitude plus 500, the exceptional paths are guards rather than the normal operating equation.

**Important semantic boundary:** the first proportional division's R0 is unambiguously loaded from R14, which contains D422; its gate uses D420. Do not silently replace this with 500×e420/D420. This may be a deliberate shared normalization or a bank/channel cross-dependency; the software arithmetic is target-proven, while the functional reason for that asymmetry is not.

### 2.3 Proportional outputs

The resulting signed P-side values are staged in:

| Structure offset | Effective RAM | Role |
|---|---|---|
| +0x63E | FFFF1692 | First P-side term |
| +0x640 | FFFF1694 | Second P-side term |

The raw error units, the precise identity of the two channels, and the sensor/target producers of e420/e422 remain unresolved. In particular, this calculation alone does not prove that either word is a direct AFR value in engineering units.

## 3. Integral-rate input and update equation

### 3.1 Lookup results and ROM coefficients

Reuse the already verified 0x10A54/0x10A64 trace in EL19A_WO90201_TRACE_V1.md:

- Bank 1 map 0x10A54 result is stored/clamped into U8[FFFF1054+0x38F];
- Bank 2 map 0x10A64 result is stored/clamped into U8[FFFF1054+0x390].

The later PI calculation loads two ROM coefficient bytes:

- ROM[0x8D5F] = 0x24 = 36;
- ROM[0x8D60] = 0x24 = 36.

It multiplies the corresponding UBYTE lookup result by 36, then by the per-channel UWORD state multiplier:

- Bank 1: U16[FFFF1054+0x62E];
- Bank 2: U16[FFFF1054+0x630].

The signed divider sub_21AC0 receives 125 (immediate 0x7D) as divisor. The per-pass incremental terms are therefore:

dI1 = trunc0(36 × U8[FFFF1054+0x38F] × U16[FFFF1054+0x62E] / 125)
dI2 = trunc0(36 × U8[FFFF1054+0x390] × U16[FFFF1054+0x630] / 125)

No physical rate, timebase, airflow or fuel-mass unit is assigned to these terms.

### 3.2 Snapshot-aware conditional integration

Before the callback dispatch, the current two-word correction output is copied into the previous-state snapshot:

- FFFF2118 → FFFF2134;
- FFFF211A → FFFF2136.

The PI update checks the snapshot against the upper and lower correction bounds:

- 0x0917E = 0x7D00 = 32000 = 125%;
- 0x09180 = 0x4B00 = 19200 = 75%.

For Bank 1, the code compares FFFF2134 with the upper bound, examines the sign of the current Bank 1 integral increment, and, on the alternative branch, compares the snapshot with the lower bound. The resulting hold/admit state is written to U8[FFFF8B64+0xB0] = FFFF8C14.

For Bank 2, the same pattern uses FFFF2136, the corresponding increment register, and the upper/lower bound pair. Its hold/admit state is written to U8[FFFF8B64+0xB1] = FFFF8C15.

These states select zero or the computed increment before the accumulator addition. The branch structure implements directional integration restraint at the correction endpoints: an increment that would drive an already endpoint-limited output farther outward is suppressed; an increment that moves it back inward may be admitted. The flags are explicit software state, not proof of physical sensor units.

### 3.3 Persistent accumulator state

The two accumulator sums are calculated independently:

A1_new = U32[FFFF8B64+0x1C] + admitted_dI1
A2_new = U32[FFFF8B64+0x20] + admitted_dI2

They are stored as longwords at:

| Structure offset | Effective RAM | Store PC |
|---|---|---:|
| +0x634 | FFFF1688 | 0x57BB4 |
| +0x638 | FFFF168C | 0x57BC4 |

The accumulators are therefore not the same objects as the signed P terms at +0x63E/+0x640.

## 4. P + I combination and output clamp

The code combines each P-side term with its own accumulator contribution:

- the first accumulator sum in R1 is divided by 200 (0xC8) using sub_21AC0, then added to the signed word at FFFF1054+0x63E;
- the second accumulator sum in R1 is divided by the same 200, then added to the signed word at FFFF1054+0x640.

The combined values are staged at:

| Structure offset | Effective RAM |
|---|---|
| +0x642 | FFFF1696 |
| +0x644 | FFFF1698 |

This confirms the bank-specific accumulator-to-output relation. It also corrects a possible register-flow misreading: at the first combine call, R1 is the first accumulated sum formed at 0x57BA4–0x57BA8; it is not a leftover remainder from the preceding division. At the second combine call, R1 is explicitly loaded from the second accumulator sum (R10).

The combined terms then enter the existing two-channel limit calculation using the ROM bound pairs:

- channel 1: 0x14EF4/0x14EF6;
- channel 2: 0x14EF8/0x14EFA.

The path uses the 75%/125% calibration limits and the 0x6400 unity reference. It writes the final bounded UWORD outputs:

- FFFF2118 at 0x57CDC;
- FFFF211A at 0x57CEC.

The previous-state snapshot FFFF2134/FFFF2136 is distinct from these current outputs. The output words remain internal normalized correction factors; a physical injector on-time or AFR unit is not established by this software connection.

## 5. Closed-loop A/F output → STFT Bank 1

The routine beginning at loc_55264 provides the target-side arbitration handoff:

1. It sets GBR to FFFF33CC at 0x55276–0x55278.
2. It loads R10 with FFFF1C6C at 0x55286.
3. It calls sub_55518 at 0x55306. That arbiter reads the A/F correction state and mode/permission inputs, and supplies the selected/calculated factor through the FFFF33CC state.
4. The caller performs its channel/flag and bound processing.
5. With the normal calculated path selected, 0x55378 writes the calculated word from R6 to @R10 = FFFF1C6C.
6. On the alternate branch selected by FFFF9BC0.bit1, 0x5537A reads U16[GBR+0] = U16[FFFF33CC] and 0x5537E writes that unity/override value to FFFF1C6C.

This closes the important Bank 1 software edge:

sub_56B3C
  → FFFF2118 / FFFF211A
  → sub_55518 arbitration
  → FFFF33CC / related selection state
  → loc_55264
  → U16[FFFF1C6C] (STFT Bank 1)

The direct Bank 1 store is target-proven. Do not automatically duplicate the same exact store claim for FFFF1C6E: the bounded exact-address scan found no matching direct code reference to the Bank 2 STFT word. A computed/base-relative or different caller path may still exist.

## 6. LTFT state and sub_915A4 boundary

Retain Gemini's designation of sub_915A4 as the LTFT update path in the project operating model. The inspected target body and its sub_90EA4 caller establish that it:

- accepts caller-supplied working/output pointers;
- reads and clamps a signed byte input;
- calls the 0x1003E/0x0FBA8 and 0x10984/0x0FBC8 lookup paths;
- fills the caller's FFFF97xx working/qualification block.

The bounded direct trace reviewed so far does not itself show a literal store to FFFF1C82 from sub_915A4, and the direct sub_90EA4 stack output destinations reviewed are in the FFFF97xx working area. This is a remaining writer/commit-point join, not a rejection of Gemini's working LTFT interpretation. The exact path from the controller/short-term state to the persistent LTFT word still needs its pointer/consumer edge to be captured.

Downstream use of the LTFT state is real: sub_706B6 reads FFFF1C6C and FFFF1C82 and combines them with FFFF1C9A and FFFF8494 into a later multiplier/state at FFFF1054+0x53C. This is a consumer, not the LTFT updater.

## 7. Current A/F PI family disposition

| Object / path | Current disposition |
|---|---|
| 0x10A54/0x10A64 | Target-traced Bank 1/2 integral-rate map pair; raw UWORD storage and physical units retained as unresolved |
| 0x8C8A | Target-read smoothing value 10 used with 50 to form the 500 error-shaping offset |
| 0x89E2/0x89E3 | Target-read P-side gain bytes, both 120; 100 divisor in the P output scaling |
| 0x8D5F/0x8D60 | Target-read integral increment coefficients, both 36 |
| +0x62E/+0x630 | Bank-specific UWORD multipliers in integral-rate calculation; physical unit unresolved |
| +0x634/+0x638 | Bank-specific longword integral accumulators |
| +0x63E/+0x640 | Signed P-side terms |
| +0x642/+0x644 | Combined P plus accumulator/200 terms |
| FFFF2118/FFFF211A | Final bounded banked correction outputs |
| FFFF8C14/FFFF8C15 | Per-bank conditional-integration hold/admit state bytes |
| FFFF1C6C | Directly updated STFT Bank 1 word after arbitration |
| FFFF1C6E | Bank 2 STFT state is identified, but its matching writer has not been joined in the bounded direct-address trace |
| sub_915A4 / FFFF1C82 | Retain Gemini LTFT-updater interpretation; exact direct/indirect store to the persistent LTFT word remains to be joined |

Keep this A/F PI family separate from the QH0 PI-like block at 0x09746–0x09752 and the seven provisional donor Nissan servo PI placements.

## 8. Remaining bounded discriminators

1. Trace the producer of signed error words FFFF1054+0x420/+0x422, including their relationship to the Gemini-referenced measured/target A/F state. Preserve the common D422 P-side divisor exactly unless a specific caller/alias fact changes it.
2. Resolve whether the shared second-error magnitude in both P-side divisions is the intended paired-channel normalization or a bank-selection quirk from upstream input construction.
3. Reuse the PID crosswalk and join the alternate Bank 2 arbitration/write path to FFFF1C6E; do not begin a broad literal search again.
4. Follow the Gemini-identified LTFT updater's caller-provided output stores to the persistent FFFF1C82/FFFF1C84 words; preserve the already established lookup and caller-qualification subtraces.
5. Keep physical AFR scale, sensor conversion, timebase, injector on-time, and final hardware endpoint unresolved unless separate target or board evidence proves them.

No broad scan, new scanner, ROM modification, calibration edit or XDF regeneration is required for these discriminators.

## 9. Evidence pins

- Gemini working note gem 12 29 2.txt, blob SHA-1 c1beab0f7c7ecfc926cba94cde9e4cb981a58094.
- EVIDENCE/EL19A_WO90201_TRACE_V1.md, blob SHA-1 7cd8150d1ede76cfc15525d1594fac24cb52f96b — 0x10A54/0x10A64 geometry, query/callsite and result-store trace.
- EVIDENCE/EL19A_AF_PI_CALIBRATION_INPUT_MAP_AND_CONTROLLER_RECONCILIATION_2026-12-29.md, blob SHA-1 0099e4143426b7b27057e5ee8e442822ffccd428 — prior controller calibration map and output-bound reconciliation.
- Pinned annotated LST SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549; relevant ranges include 0x57750–0x5783A, 0x57AA4–0x57CEC, 0x55264–0x55392, and the sub_915A4/sub_90EA4 bodies.
- V23 XML blob at review start: 0b1d71772b3afe63f6e91035ee4206c828225538 (read-only reference; no definition changed).

## 10. Change boundary

RECORD_ONLY. No ROM, LST, A2L, XML/XDF, axes/scalings, calibration values, scanner/tooling, live ECU data or physical test results changed.


## 11. Follow-on checkpoint — signed P-input producers, Bank 2 STFT and LTFT output boundary (2026-12-30)

This checkpoint supersedes the corresponding open-item status in §8 where noted; it does not alter the existing P/I equations or calibration interpretation.

### 11.1 Signed P-input producer join

The sub_56B3C routine establishes the working-structure base rather than receiving either signed error as a standalone external pointer:

- At PC 0x57190 it loads FFFF1054 into R2; at PC 0x571A2 it places that base pointer in its local stack frame at R15+0x40.
- The first signed word is written at structure offset +0x420 (PC 0x57688 on the normal calculated path; PC 0x57692 on the guarded I-VECT1 fallback path). Its calculation uses the function's local/query state, working-structure fields including +0x534 and +0x6C6, and interpolation/helper calls. The fallback writes I-VECT1 (0x8000).
- The second signed word is independently written at +0x422 (PC 0x5774E normal path; PC 0x57758 guarded I-VECT1 fallback). Its branch uses ROM data based at 0x8C81, working-structure field +0x536, further arithmetic and interpolation/helper calls. It is not a simple copy or sign transform of +0x420.
- The P stage subsequently reads both signed words through the same +0x40 local base pointer, takes their magnitudes and adds the 500 shaping offset before applying the already documented P-side division logic.

This closes the structural producer edge: both operands are internally generated members of the FFFF1054 A/F controller working structure, through separate model/interpolation branches. It does not yet prove their physical engineering units, exact external sensor conversion, or that either is literally a measured-minus-target AFR quantity. The Gemini measured/target interpretation remains a working hypothesis, not a new target-proven unit assignment. In particular, do not treat the RAM symbol FFFF8BBE as their proven immediate source merely because it appears in the related working data.

### 11.2 Bank 2 STFT writer remains open

The Bank 1 output handoff at loc_55264 is explicitly bound to R10=FFFF1C6C (PC 0x55286), calls sub_55518 at PC 0x55306, and writes the selected value through @R10 (PC 0x55378, or the override copy at PC 0x5537E). The override reads the word at FFFF33CC. The direct-call inventory for sub_55518 contains this one callsite.

The paired calibration output from sub_56B3C is indeed two words: the first is stored at FFFF2118, and the second at FFFF211A by a +2 write from the same output base. That does not, by itself, prove a Bank 2 STFT-state writer. In the bounded follow-up, FFFF1C6E has only its RAM data declaration and no literal code cross-reference; the other reviewed FFFF1C6C sites are readers. No writer using a computed base-plus-two alias was positively joined to the Bank 2 word. Keep FFFF1C6E as the identified Bank 2 STFT state but leave its writer open; do not synthesize a mirror of the Bank 1 routine.

### 11.3 LTFT updater-to-persistent-word boundary remains open

The inspected caller sub_90EA4 invokes sub_915A4 at PC 0x910CA. The updater is pointer-oriented: it reads caller-supplied destinations from stack arguments and writes derived byte/word/longword outputs through those pointers while maintaining its FFFF9728 working/qualification block. The caller's reviewed destination setup and post-call copies remain in its FFFF97xx working area and adjacent caller workspace; none of the inspected pointer values is proven to resolve to FFFF1C82 or FFFF1C84.

The bounded cross-reference confirms sub_706B6 reads FFFF1C82 as a consumer, but does not establish an updater write. No direct literal store to either persistent LTFT word was found in this follow-up. Retain Gemini's sub_915A4 LTFT-update role; the exact pointer/commit chain into Bank 1/Bank 2 persistent LTFT state remains the outstanding edge. Do not downgrade the updater identity based only on the missing direct-address store.

### 11.4 Updated disposition

| Join | Status after this checkpoint |
|---|---|
| Producers of signed +0x420/+0x422 | **Structurally closed** to separate internal sub_56B3C model/interpolation paths through base FFFF1054; physical units/source conversion remain open |
| Shared D422 in both P divisions | **Still open** as a functional explanation; preserve target arithmetic as observed |
| Bank 1 STFT handoff | **Closed** to FFFF1C6C |
| Bank 2 STFT handoff | **Open**; no matching writer proved |
| LTFT updater identity | **Retained** as Gemini's sub_915A4 working identification |
| LTFT persistent commit | **Open**; pointer chain to FFFF1C82/FFFF1C84 not proved |

The relevant pinned-LST anchors are 0x57190–0x571A2, 0x575A2–0x57758, 0x55264–0x55392, 0x90EA4 caller/sub_915A4, and the sub_706B6 consumer. No broad scanner or physical test was used.

RECORD_ONLY. No ROM bytes, calibration values, XML/XDF definitions, axes/scalings, A2L, LST, tooling, live ECU data or physical test results changed.


## 12. Follow-on checkpoint — LTFT indirect-commit candidate and interrupt-context limitation (2026-12-30)

### 12.1 A concrete output-store candidate exists

The only direct code caller of sub_90EA4 is loc_70C4C. It selects GBR=FFFF9A16 and calls sub_90EA4. That wrapper is itself a function-table entry: off_21858[5] at ROM 0x2186C points to loc_70C4C, and the table loop at 0x20BDE–0x20BEA dispatches six callbacks.

Within sub_90EA4, the code explicitly loads FFFF1C78 into R3 at PC 0x91078 and reads a word at offset +0x22 from that structure. After sub_915A4 returns, however, one copied result is written with a different base register: PC 0x910EE executes mov.w r0, @(0x0A,r8). The same post-call copyout uses R8-relative fields at +0x07, +0x10, +0x16, +0x20, +0x24, +0x2C and +0x30.

Therefore, if R8 equals FFFF1C78 at this callback, the +0x0A store resolves exactly to FFFF1C82 (the Bank 1 LTFT word). If R8 equals FFFF1C7A it would resolve to FFFF1C84, but neither base value has yet been proven for this call.

### 12.2 Why this is not yet a confirmed persistent LTFT write

The callback dispatch path does not initialize R8 to FFFF1C78 before calling loc_70C4C:

- The INT_ATU31_IMI3A entry prologue saves R0–R7 and R11–R13, but does not load R8 with a fixed address.
- sub_209A6 saves R8 on entry and restores it on exit. On the 0x20BC8 / 0x20BDE callback-table path, no assignment to R8 occurs before the indirect call.
- Table entry 5 selects loc_70C4C, but its wrapper also does not set R8. It only switches GBR to FFFF9A16 before calling sub_90EA4.

Thus R8 is inherited from the interrupted execution context for the relevant path. The target listing proves the R8-relative store, its offset, the callback route and the fixed FFFF1C78 read-base; it does not prove the value of inherited R8 at callback time. Do not promote PC 0x910EE to a confirmed FFFF1C82 or FFFF1C84 write until that register-context value is independently established.

The correct disposition is **LTFT persistent-commit candidate identified; destination unresolved**. This narrows the old open question from “where might the commit occur?” to the exact candidate store and one missing base-register fact. It does not reject Gemini's sub_915A4 updater identification.

### 12.3 Bank 2 STFT search result

The Bank 1 STFT handoff remains hard-bound to FFFF1C6C through R10 in loc_55264. The bounded follow-up did not identify a second writer to FFFF1C6E, either by literal address or by a positively attributable base-plus-two store. The paired FFFF2118/FFFF211A controller outputs do not establish a Bank 2 STFT commit. Keep the Bank 2 STFT writer OPEN; do not mirror the Bank 1 implementation by assumption.

### 12.4 Updated disposition

| Join | Status after this checkpoint |
|---|---|
| Signed P input producers +0x420/+0x422 | Structurally closed to separate sub_56B3C model/interpolation paths; units remain open |
| Shared D422 P-side divisor | Functional explanation open; preserve observed arithmetic |
| Bank 1 STFT | Closed to FFFF1C6C |
| Bank 2 STFT | Open; no matching writer proved |
| sub_915A4 LTFT updater identity | Retained as Gemini's working identification |
| sub_90EA4 persistent LTFT copyout | Exact candidate store PC 0x910EE identified; FFFF1C82/FFFF1C84 destination conditional on inherited R8, which is unresolved |

Relevant pinned-LST anchors: INT_ATU31_IMI3A prologue and callback return at 0x2040C/0x20854; sub_209A6 entry and dispatch at 0x209A6/0x20BDE; table entry 0x2186C; loc_70C4C; sub_90EA4 at 0x91078–0x910EE; Bank 1 handoff at 0x55264–0x55392. No physical or live ECU test was used.

RECORD_ONLY. No ROM bytes, calibration values, XML/XDF definitions, axes/scalings, A2L, LST, tooling, live ECU data or physical test results changed.


## 13. Follow-on checkpoint — R8 lifetime resolution and rejection of the PC 0x910EE LTFT candidate (2026-12-30)

This section supersedes the PC 0x910EE LTFT-candidate interpretation in §12.2. The callback's incoming R8 is inherited from the interrupted context, but the caller's inherited value does **not** determine the effective address of the store at PC 0x910EE: sub_90EA4 explicitly rebinds R8 before reaching that instruction.

### 13.1 Incoming R8 at the callback

The interrupt/callback route confirms the incoming-register boundary:

- INT_ATU31_IMI3A's prologue saves R0–R7 and R11–R13, not R8. sub_209A6 saves R8 on entry and restores it on exit.
- On the relevant branch through loc_20B60 → loc_20BC8 → loc_20BDE, the dispatcher selects off_21858. The two R8 assignments in sub_209A6 are on other, mutually exclusive dispatch branches: PC 0x20A7C loads 0x2245C on the 0x2170C table path; PC 0x20C54 loads FFFF2EE4 on the separate loc_20C38 / 0x21760 path. Neither assignment executes on the off_21858 route.
- off_21858[0..4] calls loc_253A2, loc_3470C, loc_347C4, locret_43C40 and loc_5337E before entry 5 calls loc_70C4C. The bounded callback-body review found no R8 references in entries 0–4; the nested helpers reviewed for entries 0–2 likewise do not modify R8.

Consequently, the incoming R8 at loc_70C4C is the preempted foreground value. Its runtime value is not statically proven to be FFFF1C78 or FFFF1C7A. This confirms the interrupt-context observation from §12 but does not support the prior assumption that the value survives unchanged through sub_90EA4.

### 13.2 sub_90EA4 explicitly rebinds R8 before PC 0x910EE

The function's own register lifetime resolves the store destination:

- PC 0x90EA4 saves the incoming R8 on the stack.
- PC 0x90F6C executes mov.l off_911A8,r8. The literal at off_911A8 (ROM 0x911A8) is FFFF3370.
- Between this load and PC 0x910EE, R8 is used as the FFFF3370 structure base; no intervening instruction changes the R8 register value.
- PC 0x910EE executes mov.w r0,@(0x0A,r8). The intervening call to sub_915A4 at PC 0x910CA does not alter R8; the inspected sub_915A4 body contains no R8 reference. Its effective destination is therefore FFFF3370 + 0x0A = **FFFF337A**.
- The separate FFFF1C78 reference is loaded into R2 at PC 0x90F1E and used for a read from offset +0x22 (FFFF1C9A). It is not the base of the PC 0x910EE store.
- The memory map identifies FFFF3370 as a word and leaves FFFF337A/FFFF337B as untyped/undefined bytes. No semantic LTFT label is established for FFFF337A.
- Later internal code may reuse R8 for another temporary base (PC 0x91246); the saved caller value is restored in the RTS delay slot at PC 0x9150E.

Thus PC 0x910EE is a word write to raw RAM at FFFF337A, not a write to FFFF1C82 or FFFF1C84. The inherited foreground R8 is relevant to entry into the callback, but the callee's explicit rebase makes it irrelevant to this store's effective address.

### 13.3 Corrected disposition

| Object / path | Corrected disposition |
|---|---|
| Incoming R8 at loc_70C4C | Inherited from interrupted foreground context; exact runtime value remains dynamic/unresolved |
| sub_90EA4 PC 0x90F6C | Explicitly loads R8 = FFFF3370 |
| sub_90EA4 PC 0x910EE | Writes U16 to FFFF337A; **reject as an LTFT persistent-commit candidate** |
| FFFF1C78 at PC 0x90F1E | Separate read base; U16 at +0x22 is FFFF1C9A |
| sub_915A4 | Retain Gemini's LTFT-updater identity as the working interpretation |
| Persistent LTFT commit to FFFF1C82/FFFF1C84 | Still OPEN; this correction disproves only the PC 0x910EE candidate |
| Bank 2 STFT writer to FFFF1C6E | Still OPEN; no mirrored Bank 1 path assumed |

This is a static target-code correction only. It does not change the A/F PI equations, Bank 1 STFT handoff, or any calibration interpretation.

Relevant pinned-LST anchors: INT_ATU31_IMI3A prologue 0x2040C; sub_209A6 entry/dispatch/restore 0x209A6–0x20DAE; off_21858 table 0x21858–0x2186C; sub_90EA4 R8 save/rebase/store/restore 0x90EA4, 0x90F6C, 0x910EE and 0x9150E; off_911A8 at 0x911A8; FFFF3370 RAM declaration and FFFF337A/B untyped bytes. No physical or live ECU test was used.

RECORD_ONLY. No ROM bytes, calibration values, XML/XDF definitions, axes/scalings, A2L, LST, tooling, live ECU data or physical test results changed.
