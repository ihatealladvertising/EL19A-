# WO90234 C0D6 Continuation Checkpoint V3

**Date:** 2026-12-08  
**Work order:** WO90234 — remains IN_PROGRESS  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian  
**ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

## V3 finding: FFFF2930 -> FFFF2434 -> FFFF243C -> FFFF251C / FFFF2518

This is an additive continuation of the V2 C0D6 result path. It supersedes the V2 stop boundary at FFFF2930, but does not establish a physical sink.

### 1. First U32 consumer: FFFF2930 is read directly by sub_A953A

In the sub_A90BA caller:
- At 0xA9266, UWORD[FFFF2150+0x7E6] = FFFF2936 is read into R4 and passed to sub_A9580 at 0xA926E.
- sub_A9580 writes UWORD FFFF2938 at 0xA959E and then U32 FFFF2930 (base FFFF2150 + 0x7E0) at 0xA95B0.
- The caller then loads offset 0x7E0 at 0xA9272 and reads the longword at FFFF2930 into R4 at 0xA9274.
- It loads offset 0x7EC at 0xA9276 and calls sub_A953A at 0xA9278; delay slot 0xA927A reads U32[FFFF2150+0x7EC] into R5.
- sub_A953A subtracts R5 from R4 at 0xA953C, loads destination offset 0x2E4 at 0xA953E, and its RTS delay slot at 0xA9542 stores the U32 result at FFFF2150+0x2E4 = FFFF2434.

Therefore:
U32[FFFF2434] = U32[FFFF2930] - U32[FFFF2150+0x7EC]
(widths/unsigned interpretation as machine U32 subtraction; no engineering unit inferred).

This is a second proven use of the C0D6-derived value. It is beyond WO65071's sub_A9580 staging result and was not in the short WO90132 / WO111 reports.

### 2. FFFF2434 is consumed by sub_A938E

The caller loads offset 0x2E4 at 0xA927C and reads U32[FFFF2434] into R4 at 0xA927E. It obtains U8[FFFF9F2C+7] at 0xA9280 and passes it as R5 to sub_A938E via delay slot 0xA9284.

sub_A938E:
- Sets GBR=FFFF34C1 at 0xA93A0–0xA93A2.
- Preserves the input U32 in R9 and conditionally bounds it against constants ROM dwords 0x4C4B40 / 0xFFB3B4C0 at 0xA93A6–0xA93BA.
- Builds a scaled/indexed intermediate from the bounded value and UWORD ROM[0x9300] at 0xA93BC–0xA93D2; the active branch calls sub_21AC0 at 0xA93DC. A fallback branch uses signed-range constants including 0x7FFFFFFF.
- The alternate input/state path reads U8[0x85C3] and U32[FFFF9F40], uses UWORD 0x03E8 as a helper parameter at 0xA9410/0xA941E, and conditionally adds that result.
- Clamps the derived intermediate and status conditions, then at 0xA9492 writes U32 to FFFF2150+0x2EC = FFFF243C.
- At 0xA94A0 it also writes U32 R11 to FFFF9F40 and updates the GBR-relative status byte FFFF34C1+0xAA.

The arithmetic/selection is target-proven; the intended physical meaning of the constants, table parameter, FFFF9F40 state and FFFF243C output is not identified. Do not call this MAF, knock, airflow, torque, fuel or an actuator quantity.

### 3. FFFF243C is consumed by sub_A94B8

After sub_A938E, the caller reloads offset 0x2EC at 0xA9286, reads U32[FFFF243C] into R4 at 0xA928A, reads U8[FFFF84B4+6] at 0xA928C and copies it to R6 in the delay slot at 0xA9290. At 0xA92B8 it reloads U8[FFFF9F2C+7] and passes that byte as R5 to sub_A94B8 via delay slot 0xA92BC.

