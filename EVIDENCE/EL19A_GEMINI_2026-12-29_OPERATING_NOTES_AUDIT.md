# EL19A — 2026-12-29 Gemini Operating Notes Audit

**Disposition:** Additive target-evidence audit of the two Gemini notes listed below. Promotes only claims supported by the stock EL19A target listing and existing target-side records; corrects contradictions and preserves unresolved operating boundaries. This is an evidence/documentation update, not a calibration change.

**Target:** Nissan VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N, 1 MiB, big-endian.

**Target ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Pinned annotated listing SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

## 1. Source notes and audit standard

- gem 12 29.txt — Git blob SHA-1 1ae89e333836d49661be8ba78a785f3eb4f4d030; compact operating-model and selected-surface summary.
- gem 12 29 2.txt — Git blob SHA-1 c1beab0f7c7ecfc926cba94cde9e4cb981a58094; effect-prediction summary followed by a long sequence of progress/status narration.

The progress narration in the second note is not itself proof. A claim is treated as confirmed only where its target address, instruction behavior, data destination and relevant branch/context are supported by the annotated listing or existing target-evidence records. Donor descriptions and physical-unit interpretations remain separate from target-side dataflow.

## 2. Confirmed operating revelations

### 2.1 The 0x0FEE0 lookup is 64 UWORD entries

Target helper sub_22E98 begins at PC 0x22E98. It compares the unsigned query in R5 against 0x3F00 at 0x22E9C. At or above that endpoint it takes loc_22EA6, adds 0x7E to the table pointer, and reads the UWORD at 0x22EAA. For a table base of 0x0FEE0, the final read is at 0x0FF5E–0x0FF5F. The full extent is therefore 0x0FEE0–0x0FF5F: 64 UWORD entries / 128 bytes.

This corrects the 32-entry statement in the earlier PROJECT_STATE entry. The table geometry is established; its physical voltage axis and ordinate units are not.

### 2.2 ADC4 / 0x0FEE0 contributes to the operating-model accumulator

The already-recorded target path is:

ADC4 sample → adjusted query FFFF184C → 0x0FEE0 lookup in sub_369D0 → filtered FFFF1810 → target/actual comparison contribution through sub_36E02 → FFFF1814 → FFFF183C.

sub_37074 forms FFFF183C from the filtered contribution and FFFF1CD4, with the fixed -1 initialization sentinel. FFFF1820 participates as the actual-throttle comparison operand in this path; its precise signal conditioning/semantic identity remains qualified in the existing trace.

This establishes a software dataflow from the ADC4 / MAF-candidate lookup into a running operating-model accumulator. It does not prove that ADC4 is physically wired to the MAF terminal on this board, that 0x0FEE0 is calibrated in volts or g/s, or that FFFF183C is a direct air-mass measurement.

### 2.3 The loc_379B0 A552 writer and sub_37424 reader are now joined

The pinned listing closes the earlier FFFF18DC producer gap:

- loc_379B0 begins at 0x379B0 and establishes GBR = FFFF1850 at 0x379C2–0x379C4.
- The second A552 lookup call is at 0x37CC6–0x37CD0: R4 points to 0x0A552, R5/R6 point to axes 0x0E291/0x0E339, R7 carries UWORD FFFF85DA and the stack query is UBYTE FFFF857A; the return value is carried forward in R2.
- At 0x37CDA, the code stores R0 to GBR+0x8C. With GBR = FFFF1850, the destination is UBYTE FFFF18DC.
- sub_37424 uses GBR = FFFF180C. At 0x375AA it reads UBYTE GBR+0xD0, which is the same FFFF18DC byte.
- The following arithmetic zero-extends that byte, multiplies the selected R6 value by it, shifts right seven, saturates, and stores UWORD FFFF84AC at 0x375CC.

Thus the target-side address bridge is confirmed: 0x0A552 lookup → FFFF18DC → sub_37424 common output stage → FFFF84AC. The byte is used as a /128 multiplier in that output stage. 0x0A552 is not merely a dead candidate or a diagnostic-only lookup.

The listing also shows a separate A552 call in the other fuel-related path: its result is staged in FFFF18DC, multiplied by FFFF1848, and contributes to FFFF8496; sub_20DCE rolls FFFF8496 into FFFF8494. These are separate consumers and separate output words. Do not merge FFFF84AC with FFFF8496 or FFFF8494.

The A552 result is shared through one RAM byte written by different call paths. This audit closes the writer/reader address relationship, but does not claim a proven same-tick execution order between the callback paths. Query units, map identity and physical scale remain provisional; do not import donor raw/128, RPM, voltage or lambda units as confirmed EL19A scaling.

### 2.4 0x094EE is a Q15 operating-model gain, not yet a conventional fuel K

