# EL19A interrupt critical-section and FFFF1E64 writer boundary — V13

Date: 2026-12-05
Target: VERSA f501.bin, FID 8CMCKRN5, SH7058
Pinned annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`
Listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

V13 records interrupt mask operations and narrows the known direct gate access. It is not a complete nesting proof and does not close WO90092.

## 1. INT_ATU12 call critical section

INT_ATU12_IMI1AE begins at 0x026F46. At 0x027680–0x027688 it saves SR, clears the IMASK nibble using 0xFF0F, then sets it to 0xF (SR mask field 0xF0). It later restores a mask field of 0xA (0xA0) at 0x027692–0x027698. The shared helper call is at 0x0276A8, after this restore. Therefore the call executes with IMASK field 0xA, subject to the other SR bits preserved by the mask operation.

## 2. INT_ATU02 call critical section

INT_ATU02_ICI0A begins at 0x025D5A. At 0x025DAE–0x025DB6 it saves SR, clears the IMASK nibble and sets it to 0xF0. Later, on the path through 0x02687A–0x026880, it writes SR as `(SR & r12) | 0x80` before the later path to the 0x0268E0 helper call. Since r12 is a live runtime value, the complete resulting IMASK nibble is not established by this instruction sequence alone; bit 7 is set, but lower IMASK bits may be constrained by r12. Do not reduce this to a fixed priority level without tracing r12 and the complete control-flow path.

## 3. Nesting conclusion

The two helper calls are not shown under an identical SR restore:
- INT_ATU12 call: IMASK field explicitly restored to 0xA.
- INT_ATU02 call: dynamic SR mask expression with bit 7 set; exact mask unresolved.

This leaves possible higher-priority nesting/interleaving unresolved. The IPR register declarations alone do not establish active per-vector priorities. The exact runtime priority configuration and any bootloader/pre-entry configuration must be established before claiming serialization or safe mutual exclusion around the shared FFFF8650/FFFF8654 state.

## 4. FFFF1E64 direct writer boundary

The 45 literal-base references to FFFF1E63 were enumerated. In all 20 code contexts that access base+1, the instruction reads/tests the byte; no store to FFFF1E64 is present in those literal-base contexts. The startup initializer sub_275C fills several disjoint RAM ranges (including FFFF7000-series, FFFF8000-series, FFFF8500-series and related ranges) but the documented ranges do not include FFFF1E64. sub_28C6E sets GBR=FFFF1E54 and writes numerous other fields, but its inspected stores do not target offset +0x10 (FFFF1E64). These are useful bounded negatives, not a complete alias or copy-DMA audit.

## 5. Next work

1. Resolve r12 provenance and exact SR value on the INT_ATU02 path to 0x0268E0.
2. Identify actual priority programming for ATU02 ICI0A and ATU12 IMI1AE, including any bootloader configuration.
3. Complete computed-pointer, generic-copy, bulk-fill and DMA writer census for FFFF1E64.
4. Establish first eligible helper invocation and first capture with the runtime gate state.
5. Determine whether higher-priority nesting can interleave the two helper invocations and mutate shared snapshot fields.

## 6. Guardrails

No RPM/Hz/time or physical sensor conversion. Keep raw capture values. No XML, ROM, LST, A2L, scanner or production-definition changes. Preserve six successor-only axis corrections and 0x0ADF2. WO90091 remains independent.
