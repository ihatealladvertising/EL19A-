# Path-B selector-0x09 sub_2DE1C return contract — V29

Date: 2027-01-02
Status: RECORD_ONLY; full flash chain remains NO-GO.
Target: stock VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.
Primary listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## Dispatch condition

V18 maps count-below-2 State-6 primary selector 0x09 to sub_2DE1C at 0x2DE1C. This is a multi-branch staged-data handler, but all identified exits converge on a single epilogue at loc_2E6E2.

## Exit structure

The routine builds staged response records from FFFF8005 and associated table/configuration data. Its exit paths use one of two generic finalizers:

- sub_2B734, reached directly from several response branches and through loc_2E6D0. This computes message fields/checksum and calls message_update_state.
- sub_30830, reached through loc_2E6D8 / loc_2E6DE for error/default responses.

All nine identified branches to loc_2E6E2 occur after one of those helper calls. The common epilogue at 0x2E6E2–0x2E6EE only adjusts the stack and restores GBR, PR, R14, R13, and R12; it does not overwrite R0.

Representative convergence sites:
- Zero-length staged-data branch appends marker 0x49 ('I'), copies the data fields, calls sub_2B734 at 0x2DE8E–0x2DE94.
- Validated/short record branch appends marker 0x49 and byte 0x05, calls sub_2B734 at 0x2DF02–0x2DF08.
- Count/status branches call sub_2B734 at 0x2E0C0–0x2E0C8 or 0x2E0FC–0x2E102.
- Other record branches call sub_2B734 at 0x2E2E2–0x2E2EA or 0x2E31E–0x2E324.
- Error/default branches converge at loc_2E6D8 and call sub_30830 at 0x2E6D8–0x2E6E0.
- Normal final response uses loc_2E6D0 and calls sub_2B734 at 0x2E6D0–0x2E6D2.

## Return-value conclusion

By V20, both generic finalizer families propagate message_update_state output without normalizing it:
- sub_2B734 returns message_update_state R0 unchanged;
- sub_30830 returns the same generic message-state output after response construction.

message_update_state returns either E2 with bit4 set (unsigned byte 0x10–0xFF) or SCI1 SCR1 OR 0x84 (unsigned byte 0x84–0xFF). Both classes are outside outer states 0–8.

Because every identified sub_2DE1C exit reaches the common epilogue only after one of these helpers, and that epilogue preserves R0, the child is **out-of-domain on every traced completed exit**. No explicit 0–8 state return or fixed state-valued override is identified.

## Outer-state interpretation and limits

The State-6 caller stores the returned R0 into U32[FFFF821C]. On the next sub_2B4A4 pass, these out-of-domain values miss the explicit state 0–8 comparisons and reach the no-match exit at 0x2B72A.

This is a static return contract, not proof that selector 0x09 was received, that any message was transmitted, or that the no-match exit is a runtime fault. An intentional response-complete/idle sentinel convention remains possible. No flash erase/program primitive is established.

## Exact listing anchors

- State-6 count-below-2 selector-0x09 dispatch: V18 0x2C418–0x2C424.
- sub_2DE1C entry and initial staged-data branch: 0x2DE1C–0x2DE98.
- Early message-finalizer exits: 0x2DE8E–0x2DE96; 0x2DF02–0x2DF0A.
- Later response-finalizer exits: 0x2E0BE–0x2E104; 0x2E2E0–0x2E2EC; 0x2E31A–0x2E326.
- Shared generic response/error tails: 0x2E6D0–0x2E6E0.
- Common return epilogue: 0x2E6E2–0x2E6EE.
- Generic return proof: V20 sub_2B734/message_update_state and sub_30830.
- Outer-state no-match exit: 0x2B4A4–0x2B72A.

Disposition: the count-below-2 State-6 selector-0x09 child returns generic message/SCI1 state output on every identified completed exit. No state-valued return branch found. RECORD_ONLY; full flash chain NO-GO.