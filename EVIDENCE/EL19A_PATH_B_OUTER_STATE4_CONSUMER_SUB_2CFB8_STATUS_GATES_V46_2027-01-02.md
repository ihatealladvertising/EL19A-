# Path-B outer State-4 consumer and sub_2CFB8 status gates — V46

Date: 2027-01-02  
Status: RECORD_ONLY; full flash chain remains NO-GO.  
Target: stock VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.  
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
Primary listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## State-4 entry and helper-result discard

When sub_2B4A4 reads U32[FFFF821C]=4, it branches to loc_2B570 and calls sub_2CFB8 at 0x2B572.

The call result is not used as an outer-state value. Immediately after return:
- 0x2B576 reloads the status byte at FFFF82DC+4 into R6/R0;
- 0x2B57A tests bit5;
- following branches read FFFF82DC+5 and other status fields.

Thus State-4 continuation is driven by memory side effects/status bits produced by sub_2CFB8 and preceding routines, not by the helper's final R0. The helper body at 0x2CFB8–0x2D09A itself constructs status/response data and may call message helper functions; its R0 is discarded by this outer caller.

## High-priority status gates after sub_2CFB8

The outer consumer checks, in order:

1. FFFF82DC+4.bit5 at 0x2B578–0x2B57C. TST #0x20 followed by BF/S branches to state-8 commit when the bit is set.
2. FFFF82DC+5.bit6 at 0x2B582–0x2B586. TST #0x40 followed by BF/S likewise commits state 8 when set.
3. FFFF82DC+5.bit4 at 0x2B58A–0x2B58E. TST #0x10 followed by BF commits state 8 when set.

All three high-priority flags therefore force the outer word to 8 via loc_2B666, whose delay slot loads R0=8 before the shared FFFF821C store.

If all three are clear, the next gate tests FFFF82DC+5.bit7 at 0x2B590–0x2B594:
- bit7 **set**: execution falls through, clears bit7 in the status byte, ORs bit4 into FFFF82DC+4, calls sub_2C0EA, then reaches loc_2B678 with the outer state value still 4;
- bit7 **clear**: BT is taken to loc_2B5BC for the deeper state-4 branch tree.

This polarity follows SH-2 TST/BT behavior: BT branches when the tested bit is clear.

## Deeper state-4 branch tree when bit7 is clear

At loc_2B5BC, the outer consumer tests FFFF82DC+4.bit0:

- If bit0 is set, it examines U32[FFFF8220], FFFF82DC+6.bit4, FFFF82DC+8.bit7, and FFFF8212. Some branches call sub_2B758 then retain state 4; others fall through the status cleanup and may select state 3.
- If bit0 is clear, it checks FFFF82DC+7.bit6. If bit6 is set, it clears that bit and commits state 8. If bit6 is clear, it checks FFFF82DC+4.bit2.
  - If bit2 is clear, it tests FFFF8444+4 bits 7:6. Both clear means retain state 4; either set routes to the state-3 commit.
  - If bit2 is set, it calls sub_2BD18 and tests the checksum/phase-related conditions, including U32[FFFF8220], FFFF8105, and the staged phase byte. The accepted cleanup path calls sub_2C0EA and retains state 4; the alternate branch can commit state 3.

The explicit state assignments are:
- loc_2B662: R0=3, then store into U32[FFFF821C];
- loc_2B666: R0=8, then store into U32[FFFF821C];
- unchanged path at loc_2B678: retains the existing state word 4.

Some subbranches leave the current state unchanged or take the outer no-match/exit route; their protocol meaning is not assigned here.

## Return-value interpretation

A child selector that returns numeric 4 does not directly cause the outer consumer to accept a response or emit a state transition. It enters this State-4 gate. The parent calls sub_2CFB8, discards its R0, and bases subsequent actions on FFFF82DC status flags and the additional checksum/progression conditions.

For selector 0x31's table-resolved raw return of 4, this is the concrete static consumer path if the value reaches the next sub_2B4A4 invocation. It can retain 4, commit 3, or commit 8 depending on the gates above. The return value 4 alone does not determine which result occurs.

No live helper execution, serial transaction, protocol acceptance, runtime state transition, ECU fault, flash operation, ROM/calibration/XML/XDF/A2L/tooling change, or vehicle hardware test is claimed. RECORD_ONLY; full flash chain NO-GO.

## Exact listing anchors

- Outer State-4 compare and sub_2CFB8 call: 0x2B566–0x2B574.
- Post-helper status checks and high-priority state-8 gates: 0x2B576–0x2B58E.
- Bit7 gate and clear-bit7/OR-bit4 cleanup: 0x2B590–0x2B5B6.
- Deeper bit0/bit6/bit2/status/checksum branch tree: 0x2B5BC–0x2B660.
- Explicit state-3 and state-8 commits: 0x2B662–0x2B668.
- State-4 common continuation: 0x2B678–0x2B6BA.
- sub_2CFB8 body and its own message/status builder: 0x2CFB8–0x2D09A.

Disposition: outer State-4 processing discards sub_2CFB8's R0 and uses status-bit gates to retain 4 or transition to 3/8. Selector-31's raw return 4 therefore feeds a multi-gate state handler, not a one-to-one accepted-state result. RECORD_ONLY; full flash chain NO-GO.
