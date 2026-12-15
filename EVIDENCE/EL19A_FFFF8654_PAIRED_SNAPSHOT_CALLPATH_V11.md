# EL19A FFFF8654 paired snapshot and interrupt call-path refinement — V11

Date: 2026-12-05
Target: VERSA f501.bin, FID 8CMCKRN5, SH7058
Pinned annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`
Listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

V11 narrows the first-use/freshness question. It does not close WO90092 and does not modify firmware, XML, LST or scanner artifacts.

## 1. Shared sampling helper is an ordered pair

`sub_2088C` at 0x02088C directly calls:
- `sub_257AC` at 0x0257AC (call at 0x0208A6)
- then `sub_25804` at 0x025804 (call at 0x0208AC)

Both routines load the same current longword from base FFFF1054 + 0x48C = FFFF14E0. They maintain separate previous-value cells:
- sub_257AC compares against FFFF8650, stores its result at FFFF85E4, and refreshes FFFF8650.
- sub_25804 compares against FFFF8654, stores its result at FFFF1C64 (FFFF1990 + 0x2D4), and refreshes FFFF8654.

Both routines test bit 0 at byte FFFF1E64 (literal base FFFF1E63 plus offset 1) and return immediately when that bit is set. Therefore the same validity bit suppresses both updates. If the bit is clear, each routine proceeds to the second gate at FFFF20C4 (FFFF20B8 + 0x0C). When that second gate is nonzero, each writes an invalid sentinel to its result but still refreshes its respective previous-value cell from FFFF14E0. Thus the second gate affects result validity, not snapshot freshness.

## 2. Call sites and interrupt paths

The listing identifies two direct calls to sub_2088C outside the helper itself:
- 0x0268E0, after a jump-table/branch path at 0x0268D8–0x0268DE.
- 0x0276A8, reached from the path at 0x0276A6.

The annotated function header for sub_2088C identifies INT_ATU02_ICI0A and INT_ATU12_IMI1AE as its callers. These are two separate interrupt paths feeding the same ordered snapshot pair. The 0x0268E0 and 0x0276A8 call sites must be mapped through their enclosing handler/control-flow context before assigning one callsite to each vector with certainty.

INT_ATU31_IMI3A begins at 0x02040C and does not appear in this two-caller annotation. No claim is made that it invokes sub_2088C or refreshes either snapshot.

## 3. Consequence for the startup seed

The startup fill seeds FFFF8654 with 0x0000264C before channel 0 starts. The first sub_25804 invocation will replace that seed only if FFFF1E64.bit0 is clear at that invocation. If the bit is set, sub_25804 returns without refreshing the cell, and a later eligible invocation can still compare against 0x264C unless another effective writer intervenes.

If the bit is clear, the first invocation computes against the seed and then refreshes FFFF8654 from the then-current FFFF14E0 value. This conditional statement is proven from control flow; the actual runtime gate state at the first call is not yet known.

## 4. Open edges

1. Identify all writes to FFFF1E64 and establish its startup value and transitions before first sub_2088C.
2. Identify all effective writers to FFFF14E0 (including base+offset and pointer aliases) and determine whether INT_ATU02 refreshes it before calling sub_2088C.
3. Map callsites 0x0268E0 and 0x0276A8 to their exact vector/handler ancestry.
4. Establish first interrupt enable and first invocation order relative to the first ICR0A capture.
5. Resolve interrupt priority/nesting and whether the two call paths can interleave around the paired calls.
6. Continue effective writer census for FFFF8654 after startup, including computed pointers and bulk copies.

## 5. Guardrails

No physical signal identity, cadence, Hz, RPM or elapsed-time conversion. Preserve raw capture coordinate. No XML, ROM, LST, A2L, scanner or production-definition changes. Preserve the six successor-only axis corrections and 0x0ADF2. WO90091 remains independent.