sub_37424 uses UWORD 0x094EE (stock 27891) in the FFFF9984 nonzero main operating-accumulator branch. Its arithmetic scale is Q15: 27891 / 32768 = 0.85116577. The coefficient is not used by the zero-FFFF9984 ECT fallback branch, which uses the 0x10FEA ECT-indexed curve.

Working description: **Operating-Model Q15 Gain**. The old shorthand KCONST may be retained as historical donor/project context, but target evidence does not establish a conventional global injector-flow constant, MAF-to-BFS conversion factor, or direct physical fuel-mass scaling.

### 2.5 The four OBD fuel-trim RAM words have target PID identities

The target Mode 01 PID map identifies these RAM sources and their handlers:

| RAM word | Target Mode 01 identity | K-line handler/read | CAN handler/read |
|---|---|---:|---:|
| FFFF1C6C | PID 0x06 — STFT Bank 1 | 0x3216E / 0x32176 | 0xB8F14 / 0xB8F28 |
| FFFF1C6E | PID 0x08 — STFT Bank 2 | 0x321D2 / 0x321DA | 0xB8F88 / 0xB8FA2 |
| FFFF1C82 | PID 0x07 — LTFT Bank 1 | 0x321A0 / 0x321A8 | 0xB8F4E / 0xB8F60 |
| FFFF1C84 | PID 0x09 — LTFT Bank 2 | 0x32204 / 0x3220C | 0xB8FCA / 0xB8FE4 |

The OBD output path uses sub_21AC0 and the published PID conversion. These identities label the data exposed to diagnostics; they do not by themselves prove the algorithm that updates each trim word.

### 2.6 STFT/LTFT Bank 1 data participates in a fuel-correction reference branch

The existing target trace of sub_478D4 establishes a branch-selected preliminary term for the channel-0 shared reference. In the branch where FFFF1C9A > 0x4000 and ROM[0x8A87].bit1 is clear:

q0 = max(0, U16[FFFF1C6C] + U16[FFFF2236] - 0x6400).

Otherwise:

q0 = max(0, U16[FFFF1C6C] + U16[FFFF1C82] + U16[FFFF2236] - 0xC800).

The subsequent calculation uses U16[FFFF1540], adds U16[FFFF1D6E], applies the conditional centered correction and writes U16[FFFF1598]. The confirmed caller invokes sub_478D4 for channel index zero; sub_47988 then reuses that fixed FFFF1598 reference across four channel calculations. The 0x0F050 vector weights the corresponding channel-specific positive differences.

Combining the target PID crosswalk with this existing dataflow establishes that the Bank 1 STFT word and, on the alternate branch, the Bank 1 LTFT word participate in the shared fuel-loop reference calculation. This is a meaningful operating connection between diagnostic fuel-trim state and a fuel-correction branch.

It does **not** prove the closed-loop O2 PI integrator, the update/write algorithm for STFT/LTFT, the complete A/F error-to-trim path, or the final electrical injector-on time. The broader “entire closed-loop equation mapped” statement in gem 12 29 2.txt is not promoted.

## 3. Claims corrected or not promoted

### 3.1 FFFF84AC is not FFFF8496

The first note blends the FFFF84AC operating-model output with the FFFF8496 / FFFF8494 calculated-load and normal per-channel fuel path. Existing target evidence treats them as distinct RAM objects with distinct writers/consumers. No direct FFFF84AC → FFFF8494 or FFFF84AC → sub_5425C edge is established here. Do not describe the ADC4 / 0x0FEE0 route as a proven end-to-end injector path.

### 3.2 PC 0x470DE reads FFFF860D; it does not write it

sub_470CC sets GBR = FFFF85C4 at 0x470D0. The instruction at 0x470DE is MOV.B @(0x49,GBR),R0, so it reads FFFF860D into R0; 0x470E0 tests bit 3. There is no store at this PC. The second Gemini note's description of 0x470DE as a producer/writer of FFFF860D.bit3 is incorrect. The upstream producer of that bit remains open.

### 3.3 FFFF8A44/45 and the proposed 0x6400 open-loop override

Existing target evidence confirms reads of 0x9154, 0x957A and 0x957C in sub_553B8 and a relationship to qualification/state outputs FFFF8A44/FFFF8A45. The new note's assertion that nonzero FFFF8A44 forces 0x6400 into FFFF33CC is not accompanied by a reproducible writer PC, branch predicate and full dataflow in the note. It remains a verification candidate, not a promoted fact.

### 3.4 A/F target scheduler remains separate from the trim loop

sub_58F16 reads 0x0F692, 0x0F6B2, 0x0F7F2 and conditionally 0x0F6D2; it selects the 0x09106 clamp/fallback according to its source/mode state. The 0x102FC A/F sensor-conversion candidate is read in a separate A/F sensor routine. The present evidence does not join the selected target or converted sensor value to the STFT/LTFT update path or to sub_5425C. Do not combine this scheduler with the distinct 0x0AB22 rich-operation contour.

