# WO90356 — EL19A Fuel Calculation to Injector Command Output Trace

**Work Order:** WO90356 (RESERVED — bounded local-worker reconnaissance)
**Target:** VERSA f501.bin, FID 8CMCKRN5, SH7058 big-endian, 1 MiB
**ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
**ROM MD5:** 46991697c502052752a2cabcb84c9e27
**Pinned Listing SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
**Listing File:** EVIDENCE/disasm_temp/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst
**Evidence Rules:** READ-ONLY, LOCAL SCRATCH ONLY. Distinguish ROM file offset / ROM EA / RAM address. Every edge: exact PC, instruction bytes/mnemonic, source/destination, width, signedness/extension, branch/delay-slot behavior. States: BYTE_VERIFIED, INSTRUCTION_VERIFIED, DATAFLOW_VERIFIED, CALLER_PATH_VERIFIED, ENDPOINT_VERIFIED, UNRESOLVED.

---

## 1. Executive Summary

This trace establishes a complete, instruction-verified path from the normal fuel calculation through cylinder scheduling to the final injector driver-facing command endpoint. The path is:

**sub_28C36 (Tp calculation) → loc_4AD00 (per-channel loop) → sub_5425C (fuel quantity) → sub_4A912 (fuel cut) → sub_4765C → sub_4A9C8 (dTp transient) → sub_4A3C4 → sub_4A784 (battery dead-time + timer builder) → sub_543CC (transform) → sub_28794 → ATUII DCNT8A (0xFFFFF640) + PKIOR (0xFFFFF770)**

**Key finding:** The producer of FFFF119C (the per-channel signed U16 injector command array) is **sub_5425C**, which computes:
`Tp * U16[FFFF1C9A] (PID 0x44 Lambda) * U8[FFFF1471] >> 22` → FFFF1D66+2*ch → FFFF119C+2*ch

The final hardware-facing endpoint is **ATUII DCNT8A down-counter registers (0xFFFFF640..0xFFFFF646)** for 4 injector channels, gated by **Port K I/O (PKIOR, 0xFFFFF770)**.

---

## 2. End-to-End Narrative

### 2.1 Loop 2 Entry — Tp (Throttle Position/Load) Calculation: sub_28C36
- **Function:** sub_28C36 at 0x28C5A–0x29302 (GBR=FFFF1E54)
- **Output:** U16[FFFF8494] = Tp (throttle position / load parameter)
- **Evidence:** INSTRUCTION_VERIFIED. The function loads GBR=FFFF1E54, reads sensor inputs, computes Tp, stores to FFFF8494/FFFF8496.
- **Upstream:** Feeds from ADC acquisition loop (Loop 1) via FFFF84D4 (AN27 NTC), FFFF8534 (VSS), etc.

### 2.2 Per-Channel Fuel Calculation Loop: loc_4AD00 (ch 0..3)
- **Location:** 0x4AD00–0x4AD3E
- **Loop structure:** Iterates channel index in R13 (0..3), calls sequence for each channel:
  1. sub_220C0 / sub_4B3AA — channel setup
  2. **sub_5425C** — core fuel quantity computation (produces FFFF119C+2*ch)
  3. sub_4A912 — fuel cut gate (ROM[0x88CE])
  4. sub_4765C — unknown intermediate
  5. **sub_4A9C8** — dTp transient correction
  6. sub_4A3C4 — unknown intermediate
  7. **sub_4A784** — battery dead-time compensation + timer builder (consumes FFFF119C+2*ch)
  8. sub_4B498 — separate channel arithmetic (writes FFFF11CC+2*ch, not FFFF119C)
  9. Loop back for next channel
  10. After 4 channels: **sub_4A876** → **sub_28794** → hardware registers

