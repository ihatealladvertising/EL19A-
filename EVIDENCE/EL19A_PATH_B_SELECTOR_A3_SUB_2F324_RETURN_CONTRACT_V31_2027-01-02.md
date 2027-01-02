# Path-B State-6 selector-0xA3 sub_2F324 return contract — V31

Date: 2027-01-02  
Status: RECORD_ONLY; full flash chain remains NO-GO.  
Target: stock VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.  
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
Primary listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## Dispatch condition

The V18 count-below-2 State-6 primary-selector map dispatches selector `0xA3` to `sub_2F324` at `0x2F324` (dispatcher compare/target load/call at `0x2C34C–0x2C356`). The caller's common dispatcher tail then reaches `0x2C558`; the State-6 caller stores the raw child R0 into `U32[FFFF821C]`.

## Call and return inventory

The complete pinned listing body `0x2F324–0x2F45C` contains:
- exactly two JSR call sites: `0x2F34C` to `sub_21BE4`, and `0x2F444` to `sub_2B734`;
- exactly one RTS: `0x2F45A`, with the register-restore delay slot at `0x2F45C`;
- no alternate return instruction or second epilogue within the function body.

The first helper's R0 is not the function return. The JSR at `0x2F34C` has delay-slot instruction `0x2F34E: mov #3,r0`; the subsequent `0x2F35C: extu.w r0,r4` consumes that fixed value. Whatever value `sub_21BE4` placed in R0 is overwritten before it can become a return.

The body then performs its bounded table/state loops and stages response fields. Internal branch paths converge at `loc_2F430`; no branch bypasses the finalizer and returns directly.

## Finalizer and R0 preservation

At `0x2F442`, the child loads the `sub_2B734` target. It calls that helper at `0x2F444`; its delay slot at `0x2F446` moves R13 into R5 and does not assign R0.

After the helper returns, the child executes only:
- stack adjustment at `0x2F448`;
- GBR restore at `0x2F44A`;
- PR restore at `0x2F44C`;
- saved R14/R13/R12/R11/R10/R9 restores at `0x2F44E–0x2F458`;
- RTS at `0x2F45A`, with R8 restored in its delay slot `0x2F45C`.

None of these instructions assigns R0. Therefore the single completed return path propagates the R0 produced by `sub_2B734`.

By V20, `sub_2B734` propagates `message_update_state` R0 without normalization. The generic result is either E2 with bit4 set (unsigned byte `0x10–0xFF`) or SCI1 SCR1 OR `0x84` (unsigned byte `0x84–0xFF`). Both classes lie outside the outer State-0-to-8 domain.

## Return-domain conclusion

For every traced completed path through selector `0xA3` / `sub_2F324`, final child R0 is the generic `sub_2B734` message-state result. No explicit 0–8 return, fixed status override, or helper-result normalization is present.

The State-6 caller stores this out-of-domain value in `U32[FFFF821C]`. On the next outer `sub_2B4A4` invocation, it misses the explicit 0–8 comparison chain and reaches the outer no-match exit. This is a static control-flow consequence only; it does not establish a received selector, transmitted message, runtime fault, or flash operation. An intentional response-complete/idle sentinel convention remains possible.

No ROM, calibration, XML/XDF, A2L, tooling, ECU state or vehicle hardware was changed or tested. RECORD_ONLY; full flash chain NO-GO.

## Exact listing anchors

- State-6 selector-`0xA3` dispatch: `0x2C34C–0x2C356`.
- `sub_2F324` entry and first helper call: `0x2F324–0x2F35C`.
- First helper's R0 overwrite in delay slot: `0x2F34C–0x2F35C`.
- Internal loops and convergence: `0x2F360–0x2F442`.
- Final `sub_2B734` call and delay slot: `0x2F442–0x2F446`.
- Single common epilogue / RTS: `0x2F448–0x2F45C`.
- Generic finalizer return proof: V20 `sub_2B734` / `message_update_state`.
- Outer no-match handling: V19 `sub_2B4A4` admission map.

Disposition: selector `0xA3` child `sub_2F324` returns generic out-of-domain message-state R0 on every traced completed path. RECORD_ONLY; full flash chain NO-GO.
