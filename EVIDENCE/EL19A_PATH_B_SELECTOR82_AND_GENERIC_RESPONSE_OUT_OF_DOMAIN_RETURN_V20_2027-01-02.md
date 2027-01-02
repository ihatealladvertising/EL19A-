# Path-B selector-82 and generic response out-of-domain returns — V20

Date: 2027-01-02  
Status: **RECORD_ONLY**; full flash chain remains **NO-GO**.  
Target: stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.  
ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
Primary listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## Result

V18 traced the State-6 `sub_2C2C0` dispatcher and established that its common epilogue preserves the selected child’s `R0`. V19 established that the next outer `sub_2B4A4` pass explicitly recognizes only values 0–8 and that other nonzero values pass the switch and exit at `0x2B72A`.

This pass closes the two leading raw-return classes:

1. Generic response-builder returns are necessarily outside 0–8.
2. Dedicated primary selector `0x82` returns are necessarily outside 0–8 on **both** of its `sub_30688` branches.

The static path is now conclusive: when these child routes return, the exact value written to `U32[FFFF821C]` is not one of the outer routine’s explicit state numbers. The next outer call therefore has no matching state branch and exits through `0x2B72A`. The code may use this as a deliberate idle/sentinel convention; no runtime consequence is inferred.

## Generic response return proof

State-6 generic routes reach `sub_30830`. The helper constructs the staged response and calls `sub_2B734` at `0x30870`; the JSR delay slot stores the returned byte to `FFFF8214`. The wrapper epilogue at `0x30874–0x30878` restores `GBR/PR` and returns without replacing `R0`.

`sub_2B734` calls `message_update_state` at `0x2B74E` and then returns without altering the resulting `R0` at `0x2B752–0x2B754`.

The decisive return logic is `message_update_state@0x2C10C`:

- It tests phase `U32[FFFF8220]` at `0x2C118–0x2C11C`.
- At `0x2C14A–0x2C154`, if phase is nonzero it reads `FFFF82E2` and tests bit 4.
- If phase is nonzero and `FFFF82E2.bit4=1`, the branch to `0x2C15C` bypasses the SCR1 OR path. `R0` remains the byte loaded from `FFFF82E2`. Because bit 4 is set, its unsigned byte value is in `0x10–0xFF`; it cannot equal any state 0–8.
- If phase is zero, or phase is nonzero with `FFFF82E2.bit4=0`, control reaches `0x2C156`: it reads SCI1 SCR1, ORs `0x84`, writes it back, and returns that result in `R0`. The resulting byte has bits 7 and 2 set (unsigned `0x84–0xFF)); after the SH byte-load/sign-extension semantics it remains unequal to every outer state 0–8.

Therefore every completed `message_update_state` return class is out-of-domain for the outer `FFFF821C` state switch. There is no intervening normalization in `sub_2B734` or `sub_30830`.

## Selector 0x82: both child branches

The dedicated selector `0x82` route is selected by `sub_2C2C0` when `FFFF8444.bit7=0` and `FFFF8444.bit6=0` (`0x2C2EE–0x2C30E`). It calls `sub_30688`.

At `0x30692–0x30696`, `sub_30688` reads `FFFF82E2` and tests bit 3.

### E2.bit3 set

- Builds the selector-specific response field and calls `sub_2B734` at `0x306A8–0x306AC`.
- Reads E3 (`FFFF82E3`) at `0x306B0`.
- ORs `0x40` into that byte at `0x306B2`.
- Stores the updated byte back to E3 in the branch delay slot at `0x306B6`.
- Reaches the common epilogue `0x306C0–0x306C4` without changing `R0`.

The return therefore has bit 6 set, with unsigned byte range `0x40–0xFF`; it is outside the outer state range 0–8.

### E2.bit3 clear

- Calls `sub_30830` with `R4=0x82` and `R5=0x10` at `0x306B8–0x306BE`.
- Falls through to the same `sub_30688` epilogue at `0x306C0–0x306C4`.
- As proved above, the generic helper returns either E2 with bit 4 set or SCR1 with bits 7 and 2 set. Both are outside 0–8.

Thus both branches of the dedicated selector-`0x82` handler return values that miss outer-state admission.

## Combined with outer-state switch

The outer `sub_2B4A4` checks:
- `0x2B4AE–0x2B4B2`: state 2,
- `0x2B566–0x2B570`: state 4,
- `0x2B66A–0x2B676`: state 1 and then State-2 commit,
- `0x2B678–0x2B6B8`: state 3 and progression/phase split,
- `0x2B6BA–0x2B6D8`: state 8,
- `0x2B6DA–0x2B70E`: state 0 and state 5,
- `0x2B710–0x2B728`: state 6 and state 7.

For an out-of-domain nonzero value returned from State 6, none of these equality tests matches; control exits at `0x2B72A`. No coercion to state 0 or another recognized value is present in this path.

## Interpretation limits

- **Proven:** these helper and selector-82 returns are out-of-domain relative to the outer state equality tests; the raw value is stored to `FFFF821C`; the next outer invocation has no matching state handler and exits.
- **Not proven:** that any selector is ever received or executed; that the out-of-domain value persists unchanged across all other writers; that the resulting no-match exit is a fault, deadlock, or unsafe operating state; or that this behavior is unintended. A deliberate idle/sentinel return convention remains plausible.
- **Not a flash finding:** response construction, checksum, SCI register updates, and these state returns do not establish erase/program commands or a full flash programming chain.

## Exact listing anchors

- State-6 caller and raw `R0` store: `0x2B714–0x2B71A`.
- State-6 selector-82 special-gate route: `0x2C2C0–0x2C32A`.
- Generic response builder and unmodified return: `0x30830–0x30878`.
- Response-finalize/checksum/state-update sequence: `0x2B734–0x2B756`.
- Generic state return branch and SCI1 update: `0x2C10C–0x2C162`.
- Selector-82 E2.bit3 branches and E3.bit6 return: `0x30688–0x306C6`.
- Outer-state comparisons and no-match exit: `0x2B4A4–0x2B72A`.

**Disposition:** the generic message-state return and both selector-82 child branches are proven out-of-domain for the outer state switch. Preserve as an observed-in-code return/sentinel contract, not as a proven runtime failure. Remaining State-6 child routines still need individual exit auditing. RECORD_ONLY; full flash chain NO-GO.
