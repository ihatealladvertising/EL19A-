# EL19A capture-sample producer and interrupt freshness — V12

Date: 2026-12-05
Target: VERSA f501.bin, FID 8CMCKRN5, SH7058
Pinned annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`
Listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

V12 refines the producer path for FFFF14E0 and assigns the two shared-helper callsites to their vector handlers. It remains a partial checkpoint; WO90092 stays OPEN. No ROM, XML, LST, scanner or production definition was modified.

## 1. ICR0A -> FFFF14E0 -> paired snapshots

The INT_ATU02_ICI0A path reaches the branch block at 0x02689A–0x0268E2. When the FFFF8684.bit7 early-exit is not taken:
- 0x0268AE loads the ATUII_ICR0A register base (annotated as ATUII_ICR0DH_W, value FFFFF420).
- 0x0268B2 reads longword at base+0x14 = FFFFF434, the ICR0A capture register.
- 0x0268B4 loads base FFFF1054; 0x0268B6 supplies offset 0x48C.
- 0x0268BA stores the captured longword to FFFF1054+0x48C = FFFF14E0.
- 0x0268E0 calls sub_2088C.

Therefore the ICR0A capture is written to FFFF14E0 before the paired snapshot helper runs on this path. sub_2088C then calls sub_257AC followed by sub_25804. The latter compares current FFFF14E0 against FFFF8654 and conditionally refreshes FFFF8654.

## 2. Exact vector attribution of the shared helper callsites

- 0x0268E0 is within the INT_ATU02_ICI0A control-flow region beginning at 0x025D5A. The path above establishes the ICR0A store before this call.
- 0x0276A8 is within INT_ATU12_IMI1AE, whose vector handler begins at 0x026F46. This handler calls sub_2088C at 0x0276A8. No explicit ICR0A read/store to FFFF14E0 appears in the inspected INT_ATU12 handler path before that call.

The two vectors therefore do not provide identical freshness: INT_ATU02 refreshes FFFF14E0 from ICR0A before the helper; INT_ATU12 invokes the helper using the value already present in FFFF14E0. Unless another producer runs between them, INT_ATU12 can process the previously captured value again. Since sub_25804 refreshes FFFF8654 on each eligible call, repeated processing of an unchanged sample can yield a zero difference. This is a control-flow implication, not a statement about physical event cadence or units.

## 3. FFFF14E0 effective-store census boundary

The listing contains 13 explicit references to offset 0x48C. Among references where the base is FFFF1054:
- sub_257AC and sub_25804 read FFFF14E0.
- INT_ATU02 path at 0x0268BA is the identified longword store to FFFF14E0.

Other 0x48C references use different base registers (for example FFFFA378) and are not aliases of FFFF14E0. This explicit-offset census does not exclude computed pointer aliases, block copies or DMA.

## 4. FFFF1E64 gate: bounded direct-pointer negative

A regex scan of the pinned listing found 45 code references that load literal base FFFF1E63. Across the 20 code contexts that access base+1, the operation is a byte read/test; none of those literal-base contexts stores to FFFF1E64. The only explicit textual FFFF1E64 occurrences remain the helper annotations and RAM declaration.

This is a bounded negative only. It does not exclude:
- GBR-relative access with GBR=FFFF1E63;
- computed or copied pointers;
- generic byte/word/longword block initialization;
- DMA or hardware-side writes.

No runtime initial value or transition for FFFF1E64.bit0 is established. Do not infer its runtime value from the listing's default RAM .res bytes.

## 5. First-use consequence

The startup seed at FFFF8654 is 0x0000264C. On the INT_ATU02 path, a new ICR0A capture is stored into FFFF14E0 before sub_2088C. If FFFF1E64.bit0 is clear when sub_25804 runs, the first eligible calculation compares that capture against the 0x264C seed and then refreshes FFFF8654. If the bit is set, it returns without calculation or refresh. The actual gate state at first call remains unresolved.

On INT_ATU12, the helper uses the already stored FFFF14E0 value; it does not itself refresh that source.

## 6. Remaining work

1. Resolve all effective writers and initialization/copy paths for FFFF1E64, including GBR-relative and computed-pointer paths.
2. Establish the gate's startup value and transitions before the first INT_ATU02/INT_ATU12 helper call.
3. Complete first interrupt enable, first ICR0A capture and first eligible sub_25804 ordering.
4. Inspect interrupt priority/masking around the two callsites to determine possible interleaving.
5. Continue FFFF8654 post-startup alias writer census and timer register writer completeness.

## 7. Guardrails

No Hz, RPM, elapsed-time or physical signal interpretation without independent clock/source/cadence proof. Keep raw capture/query coordinates raw. No XML, ROM, LST, A2L, scanner or production-definition changes. Preserve the six successor-only axis corrections and 0x0ADF2. WO90091 remains independent.
