# EL19A Channel 7 BFR7B state/output trace — 2026-12-25

**Status:** TARGET REGISTER PATH CONFIRMED; IVT/VVT FUNCTION AND PIN ROUTING UNRESOLVED.  
**Target:** VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.  
**ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
**Pinned LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## 1. Result

The branch previously described as a TCNT7A update actually writes the 16-bit **ATUII_BFR7B_W** register at **FFFFF592**. The register is in the Channel 7 block based at FFFFF580, but it is not the counter register at FFFFF580.

The input path is a delayed RAM state:
- sub_AF17A writes one of two indexed slots at FFFF1D12+0x62 (FFFF1D74 or FFFF1D75).
- The periodic sub_20DCE routine snapshots the FFFF1D12 block into FFFF1CA8 only after its 122 callback calls complete.
- The destination FFFF1CA8+0x62 is FFFF1D0A. The Channel 7 BFR7B update reads this prior-sweep snapshot when its mode gate selects the RAM value.

Renesas documentation lists TIO7A–TIO7D as Channel 7 PWM output pins. This confirms the MCU has a possible PWM output capability associated with Channel 7. It does not establish that the target enables TIO7B, configures the corresponding port mux, connects that pin to the IVT solenoid driver, or uses this path for cam control.

No operand-level join has been established from the 0x0ADF2/0x0AF72 paired map results or the 0x0EEDE lookup into this BFR7B calculation.

## 2. Caller and callback placement

- The periodic state routine is sub_20DCE, entered by INT_TRAPA62.
- It iterates 122 function pointers from 0x2187C (0x2120C–0x21218).
- The pointer at 0x219C4 is 0x000AE670, i.e. sub_AE670. It is table entry 83 (zero-based index 82).
- sub_AE670 performs:
  1. sub_AE6D6 at 0xAE674;
  2. sub_AF290 at 0xAE678, with delay slot 0xAE67A storing R0 to R14;
  3. sub_AE82E at 0xAE67C (does not alter R14);
  4. paired sub_AE8CE lookups at 0xAE680;
  5. subsequent paired-state / correction routines under branch gates;
  6. sub_AF17A at 0xAE6C4;
  7. sub_AF410 at 0xAE6CC.

## 3. Index and state-slot producer

### 3.1 Index from sub_AF290

At 0xAF29E–0xAF2B8:
- R4 receives U8[FFFF84BA].
- R5 receives ROM breakpoint 0x8457.
- FFFF34E0.bit2 determines whether a 3-count adjustment is applied:
  - bit2 SET: use U8[FFFF84BA] directly;
  - bit2 CLEAR: subtract 3.
- sub_224D8 returns 1 when the adjusted value is <= ROM[0x8457], else 0.
- The caller stores that return in R14 at 0xAE67A.

FFFF84BA is a temperature-like state in this context; exact physical sensor identity is not assigned here.

### 3.2 Indexed writer sub_AF17A

sub_AF17A sets GBR=FFFF1D12 and forms the destination base FFFF1D12+0x62 at 0xAF1B0/0xAF228/0xAF230. The index is zero-extended R14.

- Index 0 writes FFFF1D74.
- Index 1 writes FFFF1D75.
- Several status gates select zero, 0xFF, a raw correction byte, or a calculated/saturated byte:
  - initial FFFF34B3+0x55.bit5 and FFFF34B3+6.bit0 gates can force 0xFF;
  - FFFF1D87.bit2, FFFF1DE4.bit4 and FFFF34B3+0xB8.bit6 select zero or the calculated branch;
  - FFFF1D99+0x93.bit1 chooses the raw correction byte FFFF1054+0x65E or the computed path.
- The computed path reads U32[FFFF1054+0x68C+4×index], combines its high word with factor 150, the middle byte of the selected word, and U8[FFFF84D4+0x56] through sub_21BE4, then adds an 0x80-centred term and saturates to UBYTE.
- The meanings of U32[FFFF16E0] / U32[FFFF16E4], FFFF852A and the status gates remain unresolved.

This is a target-proven indexed state update, not a cam-angle measurement or a named VVT command.

## 4. Snapshot ordering: FFFF1D74 → FFFF1D0A

After the 122 callback entries are invoked:
- 0x21222 loads source-adjacent state FFFF1D12.
- 0x2122A loads destination base FFFF1CA8.
- 0x21224 prepares length 0x6A.
- 0x21234 calls sub_2245C, copying 0x6A bytes from FFFF1D12 to FFFF1CA8.

Therefore:
- FFFF1D12+0x62 = FFFF1D74.
- FFFF1CA8+0x62 = FFFF1D0A.

sub_AF17A runs inside callback 83 before the end-of-sweep copy. sub_AF410 / sub_AF484 / sub_AF538 also run in sub_AE670 before the copy. Consequently, the BFR7B update reads the previous completed sweep's FFFF1D0A snapshot, not the FFFF1D74 byte just written earlier in that same callback pass. No wall-clock period is assigned to this callback/snapshot cycle.

## 5. Channel 7 BFR7B write

