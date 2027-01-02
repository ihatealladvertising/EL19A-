# Path-B outer State-3 progression fan-out — V48

Date: 2027-01-02  
Status: RECORD_ONLY; full flash chain remains NO-GO.  
Target: stock VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.  
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
Primary listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## Entry and first progression gate

The common outer continuation in sub_2B4A4 loads U32[FFFF821C] at 0x2B678 and compares it with 3 at 0x2B67A–0x2B67C. When equal, it enters the State-3 progression gate at 0x2B680; the non-equal branch carries the incoming value forward in R6.

State 3 first checks U32[FFFF8220]:
- if zero, the branch at 0x2B684 takes the state-5 path and sets R6=5 in the delay slot at 0x2B688;
- if nonzero, the state-3 admission continues at loc_2B68A.

## Nonzero U32[FFFF8220] progression gates

For a nonzero U32[FFFF8220], the state-3 path checks:

1. FFFF8444+4 bits7:6 (mask 0xC0) at 0x2B68A–0x2B690. If either is set, BF branches to loc_2B6B4 and selects state 6.
2. FFFF82DC+6.bit4 at 0x2B692–0x2B698. If set, BF likewise selects state 6.
3. U32[FFFF8224] against 2 at 0x2B69A–0x2B6A4. If equal to 2, the code selects state 8.
4. If U32[FFFF8224] is not 2, it tests FFFF82DC+0x0B at 0x2B6AE–0x2B6B2. If this byte is nonzero, BF takes loc_2B6BA and leaves R6=3, retaining state 3. If it is zero, fall-through reaches loc_2B6B4 and selects state 6.

The state selection is stored through the common R6-to-R0 move and U32[FFFF821C] write:
- state 6 at loc_2B6B4–0x2B6B8;
- state 8 at 0x2B6A2–0x2B6A4;
- state 5 at 0x2B6B6–0x2B6B8 when U32[FFFF8220] is zero;
- state 3 remains unchanged when the FFFF82DC+0x0B byte is nonzero.

## Same-invocation handling after the fan-out

After the progression gate, sub_2B4A4 continues through its shared state consumers in the same invocation:

- **State 3 retained:** the State-3 branch completes without entering the State-5/6/8 child handlers on this pass.
- **State 5:** loc_2B6F0 calls sub_2C220. Its staged response result is compared with 0xA1; a match selects state 0, otherwise state 4 is committed.
- **State 6:** loc_2B710 sets R0=4 and calls sub_2C2C0. The helper's returned R0 is stored into U32[FFFF821C] in the call delay slot.
- **State 8:** loc_2B6BA–0x2B6D8 checks U32[FFFF8440]. Count 3 or 4 selects state 7; other counts call sub_2B268 and reset the outer word to 0.

Thus an incoming numeric state 3 is a progression gate, not a direct command to execute one fixed child. Depending on U32[FFFF8220], FFFF8444, FFFF82DC status and progression words, it can retain 3 or move into 5, 6 or 8; the resulting state-5/6/8 consumers can perform further same-invocation actions.

## Connection to selector-0x31 raw returns

Selector 0x31's table-resolved path can return the original first staged byte 2–12. If that raw byte is exactly 3 and is consumed on the next outer pass, it enters this State-3 progression logic. Values 5, 6 and 8 from that same selector likewise enter the corresponding consumers mapped in V44. This is a numeric control-flow connection only; no valid protocol meaning or live transition is inferred from the raw byte.

No live progression, selector reception, response transmission, runtime state transition, ECU fault, flash operation, ROM/calibration/XML/XDF/A2L/tooling change or vehicle hardware test is claimed. RECORD_ONLY; full flash chain NO-GO.

## Exact listing anchors

- State-3 outer-word compare and first progression test: 0x2B678–0x2B688.
- Nonzero U32[FFFF8220] status gates: 0x2B68A–0x2B698.
- U32[FFFF8224] compare and state-8 selection: 0x2B69A–0x2B6A4.
- FFFF82DC+0x0B retain-state-3 / state-6 split: 0x2B6AE–0x2B6B8.
- State-5 consumer: 0x2B6F0–0x2B70E.
- State-6 consumer: 0x2B710–0x2B71E.
- State-8 progression-count consumer: 0x2B6BA–0x2B6D8.
- Full outer admission context: sub_2B4A4, 0x2B4A4–0x2B732.

Disposition: outer value 3 is a multi-gate progression point. It may be retained or fan out to state 5, 6 or 8, after which those consumers can update the outer state again in the same invocation. Selector-0x31 raw value 3 therefore does not have a one-to-one terminal meaning. RECORD_ONLY; full flash chain NO-GO.
