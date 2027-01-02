# Path-B State-6 selector-0x3B sub_308B0 return contract — V35

Date: 2027-01-02  
Status: RECORD_ONLY; full flash chain remains NO-GO.  
Target: stock VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.  
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
Primary listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## Dispatch condition

The V18 count-below-2 State-6 primary-selector map dispatches selector `0x3B` to `sub_308B0` at `0x308B0` (dispatcher compare/target load/call at `0x2C3BA–0x2C3C4`). The State-6 caller stores the returned child R0 into `U32[FFFF821C]`.

## Function shape and finalizer routes

The child function body is `0x308B0–0x30AD2`, with one RTS at `0x30AD0` and one common epilogue at `loc_30ACA` (`0x30ACA–0x30AD2`). The epilogue adjusts the stack and restores PR/R14; the RTS delay slot restores R13. None of these instructions writes R0.

There are three completed finalizer routes:

1. **First staged byte zero:** the `TST R6,R6` at `0x308C2` followed by `BF/S loc_3094A` at `0x308C4` routes a zero first byte through the staged-table response builder. It appends the response marker and four bytes from the selected pointer, then calls `sub_2B734` at `0x30942`. The delay slot moves R14 into R4. It branches directly to the parent common epilogue at `0x30946`; no later R0 assignment occurs.

2. **Validated nonzero-header response:** the nonzero first-byte path at `0x3094A` follows its staged-byte/table and status gates. Its response-build branches converge on `loc_30ABA` (`0x30ABA`), which calls the nested `sub_30AD4` helper. That helper appends a response marker and the byte at `FFFF2F00+0x456`, then calls `sub_2B734` at `0x30B00`. The delay slot increments R5 only; its epilogue restores GBR/PR and returns with R0 unchanged. The parent then branches from `0x30ABE` to `loc_30ACA`, without changing R0.

3. **Invalid/default response:** branches that fail the table/header/status checks converge at `loc_30AC2`, set R4=`0x3B` and R5=`0x12`, and call `sub_30830` at `0x30AC6`. Its delay slot is NOP; the parent falls through to the common epilogue without an R0 overwrite.

## Header and table gates (path selection only)

The function begins by copying the first staged byte `FFFF8005` into the response workspace at `FFFF2F00+0x456`. If it is zero, the first finalizer route above is taken.

For nonzero first-byte values:
- the second staged byte is copied to response location `FFFF2150+0x248`, and the third to `FFFF2150+0x249`;
- the first byte is compared against `4` at `0x30950`; the `BT/S` at `0x3095E` takes the alternate `loc_30A20` branch for values `>=4`;
- the lower-value path uses the table at `0x14634), the third staged byte and status/descriptor gates. Several invalid/sentinel cases route to `loc_30AC2`;
- the higher-value path checks the `0x15` boundary and its table/status conditions; invalid or out-of-range cases also route to `loc_30AC2`;
- accepted response-build branches converge on `loc_30ABA` and the nested `sub_30AD4) response builder.

These gates determine which response construction runs. They do not assign a state-valued R0.

## Return-value proof

The only parent-level finalizer calls are:
- `sub_2B734` at `0x30942`, for the zero-first-byte response route;
- nested `sub_30AD4` at `0x30ABA`, whose only finalizer is `sub_2B734` at `0x30B00);
- `sub_30830` at `0x30AC6`, for the invalid/default route.

Neither the parent common epilogue nor the nested helper epilogue changes R0 after its finalizer. The response-data and table calculations do not add an explicit state-valued return or fixed R0 override.

By V20, both `sub_2B734` and `sub_30830` propagate generic `message_update_state` output without normalization:
- E2 with bit 4 set, unsigned byte `0x10–0xFF`; or
- SCI1 SCR1 OR `0x84`, unsigned byte `0x84–0xFF).

Therefore every traced completed exit of selector `0x3B` / `sub_308B0` returns the generic out-of-domain message-state result. The nested `sub_30AD4` route does not introduce a different return class.

## Outer-state interpretation and limits

The State-6 caller stores raw child R0 into `U32[FFFF821C]`. On the next outer `sub_2B4A4` invocation, an out-of-domain value misses the explicit state 0–8 comparison chain and reaches the no-match exit. This is a static control-flow consequence only; it does not establish a selector reception, response transmission, runtime fault or flash operation. An intentional response-complete/idle sentinel convention remains possible.

No ROM, calibration, XML/XDF, A2L, tooling, ECU state or vehicle hardware was changed or tested. RECORD_ONLY; full flash chain NO-GO.

## Exact listing anchors

- State-6 selector-`0x3B` dispatch: `0x2C3BA–0x2C3C4`.
- `sub_308B0` entry and zero/nonzero first-byte split: `0x308B0–0x308C8`.
- Zero-first-byte response and direct `sub_2B734` call: `0x308C8–0x30948`.
- Nonzero-header gates and table branches: `0x3094A–0x30AB8`.
- Nested `sub_30AD4` call site: `0x30ABA–0x30AC0`.
- Nested `sub_30AD4` finalizer and preserving epilogue: `0x30AD4–0x30B0A`.
- Parent generic invalid/default finalizer: `0x30AC2–0x30AC8`.
- Parent common epilogue and single RTS: `0x30ACA–0x30AD2`.
- Generic finalizer return proof and outer no-match handling: V20 and V19.

Disposition: selector `0x3B` child `sub_308B0` returns generic out-of-domain message-state R0 on every traced completed path. RECORD_ONLY; full flash chain NO-GO.
