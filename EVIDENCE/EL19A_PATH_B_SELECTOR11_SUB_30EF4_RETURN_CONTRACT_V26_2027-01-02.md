# Path-B selector-0x11 sub_30EF4 return contract — V26

Date: 2027-01-02
Status: RECORD_ONLY; full flash chain remains NO-GO.
Target: stock VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.
Primary listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## Dispatch condition

V18 identifies the count-below-2 State-6 primary-selector 0x11 route to sub_30EF4 at 0x30EF4. The larger-count State-6 cases do not use this direct route; they fall through to the count-dependent default or one of the special count routes.

The child sets GBR=FFFF8105, reads secondary byte FFFF8004 through base FFFF8003 at 0x30EFE, and compares it with 0x80.

## Branch 1 — secondary byte 0x80

When FFFF8004==0x80:
- reads the current staging cursor from FFFF8105;
- writes the word IVECT1=0 to FFFFB616 at 0x30F0A–0x30F10;
- appends response byte 0x51 ('Q') to the message buffer at cursor+5 (0x30F12–0x30F1C);
- calls sub_2B734 at 0x30F22, with delay slot ADD #1,R5.

sub_2B734 calls message_finalize_fields, message_buffer_checksum, then message_update_state; it returns the latter's R0 without normalization. The caller has no later assignment to R0. Its epilogue only restores GBR and PR.

Final return: generic message_update_state output. By V20, that is either E2 with bit4 set or SCI1 SCR1 OR 0x84; both are outside outer states 0–8.

## Branch 2 — every secondary byte other than 0x80

At 0x30F08, a non-match branches to loc_30F2A:
- loads sub_30830;
- sets R4=0x11, with delay slot R5=0x12;
- calls the generic message builder at 0x30F2E;
- returns through the same epilogue 0x30F32–0x30F36, with no subsequent R0 normalization.

By V20, sub_30830 also propagates the message_update_state out-of-domain result.

Final return: generic message_update_state output, outside outer states 0–8.

## Return contract

| Secondary FFFF8004 | Child path | Final R0 | Outer-state compatibility |
|---|---|---|---|
| 0x80 | append 0x51, call sub_2B734 | message_update_state result | Out-of-domain |
| Any other byte | sub_30830(R4=0x11,R5=0x12) | message_update_state result | Out-of-domain |

There is no explicit 0–8 return or selector-dependent state code in either branch. Both paths return a generic peripheral/message state value and rely on the same outer no-match behaviour described in V19/V20. This does not prove a live failure or unintended lockup; it may be an intentional terminal/idle sentinel after the response path.

## Exact listing anchors

- State-6 count-below-2 selector-0x11 dispatch: V18 0x2C3EC–0x2C3FA.
- sub_30EF4 selector read and comparison: 0x30EF4–0x30F08.
- Secondary-0x80 response append and shared finalizer: 0x30F0A–0x30F26.
- Generic alternate response route: 0x30F2A–0x30F30.
- Common epilogue: 0x30F32–0x30F38.
- Shared generic return chain: sub_2B734 at 0x2B734–0x2B756; message_update_state at 0x2C10C–0x2C162; sub_30830 at 0x30830–0x30878.

Disposition: the State-6 selector-0x11 child is fully out-of-domain on both secondary-byte branches. No special state-valued return was found. RECORD_ONLY; full flash chain NO-GO.