sub_A94B8:
- Selects a previous-state or derived branch based on whether R5 is zero.
- Uses U32[FFFF9F44] in the nonzero branch, or derives a scaled term from R6 and constant 0x2710 in the zero branch.
- Adds the R4 input and bounds the result against ROM dword limits 0x1F47D0 and 0xFFF85EE0.
- Writes U32 to FFFF2150+0x3CC = FFFF251C at 0xA9518.
- Calls sub_21AC0 with parameter 0x2710 at 0xA951C and writes a UBYTE result to FFFF2150+0x3C8 = FFFF2518 at 0xA952A.
- Writes the bounded U32 state to FFFF9F44 at 0xA952E.

After that call the caller continues to update several internal flag fields under FFFF9F2C / FFFF9F3C conditions and invokes sub_A8DDC. This is an internal monitor/qualification-style state path, but no DTC definition, sensor identity, unit or external actuator sink is established here.

### 4. Source/dependency additions and stop boundary

Consumer-discovered operands beyond the original 14-map roster:
- U32[FFFF2150+0x7EC], subtracted from the C0D6-derived U32.
- U8[FFFF9F2C+7], branch/status input to sub_A938E and R5 selector input to sub_A94B8.
- U8[FFFF84B4+6], R6 input to sub_A94B8.
- ROM dword constants 0x4C4B40 / 0xFFB3B4C0, UWORD ROM[0x9300], ROM dword 0x7FFFFFFF.
- U8 ROM[0x85C3], U32[FFFF9F40], UWORD parameter 0x03E8.
- U8[FFFF84B4+6], U32[FFFF9F44], ROM dword bounds 0x1F47D0 / 0xFFF85EE0, parameter 0x2710.
- Derived RAM outputs FFFF2434, FFFF243C, FFFF251C, FFFF2518, FFFF9F40, FFFF9F44 and FFFF34C1+0xAA status.

V3 stop: C0D6 result is traced through a chained, range-bounded RAM calculation and status update. No subsequent physical consumer of FFFF251C / FFFF2518 / FFFF9F44, named DTC interpretation, board I/O or engine-control actuator is established. The C0D6 physical role and units remain unresolved. Do not state that FFFF2930 is unconsumed; it is now confirmed as an input to sub_A953A and, through FFFF2434, to sub_A938E / sub_A94B8.

### 5. Verification

The cited instruction blocks were read from the pinned annotated target LST:
- 0xA9266–0xA9290: caller direct read and call sequence.
- 0xA953A–0xA9542: U32 subtraction and FFFF2434 store.
- 0xA938E–0xA94B4: bounded state calculation, FFFF243C / FFFF9F40 stores and status update.
- 0xA94B8–0xA9536: bounded second stage, FFFF251C / FFFF2518 / FFFF9F44 stores.
No XML, ROM, LST or calibration scaling was modified. WO90234 remains IN_PROGRESS.


---

# WO90234 C0D6 Caller Status-Record Continuation — V4

**Date:** 2026-12-08  
**Work order:** WO90234 — IN_PROGRESS  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian  
**Pinned LST:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst  
**LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

## 1. New downstream read of FFFF2518

The caller after sub_A94B8 uses R14 as the preserved base FFFF2150 (established at 0xA91E6; the intervening callees preserve R14):
- 0xA92BE loads offset 0x3C8 from word_A9400.
- 0xA92C0 reads UBYTE @(r0,r14), therefore UBYTE[FFFF2150+0x3C8] = UBYTE FFFF2518, into R6.
- 0xA92C2 sets R0=0x14; 0xA92C4 stores R6 to stack+0x14; 0xA92C6 moves the byte back to R0.
- R11 was set to FFFF9F3C at 0xA91CC and is not overwritten by sub_A8EF4, sub_A95BA, sub_A9580, sub_A953A, sub_A938E or sub_A94B8.
- 0xA92C8 writes R0 to @(2,R11), therefore UBYTE FFFF9F3E receives the FFFF2518 result.

This proves FFFF2518 is not terminal: its low byte is copied into the caller's FFFF9F3C status/output structure at +2. Exact literal search for FFFF9F3E finds no code reader beyond its allocation record. GBR-relative aliases or broader structure iteration were not exhaustively audited, so do not claim the byte is globally unread.

## 2. Bounded negative for U32 FFFF251C

The producer remains the U32 store at 0xA9518 to FFFF2150+0x3CC = FFFF251C.

