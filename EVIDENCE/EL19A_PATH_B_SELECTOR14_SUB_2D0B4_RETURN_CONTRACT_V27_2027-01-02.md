# Path-B selector-0x14 sub_2D0B4 return contract — V27

Date: 2027-01-02
Status: RECORD_ONLY; full flash chain remains NO-GO.
Target: stock VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.
Primary listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## Dispatch condition

V18 maps count-below-2 State-6 primary selector 0x14 to sub_2D0B4 at 0x2D0B4. The routine is short and has one linear exit.

## Control flow and temporary response

At 0x2D0B8–0x2D0C8, sub_2D0B4 sets GBR=FFFF8105, reads the current message cursor, and appends byte 0x54 ('T') to the staging response.

At 0x2D0CC, it calls sub_2B734. That helper finalizes the fields, computes the message checksum, and calls message_update_state. Its resulting R0 is initially returned to this caller, but it is not the final function result.

## Final R0 overwrite

After sub_2B734 returns, the child performs additional work:
- Reads/modifies byte FFFF35CB+0x1B by ORing bit 2 at 0x2D0D2–0x2D0E0.
- Loads base pointer FFFFA378 into R2 at 0x2D0E2.
- Loads dword FFFF9904 into R6 at 0x2D0E4.
- Loads literal 0x3A8 into R0 at 0x2D0E6.
- Stores R6 to [FFFFA378 + 0x3A8] at 0x2D0E8.

The epilogue at 0x2D0EA–0x2D0EE restores GBR and PR but does not modify R0.

**Final return: R0=0x3A8.** The generic message_update_state value from sub_2B734 is overwritten before return. The final value is a fixed offset/token used in the preceding indexed store, not an outer state.

## Outer-state compatibility

The State-6 caller stores the returned R0 into U32[FFFF821C]. On the next sub_2B4A4 pass, the explicit outer state comparisons cover 0–8 only. The literal 0x3A8 return misses those compares and reaches the no-match exit at 0x2B72A.

This is a static control-flow conclusion. The literal may be a deliberate terminal/idle or handoff sentinel, but that semantic is not established by this child alone. No runtime selector, response, state transition, lockup, or flash operation is observed.

## Exact listing anchors

- State-6 count-below-2 selector-0x14 route: V18 0x2C36C–0x2C378.
- sub_2D0B4 response byte append: 0x2D0B4–0x2D0CA.
- Generic response finalizer call: 0x2D0CC–0x2D0D0.
- FFFF35CB flag update and FFFFA378+0x3A8 indexed store: 0x2D0D2–0x2D0E8.
- Return epilogue preserving R0: 0x2D0EA–0x2D0F0.
- Outer-state no-match exit: 0x2B4A4–0x2B72A.

Disposition: selector-0x14 / sub_2D0B4 has a fixed final R0=0x3A8, which replaces the temporary generic message-state return and is outside the outer 0–8 state domain. Preserve as a fixed non-state return token/offset; do not promote it to a command meaning without more surrounding evidence. RECORD_ONLY; full flash chain NO-GO.