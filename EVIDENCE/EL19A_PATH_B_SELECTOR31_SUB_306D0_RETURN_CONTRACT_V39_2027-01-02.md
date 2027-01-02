# Path-B State-6 selector-0x31 sub_306D0 return contract — V39

Date: 2027-01-02  
Status: RECORD_ONLY; full flash chain remains NO-GO.  
Target: stock VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.  
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
Primary listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## Dispatch and function shape

V18's count-below-2 State-6 selector map dispatches primary selector `0x31` to `sub_306D0` at `0x306D0` (dispatcher compare/target/call at `0x2C442–0x2C44A`).

The child spans `0x306D0–0x30810` and has one RTS at `0x3080E`, with the R13 restore in its delay slot. Its common epilogue at `0x30806–0x30810` restores stack, GBR, PR and saved R14/R13; it does not otherwise normalize R0.

## First staged byte is zero

At `0x306E2–0x306EC`, the child reads `U8[FFFF8005]` and copies it to `FFFF2150+0x83C`. If the first staged byte is zero, the `BF/S loc_3076E` branch is not taken and execution follows the response-construction path at `0x306EE–0x30766).

That path calls `sub_2B734` at `0x30766`; its delay slot stores R5 to a stack byte and does not change R0. It then branches directly to the common epilogue, preserving the generic helper return. By V20, this is generic `message_update_state` output (E2 bit4-set byte or SCI1 SCR1 OR `0x84`), outside outer states 0–8.

## Nonzero first byte: range/table rejection

The nonzero path at `loc_3076E` applies two rejection gates:
- unsigned first staged byte greater than `0x0C` branches to `loc_30800`;
- a lookup-word sentinel of `0xFFFF` from the table rooted at `0x14610` also branches to `loc_30800`.

The rejection block calls `sub_30830(R4=0x31,R5=0x12)` at `0x30800–0x30804), then enters the common epilogue. The delay slot loads R5 only, and no subsequent instruction overwrites R0. By V20, the resulting generic message-state return is outside outer states 0–8.

## Nonzero first byte: table-resolved response path

When the first byte is nonzero, no greater than `0x0C`, and its lookup entry is not `0xFFFF`, the routine builds response fields and calls `sub_2B734` at `0x307DA`. The delay slot stores R5 and does not change R0.

The child then explicitly discards that finalizer result:
- `0x307DE`: loads R0 with fixed offset `0x83C`;
- `0x307E0`: reloads the byte at `FFFF2150+0x83C`, which is the original first staged byte copied at `0x306EC);
- `0x307E2`: compares that byte with 1.

Two exits follow:

1. **First staged byte is not 1:** the `BF loc_30806` branch is taken at `0x307E4`. The common epilogue preserves the reloaded first staged byte in R0. Because this route passed the earlier range/table checks, the returned value is exactly the original first staged byte, in `2–12`. Values `2–8` numerically overlap the outer state-number range; `9–12` do not.

2. **First staged byte is 1:** the comparison succeeds and the child continues to build a derived word from response bytes at `FFFF2F00+0x36D/0x36E`. At `0x307F4`, it explicitly loads fixed `R0=0x41C`; the store at `0x307FA` uses that as the destination offset. The branch to the common epilogue does not overwrite R0, so the final child return is fixed **`0x41C`**, not the earlier sub_2B734 result and not the original byte value 1.

## Return-domain conclusion

Every traced completed path of selector `0x31` / `sub_306D0` returns one of:

- generic `message_update_state` output on the zero-first-byte route;
- generic `message_update_state` output on the greater-than-`0x0C` or `0xFFFF` lookup-sentinel error route;
- the original first staged byte `2–12` on a table-resolved response route when it is not 1;
- fixed `0x41C` when a table-resolved response route has first staged byte 1.

This is a **mixed return contract with numeric overlap**: values 2–8 can enter the outer state-number range, while generic outputs, values 9–12 and fixed 0x41C are outside. The semantic meaning of the raw 2–8 values is not assigned. The State-6 caller stores raw child R0 into `U32[FFFF821C]`; no claim is made about a resulting live outer-state transition or runtime failure.

No ROM, calibration, XML/XDF, A2L, tooling, ECU state or vehicle hardware was changed or tested. RECORD_ONLY; full flash chain NO-GO.

## Exact listing anchors

- State-6 selector-`0x31` dispatch: `0x2C442–0x2C44A`.
- Child entry and first staged-byte copy: `0x306D0–0x306EC`.
- Zero-first-byte response and `sub_2B734` call: `0x306EE–0x3076C`.
- Nonzero-byte upper bound and lookup sentinel: `0x3076E–0x30788`.
- Generic rejection and `sub_30830`: `0x30800–0x30806`.
- Table-resolved response finalizer: `0x307D8–0x307DC`.
- Finalizer-result overwrite and original-byte reload: `0x307DE–0x307E4`.
- Fixed `R0=0x41C` derived-word store: `0x307E6–0x307FC`.
- Common epilogue / sole RTS: `0x30806–0x30810`.
- Generic finalizer return bounds: V20.

Disposition: selector `0x31` / `sub_306D0` is mixed: generic out-of-domain returns, raw table-resolved staged-byte returns `2–12` (including numeric overlap 2–8), or fixed `0x41C`. Do not assign undocumented state semantics. RECORD_ONLY; full flash chain NO-GO.
