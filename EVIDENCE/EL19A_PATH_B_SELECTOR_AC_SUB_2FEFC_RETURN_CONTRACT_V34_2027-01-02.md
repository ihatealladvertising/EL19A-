# Path-B State-6 selector-0xAC sub_2FEFC return contract — V34

Date: 2027-01-02  
Status: RECORD_ONLY; full flash chain remains NO-GO.  
Target: stock VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.  
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
Primary listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## Dispatch condition

The V18 count-below-2 State-6 primary-selector map dispatches selector `0xAC` to `sub_2FEFC` at `0x2FEFC` (dispatcher compare/target load/call at `0x2C3A8–0x2C3B4`). The State-6 caller stores the returned child R0 into `U32[FFFF821C]`.

## Function shape and exits

The child body spans `0x2FEFC–0x3052A`. The pinned listing shows one RTS at `0x30528) and a common epilogue at `loc_3051A` (`0x3051A–0x3052A`). The epilogue adjusts the stack and restores PR/R14/R13/R12/R11/R10/R9; it does not write R0.

The complete function's return convergences are:
- direct early branch to `loc_3051A` at `0x2FF2A`;
- generic error branch after `sub_30830` at `0x2FF52–0x2FF58);
- response-completion branch after finalization and fixed-offset stores at `0x30502–0x30510);
- generic error/default branch through `sub_30830) at `0x30512–0x30518).

## Early fixed R0 = 0x83C branch

The child reads the first staged byte from `FFFF8005` at `0x2FF1C), zero-extends it, loads `R0=0x83C` at `0x2FF22), and compares it with the zero-extended threshold `0x81` at `0x2FF24).

If the staged byte is below `0x81`, control does not take `BT/S loc_2FF2E) and reaches the direct branch at `0x2FF2A`. The child reaches the common epilogue with R0 still equal to **`0x83C`**. The compare delay/next instruction stores the staged byte into the response workspace, but does not alter R0.

This is a fixed response-workspace offset return, not a status byte or an outer state.

## Generic sub_30830 return branches

Two branches complete through `sub_30830):

- The early invalid-descriptor branch at `0x2FF4E–0x2FF58` calls `sub_30830(R4=0xAC,R5=0x12)`, then branches directly to the common epilogue. Its delay slot only loads R5; R0 is not overwritten.
- The final default/error branch at `0x30512–0x30518` calls `sub_30830(R4=0xAC,R5=0x12)` and falls through to the same epilogue. Its delay slot only loads R5; R0 is not overwritten.

By V20, `sub_30830` propagates generic `message_update_state` output without normalization: E2 with bit 4 set (`0x10–0xFF)) or SCI1 SCR1 OR `0x84` (`0x84–0xFF)). Both classes are outside outer states 0–8.

## Response-completion path: fixed R0 = 0x372

The staged-data and descriptor branches converge on `loc_304D4), which tests a stack-local status byte at `0x305`. A zero local value takes the generic `sub_30830` route at `0x30512). A nonzero value enters the response-completion builder.

The response-completion builder:
- prepares the response fields and invokes `sub_2BD74` at `0x3048A) on one subpath; that helper's R0 is copied to R5 and used as data in the continuing response construction, not returned;
- reaches `sub_2B734` at `0x30502), with its delay slot incrementing R5 only;
- after `sub_2B734` returns, explicitly loads `R0=0x83C` at `0x30506), then loads `R0=0x372` at `0x3050C);
- branches to `loc_3051A` at `0x3050E), with delay-slot instruction `0x30510` storing the response byte to `FFFF2F00+0x372).

Thus the final child R0 on this path is fixed **`0x372`**, not the preceding `sub_2B734` result and not the `sub_2BD74` data value. The constant is used as the final table/store offset and is preserved by the common epilogue.

By V20, `sub_2B734` propagates generic `message_update_state` output; that temporary result is replaced before the child returns.

## Return-domain conclusion

Every traced completed path of selector `0xAC` / `sub_2FEFC` returns one of:
- fixed `0x83C` from the early staged-byte-below-`0x81` branch;
- generic message-state output from either `sub_30830` branch;
- fixed `0x372` from the completed-response branch after the `sub_2B734` call.

All identified values/classes lie outside outer states 0–8. The State-6 caller stores raw R0 into `U32[FFFF821C]`; the out-of-domain values miss the explicit outer state-0-to-8 comparison chain on the next `sub_2B4A4` pass. This is a static control-flow consequence, not proof of a received selector, transmitted response, runtime fault, or flash operation. An intentional response-complete/idle sentinel convention remains possible.

No ROM, calibration, XML/XDF, A2L, tooling, ECU state or vehicle hardware was changed or tested. RECORD_ONLY; full flash chain NO-GO.

## Exact listing anchors

- State-6 selector-`0xAC` dispatch: `0x2C3A8–0x2C3B4`.
- Initial staged-byte threshold and fixed `R0=0x83C` branch: `0x2FF1C–0x2FF2C`.
- Early generic `sub_30830` branch: `0x2FF4E–0x2FF58`.
- Stack-local result gate: `0x304D0–0x304DA`.
- `sub_2BD74` response-data call: `0x30484–0x304A8`.
- `sub_2B734` finalizer and fixed `R0=0x372` override: `0x30500–0x30510`.
- Final generic `sub_30830` branch: `0x30512–0x30518`.
- Single common epilogue / RTS: `0x3051A–0x3052A`.
- Generic helper return proof and outer no-match handling: V20 and V19.

Disposition: selector `0xAC` child `sub_2FEFC` returns fixed `0x83C`, generic message-state output, or fixed `0x372` on every traced completed path. All are outside outer states 0–8. RECORD_ONLY; full flash chain NO-GO.
