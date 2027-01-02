# Path-B selector-0x1A sub_2F470 return contract — V28

Date: 2027-01-02
Status: RECORD_ONLY; full flash chain remains NO-GO.
Target: stock VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.
Primary listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## Dispatch condition

V18 maps the count-below-2 State-6 primary selector 0x1A route to sub_2F470 at 0x2F470. The child sets GBR=FFFF8105 and begins with two status gates from FFFF99E9 and FFFF860D.

## Return path inventory

### Early helper/status branch

If FFFF99E9.bit5 is set and FFFF860D.bit5 is set, the child tests FFFF845A.bit7.
- If FFFF845A.bit7 is clear, the TST/BT/S at 0x2F494–0x2F498 branches to loc_2F506 and calls sub_2B792 with R4=0x1A, R6=0, and delay-slot R5=0x78. By the sub_2B792 contract, the nonzero-R4 path returns either literal 0x0A or FFFF82E4|0x80. The child branches to its common epilogue without overwriting R0. Both outcomes are outside outer states 0–8.
- If FFFF845A.bit7 is set, execution falls through to loc_2F49A, calls sub_2B792 with R4=0,R6=0, builds the response fields and calls sub_2B734. The final return is the generic message_update_state result, outside states 0–8.

If FFFF99E9.bit5 is set but FFFF860D.bit5 is clear, the child clears FFFF99E9.bit5, calls sub_2B792 with R4=0,R6=0, and then enters the same generic sub_30830 error response at loc_2F6AE. Final R0 is again the generic out-of-domain message-state value.

### FFFF99E9.bit5 clear: staged secondary selector branches

When FFFF99E9.bit5 is clear, the child reads staged byte FFFF8005:
- 0x80: builds a response containing marker 0x5A ('Z') and a byte from the data word at 0xDF44, then calls sub_2B734 at loc_2F68E.
- 0x81: builds a response containing marker 0x5A and a sequence of bytes from the data word at 0xDF44, then calls sub_2B734 at loc_2F68E.
- 0x82: copies fields from the table at 0x14608 into the staging response, appends marker bytes 0x31 and 0x30, and calls sub_2B734 at loc_2F68E.
- values other than 0x80/0x81/0x82 are compared with 0x83. Non-match goes to loc_2F6B8, which calls sub_30830 with R4=0x1A,R5=0x10; final R0 is the generic out-of-domain result.

For the 0x80/0x81/0x82 responses, sub_2B734 returns message_update_state output. The child branches to loc_2F6C2 and does not reassign R0. By V20, that result is outside 0–8.

### Staged byte 0x83

If FFFF8005==0x83, the child reads FFFF860D and tests bit5:
- If bit5 is set, it goes to loc_2F6AE and calls sub_30830 with R4=0x1A,R5=0x94; final R0 is the generic out-of-domain result.
- If bit5 is clear, it loads the original FFFF99E9 byte from R5, ORs 0x20 into it, stores the modified byte back to FFFF99E9 at 0x2F6AC, and returns that same modified byte through loc_2F6C2. Since bit5 is forced on, the unsigned returned value is in 0x20–0xFF and is outside outer states 0–8.

## Return class summary

| Condition / branch | Final R0 | Outer-state compatibility |
|---|---|---|
| FFFF845A.bit7 clear on early helper route | 0x0A or FFFF82E4|0x80 | Out-of-domain |
| Early generic error branches | message_update_state result | Out-of-domain |
| Staged FFFF8005 = 0x80, 0x81, or 0x82 | message_update_state result | Out-of-domain |
| Staged FFFF8005 other than 0x80/0x81/0x82/0x83 | sub_30830 result | Out-of-domain |
| Staged FFFF8005 = 0x83 and FFFF860D.bit5 set | sub_30830 result | Out-of-domain |
| Staged FFFF8005 = 0x83 and FFFF860D.bit5 clear | FFFF99E9 original byte OR 0x20 | Out-of-domain |

No branch returns an explicit value in the outer 0–8 range. The child is therefore out-of-domain for every identified completed path.

## Outer-state interpretation and limits

The State-6 parent stores the child's R0 into U32[FFFF821C]. On the next outer sub_2B4A4 pass, all return classes identified above miss its explicit state comparisons and reach the no-match exit at 0x2B72A.

This is static control flow. The report does not prove selector 0x1A was received, that the response was transmitted, or that the no-match exit is a runtime fault. An intentional response-complete/idle sentinel remains plausible. No flash erase/program primitive is established.

## Exact listing anchors

- State-6 count-below-2 selector-0x1A dispatch: V18 0x2C3FC–0x2C408.
- sub_2F470 entry and early gates: 0x2F470–0x2F49E.
- Early helper/status routes: 0x2F4A0–0x2F522.
- Staged 0x80/0x81/0x82 data-response routes: 0x2F524–0x2F5E4.
- Staged 0x83 / generic-response tail: 0x2F5F2–0x2F6C8.
- sub_2B792 nonzero-R4 contract: 0x2B792–0x2B822.
- Generic sub_2B734/sub_30830 return: V20, 0x2B734–0x2B756, 0x30830–0x30878, 0x2C10C–0x2C162.
- Outer-state no-match exit: 0x2B4A4–0x2B72A.

Disposition: the count-below-2 State-6 selector-0x1A child returns out-of-domain on all traced branches, including the explicit FFFF99E9|0x20 status-byte branch. No state-valued return found. RECORD_ONLY; full flash chain NO-GO.