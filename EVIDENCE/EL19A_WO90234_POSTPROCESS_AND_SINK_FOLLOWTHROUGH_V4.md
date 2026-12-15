# WO90234 — Post-processing and sink follow-through V4

**Date:** 2026-12-08  
**Work order:** CONTROL/WO90234.md — IN_PROGRESS  
**Target ROM:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB  
**Target SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Pinned annotated LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Definition baseline:** V17 validated working XML. WO90234 did not alter it.

## 1. Purpose and corrections to earlier follow-through

This V4 continues the V2/V3 downstream notes. It corrects incomplete reader counts and stale stop boundaries, while preserving the earlier evidence history.

The governing rule remains: a target-side RAM dataflow or state/event dispatcher is not, by itself, proof of a physical engine-control quantity or actuator endpoint. No map in this report is promoted to degrees, torque, airflow, throttle, VTC, fuel or knock-retard units.

New bounded results:
1. The earlier “second reader” wording for 0x11FC4 was too narrow. There are six distinct target reader contexts: one custom resampling family with three internal ROM-base references, the standard +0x732 lookup, three supervisor reads (+B4E / +0x73C / +B50), and one separate +B38 path.
2. The +B38 path is consumed by loc_704D0 and becomes +B2E. +B2E then has two distinct later readers: loc_6CD6C and sub_8B8A4. The latter computes +0x2C8 and can invoke sub_71F74 with event selector 0x58.
3. +0x73C is a separate result slot from a separate 0x11FC4 reader. It is consumed by loc_704D0 in one branch and by sub_82D82, which stores an absolute difference at FFFF2150+0x2D4 and can invoke sub_71F74 with event selector 0x53. Do not merge this with the +B2E branch or claim sub_82D82 reads +B2E.
4. The C756/C956 +0x516/+0x526 chain is now bounded through +0x604/+0x606 in sub_6B484. +0x606 is used inside that routine to update +0x604; no physical endpoint follows from the branch.
5. FFFF1630 from the Trustful FFFF1028 route has a newly verified consumer at 0x68A08. The chain reaches +0x52C, +0x5C4, +0x2E4, FFFF2150+0xA78/+0xA76 and FFFF1054+0x57C. This corrects the V2 statement that FFFF1630 lacked further consumers.

## 2. Full 0x11FC4 reader-context reconciliation

The pinned listing has eight literal references to ROM base 0x11FC4, representing six distinct reader contexts. The three references at 0x69342 / 0x69360 / 0x6938A are part of one custom table-resampling routine, not three independent query contracts.

### 2.1 Custom row/column resampling family: sub_692B8

At 0x69342, 0x69360 and 0x6938A, sub_692B8 references rows/cells of the 0x11FC4 16×16 UWORD data while walking an index/row selection and constructing an interpolated row representation. The query/state selection is based on the UWORD at FFFF1860+0x10C and the row/column vectors associated with 0x128AE / 0x129EE. It then calls sub_23170 and writes UWORD FFFF1054+0x72C at 0x6947C.

This is a different use mode from sub_230E8's single lookup at 0x6978E. It is not counted as three independent calibration variants.

The caller at 0x695D2 performs:
- sub_692B8;
- sub_69496;
- sub_694CA.

sub_69496:
- if FFFF1E6E+3.bit0 is clear and FFFF1D99+0x40.bit4 is clear, reads +0x72C, compares with +0x3B0, and stores the bounded result at +0x728;
- under the alternate status branch, copies +0x5BC to +0x728 instead.

sub_694CA processes +0x728 and updates additional internal state:
- Under FFFF1D99+0x9D.bit1, it interpolates ROM vectors 0x128FE / 0x12D58 using sub_2319C and stores UWORD FFFF1054+0x6D0; it also sets the corresponding status bit.
- It then compares +0x728 with ROM 0x12CBE. Depending on the comparison it uses ROM 0x12BDE or 0x12B9E / 0x12C7E through sub_2319C and stores the output at +0x6FC.
- If ROM 0x8B51.bit6 is set, it takes the existing +0x6CE value. Otherwise it uses ROM byte 0x113A3 and UWORD query FFFF1860+0x10C to compute a bounded result, compares it with +0x6D0 and selects the lower value.
- The final word is stored at FFFF1054+0x700. The intermediate +0x6CE/+0x6D0/+0x6FC/+0x700 fields remain RAM state.

