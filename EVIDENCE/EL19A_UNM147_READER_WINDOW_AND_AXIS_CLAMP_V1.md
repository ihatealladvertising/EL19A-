# UNM_147 / UNM_154 — actual reader windows, query clamp and Trustful-axis offset reconciliation

Date: 2026-12-05  
Target: EL19A / 8CMCKRN5 / SH7058  
Source listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
Pinned LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
Related prior finding: FND-000041.  
Source WO: WO90043.

## 1. Correct reader identity and calls

The UNM inventory's `sub_66CDC@0x66E1A` / `sub_66CDC@0x66E1E` labels point at pointer loads, not helper calls. `sub_66CDC` ends at `0x66DF4`. The relevant reader block is `loc_66DF6`, reached by the dispatch tail-jump at `0x6ECFC` after `sub_6F89A`.

Within `loc_66DF6`:
- `0x66E18`: table pointer `R4=0x0D456`.
- `0x66E1A`: X-axis pointer `R12=0x0F6F2`, then copied to `R5` at `0x66E22`.
- `0x66E1E`: Y-axis pointer `R13=0x1133A`.
- `0x66E16/0x66E1C`: X query `R7=U16[FFFF1000]`.
- `0x66E14/0x66E24`: Y query `U16[FFFF84D4+0x2A]=U16[FFFF84FE]`, passed on the stack.
- Actual `sub_22D30` call for map `0x0D456`: `0x66E26`; result stored at `GBR+0x9E=FFFF10C6`.
- Second map pointer `R4=0x0D656` is loaded at `0x66E36`; actual `sub_22D30` call: `0x66E3C`; result stored at `GBR+0xA0=FFFF10C8`.

GBR is `FFFF1028`. The two maps are separate 16×16 UWORD_BE surfaces. Their Trustful payload twins are `0x121C4` and `0x123C4`; retain separate placements.

## 2. Exact X-axis pointer window — UNM_147

The literal loaded by the normal reader is `0x0F6F2`. The exact 32-byte window beginning at that pointer is:

`0049 005C 0076 00A8 00D2 010D 013E 0195 01D9 021B 025A 028C 02FC 02FC 02FC 0030`

This is 16 UWORD_BE entries. It is not monotonic: the final value drops from `0x02FC` to `0x0030`.

A separate 32-byte window beginning at `0x0F6F0` is:

`0000 0049 005C 0076 00A8 00D2 010D 013E 0195 01D9 021B 025A 028C 02FC 02FC 02FC`

That `0x0F6F0` window is byte-identical to the Trustful axis at `0x128DE`. It is **not** the window used by the normal reader: the code points two bytes later, at `0x0F6F2`. The actual `0x0F6F2` reader window differs from the `0x128DE` window at 17 of 32 byte positions and includes the trailing `0x0030`.

The previous inventory preview for UNM_147 included the leading `0x0000` from `0x0F6F0` while declaring the start as `0x0F6F2`. The corrected pointer-aligned bytes are recorded in the TSV. The old EL13A delta count is retained only as a legacy count pending a pointer-aligned donor recheck.

## 3. Y-axis pointer window — UNM_154

The actual Y-axis pointer is `0x1133A`. Its 16 UWORD_BE values are:

`0000 0014 0028 003C 0050 0064 0096 00C8 012C 0190 01F4 0258 02BC 0320 0384 09F6`

This vector is strictly increasing. It is byte-identical to the Trustful Y axis at `0x12E18`. The UNM_154 payload preview is correctly aligned; only its reader attribution needs correction to `loc_66DF6` / `sub_22D30` at `0x66E26` and `0x66E3C`.

## 4. Query producer and helper boundary behavior

The X query is not an unconstrained raw input. The established writer trace in WO65305 / WO65484 follows `sub_6F89A` through the write at `0x6F884`:
- `U16[FFFF1000]` is derived from the `0x2D7` scale and `0x49` offset, divided by `0x320`, with the input bounded at `0x320`.
- Therefore the X query domain is `0x0049–0x02D7`.

`sub_22D30` calls `sub_2340C` for each UWORD axis with maximum byte offset `R4=0x1E`. `sub_2340C` reads UWORD_BE values, steps the byte offset by `-2`, and returns the selected byte offset in `R4` and fraction in `R5`. At the maximum entry, when `q > axis[15]`, the max-index branch returns with fraction zero (the `0x23446` delay-slot instruction sets `R5=0`).

For the actual normal X-axis pointer:
- `axis[15] = 0x0030`.
- Every produced X query is at least `0x0049`, so every query is greater than the final axis value.
- The helper therefore returns byte offset `0x1E` (point index 15) and fraction zero for every normal-bank X query.
- `loc_232D0` uses that zero first-axis fraction to skip interpolation between X rows. The normal-bank D456/D656 lookups therefore use the final X row only; the X query does not traverse the 16 rows on this path.

This is a reader/pointer behavior, not proof of a physical axis identity. The `0x0F6F2` vector may be an intentional shifted/wrap arrangement or a target-side pointer/data mismatch; the available evidence does not decide which. Do not silently substitute `0x0F6F0` or the Trustful `0x128DE` window.

## 5. Result sinks and first consumers

The D456 and D656 results are stored as UWORDs at `FFFF10C6` and `FFFF10C8`. They are immediately consumed in the weighted blend at `0x66E6E–0x66E88`:
- Weight lookup: `sub_22F80`, table `0x10286`, axis `0x1072C`, query `U16[FFFF16C2]`.
- When `FFFF99E7.bit0` is clear, `FFFF16C2` is refreshed from `U16[FFFF84FE]`; otherwise the prior value is retained.
- The blend combines `U16[FFFF10C6]` and `U16[FFFF10C8]` using the returned weight and stores the result at `U16[FFFF1002]`.

The normal-bank first-axis clamp is shared by both D456 and D656 calls. The Y-axis lookup and the separate blend-weight lookup remain active.

## 6. Disposition and correction boundary

**Established:** correct reader block and helper-call PCs; both map pointers; both axis pointers; both query operands; exact normal X and Y pointer windows; Trustful comparisons; X-query range; helper endpoint behavior; fixed-row normal-bank X result; map result sinks and weighted consumer.

**Corrected:** UNM_147's payload preview was two bytes early relative to its declared address; the actual normal reader pointer is `0x0F6F2`. The prior claim that the normal X axis at `0x0F6F2` is byte-identical to Trustful `0x128DE` is not supported. The `0x0F6F0` window is the byte-identical one. UNM_147 and UNM_154 reader labels are pointer-load references, not helper-call PCs.

**Unresolved:** whether the normal-bank X-pointer shift is intentional or a target-side data/pointer mismatch; EL13A diff count after pointer-aligned comparison; physical meaning/units of either axis; producer semantics for `FFFF84FE`.

**No-repeat boundary:** do not repeat the two map callsites, helper contract, X/Y query operands, output staging cells or blend. Reopen only for the pointer-shift intent, pointer-aligned donor diff, or unresolved physical semantics. No XML change.
