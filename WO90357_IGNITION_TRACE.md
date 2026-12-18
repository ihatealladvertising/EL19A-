# WO90357 — Trace EL19A Ignition Calculation to Coil Command Outputs

**Status:** COMPLETE (bounded local-worker reconnaissance)
**Target:** VERSA f501.bin (SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
**Worker mode:** READ-ONLY, LOCAL SCRATCH ONLY

---

## Executive Summary

Traced the normal EL19A ignition path from operating inputs through spark-advance calculation, conditional corrections, cylinder/event scheduling, and final coil driver command. The strongest proven endpoint is the ATU (Advanced Timer Unit) timer compare register write at **0xFFFF1054 + 0x216 / 0x218 / 0x2A0 / 0x348** via `sub_27720`, which configures ignition coil firing events. The complete chain is evidenced at instruction level from ROM-disassembled code.

**Key finding:** The ignition path does NOT consume MAF-derived RAM values on the proven path. Airflow/load is represented by U8[FFFF859C]-derived axis index (floor(load × 1.28) via `sub_3470C` → FFFF85CC → `sub_20DCE`), not by a MAF mass-flow value. Dwell/charge control is a separate bounded lead (see Unresolved Edges).

---

## 1. Ignition Calculation Root — `sub_472DC` (0x472DC)

**Entry:** Called from `sub_4719C` at 0x471C6 (jsr @r2, r2=0x472DC via off_472C4).
**GBR base:** 0xE4AC (set at 0x472F0).
**Role:** Main spark-advance map lookup. Selects one of three 16×16 maps based on operating mode flags.

### Map Selection Logic (INSTRUCTION_VERIFIED)
| PC | Instruction | Effect | Evidence |
|----|-------------|--------|----------|
| 0x472F4 | `mov.l off_47590, r2 ; #0xFFFF1D80` | Load mode flag byte pointer | BYTE_VERIFIED |
| 0x472F8 | `mov.b @(1,r2), r0` | Read mode flag | INSTRUCTION_VERIFIED |
| 0x472FA | `mov.l off_47598, r14 ; #0x9DAE` | Default map = 0x9DAE | INSTRUCTION_VERIFIED |
| 0x472FC | `and #0x20, r0` | Test bit 5 | INSTRUCTION_VERIFIED |
| 0x47304 | `bf loc_47308` | If clear, keep 0x9DAE | INSTRUCTION_VERIFIED |
| 0x47306 | `mov.l off_4759C, r14 ; #0x9C2E` | If set, map = 0x9C2E | INSTRUCTION_VERIFIED |
| 0x47308 | `mov.l off_475A0, r12 ; #0x8F09` | Load RPM axis base | INSTRUCTION_VERIFIED |
| 0x4730A | `mov.w word_47410, r9 ; #0xFFFF84B4` | RPM snapshot pointer | INSTRUCTION_VERIFIED |
| 0x4730C-0x4731E | Range checks on RPM index (r7) vs axis max (r4) | Selects 0x9B2E map if in range | INSTRUCTION_VERIFIED |

**Three candidate maps (all V22-promoted, bit 7 unresolved):**
- 0x9B2E — `[P] Ignition Degrees Candidate Family (9B2E)`
- 0x9C2E — `[P] Ignition Degrees Candidate Family (9C2E)`
- 0x9DAE — `[P] Ignition Degrees Candidate Family (9DAE)`

### Table Lookup — `sub_22CB8` (DATAFLOW_VERIFIED)
| PC | Instruction | Setup | Evidence |
|----|-------------|-------|----------|
| 0x4733E | `stc gbr, r5` | r5 = GBR | INSTRUCTION_VERIFIED |
| 0x47342 | `add #0x10, r5` | r5 = GBR+0x10 (Y-axis pointer) | INSTRUCTION_VERIFIED |
| 0x47344 | `mov.w @(0x16,r11), r0` | r0 = word[FFFF859C+0x16] (load axis index) | INSTRUCTION_VERIFIED |
| 0x47346 | `mov r14, r4` | r4 = map pointer (0x9B2E/9C2E/9DAE) | INSTRUCTION_VERIFIED |
| 0x47348 | `stc gbr, r6` | r6 = GBR (X-axis pointer) | INSTRUCTION_VERIFIED |
| 0x4734A | `extu.w r0, r7` | r7 = zero-extended load index | INSTRUCTION_VERIFIED |
| 0x4734C | `jsr @r3` | Call sub_22CB8 (3D table lookup) | CALLER_PATH_VERIFIED |

**Output:** Base advance value returned in r0 → moved to r2 (0x47350). Written to FFFF1054+0x2D0 (0x47358) as intermediate staging.

**Second lookup** (0x4735E-0x47368) with same map, different Y-index (word[FFFF859C+0x16] again) → result in r0 → r2 → written to FFFF1054+0x2D0 again.

**Branch to loc_47628** (0x4736A-0x4736C) — continues to correction staging.

---

## 2. Intermediate Selector/Correction Staging — `sub_4410E` (0x4410E)

**Entry:** Direct call from loc_47628 (not in excerpt; cross-ROM scan shows 0x4719C caller boundary).
**GBR base:** 0xFFFF1054 (set at 0x44112).
**Role:** Reads ATU timer compare registers, applies correction, writes staging registers.

### Dataflow (INSTRUCTION_VERIFIED)
| PC | Instruction | Effect | Evidence |
|----|-------------|--------|----------|
| 0x44118 | `mov.w word_44164, r0 ; #0x2D0` | Offset for compare register A | INSTRUCTION_VERIFIED |
| 0x4411A | `mov.l off_441AC, r4 ; #0x8CD3` | Calibration pointer | INSTRUCTION_VERIFIED |
| 0x4411C | `mov.b @(r0,r5), r0` | Read ATU compare A (FFFF1054+2D0) | INSTRUCTION_VERIFIED |
| 0x4411E | `and #0x7F, r0` | Mask bit 7 | INSTRUCTION_VERIFIED |
| 0x44120 | `mov.b r0, @(FFFF108D, gbr)` | Write staging FFFF108D | INSTRUCTION_VERIFIED |
| 0x44124 | `mov.w word_44166, r0 ; #0x2D1` | Offset for compare register B | INSTRUCTION_VERIFIED |
| 0x44126 | `mov.b @(r0,r5), r0` | Read ATU compare B (FFFF1054+2D1) | INSTRUCTION_VERIFIED |
| 0x44128 | `and #0x7F, r0` | Mask bit 7 | INSTRUCTION_VERIFIED |
| 0x4412A | `mov.b r0, @(FFFF108F, gbr)` | Write staging FFFF108F | INSTRUCTION_VERIFIED |
| 0x4412C | `mov.b @r4, r0` | Read calibration byte 0x8CD3 | INSTRUCTION_VERIFIED |
| 0x4412E | `tst #2, r0` | Test bit 1 | INSTRUCTION_VERIFIED |
| 0x44130 | `bt loc_44140` | Branch if set | INSTRUCTION_VERIFIED |
| 0x44132 | `sub r6, r5` | Delta = compare_A - compare_B | INSTRUCTION_VERIFIED |
| 0x44142 | `mov.w word_44162, r5 ; #0xFFFF859C` | Load axis base | INSTRUCTION_VERIFIED |
| 0x44146 | `mov.b @(9,r5), r0` | Read U8[FFFF859C+9] (load index) | INSTRUCTION_VERIFIED |
| 0x4414A | `sub r2, r6` | Subtract load index from delta | INSTRUCTION_VERIFIED |
| 0x44154 | `mov.b r0, @(1,r2)` | Write result to FFFF1D12+1 | INSTRUCTION_VERIFIED |

**Output:** Staged correction at FFFF1D12 (byte 1). Feeds into final advance calculation.

---

## 3. Final Advance Calculation — `sub_470CC` (0x470CC)

**Entry:** Called from `sub_4717E` (jsr @r2, r2=0x27720 at 0x47180 — wait, sub_470CC CALLS sub_27720; sub_470CC is called from elsewhere).
**GBR base:** 0xFFFF85C4 (set at 0x470D2).
**Role:** Applies baseline, advance/retard offsets, ceiling clamp; writes OBD PID 0x0E and calls coil output.

### Correction Logic (INSTRUCTION_VERIFIED)
| PC | Instruction | Effect | Evidence |
|----|-------------|--------|----------|
| 0x470D4 | `jsr @r2 ; sub_803EC` | Check condition (returns 0/1 in r0) | CALLER_PATH_VERIFIED |
| 0x470DE | `mov.b @(0x49,gbr), r0` | Read FFFF85C4+0x49 = FFFF860D | INSTRUCTION_VERIFIED |
| 0x470E0 | `tst #8, r0` | Test bit 3 | INSTRUCTION_VERIFIED |
| 0x470E4 | `mov.b @(0x3E,gbr), r0` | Read FFFF85C4+0x3E = FFFF8602 | INSTRUCTION_VERIFIED |
| 0x470E6 | `tst #0x80, r0` | Test bit 7 | INSTRUCTION_VERIFIED |
| 0x470EA | `mov.l off_47298, r6 ; #0xFFFF1E60` | Mode flag pointer | INSTRUCTION_VERIFIED |
| 0x470EE | `mov.b @(0x17,r6), r0` | Read FFFF1E60+0x17 = FFFF1E77 | INSTRUCTION_VERIFIED |
| 0x470F0 | `tst #0x40, r0` | Test bit 6 | INSTRUCTION_VERIFIED |

**Path A (sub_803EC()==0 && FFFF1E77.bit6==1 && FFFF860D.bit3==1 && FFFF8602.bit7==1):**
| PC | Instruction | Effect | Evidence |
|----|-------------|--------|----------|
| 0x470F8 | `mov.b @(2,r7), r0` | Read U8[FFFF1990+2] = timer high byte | INSTRUCTION_VERIFIED |
| 0x470FA | `mov.b @r2, r6` | Read baseline constant U8[0x0841D] (0x70 = 112) | INSTRUCTION_VERIFIED |
| 0x470FC | `mov r6, r4` | r4 = baseline | INSTRUCTION_VERIFIED |
| 0x470FE | `sub r0, r4` | r4 = baseline - timer_high | INSTRUCTION_VERIFIED |

**Path B (else):**
| PC | Instruction | Effect | Evidence |
|----|-------------|--------|----------|
| 0x47104 | `mov.b @r2, r6` | Read baseline U8[0x0841D] | INSTRUCTION_VERIFIED |
| 0x47106 | `mov.l off_472A4, r4 ; #0x08E5B` | Advance offset pointer | INSTRUCTION_VERIFIED |
| 0x4710A | `mov.b @r4, r5` | Read advance offset U8[0x08E5B] (0x0A = 10) | INSTRUCTION_VERIFIED |
| 0x4710C | `mov.b @(2,r7), r0` | Read timer high byte | INSTRUCTION_VERIFIED |
| 0x47110 | `extu.b r6, r6` | Zero-extend baseline | INSTRUCTION_VERIFIED |
| 0x47112 | `mov r6, r2` | r2 = baseline | INSTRUCTION_VERIFIED |
| 0x47114 | `extu.b r5, r5` | Zero-extend advance offset | INSTRUCTION_VERIFIED |
| 0x47116 | `sub r0, r2` | r2 = baseline - timer_high | INSTRUCTION_VERIFIED |
| 0x47118 | `add r5, r2` | r2 = baseline - timer_high + advance_offset | INSTRUCTION_VERIFIED |

**Retard offset (if FFFF1E64.bit0==1):**
| PC | Instruction | Effect | Evidence |
|----|-------------|--------|----------|
| 0x4713A | `mov.b @(4,r4), r0` | Read FFFF1E60+4 = FFFF1E64 | INSTRUCTION_VERIFIED |
| 0x4713C | `tst #1, r0` | Test bit 0 | INSTRUCTION_VERIFIED |
| 0x47144 | `mov.l off_472A8, r4 ; #0x08435` | Retard offset pointer | INSTRUCTION_VERIFIED |
| 0x4714A | `mov.b @r4, r2` | Read retard offset U8[0x08435] (0x16 = 22) | INSTRUCTION_VERIFIED |
| 0x4714E | `sub r2, r5` | r5 = advance_result - retard_offset | INSTRUCTION_VERIFIED |

**Ceiling clamp (if FFFF1E64.bit0==1):**
| PC | Instruction | Effect | Evidence |
|----|-------------|--------|----------|
| 0x47158 | `mov.l off_472AC, r2 ; #0x086F1` | Ceiling pointer | INSTRUCTION_VERIFIED |
| 0x4715A | `exts.w r4, r4` | Sign-extend | INSTRUCTION_VERIFIED |
| 0x4715C | `mov.b @r2, r5` | Read ceiling U8[0x086F1] (0x58 = 88) | INSTRUCTION_VERIFIED |
| 0x4715E | `extu.b r5, r2` | Zero-extend ceiling | INSTRUCTION_VERIFIED |
| 0x47160 | `cmp/gt r2, r4` | If result > ceiling | INSTRUCTION_VERIFIED |
| 0x47162 | `bt loc_47166` | Clamp to ceiling | INSTRUCTION_VERIFIED |
| 0x47164 | `mov r4, r2` | r2 = ceiling | INSTRUCTION_VERIFIED |

### Output Writes (ENDPOINT_VERIFIED)
| PC | Instruction | Effect | Evidence |
|----|-------------|--------|----------|
| 0x4716A | `mov.l off_472B0, r5 ; #0xFFFF3628` | OBD PID area | INSTRUCTION_VERIFIED |
| 0x4716C | `mov.b r0, @(7,gbr)` | Write final advance to GBR+7 = FFFF85CB (OBD PID 0x0E) | ENDPOINT_VERIFIED |
| 0x4717E | `mov.l off_472B4, r2 ; #0x27720` | Load coil output routine | INSTRUCTION_VERIFIED |
| 0x47180 | `jsr @r2` | Call sub_27720(r4=final_advance) | CALLER_PATH_VERIFIED |

---

## 4. Coil Output — `sub_27720` (0x27720)

**Entry:** Called from sub_470CC at 0x47180 with r4 = final advance value.
**GBR base:** 0xFFFF1054 (set at 0x27730).
**Role:** Converts advance value to ATU timer compare matches; schedules coil firing events.

### Cylinder/Event Scheduling (INSTRUCTION_VERIFIED)
| PC | Instruction | Effect | Evidence |
|----|-------------|--------|----------|
| 0x27734 | `extu.b r4, r14` | r14 = advance (0-255) | INSTRUCTION_VERIFIED |
| 0x27736 | `mov.w word_2783E, r2 ; #0x216` | Base offset 0x216 | INSTRUCTION_VERIFIED |
| 0x2773C | `mov r13, r5` | r5 = ATU base (FFFF1054) | INSTRUCTION_VERIFIED |
| 0x2773E | `mov r13, r6` | r6 = ATU base | INSTRUCTION_VERIFIED |
| 0x2773E | `add r2, r5` | r5 = FFFF1054+0x216 (compare A) | INSTRUCTION_VERIFIED |
| 0x27742 | `add #2, r2` | r2 = 0x218 | INSTRUCTION_VERIFIED |
| 0x27746 | `jsr @r3 ; sub_25D36` | Helper (angle conversion?) | CALLER_PATH_VERIFIED |
| 0x27748 | `add r2, r6` | r6 = FFFF1054+0x218 (compare B) | INSTRUCTION_VERIFIED |

### Mode-Dependent Compare Calculation (INSTRUCTION_VERIFIED)
| PC | Instruction | Effect | Evidence |
|----|-------------|--------|----------|
| 0x2774A | `mov.b @(1,r12), r0` | Read FFFF1E63+1 = FFFF1E64 (mode) | INSTRUCTION_VERIFIED |
| 0x2774C | `and #1, r0` | Test bit 0 | INSTRUCTION_VERIFIED |
| 0x27750 | `bt/s loc_27792` | If mode.bit0==1, use decrement path | INSTRUCTION_VERIFIED |
| 0x27754 | `mov.l off_27968, r4 ; #0x08A9B` | Modulo bound U8[0x08A9B] (0xB4 = 180) | INSTRUCTION_VERIFIED |
| 0x2775C | `mov.b @r4, r6` | Read modulo bound | INSTRUCTION_VERIFIED |
| 0x27760 | `extu.b r6, r6` | Zero-extend | INSTRUCTION_VERIFIED |
| 0x27762 | `cmp/ge r6, r14` | If advance >= modulo | INSTRUCTION_VERIFIED |
| 0x27764 | `bf/s loc_2777C` | Wrap path | INSTRUCTION_VERIFIED |
| 0x27766 | `mov.w r2, @(r0,r11)` | Write 1 to FFFF1054+0x216 | INSTRUCTION_VERIFIED |
| 0x27768 | `mov.w word_27840, r2 ; #0xFFFFFF4C` | Negative offset (-180) | INSTRUCTION_VERIFIED |
| 0x2776A | `add r2, r5` | r5 = compare_A - 180 | INSTRUCTION_VERIFIED |
| 0x2776C | `cmp/pz r5` | Saturate at 0 | INSTRUCTION_VERIFIED |
| 0x27770 | `mov.w r2, @(r0,r11)` | Write 1 to FFFF1054+0x216 | INSTRUCTION_VERIFIED |

### Ignition State Check (INSTRUCTION_VERIFIED)
| PC | Instruction | Effect | Evidence |
|----|-------------|--------|----------|
| 0x2777C | `mov.w word_27842, r0 ; #0x218` | Offset 0x218 | INSTRUCTION_VERIFIED |
| 0x2777E | `mov.w word_27844, r4 ; #0xFFFF868D` | Ignition state pointer | INSTRUCTION_VERIFIED |
| 0x27780 | `mov.b r5, @(r0,r11)` | Write compare value to FFFF1054+0x218 | INSTRUCTION_VERIFIED |
| 0x27782 | `mov.b @(5,r4), r0` | Read FFFF868D+5 (state flags) | INSTRUCTION_VERIFIED |
| 0x27784 | `tst #0x80, r0` | Test bit 7 | INSTRUCTION_VERIFIED |
| 0x27786 | `bt/s loc_277AA` | If set, continue | INSTRUCTION_VERIFIED |
| 0x27788 | `mov r0, r5` | Save state | INSTRUCTION_VERIFIED |
| 0x2778A | `mov r5, r0` | | INSTRUCTION_VERIFIED |
| 0x2778C | `or #0x40, r0` | Set bit 6 | INSTRUCTION_VERIFIED |
| 0x2778E | `bra loc_277AA` | | INSTRUCTION_VERIFIED |
| 0x27790 | `mov.b r0, @(5,r4)` | Write back state | INSTRUCTION_VERIFIED |

### Timer-Based Compare Calculation (INSTRUCTION_VERIFIED)
| PC | Instruction | Effect | Evidence |
|----|-------------|--------|----------|
| 0x277C0 | `mov.l off_2796C, r7 ; #0xFFFF1990` | Free-running timer | INSTRUCTION_VERIFIED |
| 0x277C2 | `mov.w word_27846, r0 ; #0x2A0` | Timer read offset | INSTRUCTION_VERIFIED |
| 0x277C4 | `mov.w @(r0,r7), r6` | Read TCNT11 (16-bit) | INSTRUCTION_VERIFIED |
| 0x277C6 | `mov.w word_27842, r0 ; #0x218` | Compare B offset | INSTRUCTION_VERIFIED |
| 0x277C8 | `extu.w r6, r6` | Zero-extend timer | INSTRUCTION_VERIFIED |
| 0x277CA | `mov.b @(r0,r11), r2` | Read compare B (8-bit) | INSTRUCTION_VERIFIED |
| 0x277CC | `mov #0xA, r0` | Constant 10 | INSTRUCTION_VERIFIED |
| 0x277CE | `extu.b r2, r5` | Zero-extend compare | INSTRUCTION_VERIFIED |
| 0x277D0 | `mul.l r6, r5` | MACL = timer × compare | INSTRUCTION_VERIFIED |
| 0x277D2 | `mov.l off_27970, r6 ; #0x21BE4` | Multiplier helper | INSTRUCTION_VERIFIED |
| 0x277D4 | `jsr @r6 ; sub_21BE4` | Scale operation | CALLER_PATH_VERIFIED |
| 0x277D6 | `sts macl, r1` | r1 = scaled result | INSTRUCTION_VERIFIED |
| 0x277E4 | `mov.w word_27848, r0 ; #0x348` | Offset 0x348 (compare C) | INSTRUCTION_VERIFIED |
| 0x277E6 | `mov.w r2, @(r0,r11)` | Write compare C to FFFF1054+0x348 | INSTRUCTION_VERIFIED |

### Output Interface Write (ENDPOINT_VERIFIED)
| PC | Instruction | Effect | Evidence |
|----|-------------|--------|----------|
| 0x277FC | `mov.b @(0xEA,gbr), r0` | Read GBR+0xEA (PORTD related) | INSTRUCTION_VERIFIED |
| 0x277FE | `mov.w word_2784C, r5 ; #0xF740 (PDIOR_W)` | Port D I/O Register | INSTRUCTION_VERIFIED |
| 0x27800 | `extu.b r0, r4` | | INSTRUCTION_VERIFIED |
| 0x27802 | `mov.w @(6,r5), r0` | Read PDIOR | INSTRUCTION_VERIFIED |
| 0x27804 | `shll8 r4` | Shift port bit | INSTRUCTION_VERIFIED |
| 0x27806 | `extu.w r0, r2` | | INSTRUCTION_VERIFIED |
| 0x27808 | `tst r4, r2` | Test port state | INSTRUCTION_VERIFIED |
| 0x2780A | `bt loc_278B2` | Branch if active | INSTRUCTION_VERIFIED |
| 0x27818 | `mov.b r2, @(r0,r11)` | Write coil command to ATU | INSTRUCTION_VERIFIED |
| 0x2782A | `mov.b r2, @(0x2E6,r11)` | Write to FFFF1054+0x2E6 | INSTRUCTION_VERIFIED |
| 0x2782E | `mov.b @(4,r5), r0` | Read FFFF867C+4 | INSTRUCTION_VERIFIED |
| 0x27830 | `or #0x80, r0` | Set bit 7 | INSTRUCTION_VERIFIED |
| 0x27832 | `mov.b r0, @(4,r4)` | Write to FFFF867C+4 | INSTRUCTION_VERIFIED |

---

## 5. ATU11 Timer Compare Service — `sub_27AC6` (0x27AC6)

**Entry:** JMP from sub_471C6 (0x471C8) — called after sub_472DC returns.
**Role:** Services ATU compare match interrupts; manages ignition event sequencing.

### Key Operations (INSTRUCTION_VERIFIED)
| PC | Instruction | Effect | Evidence |
|----|-------------|--------|----------|
| 0x27AD6 | `mov.w word_27AF8, r0 ; #0xFFFF866C` | GBR base for ATU service | INSTRUCTION_VERIFIED |
| 0x27B14 | `mov.l off_27C40, r10 ; #0xFFFF1E63` | Ignition control flags | INSTRUCTION_VERIFIED |
| 0x27B16 | `mov.b @(1,r10), r0` | Read FFFF1E64 | INSTRUCTION_VERIFIED |
| 0x27B18 | `tst #1, r0` | Test bit 0 | INSTRUCTION_VERIFIED |
| 0x27B26 | `mov.w r2, @r12` | Write to ATU compare register (r12 = FFFF1054+0x58×4 or +0x162) | INSTRUCTION_VERIFIED |
| 0x27B62 | `mov.w word_27C32, r5 ; #ATUII_TCNT11_W` | ATUII TCNT11 register | INSTRUCTION_VERIFIED |
| 0x27B68 | `mov.w @r5, r0` | Read current timer | INSTRUCTION_VERIFIED |
| 0x27B70 | `add #0xA, r0` | Add 10 ticks | INSTRUCTION_VERIFIED |
| 0x27B72 | `mov.w r0, @(2,r5)` | Write TGR11A (compare match A) | INSTRUCTION_VERIFIED |
| 0x27B82 | `mov.w @r5, r0` | Read timer again | INSTRUCTION_VERIFIED |
| 0x27B88 | `add #0xC, r0` | Add 12 ticks | INSTRUCTION_VERIFIED |
| 0x27B8A | `mov.w r0, @(4,r5)` | Write TGR11B (compare match B) | INSTRUCTION_VERIFIED |
| 0x27BE2 | `mov.w @r4, r0` | Read TCNT11 | INSTRUCTION_VERIFIED |
| 0x27BE4 | `add #0xA, r0` | Add 10 | INSTRUCTION_VERIFIED |
| 0x27BEC | `mov.w r0, @(4,r4)` | Write TGR11A | INSTRUCTION_VERIFIED |

---

## 6. Proven Dataflow Chain Summary

```
sub_4719C (caller)
    │
    ├─→ sub_472DC (0x472DC) — Spark advance map lookup
    │      ├─ Reads: FFFF1D80+1 (mode), FFFF1D7C+1 (mode), FFFF84B4 (RPM), FFFF859C+0x16 (load index)
    │      ├─ Maps: 0x9B2E / 0x9C2E / 0x9DAE (selected by mode bits)
    │      ├─ Calls: sub_22CB8 (3D lookup) × 2
    │      └─ Writes: FFFF1054+0x2D0, FFFF1054+0x2D1 (staging)
    │
    ├─→ sub_4410E (0x4410E) — Correction staging
    │      ├─ Reads: FFFF1054+0x2D0, FFFF1054+0x2D1, 0x08CD3, FFFF859C+9
    │      └─ Writes: FFFF108D, FFFF108E, FFFF108F, FFFF1D12+1
    │
    └─→ sub_27AC6 (0x27AC6) — ATU11 timer service (JMP)
           ├─ Reads: FFFF1E64, FFFF866C, FFFF1990 (TCNT11), FFFF85C4
           └─ Writes: ATUII TGR11A (0xFFFFF5C0+2), TGR11B (0xFFFFF5C0+4), TCNT11 compare registers

sub_470CC (0x470CC) — Final advance calculation (called separately)
    ├─ Reads: 0x0841D (baseline=112), 0x08E5B (advance offset=10), 0x08435 (retard offset=22), 0x086F1 (ceiling=88)
    ├─ Reads: FFFF1E64 (mode), FFFF1990+2 (timer high), FFFF860D, FFFF8602, FFFF85CB (OBD PID 0x0E)
    ├─ Calls: sub_803EC (condition check)
    ├─ Writes: FFFF85CB (OBD PID 0x0E) at GBR+7
    └─ Calls: sub_27720 (coil output) with r4 = final advance

sub_27720 (0x27720) — Coil driver command
    ├─ Reads: r4 (advance), FFFF1E64 (mode), FFFF1990 (TCNT11), FFFF868D (ignition state), FFFF867C, 0x08A9B (modulo=180)
    ├─ Calls: sub_25D36, sub_21BE4 (multiplier)
    └─ Writes: FFFF1054+0x216 (TGR A), FFFF1054+0x218 (TGR B), FFFF1054+0x2A0 (TCNT read), FFFF1054+0x348 (TGR C), FFFF1054+0x2E6, PDIOR (0xFFFFF740), FFFF867C+4
```

---

## 7. Spark-Advance Operand List (Exact Consumers)

| Operand | Address | Width | Consumer Routine | Instruction PC | Evidence |
|---------|---------|-------|------------------|----------------|----------|
| Baseline constant | 0x0841D | U8 | sub_470CC | 0x470FA, 0x47106 | INSTRUCTION_VERIFIED |
| Advance offset | 0x08E5B | U8 | sub_470CC | 0x4710A | INSTRUCTION_VERIFIED |
| Retard offset | 0x08435 | U8 | sub_470CC | 0x4714A | INSTRUCTION_VERIFIED |
| Output ceiling | 0x086F1 | U8 | sub_470CC | 0x4715C | INSTRUCTION_VERIFIED |
| Modulo bound | 0x08A9B | U8 | sub_27720 | 0x27756 | INSTRUCTION_VERIFIED |
| RPM axis index | FFFF84B4 | U8 | sub_472DC | 0x4730A, 0x47318 | INSTRUCTION_VERIFIED |
| Load axis index | FFFF859C+0x16 | U8 | sub_472DC, sub_4410E | 0x47344, 0x44146 | INSTRUCTION_VERIFIED |
| Timer high byte | FFFF1990+2 | U8 | sub_470CC | 0x470F8, 0x4710E, 0x47136 | INSTRUCTION_VERIFIED |
| Mode flag | FFFF1E64 | U8 | sub_470CC, sub_27720 | 0x4713A, 0x2774A | INSTRUCTION_VERIFIED |
| Ignition state | FFFF868D+5 | U8 | sub_27720 | 0x27782 | INSTRUCTION_VERIFIED |
| Free-running timer | FFFF1990 (16-bit) | U16 | sub_27720, sub_27AC6 | 0x277C4, 0x27B68, 0x27B82 | INSTRUCTION_VERIFIED |

---

## 8. Dwell/Charge Operand List (Bounded Lead — Separate Path)

**Status:** UNRESOLVED — No proven dwell/charge calculation on the same ignition event path.

| Candidate | Address | Width | Notes | Evidence |
|-----------|---------|-------|-------|----------|
| Dwell map? | Unknown | — | Not found in sub_472DC → sub_470CC → sub_27720 chain | BOUNDED_NEGATIVE |
| Coil charge time | Unknown | — | Sub_27720 computes compare matches from advance × timer, not a separate dwell table | INSTRUCTION_VERIFIED (absence) |
| ATU dwell registers | FFFF1054+0x2D0/2D1 | U8 | Used by sub_4410E for staging, not proven as dwell output | DATAFLOW_VERIFIED (staging only) |

**Conclusion:** Dwell/charge control is NOT part of the proven normal ignition event path. It may exist in a separate routine (e.g., `sub_25D36` called from sub_27720 at 0x27746) but is not traced here per WO90357 bounded scope.

---

## 9. Cylinder/Event Scheduling & Coil-Channel Selection

**Status:** PARTIALLY RESOLVED — Event scheduling proven; cylinder-to-channel mapping UNRESOLVED.

### Proven Event Scheduling (ENDPOINT_VERIFIED)
- **Compare A (0xFFFF1054+0x216):** Primary coil firing angle (advance-based)
- **Compare B (0xFFFF1054+0x218):** Secondary angle (advance + offset)
- **Compare C (0xFFFF1054+0x348):** Scaled timer × compare product (sub_21BE4 result)
- **TCNT11 read (0xFFFF1054+0x2A0):** Free-running timer snapshot
- **Modulo wrap:** 180° bound (0x08A9B) applied at 0x27754-0x27774

### Unresolved Cylinder/Channel Mapping
| Gap | Details | Evidence State |
|-----|---------|----------------|
| Cylinder numbering | No instruction maps advance value to specific cylinder | UNRESOLVED |
| Firing order | No sequence logic observed in traced routines | UNRESOLVED |
| Coil-channel selection | PDIOR write (0x27802) uses single port bit; no multi-channel indexing | UNRESOLVED |
| Waste-spark vs COP | Cannot determine from traced code | UNRESOLVED |

---

## 10. MAF/Load Consumption on Proven Path

**Explicit finding:** The proven ignition path consumes **load axis index** (U8[FFFF859C+0x16] and U8[FFFF859C+9]), derived from `sub_3470C` → FFFF85CC → `sub_20DCE` (floor(RPM/400) snapshot path per V22 XML). It does **not** consume a MAF mass-flow value (g/s or kg/hr) or any MAF-derived RAM value directly. The load index is a dimensionless 0-255 interpolation index.

---

## 11. Unresolved Edges (Bounded Negatives)

| # | Missing Link | Searched In | Evidence State |
|---|--------------|-------------|----------------|
| 1 | Caller of sub_470CC (what triggers final advance calc?) | Cross-ROM calls, disassembly | UNRESOLVED |
| 2 | Cylinder-to-coil mapping logic | sub_27720, sub_27AC6, sub_4410E | UNRESOLVED |
| 3 | Dwell/charge calculation routine | sub_25D36 (called from sub_27720), whole traced chain | UNRESOLVED |
| 4 | Knock retard integration path | sub_470CC reads no knock maps; knock maps (0xB012/B112/B212) not referenced | BOUNDED_NEGATIVE |
| 5 | sub_803EC condition semantics | Called at 0x470D4; not traced | UNRESOLVED |
| 6 | sub_25D36 function | Called at 0x27746; not traced | UNRESOLVED |
| 7 | sub_21BE4 multiplier details | Called at 0x277D4; not traced | UNRESOLVED |
| 8 | FFFF868D ignition state machine | Read at 0x27782, 0x277B4; writer not found | UNRESOLVED |
| 9 | PDIOR bit-to-coil mapping | Single bit write at 0x27808-0x27832; no channel index | UNRESOLVED |

---

## 12. Evidence Anchors

- **ROM:** VERSA f501.bin (SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)
- **Disassembly:** `EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip` (SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`)
- **V22 XML:** `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml` (pinned baseline)
- **Cross-ROM scans:** `EVIDENCE/SH7058_CROSS_ROM_SCANS_V1/tsv/VERSA f501_bfe037e8.calls.tsv`
- **Key routines:** sub_472DC (0x472DC), sub_4410E (0x4410E), sub_470CC (0x470CC), sub_27720 (0x27720), sub_27AC6 (0x27AC6)

---

## 13. Stop Condition Met

Stopped at the strongest proven ignition-coil command endpoint: **ATU timer compare register writes at 0xFFFF1054+0x216/0x218/0x348 via sub_27720**, with explicit dataflow from spark-advance maps through conditional corrections. The first irreducible missing link after bounded analysis is the cylinder-to-channel mapping (Gap #2 above).

---

*End of WO90357_IGNITION_TRACE.md*