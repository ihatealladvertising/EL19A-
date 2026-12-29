# EL19A FFFF84AC operating-model output and 0x094EE branch trace — 2026-12-29

## Scope and basis

Bounded target-side follow-through on sub_37424, its preceding sub_369D0 producer stage, and the shared UWORD output at FFFF84AC. ROM basis is stock VERSA f501.bin (1 MiB, FID 8CMCKRN5, SH7058). This note records target listing/disassembly observations; it does not claim live-ECU validation.

## Confirmed writer and correction

The complete annotated listing contains one confirmed direct writer to UWORD FFFF84AC in this trace: sub_37424, PC 0x375CC. The function loads base FFFF8494 at 0x375C4, then stores r0 at displacement +0x18, i.e. FFFF84AC.

Direct references at 0x547CC, 0x54DDE, and 0x5C932 are reads/contextual address references, not stores to this word. The earlier attribution of sub_28C5A as a second writer is withdrawn: its inspected body does not establish a store to FFFF84AC or a pointer to the FFFF8494 structure. Disposition is one confirmed writer; no second writer established, not a universal proof against all computed/indirect aliases.

## Callback dispatch

sub_37424 is entry 3 in the seven-entry callback vector at off_21744 (table address 0x21744), immediately after loc_369D0. The group is dispatched by the INT_ATU31_IMI3A service around 0x209A6–0x20D9A.

Entry conditions established from the SH-2 tests/branches:
- FFFF8641.bit1 must be clear for the service to proceed past its reentrancy/busy check; the service sets that bit while executing.
- FFFF8641.bit5 must be set for the off_21744 group to dispatch.
- Bits 6 and 7 gate earlier callback groups, not this group itself.
- The exact timer period/frequency has not been established.

## Two input branches in sub_37424

At 0x37456, the routine tests byte U8[FFFF9916+0x6E] (effective address FFFF9984):
- Nonzero selects the main operating-accumulator branch (loc_37466).
- Zero selects the ECT-indexed fallback branch (loc_3758C).

The main branch has additional raw status/mode/validity gates involving FFFF99F1 bits 7/6, FFFF371E+0x132, FFFF861A+2 bit 0, U16[FFFF199C], and U16[FFFF85C4+0xA]. Their semantic names are not established and should remain raw gate conditions.

In the main branch, U32[FFFF183C] is read at 0x374C8. A nonpositive accumulator takes a fallback subpath; a positive value is processed using ROM UWORD 0x094EE, ROM bytes 0x8B83 and 0x8A0A, and interpolation/division helpers sub_21BE4 / sub_21E44, with intermediate limits. Thus 0x094EE participates only in this main branch, not the ECT fallback.

The ECT fallback queries ROM UWORD vector 0x10FEA using U8[FFFF84B8] (AN27 ECT/coolant temperature) through sub_22E60; results are staged at FFFF1844 and FFFF1848. The lookup axis/input association is target-supported; the curve's output physical meaning remains provisional.

Both branches converge at loc_375AA. The common output stage uses U8[FFFF18DC] and selected r6:

    FFFF84AC = min(65535, floor(r6 * U8[FFFF18DC] / 128))

This equation is based on the observed multiply, right shift by seven, saturation, and final UWORD store. The physical meaning/units of FFFF18DC remain unresolved.

## Upstream accumulator lineage

sub_369D0 is the preceding callback entry and prepares the state consumed by sub_37424. It calls sub_36A80, sub_36D80, sub_36A08, sub_36A26, sub_36E02, and sub_37074, among other setup paths.

sub_3717E initializes FFFF1830 from IVECT1 (0xFFFFFFFF, signed -1). sub_37074 then assembles:

    FFFF183C = max(0, int16(FFFF1830) + U32[FFFF1814] + U16[FFFF1CD4])
    FFFF183C = max(0, U32[FFFF1814] + U16[FFFF1CD4] - 1)

The -1 is a fixed sentinel/bias, not a live sensor correction.

FFFF1814 is derived from filtered throttle target FFFF1810 minus actual throttle position FFFF1820, weighted/interpolated with ROM data (including 0x8304) and status context. This supports an electronic-throttle target/actual error contribution; it does not establish a direct MAF mass-flow quantity. FFFF1CD4 is a zero-extended UWORD shared with a companion calculation; its physical interpretation remains open.

## Consumers / separation from nearby state

sub_5475E and sub_54D6C use a base pointer to FFFF84AC and inspect byte fields at offsets +0x0A and +0x03 against ROM thresholds (0x857E, 0x857F, 0x8588, 0x8589, 0x830D) under monitor/status gates. These are evidence of downstream monitoring/qualification use, not a physical-unit assignment.

sub_5C91A reads U8[FFFF84AE] (offset +2) as a selector into vector 0x10BAE; it does not write FFFF84AC. Keep FFFF84A8 (separate MAF/PID-0x10 output) and FFFF8496 (separate calculated-load/PID-0x04 path) distinct from FFFF84AC.

## Working dispositions

| Item | Working label / disposition | Confidence |
|---|---|---|
| ROM 0x094EE | Operating-Model Q15 Gain (0.85116577); raw UWORD 27891 / 32768 | High for arithmetic; physical unit unknown |
| RAM FFFF183C | Operating-Model Accumulator | High for construction; input semantics partly open |
| ROM 0x10FEA | ECT-Indexed Compensation Curve | High for ECT-indexed lookup; output meaning provisional |
| RAM FFFF18DC | Final Output-Stage Multiplier (raw UBYTE) | High for arithmetic position; semantic role unknown |
| RAM FFFF84AC | Shared Calculated Operating-Model Reference (UWORD) | High for writer/formula; physical unit unknown |
| RAM FFFF9984 | Raw branch selector/state byte; meaning unresolved | High for branch polarity, low for semantics |

## Corrections and limits

- Withdraw the unsupported second-writer attribution to sub_28C5A.
- Do not invert the FFFF9984 branch polarity: nonzero selects the 0x094EE main branch; zero selects ECT fallback.
- Do not assign engineering units to FFFF183C, FFFF18DC, or FFFF84AC.
- The callback period, meanings of raw gate bits, active producer/semantic identity of FFFF18DC, and exact physical output represented by FFFF84AC remain open.
- RECORD_ONLY: no ROM bytes, LST, XML/XDF, axes/scalings, or calibration payload changed.