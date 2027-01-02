# Path-B State-6 selector-0x33 sub_2FB8C return contract — V41

Date: 2027-01-02  
Status: RECORD_ONLY; full flash chain remains NO-GO.  
Target: stock VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.  
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
Primary listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## Dispatch and terminal structure

V18's count-below-2 State-6 selector map dispatches primary selector `0x33` to `sub_2FB8C` at `0x2FB8C` (dispatcher compare/target/call at `0x2C45E–0x2C466`).

The routine has no local RTS epilogue. Its two terminal paths are tail calls:
- accepted response: `JMP sub_2B734` at `0x2FC42`;
- rejected/invalid input: `BRA sub_30830` at `0x2FC48`, with delay-slot R5=`0x12`.

These tail transfers preserve the caller's PR so the selected generic helper returns directly to the State-6 dispatcher caller. Under V20, both helpers propagate the same generic `message_update_state` R0 class.

## Input range and table validation

The routine reads the staged first byte `U8[FFFF8005]` at `0x2FB92`, zero-extends it, and copies it to `FFFF2150+0x83C` in the delay slot at `0x2FB9C).

It applies these gates:
- The byte must be at least 1. `CMP/GE #1` followed by `BF/S loc_2FC46` at `0x2FB98–0x2FB9A` rejects zero.
- The byte must be no greater than 10. `CMP/GT #0x0A` followed by `BT loc_2FC46` at `0x2FB9E–0x2FBA2` rejects values above 10.
- The 16-bit lookup entry indexed from the table rooted at `0x14614` must not equal `0xFFFF`. The sentinel compare and rejection branch are at `0x2FBA4–0x2FBB6`.

Any failed gate reaches `loc_2FC46`, sets R4=`0x33`, and tail-branches to `sub_30830(R5=0x12)`. The delay slot at `0x2FC4A` sets R5; R0 is the helper return.

## Per-value status gates and response flag

For table-resolved staged values 1–10, the routine computes a one-byte response flag in R7:

- Value 1 tests `U8[FFFF35CB+0x24].bit5` at `0x2FBBE–0x2FBC6`. Because `BF` branches when T=0 and `TST #0x20` sets T when the bit is clear, a **set** bit takes the flag-1 route.
- Value 2 branches directly to the flag-1 route at `0x2FBCA–0x2FBCC`; no additional status bit is tested.
- Values 3 and 7 test `U8[FFFF3614+4].bit4` at `0x2FBD6–0x2FBDC). A set bit takes the flag-1 route.
- Value 4 tests `U8[FFFF3614+4].bit7` at `0x2FBE4–0x2FBEA`. A set bit takes the flag-1 route.
- Value 5 tests `U8[FFFF3614+4].bit6` at `0x2FBF2–0x2FBF8`. A set bit takes the flag-1 route.
- Value 6 branches directly to the flag-1 route at `0x2FBFA–0x2FC00`; no additional status bit is tested.
- Value 8 tests `U8[FFFF3628+5].bit4` at `0x2FC06–0x2FC0C`. A set bit takes the flag-1 route.
- Values 9 and 10 fall through to the flag-0 route.

At `loc_2FC12`, R7 is explicitly set to 1. At `loc_2FC0E`, R7 is explicitly set to zero in the branch delay slot. These are response fields, not function return values.

## Accepted response and generic terminal helper

The common response builder at `0x2FC14–0x2FC40` appends:
- marker byte `'s'`;
- the original staged first byte (1–10);
- the computed one-byte flag (0 or 1).

It then loads the `sub_2B734` target and performs a tail `JMP` at `0x2FC42). The delay slot at `0x2FC44` loads the current SCI index byte into R4; it does not replace the generic finalizer result because the helper has not yet been entered. No local return or post-helper R0 normalization exists.

By V20, `sub_2B734` returns `message_update_state` output: E2 with bit4 set (unsigned byte `0x10–0xFF`) or SCI1 SCR1 OR `0x84` (unsigned byte `0x84–0xFF`). Both classes are outside outer states 0–8.

## Rejection terminal helper

All zero, above-10, and missing-table-entry cases converge at `loc_2FC46`. It loads R4=`0x33` and tail-branches to `sub_30830` at `0x2FC48`; the delay slot sets R5=`0x12`. By V20, `sub_30830` propagates the same generic `message_update_state` output classes, also outside outer states 0–8.

## Return-domain conclusion

Every traced completed path of selector `0x33` / `sub_2FB8C` ends in either:
- tail `JMP sub_2B734` for a valid staged value 1–10 and table entry; or
- tail `BRA sub_30830` for zero, out-of-range, or table-sentinel input.

Both terminal helpers return generic message-state R0 outside outer states 0–8. The per-value status checks affect only the response flag appended to the message; they do not create a child-owned state-valued R0. There is no direct numeric return, no local R0 override, and no independent return epilogue.

The State-6 caller receives the selected helper's raw R0 and stores it into `U32[FFFF821C]`. An out-of-domain value misses the outer explicit state 0–8 equality chain on the next `sub_2B4A4` invocation. This is a static control-flow consequence only; no live selector reception, response transmission, runtime fault, or flash operation is inferred. An intentional response-complete/idle sentinel convention remains possible.

No ROM, calibration, XML/XDF, A2L, tooling, ECU state or vehicle hardware was changed or tested. RECORD_ONLY; full flash chain NO-GO.

## Exact listing anchors

- State-6 selector-`0x33` dispatch: `0x2C45E–0x2C466`.
- Staged-byte read/copy and minimum/range gates: `0x2FB8C–0x2FBA2`.
- Lookup-table sentinel test: `0x2FBA4–0x2FBB6`.
- Per-value status gates and R7 flag selection: `0x2FBB8–0x2FC14`.
- Response-field builder: `0x2FC14–0x2FC40`.
- Tail `JMP sub_2B734` and delay slot: `0x2FC42–0x2FC44`.
- Generic rejection tail `BRA sub_30830`: `0x2FC46–0x2FC4A`.
- Generic helper return bounds: V20.

Disposition: selector `0x33` / `sub_2FB8C` has a single return domain: generic out-of-domain message-state R0 via `sub_2B734` or `sub_30830`. No state-valued return was identified. RECORD_ONLY; full flash chain NO-GO.
