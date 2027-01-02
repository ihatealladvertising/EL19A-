# Path-B selector-0x36 / count-3 child return contract — V21

Date: 2027-01-02  
Status: **RECORD_ONLY**; full flash chain remains **NO-GO**.  
Target: stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.  
ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
Primary listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## Scope and dispatch condition

V18 mapped the count-dependent State-6 selector tree. When `U32[FFFF8440]==3), both `FFFF8444.bit7` and `FFFF8444.bit6` are clear, and primary staged selector `FFFF8003==0x36`, the dispatcher calls `sub_30D04@0x30D04` at `0x2C514–0x2C51E`.

This pass traces `sub_30D04` through its return. It does not assign a command/function semantic to the selector or its underlying data structure.

## Return control flow

`sub_30D04` sets `GBR=FFFF844E`, reads the first two staged bytes from `FFFF8005/FFFF8006`, combines them into a 16-bit value, and compares that value against the 16-bit value at `FFFF8454` (via `dword_8448+6)).

It then has two broad outcomes:

### Outcome A — status 1, followed by generic message-state return

If the staged two-byte value matches the existing value, or the range/table-bound checks pass and the record/update helper path is taken, control reaches `loc_30D66`. The branch delay slot at `0x30D68` sets `R2=1`.

At `loc_30D76`, `R2` is copied into `R0` and compared with 1. For this outcome the compare succeeds, so the handler:
- reads the current buffer cursor at `FFFF8105`,
- appends byte `0x76` ('v') to the staged response,
- calls `sub_2B734` at `0x30D8E`.

`sub_2B734` calls `message_update_state` and returns its `R0) without normalization. By V20, this is necessarily out of the outer state range: either E2 with bit4 set, or SCI1 SCR1 OR `0x84`. The handler then reaches its epilogue at `0x30D92–0x30D96` without reloading `R0`.

**Returned class:** out-of-domain generic message/SCI1 value, not 1. The temporary `R2=1` is only a branch/status selector; it is not the final function return.

### Outcome B — generic error response followed by explicit zero

If comparisons or bounds fail, control reaches `loc_30D6A`:
- calls `sub_30830` with `R4=0x36`, `R5=0x90` at `0x30D6A–0x30D72`;
- then loads `R2=IVECT1` (zero) at `0x30D74`;
- at `loc_30D76`, copies `R2) to `R0`.

Since `R0=0`, the `cmp/eq #1` is false and the response append / `sub_2B734` path is skipped. The routine returns with `R0=0`.

**Returned class:** explicit zero, which is within the outer state set and selects the outer State-0 gate on the next `sub_2B4A4` invocation.

## Return contract summary

| Branch condition | Final returned R0 | Outer-state compatibility |
|---|---|---|
| Existing two-byte value matches, or record/range validation passes into the `loc_30D66` route | `message_update_state` result after response finalization | Out-of-domain (V20: E2.bit4-set byte or SCR1|0x84) |
| Comparison / range / table-bound validation fails and enters `loc_30D6A` | `0` | In-domain; outer State 0 |
| Temporary internal selector/status | `R2=1` before response call | Not the final return value |

This child therefore does **not** return a simple Boolean 0/1. Its successful route sends a response and returns the generic out-of-domain SCI1/message-state value; its error/fallback route returns 0 after building the error response.

## Outer-state consequence and limits

The State-6 caller stores the child's final `R0` into `U32[FFFF821C]`. The next outer call:
- recognizes return 0 as State 0 and applies its E0.bit5 gate;
- does not recognize the generic message-state result, which is outside 0–8, and exits at `0x2B72A`.

As with V20, this is an in-code return-domain fact, not proof of a runtime lockup or unintended failure. An out-of-domain value may be an intentional terminal/idle sentinel after the response path. No live selector receipt, response transmission, or state transition is observed.

## Exact listing anchors

- State-6 dispatcher selector-36 route: `0x2C50C–0x2C51E`.
- `sub_30D04` entry and staged two-byte comparison: `0x30D04–0x30D3A`.
- Record/range check and success route: `0x30D3C–0x30D68`.
- Error response, R2=0, and common return selector: `0x30D6A–0x30D76`.
- Success response append and generic message-state call: `0x30D76–0x30D96`.
- Shared `sub_2B734 → message_update_state` return proof: V20 report, `0x2B734–0x2B756), `0x2C10C–0x2C162`.

**Disposition:** selector-0x36/count-3 child return is closed as a two-class result: success-response path returns an out-of-domain generic value; validation/error path returns zero. Continue with the other count-dependent State-6 children, especially selector `0x37) / `sub_30DAC) and the multi-branch `0x34) / `sub_30B2C) route. RECORD_ONLY; full flash chain NO-GO.
