# EL19A ICR0A / TI0A input-path refinement — V7

Date: 2026-12-05  
Target: VERSA f501.bin, FID 8CMCKRN5, SH7058  
Pinned annotated LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

V7 refines the V6 capture-input boundary. The target listing and SH7058 manual support the functional input name **PA0/TI0A** and show PA0 configured as an input. The fitted package, board trace, harness signal and physical meaning remain unproven.

## 1. Target-side Port A input configuration

- `sub_2AA4` calls `sub_258C` at 0x2AB8 as part of the peripheral initialization path (also invoked from 0x270A).
- `sub_258C` loads `PAIOR_W` base FFFFF720 and writes UWORD 0x7E7E to PAIOR at 0x2598.
- PAIOR bit 0 is therefore clear.
- The SH7058 manual states that PAIOR bits PA15IOR..PA0IOR correspond to pins PA15/RxD0..PA0/TI0A, and a cleared IOR bit configures the pin as input when used for an ATU-II input/output function.
- `sub_258C` also writes PACRH=0x044E and PACRL=0x044E at 0x259C and 0x25A0. Do not infer a PA0 mode field from those values; the relevant target-side direction evidence is PAIOR bit 0.

This is target firmware configuration consistent with PA0/TI0A as an input. It is not a board-level continuity measurement.

## 2. Hardware-manual mapping

The Renesas SH7058 hardware manual identifies:
- TI0A–TI0D as ATU-II channel-0 input-capture input pins.
- PA0/TI0A as the Port A pin function.
- Package-specific TI0A pad mapping: FP-256H pin 125; BP-272 pad U18.

Reference: Renesas, *SH-2E SH7059 F-ZTAT, SH7058S F-ZTAT Hardware Manual*, Rev. 5.00, Table 1.2 / Table 1.3, pages 12 and 20; Port A IO register description, page 745. The manual includes the SH7058 (Rev.3) column in its comparison tables. Official document: https://www.renesas.com/en/document/mah/sh-2e-sh7059-f-ztattm-sh7058s-f-ztattm-hardware-manual

The target ECU's actual SH7058 package option is not established in the current evidence, so do not select FP-256H pin 125 or BP-272 pad U18 as the installed physical pin.

## 3. Joined capture and query chain

The V6 source chain remains:
1. `INT_ATU02_ICI0A` branch R0=0x0B, with FFFF8684.bit7 set, reads UDWORD ICR0A at FFFFF434–FFFFF437 at 0x268B2 and stores it to FFFF14E0 at 0x268BA.
2. The handler calls `sub_2088C` at 0x268E0; `sub_257AC` and `sub_25804` consume the current sample.
3. `sub_25804` produces FFFF1C64 from the underflow-adjusted difference against FFFF8654 (or the 0xFFFFFFFF invalid marker).
4. `loc_347C4` derives UWORD FFFF85EA from FFFF1C64 and ROM byte 0x8A0A (or IVE​​CT1 fallback).
5. `sub_20DCE` copies FFFF85EA to FFFF85C2 in its 40-byte snapshot.
6. `sub_3964C` floors FFFF85C2 at 0x20 and stores FFFF196C.
7. `sub_230E8` consumes FFFF196C as its R7/Y query, with the proven reader-specific UBYTE ×16 coordinate transform.

## 4. Remaining hardware boundary

Now established:
- ATU-II channel-0 ICR0A is the register source for the FFFF14E0 update on the gated INT_ATU02 path.
- The functional channel-0 capture input is TI0A, mapped to PA0/TI0A by the SH7058 manual.
- Target initialization writes PAIOR=0x7E7E, leaving PA0 direction bit 0 clear (input).

Still unresolved:
- Which package option is fitted and the exact ECU board pad/trace/harness connection.
- The external signal source and capture edge/event configuration.
- Actual runtime counter clock, operating φ and any relevant prescaler/start conditions. Device-level channel-0 clock architecture must not be turned into a measured wall-clock period.
- FFFF8654 initial value before first software refresh.
- Relative freshness when INT_ATU12_IMI1AE calls `sub_2088C` without an explicit matching ICR0A refresh.
- Any physical interpretation such as crank/cam speed, RPM, Hz or elapsed-time units.

## 5. v7 definition constraints

- Keep FFFF196C and all dependent query coordinates raw UWORD; no RPM/Hz conversion.
- Apply only the exact reader-specific helper multiplier.
- Preserve map × dimension × reader × exact query operand joins.
- Keep six successor-only corrections: 0x0A0E2 Y; 0x0AFF2 X/Y; 0x0B012 Y; 0x0B112 Y; 0x0B212 Y.
- Keep 0x0ADF2 unchanged with static raw axes.
- Do not modify v6 or production XML.
