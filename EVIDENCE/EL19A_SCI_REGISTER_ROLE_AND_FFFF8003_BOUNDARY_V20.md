# EL19A SCI register-role clarification and FFFF8003 producer boundary — V20

Date: 2026-12-05
Target: VERSA f501.bin, FID 8CMCKRN5, SH7058
Pinned listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

## Purpose

V20 tightens the wording of V19's SCI-side observation. The evidence proves manipulation of SCI1 control and transmit registers in the surrounding message subsystem. It does not yet prove that the selector byte FFFF8003 is populated by reading SCI1 receive-data register FFFFF00D.

## 1. Exact SCI1 register roles in the inspected code

The target listing's register map identifies:
- SCI_SMR1_B = FFFFF008
- SCI_BRR1_B = FFFFF009
- SCI_SCR1_B = FFFFF00A
- SCI_TDR1_B = FFFFF00B
- SCI_SSR1_B = FFFFF00C
- SCI_RDR1_B = FFFFF00D

In sub_2C760 (entry 0x2C75E), R8 is loaded with FFFFF008 at 0x2C76E. The accesses at 0x2C79E–0x2C7A2 and 0x2C862–0x2C86C are therefore reads/modifications/writes of SCI1 SCR, not RDR. The first operation ORs 0x50 into SCR1; the later operation masks with 0xDF, clearing bit 5. This routine also polls TCNT0 at FFFFF430 for elapsed-counter intervals and accesses the FFFF82E0 state block.

The message_update_state helper (0x2C10C) explicitly loads SCI_SMR1_B base FFFFF008, then writes the byte at offset +3 (SCI1 TDR, FFFFF00B) from the message field at FFFF810A. It also updates SCI control/status state. This is direct SCI1 transmit-side evidence in the message subsystem.

A complete code-text search for SCI_RDR1_B and FFFFF00D found only the register-map declaration, not an executable read. This is a bounded textual/disassembly negative only: computed-base/offset accesses, indirect helpers, DMA, and alternate aliases still require review.

## 2. FFFF8003 selector and nearby message block

The existing V19 facts remain:
- sub_2C220 reads FFFF8003 and dispatches selector 0x34 to sub_2C574.
- sub_2C760 reads FFFF8003 after its polling/validation path and dispatches 0x34 to sub_2C574.
- sub_31070 independently tests FFFF8003 for 0x34.
- sub_30B2C reads the adjacent FFFF8004 field in its related state branch.
- sub_2CEA0 and sub_2CEDA construct/finalize message fields in the FFFF810A region; inspected bodies do not write FFFF8003.

The sub_2C760 routine also walks the pointer list at ROM off_13AE8. Its first entry is FFFF8000; after choosing a pointer it writes a ROM-derived byte to the selected destination through an indirect pointer. This is a real table-driven write into the FFFF8000 region, but the inspected store is to the selected base pointer, not a demonstrated write to FFFF8003. The table's remaining entries are FFFF8471, FFFF9840, FFFFA072 and FFFF2118. The pointer-selection/callback path needs full provenance before assigning it a transport role.

## 3. Current defensible conclusion

The code contains an SCI1-enabled message-processing subsystem with explicit SCI1 transmit-data writes and a shared command selector at FFFF8003. However, the actual producer of FFFF8003 is not proven. Do not state that it is copied from SCI1 RDR1, that a particular SCI ISR fills it, or that the complete command packet format is known.

The 0x34 dispatch's execution context relative to INT_TRAPA62's service loop remains unresolved.

## 4. Next exact work

1. Trace SCI1 status/data access via computed base aliases and indirect helpers, including all writers/readers of FFFF8003 and FFFF8000..FFFF800F.
2. Resolve off_13AE8 table initialization and callback targets; distinguish static vector/callback setup from message data transfer.
3. Identify all callers/entry paths of sub_2C760 and sub_2C220 and map their foreground/interrupt context.
4. Continue destination-aware generic-copy/fill and computed/GBR alias analysis for FFFF1E54..FFFF1E6F; retain the V17 distinction between FFFF1E55 and FFFF1E64.bit0.
5. Keep FFFF1E64.bit0 startup value and first eligible-call state unresolved.

## 5. Guardrails

No physical-unit interpretation. No XML, ROM, LST, A2L, scanner, or production-definition changes. Preserve all six successor-only axis corrections; 0x0ADF2 remains unchanged. WO90091 remains independent.