A full literal search of the annotated listing for H'3CC produced 47 occurrences (the Files search returned all 47; no next page remained). Each occurrence was checked against its actual base register/address:
- The only occurrence with base FFFF2150 is 0xA9518, a U32 store to FFFF251C.
- The apparent later B804E read is not FFFF251C: the enclosing B7E path has R10=FFFF2150 but R11=FFFF2F00 at 0xB7E42, and B804E uses R11. It reads FFFF2FCC, not FFFF251C.
- Other H'3CC occurrences use bases FFFF1054, FFFFA378, FFFF2F00, and other structures, not FFFF2150.

**Bounded disposition:** no direct later literal-offset read of FFFF251C was found within the complete H'3CC occurrence set in this LST. This is not a global computed-pointer, callback or runtime-memory proof. Keep the negative scoped to this complete fixed-offset reference sweep.

## 3. FFFF9F44 feedback boundary

Exact literal search for FFFF9F44 returns:
- 0xA94C4 read of U32[FFFF9F44] as prior state in sub_A94B8's nonzero-selector branch.
- 0xA952E write of the bounded U32 result back to FFFF9F44.
- data allocation entry only.

Thus FFFF9F44 is a self-feedback state variable in this routine. No other direct literal reader was found in this pass. Computed/GBR aliases and runtime iteration are outside the exact-string boundary.

## 4. Revised chain and current stop

0x0C0D6 lookup -> FFFF2936 -> sub_A9580 -> FFFF2930 -> sub_A953A -> FFFF2434 -> sub_A938E -> FFFF243C -> sub_A94B8 -> FFFF251C / FFFF2518 / FFFF9F44

Then:
- FFFF2518 -> caller reads it at 0xA92C0 -> FFFF9F3E at 0xA92C8.
- FFFF251C: only direct write found in the full fixed H'3CC scan; no direct later read within that bounded sweep.
- FFFF9F44: read/write feedback at A94C4/A952E; no other direct literal reader found in this pass.
- FFFF9F3E: no exact literal reader found after its caller copy; aliases not fully searched.

No physical unit, sensor identity, DTC definition, board I/O, MMIO endpoint, spark/fuel/torque/airflow/actuator sink is proved. Do not assign any of those semantics to C0D6.

## 5. Verification and no-edit boundary

Source instruction blocks were read from the pinned LST:
- 0xA92BE–0xA92C8: FFFF2518 read/copy into FFFF9F3E.
- 0xA91CC: R11=FFFF9F3C.
- 0xA94C4 / 0xA952E: FFFF9F44 self-feedback.
- 0xB7E3A–0xB804E: B804E base is FFFF2F00, not FFFF2150.
- All 47 H'3CC literal occurrences were returned in the bounded listing search; only A9518 uses FFFF2150 as its base.

No XML, ROM, LST or calibration scaling was changed. WO90234 remains IN_PROGRESS.


## V5 addendum — FFFF9F3E exact and GBR-relative reader boundary (2026-12-08)

After the FFFF2518 copy at A92C8, the status byte lands at FFFF9F3E. A follow-up search found:
- Exact-string FFFF9F3E: only the LST memory-allocation record, no direct code reader.
- Exact-string FFFF9F3C: the caller's R11 base at A91CC, an earlier byte update at A9106, and later record fields at A936A–A9376; no other direct base reference surfaced.
- The only routine in this caller that explicitly loads GBR=FFFF9F33 is sub_A8EF4 at A8EF6–A8EF8. Its GBR-relative byte accesses are +0x08 (FFFF9F3B), +0x15 (FFFF9F48), +0x02 (FFFF9F35), +0x09 (FFFF9F3C) and +0x0A (FFFF9F3D); it does not access +0x0B (FFFF9F3E).
- This does not prove the field is globally unread: other routines may use computed pointers, copied structures, callbacks or other GBR bases. It does establish a bounded negative for exact reference and the sole directly identified FFFF9F33 GBR-relative routine in this caller chain.

**Stop:** FFFF9F3E is a copied internal status/output byte with no physical endpoint or semantic identity established. WO90234 remains IN_PROGRESS.