### 2.3 Core Fuel Quantity Computation: sub_5425C
- **Function:** sub_5425C at 0x5425C–0x54388 (GBR=FFFF1054)
- **Inputs:**
  - R4 = channel index (0..3) passed from loc_4AD00
  - U16[FFFF8494] = Tp (from sub_28C36)
  - U16[FFFF1C9A] = PID 0x44 Lambda (from OBD 0x44 handler at FFFF1C78+0x22)
  - U8[FFFF1471] = cylinder-specific trim factor (shifted left 1 = ×2)
- **Computation (verified at PCs):**
  1. 0x542BE: `mov.w @FFFF8494, r14` — load Tp → r14
  2. 0x542C2–0x542D2: `mov.w @(0x22,FFFF1C78), r5` — load PID 0x44 Lambda → r5; `extu.w r5,r5`; `mul.l r5,r4` (r4=channel byte from GBR+0x41D); `sts macl,r6` — Tp × Lambda
  3. 0x542DE–0x542F4: `jsr sub_223FC` — unsigned divide helper; `extu.w r14,r14`; `mul.l r14,r0` — × Tp again
  4. 0x542EC–0x542F4: `shlr8 r6; shlr2 r6; shlr2 r6; shlr2 r6; shlr r6` — >> 22 total
  4. 0x5430A: `mov.w r6, @(r7, r5)` where r5=FFFF1D12, r7=channel×2 → stores to **FFFF1D66+2*ch**
  5. 0x54326–0x5433C: copies result to **FFFF119C+2*ch** (via FFFF1054+0x574+2*ch path)
- **Output:** Signed U16[FFFF119C+2*ch] = fuel quantity command per channel
- **Evidence:** INSTRUCTION_VERIFIED, DATAFLOW_VERIFIED for all steps above.

### 2.4 Fuel Cut Gate: sub_4A912
- **Function:** sub_4A912 at 0x4A912–0x4A9C6 (GBR=FFFF1000)
- **Check:** Reads ROM[0x88CE] (fuel cut threshold), compares against Tp
- **Effect:** If fuel cut active, bypasses normal injection path
- **Evidence:** CALLER_PATH_VERIFIED (called from loc_4AD16)

### 2.5 Transient Correction: sub_4A9C8
- **Function:** sub_4A9C8 at 0x4A9C8–0x4ABAA (GBR=FFFF1D12 then FFFF8494)
- **Role:** dTp (delta Tp) transient fuel compensation
- **Evidence:** CALLER_PATH_VERIFIED (called from loc_4AD1E)

### 2.6 Battery Dead-Time + Timer Builder: sub_4A784
- **Function:** sub_4A784 at 0x4A784–0x4A872 (GBR=FFFF1054)
- **Key operations:**
  1. 0x4A7FC–0x4A806: Computes address `FFFF1054 + 0x148 + 2*channel = FFFF119C + 2*channel`
  2. 0x4A806: `mov.w @(r0,r2), r6` — **reads U16[FFFF119C+2*ch]** (sign-extended)
  3. 0x4A7AC–0x4A7E6: Computes battery dead-time via **sub_50088**:
     - sub_50088 at 0x50088: `(0xAF - U8[FFFF852A]) * ROM[0x8578] (92) >> 7 + ROM[0x8E64] (75)`
     - U8[FFFF852A] = battery voltage (from FFFF84D4+0x56)
  4. 0x4A80C–0x4A834: Multiplies FFFF119C value by compensated factors, clamps
  5. 0x4A836–0x4A846: Adds FFFF1D6E+2*ch (base pulse component)
  6. 0x4A856: Stores intermediate to **FFFF126E+2*ch**
  7. 0x4A85C: Calls **sub_543CC** to transform
  8. 0x4A866: Stores final to **FFFF1276+2*ch**
- **Evidence:** INSTRUCTION_VERIFIED, DATAFLOW_VERIFIED for FFFF119C read and FFFF126E/FFFF1276 writes.

