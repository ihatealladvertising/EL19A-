# EL19A ATU-II channel-0 clock configuration and FFFF8654 boundary — V8

Date: 2026-12-05  
Target: VERSA f501.bin, FID 8CMCKRN5, SH7058  
Pinned annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
Listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

V8 is an additive hardware/software evidence refinement. It does not alter ROM, LST, XML, scanner code, or prior V7 artifacts.

## 1. Channel-0 timer configuration recovered

The NEXT6.16 listing confirms the following target writes:

| Register | Address | Target instruction | Value | Finding |
|---|---:|---:|---:|---|
| TCNT0H/L | FFFFF430–433 | sub_243AE, 0x243BA | 0 | Counter initialized to zero |
| TIOR0 | FFFFF42A | sub_243AE, 0x243CA | 0x02 | ICR0A input capture on falling edge |
| TIER0 | FFFFF42E | sub_243AE, 0x243D6 | 0x0001 | ICF0A interrupt enabled |
| PSCR1 | FFFFF404 | sub_B86C0, 0xB8708 | 0x1F | First-stage clock divider set to Pφ/32 |
| TSTR1 | FFFFF401 | sub_B86C0, 0xB870C | 0x0B | STR0 bit 0 set; channel-0 TCNT0 starts |

The same TSTR1 value 0x0B is written by sub_2982 at 0x2996. A separate setup path, sub_246B4, writes 0x73 to TSTR1 at 0x246CC; this also leaves STR0 bit 0 set. The complete runtime ordering and any later mode-dependent changes should remain part of the writer census rather than assuming one write is globally final.

The SH7058 hardware manual establishes:
- Channel 0 uses PSCR1; the PSCR1 value 0x1F selects Pφ/32.
- Channel 0 has no second-stage TCR divider; its clock is the PSCR1-scaled φ' clock.
- TSTR1 bit 0 starts TCNT0.
- TIOR0 selects the edge stored in ICR0A; value 0x02 selects falling-edge capture for input A.
- ICR0A is a 32-bit capture register holding TCNT0 when the configured external capture edge is detected.

Therefore the software sample read at FFFFF434 is a captured channel-0 counter value with a target-configured first-stage divider of Pφ/32 and a falling-edge capture setting.

This establishes a clock divider, not an operating frequency. The actual φ/Pφ source frequency is not established by the ROM evidence here.

## 2. Target input pin

V7 remains valid: sub_2AA4 calls sub_258C, and sub_258C writes PAIOR=0x7E7E at 0x2598. PA0 IOR bit 0 is clear. The SH7058 manual maps PA0 to TI0A and identifies TI0A as a channel-0 capture input.

Package options in the manual are FP-256H pin 125 or BP-272 pad U18. The fitted package, board trace and harness signal remain unknown. No crank/cam/speed semantics are assigned.

## 3. FFFF8654 initialisation/freshness boundary

The exact NEXT6.16 listing was searched for the literal `FFFF8654`:
- One code reference: sub_25804 at 0x25804 loads the address.
- One RAM declaration: FFFF8654 is declared UNDEFINED.
- No direct literal-address initialisation store is present in this bounded literal-reference search.

sub_25804 behaviour is unchanged:
- If FFFF1E64+1 bit 0 is set, it returns before refreshing the snapshot.
- Otherwise it reads current U32[FFFF14E0], compares against U32[FFFF8654], applies unsigned underflow correction and shifts right by five.
- It stores the result or invalid marker at FFFF1990+0x2D4.
- Its RTS delay slot copies current U32[FFFF14E0] to U32[FFFF8654] on either non-early-return branch.

The literal-reference negative is not proof that the cell is never initialized: indexed stores, block clears/copies, GBR aliases, pointer-derived writes and DMA remain to be exhaustively excluded. Nor does it establish the value seen by the first eligible invocation.

## 4. Freshness boundary

The V6/V7 software chain remains:
ICR0A → FFFF14E0 → sub_25804 → FFFF1C64 → loc_347C4 → FFFF85EA → snapshot FFFF85C2 → sub_3964C → FFFF196C.

The INT_ATU02_ICI0A path refreshes FFFF14E0 from ICR0A before calling sub_2088C. The INT_ATU12_IMI1AE path also calls sub_2088C but has no matching explicit ICR0A refresh in its inspected handler. Therefore it may process the last stored sample, subject to the common routine's FFFF1E64.bit0 gate.

Relative freshness among INT_ATU02, INT_ATU12, INT_ATU31 and INT_TRAPA62 remains unresolved. The separate previous-sample snapshots and their alternate writers must be considered together.

## 5. Remaining work

1. Trace every TSTR1 and PSCR1 writer and establish reachable order, gating and mode-dependent reconfiguration; include sub_246B4's 0x73 write and sub_B86C0's gated 0x1F/0x0B writes.
2. Complete FFFF8654 effective-address writer census: indexed/GBR writes, pointer aliases, block copies/clears, startup RAM init, DMA and all relevant copy lengths/ranges.
3. Establish the first eligible sub_25804 call relative to timer start, first ICR0A capture and any reset/default path.
4. Establish freshness/serialization across INT_ATU02_ICI0A and INT_ATU12_IMI1AE, then join to INT_ATU31_IMI3A and INT_TRAPA62.
5. Recover actual ECU package, board routing and harness connection independently.

## 6. Guardrails

- No RPM, Hz, elapsed-time or other physical conversion.
- Retain raw UWORD query semantics and reader-specific helper transforms.
- No XML, ROM, LST, A2L, scanner or production-definition changes.
- Preserve the six successor-only axis corrections and keep 0x0ADF2 unchanged.
- V7 remains the previous published checkpoint; V8 is additive.
