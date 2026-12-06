# EL19A paired-snapshot interrupt nesting — V14 priority proof

Date: 2026-12-05
Target: VERSA f501.bin, FID 8CMCKRN5, SH7058
Pinned annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`
Listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

V14 resolves the INT_ATU02 callsite mask and the target's ATU02/ATU12 interrupt priority assignments. It corrects V13's temporary uncertainty about r12. This is a conditional runtime-mode proof: the priority values apply after the INT_TRAPA62 -> sub_24D98 -> sub_246EC setup path has executed.

## 1. Exact IPR configuration

sub_246EC at 0x0246EC calls sub_259C4 at 0x0246FC. sub_259C4 uses base FFFFED00 and writes:
- IPRC (FFFFED04) = 0xF7F8.
- IPRD (FFFFED06) = 0xFF8A.

Per the SH7058 Hardware Manual:
- ATU02 ICI0A uses IPRC bits 3–0.
- ATU12 IMI1E uses IPRD bits 3–0.
- IPR priority values are 0–15, where 0 masks the source.

Therefore the configured priorities are:
- INT_ATU02_ICI0A = 0x8.
- INT_ATU12_IMI1AE / IMI1E = 0xA (10).

Manual references: Renesas SH7058 Hardware Manual, Table 7.3 (ATU02/ATU12 vector-to-IPR mapping, p.108) and Table 7.4 (IPRC/IPRD source bit assignments, p.116):
`https://www.renesas.com/en/document/mah/sh-2e-sh7058-f-ztat-tm-hardware-manual?r=1054746`

## 2. INT_ATU02 SR mask correction

V13 described r12 as a live value at the 0x02687A SR update. Full register provenance corrects that:
- r12 is loaded with a value from RAM earlier in the handler, but is overwritten at 0x026816 by `mov.w word_26892,r12`, where word_26892 = 0xFF0F.
- MOV.W sign-extends this to 0xFFFFFF0F.
- At 0x02687A–0x026880, the handler computes `(SR & 0xFFFFFF0F) | 0x80`, setting the IMASK field exactly to 0x8 before the path reaches sub_2088C at 0x0268E0.

Thus the INT_ATU02 helper call runs at mask level 8, matching its configured priority 8. V13's "r12 live / exact mask unresolved" statement is superseded.

## 3. INT_ATU12 SR mask

INT_ATU12_IMI1AE sets IMASK=0xF in its critical section at 0x027680–0x027688, restores IMASK=0xA at 0x027692–0x027698, then calls sub_2088C at 0x0276A8. This matches the configured priority 10.

## 4. Nesting result

After the TRAPA62 setup path has executed and the IPR values above are active:
- INT_ATU12 priority 10 is higher than INT_ATU02 priority 8.
- INT_ATU02's helper call runs at mask 8, so a pending INT_ATU12 at priority 10 is eligible to preempt it.
- INT_ATU12's helper call runs at mask 10, so INT_ATU02 at priority 8 cannot preempt it.

Therefore the shared sub_2088C helper can be re-entered in one direction: INT_ATU12 can interrupt INT_ATU02 while the outer helper is executing. The helper calls sub_257AC and sub_25804 sequentially and both mutate shared previous-sample state (FFFF8650 and FFFF8654). An INT_ATU12 arrival between these operations, or during either routine, can execute the pair before the outer INT_ATU02 resumes. This creates a real potential interleaving of the paired snapshots. Whether a particular event actually lands in the critical interval depends on event timing and peripheral flags; static analysis proves eligibility, not occurrence.

A repeated invocation with unchanged FFFF14E0 can refresh FFFF8650/FFFF8654 again and yield zero differences. The exact resulting values depend on the precise preemption point.

## 5. Setup ordering caveat

Poweron_Reset has a conditional TRAPA #0x3E at 0x0268BC before calling sub_2AA4 at 0x0268BE. INT_TRAPA62's handler calls sub_24D98, which calls sub_246EC and therefore sub_259C4. However, sub_2AA4 subsequently calls sub_283E, which clears IPRA–IPRL (FFFFED00 through FFFFED16) to zero. Thus a priority setup performed by that early conditional trap is cleared by the following startup initialization. Other TRAPA #0x3E callsites exist (including 0x0010F4 and 0x00157E); a later execution of INT_TRAPA62 re-applies the timer/IPR setup. The active mode's most recent setup occurrence remains part of first-use sequencing.

## 6. Remaining work

1. Establish which TRAPA #0x3E callsite performs the effective post-reset timer/IPR setup in normal operation and its ordering relative to first capture/interrupt enable.
2. Verify no later path clears or overwrites IPRC/IPRD after the active setup.
3. Resolve FFFF1E64 startup state and all computed/bulk/DMA writer paths.
4. Continue exact first-use and alias census for FFFF8654, plus INT_ATU31_IMI3A / INT_TRAPA62 side paths.

## 7. Guardrails

No RPM, Hz, elapsed-time or physical signal interpretation. Keep raw capture values raw. No XML, ROM, LST, A2L, scanner or production-definition changes. Preserve six successor-only axis corrections and 0x0ADF2. WO90091 remains independent.
