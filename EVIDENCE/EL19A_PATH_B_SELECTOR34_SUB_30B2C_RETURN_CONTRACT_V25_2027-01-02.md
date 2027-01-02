# Path-B selector-0x34 sub_30B2C return contract — V25

Date: 2027-01-02  
Status: **RECORD_ONLY**; full flash chain remains **NO-GO**.  
Target: stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.  
ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
Primary listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## Scope

V18 mapped primary selector `0x34` to `sub_30B2C@0x30B2C` for the relevant State-6 routes. V24 established that two internal branches of this child call `sub_31070`, which clears the full `FFFF8444/FFFF8445` pair under a count-below-3 condition.

This pass enumerates `sub_30B2C`'s return classes. The important distinction is whether a response helper's `R0` actually survives the child or is overwritten by the stack-held branch status before return.

## Entry dispatch and first split

At `0x30B2C–0x30B4C`, the child reads `FFFF8444`:
- If bit 7 is clear, it enters the main count/status route at `loc_30B58`.
- If bit 7 is set but bit 6 is clear, it enters `loc_30C08`.
- If both bits are set, it reads secondary selector `FFFF8004`:
  - `0x80` enters `loc_30B58`;
  - `0x83` enters `loc_30C08`;
  - another value calls `sub_30830` with `R4=0x34, R5=0x12`, then returns from the child with that generic helper's raw `R0`.

By V20, a completed `sub_30830 → sub_2B734 → message_update_state` return is necessarily outside outer states 0–8.

## Main count/status route: loc_30B58

The child loads `GBR=FFFF8104` and reads `U32[FFFF8440]` at `0x30B64). It initializes a stack byte to zero at `0x30B68).

### Count equals 3

The branch at `0x30B6A–0x30B6C` goes to `loc_30BBA`, which sets the stack-held status byte to 1. The child then:
- appends response bytes `'t'` and `0x80` at `0x30BC4–0x30BE2`;
- calls `sub_2B734` at `0x30BE8), which returns the generic message/SCI state value;
- because `U32[FFFF8440] >= 3`, skips the reset call at `0x30BF0).

There is no later assignment to R0 before the epilogue. **Final return:** generic `message_update_state` result, necessarily out-of-domain (V20).

### Count equals 2

The branch at `0x30B72–0x30B74` enters `loc_30B80`. It sets `FFFF8444.bit7`, then checks:
1. `FFFFB36E` against ROM constant `0x94C6` at `0x30B8C–0x30B92`;
2. byte `FFFF1D12+0x36` for zero at `0x30B96–0x30B9C).

If both checks pass, it calls `sub_2B792` with `R4=0, R6=0` (the helper's returned R0 is not used), then sets the stack-held status byte to 1.

If either check fails, it calls `sub_2B792` with `R4=0x34, R6=0` (again the helper's R0 is not used), then sets the stack-held status byte to 0.

At `loc_30BBE`, the stack byte is loaded into R0 and compared with 1:
- **Status 1:** appends `'t'` and `0x80`, calls `sub_2B734`, and returns the generic out-of-domain result. Since count is below 3, this route writes `U32[FFFF8440]=3` and calls `sub_31070` at `0x30BF2–0x30BFC`; V24 proves that helper's call resets `FFFF8444/FFFF8445` to zero.
- **Status 0:** skips the response append and returns the stack-loaded value 0. **Final return:** explicit outer State 0.

This is a significant detail: the child does not return the `sub_2B792` result on either count-2 branch. It uses the helper only as part of the decision path; the final status is the explicitly stored 1/0.

### Other count values

If the count is neither 2 nor 3, `sub_30830` is called with `R4=0x34, R5=0x12` at `0x30B76–0x30B7A`. However, control then reaches `loc_30BBE`, which reloads the original stack-held status byte (zero) into R0. It therefore **overwrites** the generic helper's raw R0 before testing it and returning.

**Final return:** explicit zero, not the generic message-state result.

## Secondary/status route: loc_30C08

The path is entered when the E4 bit gate directs to `loc_30C08). It sets `GBR=FFFF8104` and evaluates several status/threshold conditions.

### Direct generic-response exits

