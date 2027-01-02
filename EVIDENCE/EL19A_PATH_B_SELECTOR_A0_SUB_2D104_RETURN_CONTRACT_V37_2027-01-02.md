# Path-B State-6 selector-0xA0 sub_2D104 return contract — V37

Date: 2027-01-02  
Status: RECORD_ONLY; full flash chain remains NO-GO.  
Target: stock VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.  
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
Primary listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## Dispatch condition and function shape

V18's count-below-2 State-6 primary-selector map dispatches selector `0xA0` to `sub_2D104` at `0x2D104` (compare/target/call at `0x2C46C–0x2C478`). The child reads the staged first byte from `FFFF8005` and works with a status byte at `FFFF34C1+0x7A`.

The child spans `0x2D104–0x2D436), has one RTS at `0x2D434), and one common epilogue at `0x2D428–0x2D436`. The epilogue restores stack, GBR, PR and saved registers; it does not assign R0.

## Status-byte admission and generic rejection

The initial status byte `U8[FFFF34C1+0x7A]` is loaded into R4 at `0x2D11E). The staged first byte is tested against recognized values and data subtypes. The child prepares/updates response status and eventually writes R4 into `FFFF34C1+0x7A) at `0x2D292).

It reloads that byte into R13 and tests bit 3 at `0x2D294–0x2D29A`:
- If bit 3 is clear, the child branches to `loc_2D41E), calls `sub_30830(R4=0xA0,R5=0x12)`, then reaches the common epilogue. No later child instruction overwrites R0; this path propagates the generic helper result.
- If bit 3 is set, processing continues to the secondary flag gate at `loc_2D2A0`.

By V20, the `sub_30830` result is generic `message_update_state` output: E2 with bit4 set (`0x10–0xFF)) or SCI1 SCR1 OR `0x84` (`0x84–0xFF)). Both are outside outer states 0–8.

## Secondary status gate: direct sub_2B792 return

At `0x2D2A0–0x2D2A8`, the child tests bit 5 of `U8[FFFF34B2]`. If bit 5 is clear, it branches to `loc_2D40E` and calls:

- `sub_2B792(R4=0xA0,R5=0x78,R6=5)` at `0x2D416);
- delay slot `0x2D418` sets R6 to 5;
- branch at `0x2D41A` goes directly to the common epilogue.

No child instruction after this call changes R0. The call-specific `sub_2B792` route is the nonzero-R4 branch (R4=`0xA0`) with nonzero R6 (5):
- if E3.bit3 is clear, the helper sets that bit and returns `U8[FFFF82E4] | 0x80`;
- if E3.bit3 is already set and the word at `FFFF82E6` is nonzero, it also returns `U8[FFFF82E4] | 0x80`;
- if E3.bit3 is already set and the word at `FFFF82E6` is zero, the helper invokes `sub_30830` but overwrites its result with literal `0x0A`.

Thus the direct helper-return class is **`0x0A` or `U8[FFFF82E4] | 0x80`**. Both are numerically outside outer states 0–8. The generic helper value on the zero-word sub-branch is not propagated.

## Secondary status gate: accepted response path and fixed R0 = 0x90

If bit 5 of `U8[FFFF34B2]` is set, the child enters its extended response-building branch at `loc_2D2AC`. The internal header/status dispatch covers staged values including `0x03`, `0x06`, `0x70`, `0x81`, `0x82`, `0x84`, `0x85), `0x88`, `0x92), and `0x94`, plus its fallback status-update path. The branches converge through `loc_2D3B2).

The converged route:
1. Calls `sub_2B792(R4=0,R5=0,R6=0)` at `0x2D3D6`. This clears the relevant E3/E2 flag bits in the helper's R4-zero path; the helper return is intermediate.
2. Calls `sub_2B734` at `0x2D3E2`; the delay slot copies its R0 to R5.
3. Checks the updated `FFFF34C1+0x7A` byte. If its bit 3 is clear, the child calls `sub_BE2B8` at `0x2D3F2`, uses the helper output in R4, then explicitly sets R0 to `IVECT1` and clears the associated GBR+4 byte.
4. Regardless of that sub-branch, the common tail at `0x2D3FA–0x2D40A` clears selected status bits and then explicitly loads **`R0=0x90`** at `0x2D402`. It zero-extends and uses this value as the final indexed store offset at `0x2D406), then branches to the common epilogue.

The final R0 is fixed **`0x90`**, not the `sub_2B792`, `sub_2B734`, or `sub_BE2B8` helper value. The helper results are inputs to status/response work and are overwritten before return.

## Return-domain conclusion

Every traced completed exit of selector `0xA0` / `sub_2D104` returns one of:
- generic `sub_30830` message-state output when the status-byte bit-3 gate fails;
- `0x0A` or `U8[FFFF82E4] | 0x80` from the direct `sub_2B792(R4=0xA0,R6=5)` route when status bit 3 is set but `FFFF34B2.bit5` is clear;
- fixed `0x90` from the extended response route when status bit 3 and `FFFF34B2.bit5` are set.

All identified return classes are outside outer states 0–8. The State-6 caller stores child R0 into `U32[FFFF821C]`; such an out-of-domain value misses the explicit outer state-0-to-8 comparison chain on the next `sub_2B4A4` invocation. This is a static control-flow consequence only; no live transaction, runtime failure, or flash operation is inferred. An intentional response-complete/idle sentinel convention remains possible.

No ROM, calibration, XML/XDF, A2L, tooling, ECU state or vehicle hardware was changed or tested. RECORD_ONLY; full flash chain NO-GO.

## Exact listing anchors

- State-6 selector-`0xA0` dispatch: `0x2C46C–0x2C478`.
- Staged-byte selector tests and initial status preparation: `0x2D104–0x2D28E`.
- Status-bit3 generic rejection and secondary bit5 test: `0x2D294–0x2D2A8`.
- Direct `sub_2B792(R4=0xA0,R6=5)` call and epilogue branch: `0x2D40E–0x2D41C`.
- Extended response-builder dispatch: `0x2D2AC–0x2D3B2`.
- Intermediate `sub_2B792(R4=0,R6=0)` and `sub_2B734` calls: `0x2D3D0–0x2D3E4`.
- `sub_BE2B8` conditional call: `0x2D3E6–0x2D3F8`.
- Fixed `R0=0x90` overwrite and final indexed store: `0x2D3FA–0x2D40A`.
- Common epilogue / single RTS: `0x2D428–0x2D436`.
- Generic helper and `sub_2B792` call-specific return proof: V20 and the helper body `0x2B792–0x2B822).

Disposition: selector `0xA0` / `sub_2D104` returns generic message-state output, the call-specific `0x0A` / `FFFF82E4|0x80` helper class, or fixed `0x90`; all are outside outer states 0–8. RECORD_ONLY; full flash chain NO-GO.
