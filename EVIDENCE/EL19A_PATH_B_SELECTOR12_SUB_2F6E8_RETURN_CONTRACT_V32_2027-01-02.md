# Path-B State-6 selector-0x12 sub_2F6E8 return contract — V32

Date: 2027-01-02  
Status: RECORD_ONLY; full flash chain remains NO-GO.  
Target: stock VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.  
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
Primary listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## Dispatch condition

The V18 count-below-2 State-6 primary-selector map dispatches selector `0x12` to `sub_2F6E8` at `0x2F6E8` (dispatcher compare/target load/call at `0x2C35C–0x2C366`). The dispatcher common tail reaches `0x2C558`; the State-6 caller stores raw child R0 into `U32[FFFF821C]`.

## Validation and response split

The child copies the three staged header bytes from `FFFF8005..FFFF8007` into working/response state, then applies the following selector validation:

- First staged byte, `FFFF8005`, must equal `1` (`0x2F71E–0x2F724`).
- Second staged byte, `FFFF8006`, must equal `1` (`0x2F728–0x2F72E`).
- Third staged byte, `FFFF8007`, must be unsigned `>= 0x81` (`0x2F730–0x2F736`).
- The byte at `FFFF2F00+0x372` must equal that third staged byte (`0x2F738–0x2F740`).

A failed gate branches to `loc_2F820`, which calls `sub_30830(R4=0x12,R5=0x12)` at `0x2F820–0x2F826`.

A passed gate constructs the response fields and reaches `sub_2B734` at `0x2F818`; the delay slot at `0x2F81A` saves R0 to a stack local and does not change it. The subsequent branch reaches the common epilogue.

## Call and return inventory

The complete pinned listing body `0x2F6E8–0x2F83C` has:
- one success finalizer call to `sub_2B734` at `0x2F818`;
- one validation/default finalizer call to `sub_30830` at `0x2F824`;
- one RTS at `0x2F83A), with R8 restored in its delay slot at `0x2F83C`;
- no alternate RTS or other return epilogue.

The success finalizer's delay slot stores the helper's R0 to a stack local. That local is not loaded into R0 on the way out. The failure finalizer's delay slot moves R4 to R5, also leaving R0 untouched.

The common epilogue at `0x2F828–0x2F83C` adjusts the stack and restores GBR, PR and saved registers only; it does not assign R0. Thus each branch returns the value produced by its selected finalizer.

## Return-domain conclusion

By V20, both finalizer families propagate the generic `message_update_state` R0 without normalizing it:
- E2 with bit 4 set, unsigned byte `0x10–0xFF`; or
- SCI1 SCR1 OR `0x84`, unsigned byte `0x84–0xFF`.

Both classes are outside outer states 0–8. Therefore every traced completed selector-`0x12` path returns a generic out-of-domain message-state value. No explicit 0–8 return, fixed state-valued override, or helper-result replacement is present.

The State-6 caller stores that raw child R0 into `U32[FFFF821C]`. When consumed by the next outer `sub_2B4A4` pass, an out-of-domain value misses the explicit state 0–8 equality chain and reaches its no-match exit. This is static control flow only; no selector receipt, response transmission, runtime fault or flash operation is inferred. An intentional response-complete/idle sentinel convention remains possible.

No ROM, calibration, XML/XDF, A2L, tooling, ECU state or vehicle hardware was changed or tested. RECORD_ONLY; full flash chain NO-GO.

## Exact listing anchors

- State-6 selector-`0x12` dispatch: `0x2C35C–0x2C366`.
- Header copy and first selector gate: `0x2F700–0x2F728`.
- Remaining staged-byte and table-identity gates: `0x2F728–0x2F740`.
- Success response and `sub_2B734`: `0x2F742–0x2F81A`.
- Validation/default `sub_30830`: `0x2F820–0x2F826`.
- Common epilogue and single RTS: `0x2F828–0x2F83C`.
- Generic finalizer return proof: V20 `sub_2B734` / `sub_30830` / `message_update_state`.
- Outer no-match handling: V19 `sub_2B4A4` admission map.

Disposition: selector `0x12` child `sub_2F6E8` returns generic out-of-domain message-state R0 on every traced completed path. RECORD_ONLY; full flash chain NO-GO.