The exact fixed-offset sweep for +0x6D0 shows its write and later comparison inside this routine, not a further physical consumer. The +0x6FC references are the local store and its constant definition. Do not label these states with physical units.

### 2.2 Standard single lookup: PC 0x6978E -> +0x732

The independent sub_230E8 call at 0x6978E uses:
- query U16 FFFF1860+0x10C;
- vectors 0x128AE / 0x129EE;
- map base 0x11FC4;
- result sign-centred by subtracting 0x8000 and stored at FFFF1054+0x732.

This is one of the supervisor's separate correction inputs. It is not the custom +0x72C resampling path.

### 2.3 Supervisor direct reads: +B4E, +0x73C and +B50

Three further sub_230E8 reader contexts use 0x11FC4 and the same 0x128AE / 0x129EE vectors with U16 query from FFFF1860+0x10C:
- PC 0x6A3CA in sub_6A376: sign-centred result participates in the bounded comparison/correction against FFFF2150+B4C and updates FFFF2150+B4E.
- PC 0x6A6F2 in sub_6A616: sign-centred result is bounded against the current B4E state and stored at FFFF1054+0x73C.
- PC 0x6A7D4 in sub_6A7B8: sign-centred result enters a separate bounded comparison with supervisor state and is stored at FFFF2150+B50.

These are separate call contexts and result destinations. Their common ROM map address does not make them duplicate readers or establish one shared physical meaning.

### 2.4 Separate +B38 path: PC 0x6FED4 in sub_6FD8C

The 0x6FED4 sub_230E8 call uses the same ROM base 0x11FC4 and vectors 0x128AE / 0x129EE with query from FFFF1860+0x10C. It applies its own signed-centred/bounded arithmetic and stores UWORD at FFFF2150+B38.

This is not a reader of the +732, +73C, B4E or B50 destination cells. Its later consumer is the gated branch in loc_704D0 (section 3).

## 3. +B38 / +B2E correction and event branches

### 3.1 loc_704D0 reads +B38, and writes +B2E

The loc_6ED84 sequence calls sub_6FD8C, then sub_70168, then loc_704D0. sub_70168 does not itself consume +B38; it updates separate state/correction fields. The later loc_704D0 is the direct +B38 consumer.

In loc_704D0:
- If ROM 0x8405.bit1 is set, the branch copies FFFF1054+0x73C into FFFF2150+B2E.
- Otherwise it checks FFFF34C1+0xEA flags. One branch reads UWORD FFFF2150+B38 at 0x704FE (delay-slot load at 0x70500); other branches select a FFFF3454+0x1C value or calculate additional correction candidates.
- The same routine reads +B38 again at 0x70582 and 0x705A4 under its later bounded/selection branches.
- It stores the selected UWORD result at FFFF2150+B2E at 0x705B0.

Therefore, FFFF2150+B2E is a gated/selected correction stage. It may derive from +0x73C or +B38 or other branch-specific inputs. It is not a direct physical output.

### 3.2 First +B2E consumer: loc_6CD6C

At 0x6CD6C, R4 is explicitly FFFF2150:
- reads UWORD +A2C and UWORD +B2E;
- selects the smaller input;
- sign-extends and caps it using UWORD FFFF3454+0x1C;
- writes UWORD FFFF1054+0x738 at 0x6CD92;
- then bounds with UWORD FFFF2150+A2A and writes UWORD FFFF1054+0x70C at 0x6CDAA.

This proves +B2E contributes to two later internal correction stages, +738 and +70C.

### 3.3 Second +B2E consumer: sub_8B8A4

