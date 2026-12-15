# EL19A ATU interrupt-priority lifecycle and TRAPA62 handoff — V15

Date: 2026-12-05
Target: VERSA f501.bin, FID 8CMCKRN5, SH7058
Pinned annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`
Listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

V15 adds IPR lifecycle writers and corrects the V14 reset/trap ordering statement. V14's priority/nesting result remains valid only while the sub_259C4 values are the active IPR values.

## 1. V14 address and control-flow correction

V14's prose accidentally rendered the Poweron_Reset PCs as 0x0268BC/0x0268BE. The correct PCs are 0x026BC (TRAPA #0x3E) and 0x026BE (conditional fall-through to sub_2AA4).

More importantly, the TRAPA-taken path does not flow into sub_2AA4 in the observed control flow. Vector-table entry 0x200FC points to INT_TRAPA62 at 0x25004. INT_TRAPA62 calls sub_24D98 at 0x2508A; that calls sub_246EC and sub_259C4. The handler then follows the unconditional loop at 0x250C8 back to 0x2508E. Its trailing RTS epilogue is not reached along this loop. Therefore:
- If Poweron_Reset takes TRAPA at 0x026BC, the INT_TRAPA62 service path runs and sub_2AA4 is not reached on the observed path.
- If the branch bypasses TRAPA, execution reaches sub_2AA4 at 0x026BE, which calls sub_283E and clears IPRA–IPRL.

This supersedes V14's claim that sub_2AA4 necessarily clears priorities after the early TRAPA. The mode/condition selecting these paths remains unresolved.

## 2. Additional IPR clear writer: sub_31070

sub_31070 writes zero to every 16-bit IPR register from FFFFED00 through FFFFED16, then sets:
- IPRK (FFFFED14) to 0x0F00.
- IPRL (FFFFED16) to 0x00E0.

It therefore clears IPRC (FFFFED04) and IPRD (FFFFED06), including the ATU02 and ATU12 priorities previously established by sub_259C4.

Two direct callers are present:
- 0x030BFA from the path at 0x030B58. At 0x030BF0 the routine tests the state value at GBR+0x33C; if it is below 3, it sets that field to 3 at 0x030BF6 and calls sub_31070.
- 0x030CCE from the path at 0x030C7E. It calls sub_31070 when the same GBR+0x33C state value is below 3.

The surrounding state machine and exact relation to the capture service's normal operating mode still need mapping. This is a genuine later IPR clear path, not merely a hypothetical alias.

## 3. Explicit IPRC/IPRD writer status

Within the direct FFFFFED00-based code references identified in the pinned listing:
- sub_283E clears IPRA–IPRL.
- sub_259C4 writes IPRC=0xF7F8 and IPRD=0xFF8A.
- sub_31070 clears IPRA–IPRL.
- sub_0DD0 ORs 0xF0 into IPRD only (high nibble; ATU03 group), leaving IPRD[3:0] / ATU12 untouched.
- The other identified FFFFFED00-based writes target IPRL or IPRK/IPRL, not IPRC/IPRD.

Computed pointer aliases and non-literal bases remain an open census boundary.

## 4. Conditional nesting result retained

After sub_259C4 has executed and before a later sub_283E/sub_31070 clear:
- IPRC[3:0]=8 gives INT_ATU02_ICI0A priority 8.
- IPRD[3:0]=A gives INT_ATU12 IMI1E priority 10.
- INT_ATU02 calls sub_2088C at IMASK 8.
- INT_ATU12 calls sub_2088C at IMASK 10.

Thus priority-10 INT_ATU12 can preempt priority-8 INT_ATU02 during the shared helper. This is a proven eligibility window in that configured mode, not a guarantee that every runtime mode keeps those priorities or that a preemption actually occurs. sub_31070 and sub_283E can remove the condition by clearing IPRC/IPRD.

## 5. Next work

1. Map the state machine containing sub_30B58/sub_30C7E and determine when sub_31070 runs relative to INT_TRAPA62 and capture operation.
2. Identify the normal post-reset path selecting TRAPA #0x3E at 0x026BC versus sub_2AA4 at 0x026BE.
3. Determine whether a later sub_259C4 reapplication follows sub_31070 before ATU interrupts resume.
4. Continue FFFF1E64 effective writer/initialization audit, FFFF8654 alias census, and first eligible sample proof.

## 6. Guardrails

No RPM, Hz, elapsed-time or physical signal interpretation. Keep raw capture values raw. No XML, ROM, LST, A2L, scanner or production-definition changes. Preserve six successor-only axis corrections and 0x0ADF2. WO90091 remains independent.
