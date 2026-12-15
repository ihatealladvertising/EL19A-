# EL19A sub_5CF44 SCI2 transport boundary and FFFF8478 indirect-call gap — V22

Date: 2026-12-05
Target: VERSA f501.bin, FID 8CMCKRN5, SH7058
Pinned annotated listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

## 1. sub_5CF44 uses SCI channel 2, not SCI1

The initialization path in sub_2C634 calls sub_5CF44 at PC 0x2C6B8 with R4=0x1FFF and R5=0x55 (delay slot at 0x2C6BA). The callee:
- saves R4 in R14 and R5 in R13;
- calls sub_5D79E at 0x5CF50;
- calls sci_write_control_06_and_poll at 0x5CF56;
- loads SCI_SMR2_B base FFFFF010 into R5 at 0x5CF8A;
- repeatedly polls byte offset +4 (FFFFF014, SCI2 SSR);
- writes values to byte offset +3 (FFFFF013, SCI2 TDR) at multiple sites, including 0x5CF9C, 0x5CFE0, 0x5D02C and 0x5D062;
- continues status polling and SCI cleanup before returning.

sci_write_control_06_and_poll at 0x5F116 independently loads SCI_SMR2_B base FFFFF010 and writes byte 0x06 to offset +3 (FFFFF013) when the status permits, while polling/updating SCI status/control. sub_5D79E also uses the same SCI2 base for setup and control. This is direct SCI2 transmit/control-side evidence. It is not SCI1 RDR activity.

A bounded exact-address search for SCI_RDR2_B / FFFFF015 found only the register-map declaration, not an executable read. This does not exclude computed or indirect accesses.

## 2. Separate SCI1 setup remains in sub_2C634

After the sub_5CF44 call returns, sub_2C634 loads SCI_SMR1_B base FFFFF008 at 0x2C6BC and modifies offset +2 (FFFFF00A, SCI1 SCR) before calling sub_2C74E. This confirms the routine sequences SCI2 transmit/control activity followed by SCI1 control activity. It does not prove that either channel supplies FFFF8003.

## 3. FFFF8478 call remains unexplained

sub_2C74E loads off_13AE8[0x18] = off_13B00 = FFFF8478 into R4 at 0x2C8C4 and performs an indirect JSR at 0x2C8C6. The preceding sub_2C634 zero-fill loop writes U32 zero throughout FFFF8478..FFFFB613. The inspected sub_5CF44 body is a SCI2 control/transmit routine and does not establish a copy into FFFF8478. The source and purpose of executable contents at FFFF8478, and the condition under which this indirect call is valid, remain unresolved. Do not claim that sub_5CF44 loads this RAM code or that the call is necessarily reached in every operating mode.

## 4. FFFF8003 conclusions unchanged

V21 proves the startup fill leaves FFFF8003=0x71 after overwriting only FFFF8000. The runtime producer of FFFF8003 remains unknown. sub_2C220, sub_2C74E and sub_31070 are read-side selector consumers. No SCI1 RDR1 or SCI2 RDR2 producer has been proven.

## 5. Next work

1. Trace the exact conditions and callers that enter sub_2C634 and the branch gate at FFFF860D.bit5.
2. Resolve FFFF8478: identify all writes/copies to its range, whether a RAM-code loader or indirect callback populates it, and whether sub_2C74E's JSR can execute after the zero-fill.
3. Continue FFFF8003 producer tracing across indirect/indexed writes and the FFFF8000..FFFF8473 buffer region.
4. Continue destination-aware sub_2245C and copy_longwords_by_size caller analysis; test every destination span against FFFF1E54..FFFF1E6F.
5. Keep FFFF1E64.bit0 initialization and first eligible-call state unresolved.

## 6. Guardrails

No RPM, Hz, elapsed-time or physical signal interpretation. No XML, ROM, LST, A2L, scanner or production-definition changes. Preserve all six successor-only axis corrections and leave 0x0ADF2 unchanged. WO90091 remains independent.