Under the FFFF99F0 / FFFF860B / FFFF3614 status gates, sub_8B8A4:
- loads UWORD FFFF2150+0x30E;
- reads UWORD FFFF2150+B2E at 0x8B8E2;
- computes the difference and passes it through sub_22494;
- stores the result at UWORD FFFF2150+0x2C8 at 0x8B8F4;
- if the resulting value exceeds 0x64 and GBR-relative status byte +0xD5 is nonzero, it calls sub_71F74 with R4=0x58 at 0x8B904.

This is another state/event-dispatch branch. The 0x58 selector is not a self-describing DTC or actuator label; no physical endpoint is established.

## 4. +0x73C is a separate path to +0x2D4 and event 0x53

sub_82D82 uses R4=FFFF1054, R5=FFFF1D12 and offset 0x73C:
- reads U16 FFFF1D12+0x60 and U16 FFFF1054+0x73C;
- sign-extends/subtracts and takes the absolute magnitude;
- writes UWORD FFFF2150+0x2D4 at 0x82DA6;
- if the magnitude exceeds 0x64 and the FFFF38DF+0x12C status gate is clear, it invokes sub_71F74 with R4=0x53 at 0x82DBE; otherwise it sets the status field to 0x14.

This branch is distinct from loc_704D0's selection of +0x73C or +B38 into +B2E, and distinct from sub_8B8A4's event 0x58 path. Do not say sub_82D82 reads +B2E.

The 0x53 and 0x58 event calls both terminate at a state/event dispatcher in the current evidence graph, not a verified direct hardware/engine-control write. Keep the selected callback/descriptor and later physical effects open.

## 5. C756/C956 +0x516 / +0x526 / +0x604 / +0x606

The earlier reader and selector conclusions remain:
- 0x0C756 and 0x0C956 stage at FFFF1054+0x51C/+0x51E;
- FFFF1D62 blends/selects into +0x516;
- the separate FFFF1D64 path and FFFF156C input produce +0x524;
- sub_6B036 chooses +0x516 or +0x524 into +0x526.

The follow-on manager sub_6B284 derives +0x604 from +0x516/+0x526 and associated state. sub_6B484 then:
- reads +0x604 and compares it with FFFF1D12+0x60;
- uses ROM word 0x9746 and helper arithmetic to produce a bounded UWORD at +0x606 (store at 0x6B4E6);
- reads that +0x606 value back at 0x6B4EE, combines it with additional ROM/helper inputs (including a parameter sourced through sub_21AC0), and writes the updated bounded word to +0x604 at 0x6B518.

The exact +0x606 reference audit found its write/read inside this routine; it did not establish a separate physical consumer. +0x604 is an intermediate read/modify/write state in the same correction manager. This does not establish torque, throttle, spark, VTC or any other unit.

## 6. Trustful FFFF1028 follow-through: FFFF1630 has a later reader

The separate Trustful map pair remains:
- 0x121C4 / 0x123C4 -> FFFF1732 / FFFF1734;
- weight FFFF158C -> UWORD FFFF1028.
This must not be merged with normal D456/D656 -> FFFF1002.

Earlier direct readers:
- sub_41194 reads FFFF1028 and writes FFFF2150+0x5F2 = FFFF2742 through ROM 0x8CB2 data.
- sub_411FC reads FFFF1028 and ROM UWORD 0x958A, deriving UWORD FFFF1054+0x76 = FFFF10CA.
- loc_4122C consumes +0x76, processes U8 inputs/ROM lookups 0x100BE and 0x100DE, writes FFFF1860+0x18 / +0x1A, FFFF1054+0x48 / +0x4A, then caps to +0x78 = FFFF10CC.
- sub_68074 separately consumes +0x76 to stage +0x6E2 = FFFF1736.
- sub_68916 consumes +0x78 and related correction state, writing +0x5DC = FFFF1630 and +0x5DE = FFFF1632.

### 6.1 New FFFF1630 reader: loc_68A02

Under FFFF1E6E+1.bit6 and FFFF1E6E+9.bit7:
- 0x68A08 reads UWORD FFFF1054+0x5DC = FFFF1630.
- It uses ROM byte 0x8F67, helper sub_21BE4 and GBR+0x10 to form a bounded longword.
- It writes U32 FFFF1054+0x52C at 0x68A3A (first branch) or 0x68A7C (alternate branch).

