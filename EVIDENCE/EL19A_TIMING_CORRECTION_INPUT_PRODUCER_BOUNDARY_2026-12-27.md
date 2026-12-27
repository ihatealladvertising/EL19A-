# EL19A timing-correction input producer boundary — 2026-12-27

**Target:** Nissan VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N, 1 MiB, big-endian  
**Target SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Annotated listing:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst  
**Listing SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Disposition:** RECORD_ONLY; bounded static producer search for the two state-selected operands consumed by sub_43CA0. No calibration or definition changes.

## 1. Scope and result

The preceding [knock-sensor / timing-correction trace](EL19A_KNOCK_SENSOR_TIMING_CORRECTION_TRACE_2026-12-27.md) established that sub_43CA0 selects one of three possible signed inputs for FFFF B4A8[0]:

- U8[FFFF9BD8] when FFFF3628[0].bit2 is set;
- U8[FFFF2150+0x91] when bit2 and bit3 are clear;
- the FFFF8506 snapshot-derived piecewise path when bit3 is set.

This note checks the physical RAM provenance of the first two operands and closes two misleading GBR-displacement matches. Neither producer is found in the reviewed static evidence. No combustion-knock identity is assigned.

## 2. FFFF9BD8[0]

The annotated listing's explicit FFFF9BD8 references were examined by address and surrounding instructions.

- The only direct access to byte offset zero is the read at PC 0x43CB6 in sub_43CA0, after the base pointer FFFF9BD8 is loaded at 0x43CB2.
- The other references address different fields: code around 0x31540 reads offsets +3 through the following entries and stages selected bytes into the FFFF B4A8 report/work area; code around 0x5EDAE and 0x5EDF8 reads offsets +1 and +2; and code around 0x3097E, 0x30A3E and 0xB776C derives a separate indexed/bitfield region beginning at base+0x18.
- No direct store to FFFF9BD8[0] appears among the explicit base references. This is a bounded static negative, not proof against a pointer-alias write, bulk-copy destination, peripheral/DMA ingress, or external service transaction.

The existing conditional 0x74 service/loader parser accepts destinations in FFFF8500–FFFFBCFF, so FFFF9BD8 is inside its writable window. That is only a possible firmware capability: no descriptor or transaction targeting FFFF9BD8 has been observed. It does not establish that the parser ever supplies this correction value during engine operation.

## 3. FFFF2150+0x91 = FFFF21E1

sub_43CA0 loads the FFFF2150 base at 0x43D20, adds 0x91 and reads the resulting byte at 0x43D26. The LST's memory declaration marks FFFF21E1 as RAM/undefined storage, but no code xref to the literal effective address or direct writer to this field was located in the bounded search.

Two apparent `GBR+0x91` matches are false leads:

| PC | Instruction | Actual GBR base | Effective address | Why it is unrelated |
|---|---|---|---|---|
| 0x36D0C | `mov.b @(h'91,gbr),r0` | FFFF2EC0, set at 0x36A8C–0x36A8E | FFFF2F51 | This is a different RAM byte read by the sub_36A80/sub_36D80 correction/qualification routine. |
| 0x556D8 | `mov.b r0,@(h'91,gbr)` | FFFF8A34, set by sub_55518 at 0x5552C–0x5552E | FFFF8AC5 | This is a separate boolean/status field in the FFFF8A34 workspace, not FFFF21E1. |

The second correction is important at the function boundary: the preceding sub_553B8 uses GBR=FFFF8A38, but sub_55518 explicitly switches GBR to FFFF8A34. Carrying the previous function's base across the boundary would misresolve the store.

The already-proven 0x74 service/loader destination window does **not** include FFFF21E1. Thus that conditional loader capability could potentially write FFFF9BD8[0], but cannot explain the FFFF21E1 operand.

## 4. Evidence boundary

| Operand | Target consumer | Producer result | Current disposition |
|---|---|---|---|
| FFFF9BD8[0] | sub_43CA0, read at 0x43CB6 | No direct in-ROM writer found in explicit references; indirect/copy/external ingress remains open. | Physical source and meaning unresolved. |
| FFFF21E1 | sub_43CA0, read at 0x43D26 | No target writer found; the two GBR+0x91 matches resolve to FFFF2F51 and FFFF8AC5 instead. | Physical source and meaning unresolved. |
| FFFF8506 | sub_43CA0 piecewise branch | Snapshot alias of FFFF8566; conditional 0x74 loader capability can write FFFF8566, but actual use and ordinary runtime writer remain unproven. | Physical source and meaning unresolved. |

All three remain state-selected correction operands constrained by the exact sub_43CA0 branch logic. Their negative/signed value ranges do not establish knock retard, sensor voltage, amplitude, degrees, or an accepted combustion-knock event. The separate AN26 → FFFF99D6 → P0327/P0328 electrical-diagnostic path remains unjoined.

**Disposition:** RECORD_ONLY. No ROM, LST, A2L, XML/XDF, calibration bytes, axes/scalings, tools, or work-order lifecycle changed. Static producer work has reached a bounded evidence boundary; a live trace, identified external transaction, or concrete indirect-copy lead is required to go further without reopening broad scanning.