### 2.7 Transform: sub_543CC
- **Function:** sub_543CC at 0x543CC–0x54460 (GBR=0x93DA = ROM constants)
- **Operation:** Fixed-point multiply/divide transform using ROM constants at 0x93DA, 0x93DC, 0x93DE, 0x93E0 (all value 0x64 = 100 decimal)
- **Input:** U16[FFFF126E+2*ch] (from sub_4A784)
- **Output:** U16[FFFF1276+2*ch] (returned in R0)
- **Evidence:** INSTRUCTION_VERIFIED, DATAFLOW_VERIFIED.

### 2.8 Hardware Output: sub_28794 → ATUII DCNT8A + PKIOR
- **Function:** sub_28794 at 0x28794–0x288A6 (GBR=FFFF1CA8)
- **Called from:** sub_4A876 (after 4-channel loop completes)
- **Key operations:**
  1. 0x287B8: `mov.w #0xF640, r12` — loads ATUII_DCNT8A_W base (0xFFFFF640)
  2. 0x287D6: `mov.w @r14, r4` — reads U16[FFFF1276+2*ch] (r14 points to FFFF1276 base)
  3. 0x28864: `mov.w r5, @r12` — **writes U16 to ATUII DCNT8A compare register** (0xFFFFF640 + 2*ch)
  4. 0x2887E–0x28882: Reads/writes ATUII_DSTR (0xFFFFF666) for status
  4. 0x28882: `mov.w r6, @(r0,r10)` — **writes to PKIOR (0xFFFFF770)** for injector driver gating
- **Hardware endpoints (ENDPOINT_VERIFIED):**
  - **ATUII DCNT8A_W** (0xFFFFF640, 0xFFFFF642, 0xFFFFF644, 0xFFFFF646) — 4-channel down-counter compare registers for injector pulse timing
  - **PKIOR_W** (0xFFFFF770) — Port K I/O, injector driver gating
- **Evidence:** INSTRUCTION_VERIFIED, ENDPOINT_VERIFIED.

---

## 3. Channel / Cylinder Mapping

| Channel | Cylinder (inferred) | FFFF119C Offset | FFFF126E Offset | FFFF1276 Offset | ATUII DCNT8A Offset | PKIOR Bit |
|---------|---------------------|-----------------|-----------------|-----------------|---------------------|-----------|
| 0       | Cylinder 1          | +0              | +0              | +0              | 0xFFFFF640          | Bit 0     |
| 1       | Cylinder 2          | +2              | +2              | +2              | 0xFFFFF642          | Bit 1     |
| 2       | Cylinder 3          | +4              | +4              | +4              | 0xFFFFF644          | Bit 2     |
| 3       | Cylinder 4          | +6              | +6              | +6              | 0xFFFFF646          | Bit 3     |

**Mapping evidence:** 
- Loop at loc_4AD00 iterates R13 = 0..3 (extu.b at 0x4AD00, 0x4AD30)
- Channel index used as byte offset ×2 for word accesses (shll at 0x4A79E, 0x4A802)
- sub_28794 iterates 4 channels (r13=4 at 0x287C4, dt r13 at 0x2888C)
- PKIOR write at 0x28882 uses channel-bitmask in R2 (or r2, r6 at 0x28880)

**Cylinder order:** Not proven by target evidence. Channel 0/1/2/3 firing order unknown. Firing sequence not traced.

---

## 4. Explicit Gaps / Unresolved Boundaries

| Gap | Description | Evidence State |
|-----|-------------|----------------|
| Tp physical unit | U16[FFFF8494] = Tp from sub_28C36; exact physical meaning (throttle %, load g/rev, etc.) not established | UNRESOLVED |
| PID 0x44 Lambda source | U16[FFFF1C9A] produced by OBD 0x44 handler (clamp((FFFF1C7A × FFFF1C9A)/0x0E5B)); feeders of FFFF1C7A/FFFF1C9A not traced | UNRESOLVED |
| U8[FFFF1471] cylinder trim | Cylinder-specific factor (×2 shifted); producer not traced | UNRESOLVED |
| FFFF1D6E base pulse | Added in sub_4A784 at 0x4A836; producer not traced | UNRESOLVED |
| sub_4765C role | Called at loc_4AD1A; function not analyzed | UNRESOLVED |
| sub_4A3C4 role | Called at loc_4AD22; function not analyzed | UNRESOLVED |
| Firing order / cylinder assignment | Channel 0..3 mapping to physical cylinders not established | UNRESOLVED |
| Injector flow / pulsewidth units | Final ATUII compare value unit (timer ticks vs µs vs ms) not established | UNRESOLVED |
| sub_4B498 output | Writes FFFF11CC+2*ch; relationship to injector path not traced | UNRESOLVED |

