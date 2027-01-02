# Path-B State-6 selector-0x30 sub_2D450 return contract — V38

Date: 2027-01-02  
Status: RECORD_ONLY; full flash chain remains NO-GO.  
Target: stock VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.  
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
Primary listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## Dispatch and parent boundary

V18's count-below-2 State-6 selector map dispatches primary selector `0x30` to `sub_2D450` at `0x2D450` (dispatcher compare/target/call at `0x2C40A–0x2C412`).

The parent function begins at `0x2D450` and ends at its sole RTS at `0x2DDA4`, with delay-slot restore at `0x2DDA6`. The common tail begins at `loc_2DD22` (`0x2DD22`) and converges on the one parent epilogue at `0x2DD94–0x2DDA6). `sub_2DDA8` begins after the parent RTS and is a separate helper, not part of the parent function.

## Parent's common cleanup controls final R0

All traced completed parent routes converge on `loc_2DD22). This cleanup scans four 4-byte regions:
- `FFFF9BC0–FFFF9BC3`;
- `FFFF9BC4–FFFF9BC7`;
- `FFFF9BC8–FFFF9BCB`;
- `FFFF9BCC–FFFF9BCF`.

Each of the four loops initializes its byte index from zero and tests four bytes. Any nonzero byte sets R4 to 1. After all 16 bytes are checked:
- if R4 is nonzero, the branch at `0x2DD8A` goes directly to the epilogue and preserves the incoming R0;
- if all 16 bytes are zero, the child explicitly loads `R0=0x24A` at `0x2DD90` and stores `0xFF` to `FFFF2150+0x24A` in the delay slot at `0x2DD92`. The common epilogue then preserves this fixed R0.

This is a material return postprocessor: the return value from an earlier helper survives only when at least one byte in the 16-byte scan region is nonzero.

## Finalizer sources entering common cleanup

The pinned listing identifies these convergent route families:

1. **Direct response finalizer.** The initial staged-byte cases that branch to `loc_2DCA4` build a response and call `sub_2B734` at `0x2DD1E`. Its delay slot moves R13 into R4 only; the resulting R0 is the incoming value to common cleanup.

2. **Nested response-builder routes.** Calls to `sub_2DDA8` occur at `0x2D508`, `0x2D670`, `0x2D724`, `0x2D87E`, `0x2D92C), and `0x2DC72`. The separate helper `sub_2DDA8` builds a response and calls `sub_2B734` at `0x2DDD4). Its delay slot increments R5; its epilogue restores GBR/PR and returns without assigning R0. The parent callers' delay slots/stores and branches do not replace R0 before entering `loc_2DD22`.

3. **Generic error routes.** Calls to `sub_30830` include:
   - `0x2D514`, followed by direct branch to common cleanup;
   - `0x2D684`, followed by `sub_2B18E` at `0x2D68A`;
   - `0x2D696`, followed by direct branch;
   - `0x2D730`, followed by direct branch;
   - `0x2D8A4`, followed by `sub_2B18E` at `0x2D8AA`;
   - `0x2D8B6`, followed by direct branch;
   - `0x2D958`, followed by direct branch;
   - `0x2DC7E`, followed by `sub_2B18E` at `0x2DC84`;
   - `0x2DC90`, followed by direct branch.

   On direct generic routes, `sub_30830` R0 reaches common cleanup. By V20, its output is generic `message_update_state` output (E2 bit4-set byte or SCI1 SCR1 OR `0x84`), outside states 0–8.

## sub_2B18E branch: its return is itself overwritten by parent cleanup

The three `sub_30830` routes followed by `sub_2B18E` are important:
- `0x2D684 → 0x2D68A → 0x2D68E`;
- `0x2D8A4 → 0x2D8AA → 0x2D8AE`;
- `0x2DC7E → 0x2DC84 → 0x2DC88`.

`sub_2B18E` does not preserve the preceding `sub_30830` result. It:
- zeroes all four bytes in `FFFF9BC0–FFFF9BCF` via four loops at `0x2B198–0x2B1D8`;
- continues zeroing the following response scratch regions;
- writes `0xFF` to `FFFF2150+0x24A`;
- explicitly loads `R0=0x27` at `0x2B238` and returns at `0x2B23A`.

The parent then branches directly into `loc_2DD22`. Since `sub_2B18E` has just cleared the exact 16-byte region scanned by the parent, the parent necessarily takes its all-zero branch and overwrites `R0=0x27` with **`R0=0x24A`** at `0x2DD90`. Thus 0x27 is not a final parent return on these paths.

## Final return contract

For all identified completed routes through selector `0x30` / `sub_2D450`:

- If the finalizer supplies generic `sub_2B734` or `sub_30830` output and at least one byte in `FFFF9BC0–FFFF9BCF` is nonzero when the common cleanup scans it, that generic R0 is preserved.
- If all 16 scanned bytes are zero, the child returns fixed **`0x24A`**, irrespective of the preceding helper result.
- Every identified `sub_2B18E` route first clears all 16 bytes, so it necessarily returns fixed **`0x24A`** after the parent cleanup.

Both return classes are outside outer states 0–8: V20 generic helper outputs start at `0x10`, while `0x24A` is a fixed out-of-domain value. The State-6 caller stores the raw child R0 into `U32[FFFF821C]`; an out-of-domain value misses the outer explicit state 0–8 comparison chain on the next `sub_2B4A4` invocation. This is a static control-flow consequence only; no live transaction, runtime failure or flash operation is inferred.

No ROM, calibration, XML/XDF, A2L, tooling, ECU state or vehicle hardware was changed or tested. RECORD_ONLY; full flash chain NO-GO.

## Exact listing anchors

- State-6 selector-`0x30` dispatch: `0x2C40A–0x2C412`.
- Parent entry and single RTS: `0x2D450–0x2DDA6`.
- Parent direct response finalizer: `0x2DD1A–0x2DD22`.
- Nested `sub_2DDA8` call sites: `0x2D508`, `0x2D670`, `0x2D724`, `0x2D87E`, `0x2D92C`, `0x2DC72`.
- Nested helper finalizer and return: `0x2DDAC–0x2DDDE`.
- `sub_30830` error-call routes: `0x2D510–0x2D51A`, `0x2D680–0x2D690`, `0x2D692–0x2D69C`, `0x2D72C–0x2D736`, `0x2D8A0–0x2D8B0`, `0x2D8B2–0x2D8BC`, `0x2D954–0x2D95E`, `0x2DC7A–0x2DC8A`, `0x2DC8C–0x2DC96`.
- `sub_2B18E` scratch clear, fixed R0=0x27, and RTS: `0x2B198–0x2B23C`.
- Parent cleanup scan and conditional R0=0x24A overwrite: `0x2DD22–0x2DD92`.
- Parent common epilogue and RTS: `0x2DD94–0x2DDA6`.
- Generic finalizer return bounds: V20.

Disposition: selector `0x30` / `sub_2D450` returns either generic message-state output (when the scan region contains any nonzero byte) or fixed `0x24A` (when all scanned bytes are zero). The three `sub_2B18E` routes force the latter because that helper explicitly clears the scanned region. All final classes are outside outer states 0–8. RECORD_ONLY; full flash chain NO-GO.
