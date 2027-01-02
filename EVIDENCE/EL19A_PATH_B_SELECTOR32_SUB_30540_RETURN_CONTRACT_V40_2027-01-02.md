# Path-B State-6 selector-0x32 sub_30540 return contract — V40

Date: 2027-01-02  
Status: RECORD_ONLY; full flash chain remains NO-GO.  
Target: stock VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.  
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
Primary listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## Dispatch and function shape

V18's count-below-2 State-6 selector map dispatches primary selector `0x32` to `sub_30540` at `0x30540` (dispatcher compare/target/call at `0x2C450–0x2C458`).

The child spans `0x30540–0x30662), has one RTS at `0x30660), and one common epilogue at `0x3065C–0x30662`. The epilogue restores stack, PR and R14 without assigning R0.

## Initial range and table gates

The child reads the staged first byte `U8[FFFF8005]` at `0x3054C` and copies it to `FFFF2150+0x83C) at `0x30556`.

- If the byte is zero, it branches to the generic error path `loc_30656`.
- If the byte is unsigned greater than `0x0C`, it also branches to `loc_30656`.
- Otherwise it indexes the 16-bit lookup table rooted at `0x14614). A lookup value of `0xFFFF` is the sentinel and branches to the same generic error path.

The error path calls `sub_30830(R4=0x32,R5=0x12)` at `0x30656–0x3065A), then enters the common epilogue. The delay slot sets R5 only and no child instruction overwrites R0. By V20, the child propagates generic `message_update_state` output, outside outer states 0–8.

## Selector-specific status gates

For a nonzero first byte in `1–12` with a non-sentinel lookup value, the child evaluates additional status bits for selected byte values:

- First byte 1: `U8[FFFF35CB+0x23].bit0` must be clear.
- First byte 2: `U8[FFFF3614+4].bit5` must be clear.
- First byte 3 or 7: `U8[FFFF3628+9].bit6` must be clear.
- First byte 4: `U8[FFFF3614+4].bit7` must be clear.
- First byte 5: `U8[FFFF3614+4].bit6` must be clear.
- First byte 6: `U8[FFFF3628+5].bit3` must be clear.
- First byte 8: `U8[FFFF3628+5].bit4` must be clear.

The bit tests use `TST` followed by `BF` to the rejection label, so a set tested bit sets the local rejection flag R6 to 1. Values 9–12 have no extra per-value bit test in this routine. The local flag is stored at `0x305E6`; `TST R6,R6` at `0x305EA) then splits the two response routes.

## Gates clear: direct sub_2B792 return

When the local rejection flag is zero, the child takes `loc_30648`:
- R4 is explicitly loaded with `0x32` at `0x3064A`;
- R5 is `0x78` at `0x3064C`;
- the call at `0x3064E` targets `sub_2B792`;
- its delay slot at `0x30650` sets R6=`3`;
- the child branches directly to the common epilogue at `0x30652`.

No subsequent child instruction overwrites R0. For this call-specific helper route R4 is nonzero (`0x32`) and R6 is nonzero (3). The helper's nonzero-R4 branch:
- returns `U8[FFFF82E4] | 0x80` if E3.bit3 was clear (and is set by the helper);
- also returns `U8[FFFF82E4] | 0x80` if E3.bit3 was already set and the word at `FFFF82E6` is nonzero;
- if E3.bit3 was already set and `FFFF82E6` is zero, calls `sub_30830` but then explicitly overwrites that helper result with literal `0x0A`.

Thus the direct child return is **`0x0A` or `U8[FFFF82E4] | 0x80`**. Both are numerically outside outer states 0–8. The generic helper value on the zero-word sub-branch is not propagated.

This is the nonzero-R4/R6-nonzero helper family already seen on other selector children. It is distinct from the R4-zero helper call in the response-builder route below.

## Gate rejected: response builder and generic finalizer

When one of the selector-specific status bits is set, the child enters `0x305EE–0x30644`:
- it builds a word/table response from the selected lookup entry;
- calls `sub_2B792(R4=0,R5=0,R6=0)` at `0x30634);
- saves the helper's R0 in a stack local in the JSR delay slot at `0x30636);
- reloads that temporary value as R0 at `0x3063C) and calls `sub_2B734` at `0x30640).

The `sub_2B734` call is the finalizer. Its delay slot moves R0 to R5, and the branch at `0x30644) goes to the common epilogue. No later child instruction assigns R0, so this route propagates the generic `message_update_state` return proven by V20, outside outer states 0–8. The earlier `sub_2B792` result is an intermediate response-builder input.

## Return-domain conclusion

Every traced completed path of selector `0x32` / `sub_30540` returns one of:
- generic `sub_30830` message-state output for zero, greater-than-`0x0C`, or lookup-sentinel rejection;
- direct call-specific `sub_2B792(R4=0x32,R6=3)` output: literal `0x0A` or `U8[FFFF82E4] | 0x80`, when selector-specific status gates are clear;
- generic `sub_2B734` message-state output when a selector-specific status gate is set and the response-builder route is selected.

All identified return classes are outside outer states 0–8. The response-builder's earlier `sub_2B792(R4=0,R6=0)` return is temporary and is passed into `sub_2B734`; the latter supplies the final generic message-state return. Selector 0x32 is therefore out-of-domain on all traced completed exits; no return-state semantics are assigned.

The State-6 caller stores raw child R0 into `U32[FFFF821C]`. No live outer-state transition, runtime failure or flash operation is inferred. No ROM, calibration, XML/XDF, A2L, tooling, ECU state or vehicle hardware was changed or tested. RECORD_ONLY; full flash chain NO-GO.

## Exact listing anchors

- State-6 selector-`0x32` dispatch: `0x2C450–0x2C458`.
- Child entry, first-byte copy, zero/range checks: `0x30540–0x30560`.
- Lookup table access and sentinel: `0x30562–0x30576`.
- Per-selector status-bit checks: `0x30578–0x305E4`.
- Local rejection flag and split: `0x305E6–0x305EC`.
- Direct `sub_2B792(R4=0x32,R5=0x78,R6=3)` route: `0x30648–0x30654`.
- Response-builder `sub_2B792(R4=0,R5=0,R6=0)` and final `sub_2B734`: `0x305EE–0x30644`.
- Generic range/table rejection: `0x30656–0x3065A`.
- Common epilogue / sole RTS: `0x3065C–0x30662`.
- Call-specific `sub_2B792` nonzero-R4/R6=3 behavior and generic finalizer bounds: helper body `0x2B792–0x2B822`; V20.

Disposition: selector `0x32` / `sub_30540` returns only generic message-state outputs or the direct nonzero-R4 helper class (`0x0A` or `U8[FFFF82E4] | 0x80`). All identified return classes are outside outer states 0–8. RECORD_ONLY; full flash chain NO-GO.