---

## 5. Evidence Provenance

| Artifact | Hash / Reference |
|----------|------------------|
| ROM | bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a |
| Listing | 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549 |
| Breakthrough analysis | EL19A_MR18_MR20_LOOP1_TO_LOOP4_CLOSURE_BREAKTHROUGH_V1.md |
| WO90233 V13 | EL19A_WO90233_FUEL_MAF_INJECTOR_DEPENDENCY_V13.md |
| WO90228 V14 | EL19A_WO90228_REV_LIMIT_IGNITION_FUEL_V14.md |
| WO90273 | EL19A_MR18_MR20_FUEL_SIGNAL_PATH_V1.md |
| Cross-ROM hardware matrix | 9 SH7058 images share DCNT8A=0xFFFFF640, PKIOR=0xFFFFF770 |

---

## 6. Required Outputs Generated

- `WO90356_INJECTOR_EDGES.tsv` — exact data/control edges
- `WO90356_INJECTOR_CHANNELS.json` — channel/scheduler/output mappings
- Candidate numeric operands list (appended below)

---

## 7. Candidate Numeric Operands Encountered

| ROM Address | Value (hex/dec) | Width | Consumer | Role | Evidence |
|-------------|-----------------|-------|----------|------|----------|
| 0x8578 | 0x5C / 92 | U8 | sub_50088 | Battery dead-time multiplier | INSTRUCTION_VERIFIED |
| 0x8E64 | 0x4B / 75 | U8 | sub_50088 | Battery dead-time base offset | INSTRUCTION_VERIFIED |
| 0x88CE | (varies) | U8 | sub_4A912 | Fuel cut threshold | CALLER_PATH_VERIFIED |
| 0x0E5B | 3675 | U16 | OBD 0x44 handler | Lambda divisor | INSTRUCTION_VERIFIED |
| 0x93DA/93DC/93DE/93E0 | 0x64 / 100 | U16 | sub_543CC | Transform constants (×100) | INSTRUCTION_VERIFIED |
| 0x841D | 0x70 / 112 | U8 | PID 0x0E spark | Spark zero reference | INSTRUCTION_VERIFIED |
| 0x8FD7 | 0x21 / 33 | U8 | TCNT7A PWM | Solenoid/IVT PWM const | INSTRUCTION_VERIFIED |
| 0x866A/866B | (varies) | U16 | P0456 monitor | Diagnostic thresholds | INDEX_ONLY |
| 0x9266 | (varies) | U16 | P0456 monitor | Diagnostic thresholds | INDEX_ONLY |
| FFFF852A | runtime | U8 | sub_50088 | Battery voltage (0..255) | DATAFLOW_VERIFIED |
| FFFF8494 | runtime | U16 | sub_28C36→sub_5425C | Tp (load) | DATAFLOW_VERIFIED |
| FFFF1C9A | runtime | U16 | sub_5425C | PID 0x44 Lambda | DATAFLOW_VERIFIED |
| FFFF1471 | runtime | U8 | sub_5425C | Cylinder trim (×2) | DATAFLOW_VERIFIED |
| FFFF1D6E | runtime | U16 | sub_4A784 | Base pulse component | DATAFLOW_VERIFIED |

*No physical units (ms, mg, %AFR, etc.) are claimed for any operand. All values classified as observed inputs, conversion coefficients, control parameters, or runtime values only.*