The following branches call `sub_30830` and return through `loc_30CE0` without replacing R0:
- `FFFF99F1.bit7` set: `R4=0x34, R5=0x21` (`0x30C12–0x30C1E`);
- `FFFF8602+0xB.bit5` clear: `R4=0x34, R5=0x94` (`0x30C20–0x30C2E`);
- `FFFF8534+0x56` below ROM threshold `0x8F22`: `R4=0x34, R5=0x92` (`0x30C30–0x30C44`);
- `FFFF1D12+0x36` nonzero: `R4=0x34, R5=0x93` (`0x30C46–0x30C58));
- the subsequent `FFFF8602` flag test does not have mask `0x11` set: `R4=0x34, R5=0x95` (`0x30C68–0x30C74)).

**Final return for each:** generic message/SCI state result, outside outer states 0–8 (V20).

### Accepted status/response branch

If the checks pass, `loc_30C7E` sets `FFFF8444.bit6` and compares `FFFFB36E` with ROM constant `0x94C6`:
- On mismatch, or if the saved `r6` status is nonzero, the child calls `sub_2B792` with `R4=0x34, R6=0` at `0x30CD6–0x30CDE`, then returns that helper's R0 unchanged.
- On a match with saved status zero, it calls `sub_2B792` with `R4=0, R6=0`; that helper result is not used as the final R0. The child appends `'t'` and `0x83`, calls `sub_2B734` at `0x30CC0), and returns the generic message/SCI state output. If `U32[FFFF8440] < 3`, it calls `sub_31070` at `0x30CCE), which V24 proves clears E4/E5 to zero.

### Helper-return classification for R4=0x34

For `sub_2B792(R4=0x34, R6=0)`, the helper takes its nonzero-R4 route:
- if its E3 / `FFFF82EE` conditions direct to the response branch, it returns literal `0x0A`;
- otherwise it returns `FFFF82E4 | 0x80`.

Both are outside the outer state range 0–8. Thus the `loc_30CD6` path is also out-of-domain without an extra caller-side normalization.

## Complete return-class table

| Child route | Final R0 | Outer-state class |
|---|---|---|
| Main route, count 2, status checks fail | `0` | Valid State 0 |
| Main route, count not 2/3 | `0` (stack status overwrites generic helper R0) | Valid State 0 |
| Main route, count 2 and status checks pass | Generic `message_update_state` result | Out-of-domain |
| Main route, count 3 | Generic `message_update_state` result | Out-of-domain |
| `loc_30C08` direct generic response exits | Generic `message_update_state` result | Out-of-domain |
| `loc_30C08` accepted response route | Generic `message_update_state` result | Out-of-domain |
| `loc_30CD6` helper route, `R4=0x34,R6=0) | `0x0A` or `FFFF82E4|0x80` | Out-of-domain |

No path in this child returns 1 or 2. The in-domain result found here is specifically zero.

## Outer-state interpretation and limits

The State-6 caller stores the child’s final R0 to `U32[FFFF821C]`. On a subsequent outer `sub_2B4A4` invocation:
- return 0 enters the State-0 gate;
- generic message/SCI returns, literal 10, and bit7-set status returns miss the explicit 0–8 state compares and fall through at `0x2B72A`.

The V24 `sub_31070` reset is conditional within this child and does not make all State-6 selectors safe or prove a global ordering. No message receipt, response transmission, actual state transition, or runtime no-match behavior is observed.

## Exact listing anchors

- Selector-0x34 dispatcher routes: V18 `0x2C3D6–0x2C3EA`, `0x2C46C–0x2C480`, and `0x2C4F8–0x2C548`.
- `sub_30B2C` early gates: `0x30B2C–0x30B56`.
- Main count split and status-stack return: `0x30B58–0x30BFE`.
- Secondary/status route and generic exits: `0x30C08–0x30C76`.
- Accepted response and `sub_31070` call: `0x30C7E–0x30CD0`.
- Nonzero-R4 helper result: `sub_2B792@0x2B792–0x2B822`.
- Generic result propagation: `sub_30830@0x30830–0x30878`, `sub_2B734@0x2B734–0x2B756`, `message_update_state@0x2C10C–0x2C162`.

**Disposition:** `sub_30B2C` is closed as a mixed explicit-zero / out-of-domain status-response child. Its stack-held status byte intentionally overwrites helper R0 on certain generic-response paths; only the count-2 failure and other-count fallback return explicit zero. RECORD_ONLY; full flash chain NO-GO.