This corrects the V2 stop boundary: FFFF1630 is not terminal.

### 6.2 +0x52C -> +0x5C4 -> FFFF2BC8 / FFFF2BC6 -> +0x57C

The loc_689A4 sequence explicitly calls sub_689BA, sub_68A86, sub_68ADC and sub_68AF4, then branches to loc_68B20. Therefore the +A78 to +A76 transfer is on this reached caller path, not an orphan code fragment.

- sub_68A86 reads U32 +0x52C;
- caps/branches against ROM UWORD at 0x10EEA+0x3E;
- uses ROM 0x1100A or ROM 0x1104A / 0x10F2A through sub_22FAC;
- writes a UWORD at FFFF1054+0x5C4.
- sub_68ADC writes UWORD FFFF1054+0x2E4 from ROM UWORD 0x97F4.
- sub_68AF4 multiplies the two UWORD inputs (+0x5C4 and +0x2E4), shifts right 16, saturates to UWORD and writes FFFF2150+0xA78 = FFFF2BC8 at 0x68B1A.
- loc_68B20 reads +A78 and copies it to FFFF2150+A76 = FFFF2BC6 in its RTS delay slot.
- The later reader at 0x477D2 consumes +A76, compares it with a helper-derived UWORD and caps the value, writing UWORD FFFF1054+0x57C = FFFF15D0 at 0x477EC.

This gives a concrete extended RAM chain from FFFF1630 through +0x52C / +0x5C4 / +0x2E4 / +A78 / +A76 into +0x57C. The chain remains internal state; no physical output/unit is identified.

### 6.3 Adjacent outputs and remaining bounds

- FFFF1632 (+0x5DE) is written by the adjacent branch in sub_68970. The complete fixed H'5DE offset set in the pinned LST shows the writer and no same-base later reader for FFFF1054+0x5DE; other numeric H'5DE uses have different base registers. Treat this as a bounded fixed-offset negative, not global absence.
- The exact +0x57C field search finds the new UWORD output at 0x477EC, plus unrelated uses of the same numeric offset with different base/width. No further direct FFFF1054+0x57C reader is identified in this pass.
- FFFF2742 (+0x5F2) and FFFF1736 (+0x6E2) remain internal stores with no later direct consumer established in the current bounded pass. No global indirect/callback absence is claimed.

## 7. Updated disposition and exact remaining gaps

The new sink-side graph corrects these old limitations:
- 0x11FC4 is used in six reader contexts (including a custom three-reference resampler), not only the two rows in the original V2 table.
- +B38 -> loc_704D0 -> +B2E -> loc_6CD6C (+738/+70C) and sub_8B8A4 (+2C8 / potential event 0x58).
- +0x73C -> sub_82D82 -> +0x2D4 / potential event 0x53 is separate from the B2E branch.
- C756/C956 +516/+526 now has the +604/+606 local read/modify/write step.
- Trustful FFFF1028 output FFFF1630 now has a target-proven continuation through +52C / +5C4 / FFFF2BC8 / FFFF2BC6 / +57C.

Still open:
1. Follow the descriptor/callback selected by the actual 0x53 / 0x58 event branch only when its runtime selector can be established; do not generalize all sub_71F74 paths.
2. Determine whether FFFF2150+0x2C8, +0x2D4, +0xB2E or FFFF1054+0x738/+0x70C later drive a named control/physical sink.
3. Continue from FFFF1054+0x57C / FFFF15D0 and verify if any later direct/indirect consumer is present.
4. Do not repeat the confirmed FFFF1630 read at 0x68A08, +A76 read at 0x477D2, or the completed FFFF1054+0x5DE direct-offset writer-only scan.
5. The FFFF1028 branch has no demonstrated terminal physical sink; FFFF2742 and FFFF1736 remain open at their bounded internal stages.
6. The +604/+606 state sequence is bounded within sub_6B484; no physical endpoint is established.

No XML, ROM or LST was changed. V17 remains the working validated calibration baseline. The definitions remain raw/provisional wherever units and physical roles are not proven. **WO90234 remains IN_PROGRESS.**
