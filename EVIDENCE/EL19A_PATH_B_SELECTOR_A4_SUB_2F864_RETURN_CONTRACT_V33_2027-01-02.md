# Path-B State-6 selector-0xA4 sub_2F864 return contract — V33

Date: 2027-01-02  
Status: RECORD_ONLY; full flash chain remains NO-GO.  
Target: stock VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.  
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
Primary listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## Dispatch condition

The V18 count-below-2 State-6 primary-selector map dispatches selector `0xA4` to `sub_2F864` at `0x2F864` (dispatcher compare/target load/call at `0x2C396–0x2C3A2`). The caller stores raw child R0 to `U32[FFFF821C]`.

## Function shape and common exit

The complete child body `0x2F864–0x2FB62` has one RTS at `0x2FB60` and one common epilogue at `0x2FB52–0x2FB62`. All completed branches converge there. The epilogue restores stack, GBR, PR, and saved registers; it does not assign R0.

The child has these relevant calls:
- `sub_2B792` at `0x2F92C`, `0x2F976`, `0x2F9D8`, and `0x2FA64`;
- `sub_30830` at `0x2F984`;
- `sub_2BD74` at `0x2FA4A` and `0x2FB30`;
- `sub_2B734` at `0x2FAD4` and `0x2FB4E`.

The helper result must be traced separately at each call site: some calls are temporary response-building inputs; one `sub_2B792` call returns directly; and two branches overwrite R0 with fixed store offsets before the common epilogue.

## Direct sub_2B792 status-return branch

The child reads `FFFF9BFF` into R13 at `0x2F8B4–0x2F8B8`. SH-2 `TST` sets T when the masked result is zero; therefore the `BT` at `0x2F8BC` branches when bit 7 is clear, and the `BT` at `0x2F8C2` branches when bit 6 is clear.

The direct helper-return route reaches `loc_2F96E` in either of two ways:
- FFFF9BFF bit 7 is set and bit 6 is clear; or
- bit 7 is clear, staged bytes `FFFF8005/FFFF8006` are `0xFF/0xFE`, and the combined value `(FFFF8007 << 8) + FFFF8008` is not above `0x1FFF`.

At `0x2F96E–0x2F976`, arguments are R4=`0xA4`, R5=`0x78`, R6=`3`. The call is followed by a branch directly to the common epilogue; no later child instruction overwrites R0. This is the direct `sub_2B792` return path.

The call-specific helper contract is resolved from `sub_2B792`:
- R4 is nonzero, so the helper takes its nonzero-R4 route at `0x2B7A2–0x2B7E0).
- If E3.bit3 is clear, the helper sets that bit; because R6=3 is nonzero, it returns the saved `FFFF82E4` byte OR `0x80`.
- If E3.bit3 is already set, it tests the word at `FFFF82E6`. A nonzero word returns `FFFF82E4 | 0x80`; a zero word reaches `sub_30830), but then explicitly overwrites R0 with `0x0A` at `0x2B80E).

Thus the direct child return class is **`0x0A` or `U8[FFFF82E4] | 0x80`**. Both values are outside outer states 0–8. The helper's generic `sub_30830` result on the zero-word branch is temporary and is replaced by `0x0A`.

The other `sub_2B792` calls at `0x2F92C), `0x2F9D8), and `0x2FA64` do not return directly from the child:
- `0x2F92C) is followed by a response-byte store and finalization through `sub_2B734`.
- `0x2F9D8) has its result sign-extended into R4 in the delay slot, then continues through response construction and a later child exit.
- `0x2FA64) is followed by response construction, `sub_2B734`, and the fixed-offset overwrite described below.

## Generic finalizer paths

The validation/default path at `0x2F97E–0x2F988` calls `sub_30830(R4=0xA4,R5=0x12`) and reaches the common epilogue without replacing R0.

The other response-completion paths use `sub_2B734):
- the main staged-response branch reaches `loc_2FB4E) after the `sub_2B792` helper at `0x2F92C);
- the status-clear/alternate response branch calls `sub_2B734` at `0x2FAD4), but then applies the fixed-offset overwrite below;
- the `loc_2FAEC) branch calls `sub_2BD74` to obtain a response-data pointer, uses it to build fields, and then reaches `sub_2B734` at `0x2FB4E).

