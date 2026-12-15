# EL19A DMAC register access boundary and command-0x34 dispatch refinement — V18

Date: 2026-12-05
Target: VERSA f501.bin, FID 8CMCKRN5, SH7058
Pinned annotated listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

V18 records a bounded DMAC register-reference audit and refines the command/state route that can call sub_31070. It does not close computed-pointer/DMA alias analysis or prove runtime coexistence with the TRAPA62 capture service.

## 1. DMAC register block

The target listing's register map identifies:
- DMAOR: FFFFECB0
- Channel 0: SAR0 FFFF ECC0, DAR0 FFFF ECC4, DMATCR0 FFFF ECC8, CHCR0 FFFF ECCC
- Channel 1: SAR1 FFFF ECD0, DAR1 FFFF ECD4, DMATCR1 FFFF ECD8, CHCR1 FFFF ECDC
- Channel 2: SAR2 FFFF ECE0, DAR2 FFFF ECE4, DMATCR2 FFFF ECE8, CHCR2 FFFF ECEC
- Channel 3: SAR3 FFFF ECF0, DAR3 FFFF ECF4, DMATCR3 FFFF ECF8, CHCR3 FFFF ECFC

These are SH7058 DMAC register definitions, not evidence that firmware uses DMA.

## 2. Direct-reference scan

The annotated listing search for the exact DMAOR/SAR/DAR/DMATCR/CHCR addresses returns only the register-map declarations, not code references. A code-literal search for mov.l references into FFFFECxx returns no hits. The only code-side word literal in this address neighborhood found by the FFFFEC scan is word_7699C=0xFEC0 at PC 0x076912.

That 0xFEC0 value is loaded into r2, then used as the divisor argument to sub_21AC0 after the code computes a numerator in r1. sub_21AC0 is a software division routine; it saves r2 but does not dereference it. Therefore this is not evidence of a DMAC pointer or register access.

Bounded conclusion: no direct literal code access to the listed DMAC registers was found in the pinned listing. This does not exclude computed MMIO bases, table-driven accesses, indirect writes, or other DMA-like engines/peripherals.

## 3. Command 0x34 dispatch refinement

sub_2B6F0 calls sub_2C220 when its state value r6 equals 5. sub_2C220 reads the command byte at FFFF8003 and dispatches byte value 0x34 to sub_2C574.

sub_2C574 performs message-field processing through sub_2BD74, sub_2BDA6 and sub_2BDEA, then routes a status/result through sub_2CE70 or sub_2CEDA. A second dispatcher path at 0x02C90A also calls sub_2C574 when its command byte equals 0x34.

Separately, sub_2C546 calls sub_30B2C when the selected substate is 4 and the command/type value is 0x34. That handler's conditional branches call sub_31070.

This establishes that the 0x34 identifier participates in a protocol/message and state-dispatch path. It does not establish the external sender, normal operational frequency, or whether this command path can execute while the TRAPA62 service loop is active. The protocol transport, producer of FFFF8003, and caller ancestry of sub_2B6F0 remain to be traced.

## 4. Current impact on WO90092

- sub_31070 remains a genuine conditional IPR clear path, now tied to the 0x34 protocol/state dispatch.
- The ATU02 priority-8 / ATU12 priority-10 nested-helper eligibility remains conditional on sub_259C4 having executed and no later IPR clear having run.
- No direct DMAC register use has been identified, but the negative is limited to literal-address and obvious code-literal searches.
- FFFF1E64 startup value and all computed/bulk/DMA writer possibilities remain unresolved.

## 5. Next work

1. Trace the producer and transport of FFFF8003 and identify the caller/entry path that advances sub_2B6F0.
2. Establish whether the 0x34 command dispatcher can run while INT_TRAPA62's service loop is active, or whether the modes are mutually exclusive.
3. Continue computed MMIO-base and table-driven access analysis for DMAC and the FFFF1E54–FFFF1E6F RAM block.
4. Expand sub_2245C and other generic copy callers, recording destination arguments and exact destination ranges.
5. Establish the first eligible FFFF1E64 gate value before the first sub_2088C invocation.

## 6. Guardrails

No RPM, Hz, elapsed-time or physical signal interpretation. Keep capture values raw. No XML, ROM, LST, A2L, scanner or production-definition changes. Preserve six successor-only axis corrections and 0x0ADF2. WO90091 remains independent.