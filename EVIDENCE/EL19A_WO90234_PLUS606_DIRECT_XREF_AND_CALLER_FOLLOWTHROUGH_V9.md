# WO90234 — C756/C956 +0x606 direct-reference and caller follow-through V9

**Date:** 2026-12-08  
**Work order:** CONTROL/WO90234.md — IN_PROGRESS  
**Target ROM:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB  
**Target SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Pinned annotated LST:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst  
**Pinned LST MD5:** 99635224d16ab7705445e27bf233e549  
**Pinned LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Definition baseline:** V17 validated working XML. No definition file was changed.

## 1. Scope and result

This addendum completes the bounded direct-reference check for target RAM UWORD FFFF1054+0x606 (effective address FFFF165A), then follows the call return into the shared continuation. It also records the first verified later consumer of the related +0x604 result.

The V4 report correctly stated that sub_6B484 reads +0x606 and uses it to update +0x604, but its stop boundary omitted a separate producer: loc_28C5A stores a ROM-sourced UWORD into +0x606 at 0x290A6.

**Result:** the pinned listing contains one separate +0x606 seed store, two direct +0x606 reads and one conditional +0x606 update store at the target address. Both direct reads are inside sub_6B484. The following loc_6B53C caller continuation does not directly read +0x606. The cell is an internal UWORD correction state; no physical unit, engine command or peripheral endpoint is established.

## 2. Exact 0x606 displacement census and effective-address resolution

The full pinned-listing text sweep for the exact h'606 displacement found these eight code operand loads. Each effective address was resolved from the base register, rather than assuming every h'606 operand referred to FFFF1054+0x606.

| Offset operand PC | Effective access PC | Base at access | Effective address | Access | Context |
|---|---:|---|---|---|---|
| 0x29050 | 0x290A6 | R8 = FFFF1054 (set at 0x28CEC) | FFFF165A | UWORD write | loc_28C5A; source UWORD read from ROM 0x974E at 0x2904C |
| 0x4BA58 | 0x4BA5E | R6 = FFFF2150 (set at 0x4BA54) | FFFF2756 | UWORD read | separate structure |
| 0x4DCD2 | 0x4DCD4 | R7 = FFFF2150 (set at 0x4DCCC) | FFFF2756 | UWORD read | separate structure |
| 0x4DD60 | 0x4DD64 | R7 = FFFF2150 (retained from 0x4DCCC) | FFFF2756 | UWORD write | separate structure |
| 0x4DDCC | 0x4DDD0 | R7 = FFFF2150 (set at 0x4DDC8) | FFFF2756 | UWORD read | separate structure |
| 0x6B4C4 | 0x6B4C6 | R7 = FFFF1054 (set at 0x6B4B8) | FFFF165A | UWORD read | sub_6B484 |
| 0x6B4E4 | 0x6B4E6 | R7 = FFFF1054 (retained through loc_6B4E4) | FFFF165A | UWORD write | sub_6B484; conditional update |
| 0x6B4EA | 0x6B4EE | R7 = FFFF1054 (set at 0x6B4E8) | FFFF165A | UWORD read | sub_6B484; common continuation |

Therefore, four accesses resolve to the target cell FFFF165A (one separate seed write and three operations in sub_6B484); the other four resolve to FFFF2756 and are unrelated to this target cell.

### 2.1 Separate producer/seed store

- loc_28C5A is entered through the indirect jump at 0x24F44 (the dispatch table also contains the loc_28C5A pointer at 0x24F98).
- R8 is explicitly loaded with FFFF1054 at 0x28CEC and is not overwritten before the target store.
- 0x2903A loads the ROM pointer 0x974E into R6; 0x2904C reads the UWORD at ROM 0x974E into R2.
- 0x29050 loads offset 0x606, and the branch reaches loc_290A4; 0x290A6 stores that R2 value through R8+0x606.

This establishes a distinct ROM-sourced producer for +0x606. It does not establish the physical interpretation of ROM word 0x974E or the lifecycle/operating condition that selects this dispatch entry.

### 2.2 Computed pointer near the 0x608 ring

sub_5B5AC explicitly sets R12=FFFF1054 at 0x5B5C6. At 0x5B67C it forms R7 = R12+0x608−2 = FFFF165A, but the loop starts its index at 9 and decrements through 1. The source load at 0x5B692 therefore reads R7+(2×index), whose lowest address is FFFF165C; destination stores similarly begin at FFFF165C. FFFF165A is the lower-bound pointer used in the indexed loop, not a dereferenced +0x606 word. This does not add another direct consumer of the target cell.

## 3. sub_6B484 — exact update gates and +0x604 derivation

The three target accesses are inside sub_6B484:

1. **Input/state read:** 0x6B4C6 reads UWORD FFFF1054+0x606.
2. **Conditional update:** 0x6B4E6 writes the computed or ROM-selected UWORD back to FFFF1054+0x606.
3. **Common-path use:** 0x6B4EE reads the current +0x606 value for the subsequent +0x604 calculation, whether or not the update branch ran.

The update decision is gated as follows:

- At 0x6B490, R13 receives UWORD ROM[0x9746+0x0A]. At 0x6B498, R2 receives UWORD FFFF84D4+0x38 (effective address FFFF850C); 0x6B4A2 subtracts this from R13.
- If bit 7 of U8[FFFF864A] is set, the branch to loc_6B4E8 bypasses the +0x606 update, but the common-path read at 0x6B4EE still occurs.
- Otherwise, the computed difference is compared against UWORD ROM[0x9746+0x0C]. If the difference is greater, UWORD ROM[0x9746+0x08] is selected and written to +0x606 at 0x6B4E6.
- If it is not greater, UWORD FFFF1054+0x604 is compared with UWORD FFFF1D12+0x60 (effective address FFFF1D72). If the existing +0x604 is greater than FFFF1D72, the update is skipped.
- Otherwise, the prior +0x606 value is increased by UWORD ROM[0x9746] multiplied by the computed difference, bounded to the UWORD range 0..65535, and stored at 0x6B4E6.

The common path then reads +0x606 at 0x6B4EE, passes it in R1 to sub_21AC0 with R0=10, and combines that helper result with the separately formed product UWORD ROM[0x9746+2] × difference. The combined result is bounded to signed 16-bit range −32768..32767 and stored as UWORD FFFF1054+0x604 at 0x6B518.

This establishes +0x606 as a persistent internal UWORD state input to a bounded signed +0x604 calculation. The operands are ROM constants and RAM-state values; no physical unit follows from the arithmetic alone.

## 4. Caller and following continuation

loc_6B918 is gated by ROM byte 0x8CD3 bit 7 and ROM byte 0x8B51 bit 5.

- When both gates permit the primary path, it calls sub_6B01C, sub_6B036, sub_6B284, sub_6B058 and sub_6B0EC.
- The alternate path at loc_6B942 copies FFFF1054+0x5E0 to +0x5F6, sets a status bit and stages FFFF2150+0x926 into FFFF1054+0x51A.
- Both paths converge at loc_6B964, which calls sub_6B160, sub_6B236 and then sub_6B484.
- After sub_6B484 returns, 0x6B970 branches to loc_6B53C (with the delay slot restoring PR).

The exact h'606 census above contains no additional access in loc_6B53C. That continuation performs further internal RAM-state processing and invokes lookup/arithmetic helpers (including sub_2240C, sub_22D68 and sub_223FC); this bounded follow-through did not establish a direct MMIO/peripheral write or an explicit engine actuator command. It is a shared caller continuation, not another direct consumer of +0x606.

## 5. First later reader of the derived +0x604 state

A separate direct +0x604 reader exists at 0x6741C:

- R7 is explicitly set to FFFF1054 at 0x6740A.
- 0x67418 loads the 0x604 displacement and 0x6741C reads UWORD FFFF1054+0x604.
- The routine compares that value against its current signed candidate, retains the lower value, and stores the result at FFFF2150+0xA2C (0x67428).
- The selected value is then bounded against FFFF2150+0x30E and FFFF3454+0x1C and staged at FFFF1054+0x5EE and +0x5F0.

This is a downstream state-manager use of +0x604, not another read of +0x606; no physical endpoint is proven by this continuation.

The other exact h'604 operand at 0x8F010 is not a target +0x604 access: R13 is set to FFFF2150 at 0x8EF52 and remains that base through 0x8F014, making the read address FFFF2754. As with the h'606 displacement, the effective base must be resolved before classifying an access.

## 6. Coverage, confidence and limits

- **HIGH confidence:** the separate seed store at 0x290A6; the two direct +0x606 reads and one conditional update write in sub_6B484; effective-address resolution for all eight exact h'606 operand sites; the caller sequence into loc_6B53C; and the direct +0x604 reader at 0x6741C.
- **MEDIUM confidence:** the full arithmetic/state interpretation is limited to the observed branch conditions and operations; no runtime values or calibration meaning are inferred.
- **UNRESOLVED:** the physical identity, units, runtime role and system-level consequence of +0x606/+0x604; the meaning of ROM words at 0x9746/0x974E; and whether other dynamically generated aliases or DMA paths touch the same bytes outside the explicit listing references audited here.
- The ring-loop base FFFF165A is not itself read or written by that loop; the first indexed word accessed is FFFF165C.
- The bounded LST audit is not a universal proof against every possible pointer alias, DMA or unobserved runtime path.

## 7. Disposition

**BOUNDED COMPLETE — +0x606 direct-reference and immediate caller boundary closed.** FFFF1054+0x606 is a ROM-seeded, conditionally updated internal UWORD state. Its direct reads are confined to sub_6B484 in the pinned listing; its common-path arithmetic produces bounded +0x604 state, which has a separate later reader at 0x6741C. No engine actuator endpoint, physical command, engineering unit or calibration scaling has been established.

WO90234 remains **IN_PROGRESS** because its wider Knock Slice / UWORD correction-surface objective and other downstream branches are not globally closed. V17 remains the validated working XML. No XML, ROM, LST, A2L, workbook, catalogue, Findings, index or tooling was modified.