By V20, `sub_2B734` and `sub_30830` propagate generic `message_update_state` output without normalization: E2 with bit 4 set (`0x10–0xFF)) or SCI1 SCR1 OR `0x84` (`0x84–0xFF)). Those generic return classes are outside outer states 0–8.

## Fixed R0 = 0x674 return

The response branch at `0x2FA48–0x2FA5E` calls `sub_2BD74` at `0x2FA4A` and uses the helper's R0 in arithmetic to form a word stored at `FFFF2150+0x674). Crucially, the child loads `R0=0x674` from `word_2FB6C` at `0x2FA54). The following instructions update R2 and perform the indexed word store; they do not replace R0. The branch at `0x2FA5C` goes directly to the common epilogue.

The child therefore returns fixed **`0x674`**, not the `sub_2BD74` result. The value is an indexed store offset in this path; its broader semantic meaning is not assigned. It is outside outer states 0–8.

## Fixed R0 = 0x8D return after status-byte update

The branch selected at `0x2F9C8–0x2F9CC` when bit 3 of `FFFF34C1+0x8D` is set builds a response through `sub_2B734` at `0x2FAD4). After that finalizer returns, the child:
- reads `U8[FFFF34C1+0x8D]` into R0 at `0x2FADE`;
- clears bit 2 with `AND #0xFB` at `0x2FAE0`;
- moves the masked byte to R2;
- reloads the fixed index `R0=0x8D` at `0x2FAE4–0x2FAE6`;
- branches to the common epilogue with the masked byte stored back in the delay slot at `0x2FAEA).

Thus the final child return is fixed **`0x8D`**, not the masked status byte and not the earlier `sub_2B734` result. It is outside outer states 0–8.

## Return-domain conclusion

Every traced completed exit of selector `0xA4` / `sub_2F864` returns one of:
- generic `message_update_state` output from `sub_2B734` / `sub_30830`;
- `0x0A` or `U8[FFFF82E4] | 0x80` from the direct `sub_2B792(R4=0xA4,R6=3)` branch;
- fixed `0x674`;
- fixed `0x8D`.

All identified classes lie outside outer states 0–8. No explicit 0–8 child return was identified. The State-6 caller stores the raw child R0 into `U32[FFFF821C]`; an out-of-domain value misses the outer explicit state-0-to-8 equality chain on the next `sub_2B4A4` pass. This is a static control-flow consequence, not proof of a live transaction, runtime failure, or flash operation. An intentional response-complete/idle sentinel convention remains possible.

No ROM, calibration, XML/XDF, A2L, tooling, ECU state or vehicle hardware was changed or tested. RECORD_ONLY; full flash chain NO-GO.

## Exact listing anchors

- State-6 selector-`0xA4` dispatch: `0x2C396–0x2C3A2`.
- `sub_2F864` entry/header staging and selector dispatch: `0x2F864–0x2F8B4`.
- FFFF9BFF bit gates and direct-helper preconditions: `0x2F8B4–0x2F96E`.
- Direct `sub_2B792(R4=0xA4,R6=3)` call and epilogue branch: `0x2F96E–0x2F97C`.
- Generic validation/default path: `0x2F97E–0x2F988`.
- Call-specific `sub_2B792) helper return logic: `0x2B7A2–0x2B81A`.
- Fixed `R0=0x674` store/return path: `0x2FA48–0x2FA5E`.
- Fixed `R0=0x8D` status update/return path: `0x2FAD4–0x2FAEA`.
- Generic `sub_2B734) and `sub_30830) response tails: `0x2FB4E–0x2FB50`, `0x2F97E–0x2F988`.
- Single common epilogue / RTS: `0x2FB52–0x2FB62`.
- Generic finalizer and outer no-match proofs: V20 and V19.

Disposition: selector `0xA4` child `sub_2F864` returns out-of-domain values on every traced completed path; the direct helper result and both fixed-offset overwrites are explicitly distinguished from temporary helper/response values. RECORD_ONLY; full flash chain NO-GO.