### 3.5 Other 15-surface and hardware claims

The 0x095D6 rev-cut pair, 0x0EDF0 idle target, QH0/torque maps, 0x09700 threshold/seed, 0x09796 shared floor/ADC0-offset role, and 0x0F050 shared-reference weighting already have separate target-evidence records. This audit does not duplicate or strengthen them beyond those records.

The second note's final assertion that the 0x0F050 outputs have been fully traced to injector timer hardware is not accepted as closed by the material reviewed here. Keep the FFFF1D24 downstream qualification and final ATUII/DCNT endpoint caveats from the existing 0x0F050 evidence. Likewise, do not infer milliseconds, injector dead time, EXTAL frequency, pinout or cylinder assignment from timer-domain arithmetic alone.

## 4. Consolidated operating model after this audit

1. **ADC4 / MAF-candidate operating-model path:** ADC4 → adjusted query → 64-word 0x0FEE0 → filtered target/actual comparison → FFFF183C → sub_37424 main branch with 0x094EE → common FFFF18DC/128 multiplication → FFFF84AC. Physical MAF identity, units and relation of FFFF84AC to normal injector fueling remain open.

2. **A552 correction path:** 0x0A552 has two target callers that write FFFF18DC. One path also combines that byte with FFFF1848 to update FFFF8496/FFFF8494; the loc_379B0 path's byte is read by sub_37424 to scale FFFF84AC. The callsites share the RAM staging byte; do not assume a same-cycle ordering without a callback-order trace.

3. **Normal per-channel calculation / fuel-correction path:** FFFF8494 or selected FFFF1024 → sub_5425C → per-channel reference/delta processing. Separately, the 0x0AB22 → FFFF1C9C → FFFF1C9A path and the STFT/LTFT-dependent sub_478D4 / FFFF1598 / 0x0F050 branch influence fuel-correction calculations. Complete hardware injector-on time and physical units remain open.

4. **A/F target and sensor path:** target curves, 0x09106 and 0x102FC are identified in their A/F routines, but their closed-loop update-to-trim-to-injector join is still not proven.

## 5. Do-not-repeat record and next bounded discriminators

Do not repeat the following address checks without new contradictory evidence:

- 0x0FEE0 extent: 64 UWORD entries; helper sub_22E98 clamps at query 0x3F00 and reads base+0x7E.
- loc_379B0 A552 call: PC 0x37CC6; GBR setup at 0x379C2–0x379C4; store to FFFF18DC at 0x37CDA.
- sub_37424 reader/output: FFFF18DC read at 0x375AA; FFFF84AC store at 0x375CC.
- FFFF860D.bit3: PC 0x470DE is a read, not a producer.
- PID identity crosswalk for FFFF1C6C/6E/82/84 and their Mode 01 handler locations listed above.
- sub_478D4 channel-0 reference and sub_47988 shared FFFF1598 reuse: see EL19A_0F050_REFERENCE_INPUT_AND_1C9A_SOURCE_TRACE_2026-12-29.md and EL19A_0F050_CHANNEL0_REFERENCE_PRODUCER_TRACE_2026-12-29.md.

The next useful work should be a narrow join test of the actual A/F error/permission outputs into the trim-word writers or their PI accumulator, not another global scan of FFFF860D references. The open-loop 0x6400 override should only be revisited with its exact store PC and branch context. The MAF route's remaining critical questions are the physical AN4/MAF board bridge and whether FFFF84AC has any separate alias/consumer that reaches the normal fuel calculation.

## 6. Evidence sources

- gem 12 29.txt and gem 12 29 2.txt (blob SHAs above).
- EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst (pinned SHA-256 above), especially PCs 0x22E98–0x22EAA, 0x379B0–0x37CDA, 0x375AA–0x375CC and 0x470CC–0x470E2.
- EVIDENCE/EL19A_MAF_OPERATING_MODEL_FUEL_AFR_CHAIN_RECONCILIATION_2026-12-29.md.
- EVIDENCE/EL19A_FFFF84AC_094EE_OPERATING_MODEL_TRACE_2026-12-29.md.
- EVIDENCE/EL19A_AF_PERMISSION_AND_LOOP_BOUNDARY_RECONCILIATION_2026-12-29.md.
- EVIDENCE/EL19A_0F050_REFERENCE_INPUT_AND_1C9A_SOURCE_TRACE_2026-12-29.md and EVIDENCE/EL19A_0F050_CHANNEL0_REFERENCE_PRODUCER_TRACE_2026-12-29.md.
- Existing target Mode 01 PID map extract Pasted text(20261204-151318).txt, including handlers for PIDs 0x06–0x09.

**Change boundary:** RECORD_ONLY. No ROM, LST, A2L, XML/XDF, calibration payload, axes/scalings, tooling, live-ECU data or work-order lifecycle changed.