### 5.1 Selection path

sub_AF410 reaches loc_AF47A at 0xAF47A, calls sub_AF484 at 0xAF47C, then branches to loc_AF538 at 0xAF480.

sub_AF484 updates FFFF85F4.bit6 using local control state involving FFFF1E39/FFFF1E6C, FFFF1798+0x32 and ROM bytes around 0x8FC8. The physical meaning of that selector remains unresolved.

At sub_AF538:
- FFFF3620.bit3 CLEAR selects the fallback:
  - U8[FFFF85D0] > 0 → output value 0x0339;
  - U8[FFFF85D0] == 0 → output value zero.
- FFFF3620.bit3 SET selects a calculated value:
  - FFFF85F4.bit6 SET → input byte from ROM[0x8F2C];
  - FFFF85F4.bit6 CLEAR → input byte U8[FFFF1D0A].
  - The selected UBYTE is multiplied by ROM[0x8FD7] = 33 and by 0x27 = 39.
  - sub_21AC0 divides the product by 0x50 = 80.

### 5.2 Effective destination

- At 0xAF54E/0xAF588, R2 is loaded with word_AF596 = 0xF580 (base address FFFFF580).
- At 0xAF592, the RTS delay-slot instruction is `mov.w r0,@(0x12,r2)`.
- Effective write address: FFFFF580 + 0x12 = **FFFFF592**.
- LST symbol at FFFFF592: **ATUII_BFR7B_W**.
- Access width: UWORD (16-bit).

The write is not to TCNT7A (FFFFF580). Earlier TCNT7A wording is corrected by this effective-address calculation.

## 6. What the hardware manual establishes — and does not

The Renesas SH7058 Hardware Manual, Table 1.2 (printed page 14), identifies TIO7A–TIO7D as output pins for ATU-II Channel 7 PWM. TIO7B is therefore a possible MCU PWM output endpoint for the channel.

The manual capability is not proof of this target's physical routing. This trace does not establish:
- Channel 7 TIO7B mode / compare configuration and active start state at runtime;
- the PFC mux selection that would route TIO7B to a package pin;
- board-level wiring from that pin to an IVT solenoid driver;
- whether the BFR7B path is actually the intake-cam actuator rather than another state-dependent PWM function.

Reference: [Renesas SH7058 Hardware Manual, Table 1.2 / page 14](https://www.renesas.com/en/document/mah/sh-2e-sh7058-f-ztat-tm-hardware-manual#page=56).

## 7. Relation to the candidate maps

The ADF2/AF72 lookup pair:
- returns to FFFF1708 / FFFF1707;
- is endpoint-selected/interpolated into FFFF1CA5;
- subsequently reaches FFFF1012 and further internal correction arithmetic.

The BFR7B state path:
- uses U32[FFFF16E0] / U32[FFFF16E4], FFFF852A, selected FFFF1D0A snapshot or ROM[0x8F2C];
- is written into FFFFF592.

No operand-level path has been found from the paired map result fields (FFFF1707/FFFF1708, FFFF1CA5 or FFFF1012) into the BFR7B calculation. The fact that both paths run within sub_AE670 is only shared scheduling context, not dataflow proof.

The 0x0EEDE VTC-context lookup is a separate 8×1 reader/result path; no edge from its result into BFR7B is established.

## 8. Disposition and next bounded work

- Confirmed: indexed state is written to FFFF1D74/FFFF1D75 by sub_AF17A; the 122-entry callback sweep later snapshots source block FFFF1D12 to FFFF1CA8; sub_AF538 conditionally uses FFFF1D0A and writes UWORD FFFFF592 (ATUII_BFR7B_W).
- Plausible hardware capability: Channel 7 PWM output pins TIO7A–D are documented by Renesas.
- Unresolved: meanings/producers of FFFF16E0/FFFF16E4 and FFFF85F4.bit6; Channel 7 mode/start; TIO7B PFC route and board circuit; actuator/function identity.
- No VVT or IVT solenoid assignment is made. No connection from the paired candidate maps to BFR7B is established.
- Reuse WO90375. It remains OPEN. Do not create a new WO or change lifecycle.

Source anchors:
- Pinned LST: sub_20DCE 0x20DCE+, callback loop 0x2120C–0x21218, block snapshot call 0x21234; pointer entry 0x219C4; sub_AE670 0xAE670–0xAE6D4; sub_AF290 0xAF290–0xAF304; sub_AF17A 0xAF17A–0xAF23A; sub_AF410/sub_AF484 0xAF410–0xAF534; sub_AF538 0xAF538–0xAF592.
- CONTROL/WO65037.md — paired-map output/interpolation path.
- CONTROL/WO64894.md and CONTROL/WO64899.md — FFFF85A4/FFFF85CC source lineage.
- EVIDENCE/EL19A_QUERY_RAM_PRODUCER_TRACE_V8.md — timer-derived RPM value path used to interpret FFFF85A4.
- CONTROL/WO65092.md — INT_TRAPA62/sub_20DCE scheduler and snapshot ordering.
