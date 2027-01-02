# Path-B outer-state 0 / 1 handler effects — sub_2C18A and sub_2C164 — V45

Date: 2027-01-02  
Status: RECORD_ONLY; full flash chain remains NO-GO.  
Target: stock VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.  
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
Primary listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## Why these two handlers matter

V44 mapped numeric child returns through the outer consumer sub_2B4A4. Two of the four overlap producers can return 0 or 1. Those values do not simply become stable outer states:
- value 0 enters the State-0 gate and may call sub_2C18A before committing state 1;
- value 1 calls sub_2C164, which performs SCI control-register setup and tail-enters a shared parser/progression reset routine, after which sub_2B4A4 commits state 2.

This report resolves those downstream effects statically; it does not label either child route as a successful transaction.

## Incoming value 0 — State-0 gate and sub_2C18A

At outer consumer addresses 0x2B6DA–0x2B6E4:
- R6 is the current state word (value 0);
- the gate reads byte FFFF82DC+4 and tests bit5;
- TST #0x20 followed by BT loc_2B72A takes the exit when bit5 is **clear**;
- when bit5 is **set**, the function calls sub_2C18A at 0x2B6E8;
- after return, the branch delay slot at 0x2B6EE loads R0=1, and loc_2B70C stores that value back into U32[FFFF821C].

Thus, a consumed value 0 either leaves the state word at 0 for this pass (gate bit clear) or takes the sub_2C18A transition and commits value 1 (gate bit set).

### sub_2C18A register and branch effects

The helper uses SCI_SMR1_B as its register base:
- at 0x2C18A–0x2C196 it loads SCI_SMR1_B+2, masks the byte with 0xCF, and writes it back;
- it loads U32[FFFF8220] at 0x2C198;
- if that dword is zero, it writes 0x20 to SCI_SMR1_B+0 and selects R0=0x0F for SCI_SMR1_B+1;
- if the dword is nonzero, it writes zero to SCI_SMR1_B+0; when the dword equals 3 it selects R0=0x40 for SCI_SMR1_B+1, otherwise it selects R0=0x3B;
- at 0x2C1B2–0x2C1BC it writes the selected byte to SCI_SMR1_B+1, masks SCI_SMR1_B+2 with 0xFC and returns.

The BRR byte selected by the visible paths is therefore 0x0F for FFFF8220=0, 0x40 for FFFF8220=3, or 0x3B for other nonzero values. The code-level writes are established; no physical baud rate or live SCI behavior is claimed.

## Incoming value 1 — sub_2C164 and shared loc_2C00E reset

At outer consumer addresses 0x2B66A–0x2B676:
- the value-1 comparison calls sub_2C164 at 0x2B670;
- after that helper returns, 0x2B674 explicitly loads R0=2;
- 0x2B676 stores 2 into U32[FFFF821C].

### sub_2C164 shim

sub_2C164 is a short tail-entry shim:
- loads SCI_SMR1_B;
- reads SCI_SMR1_B+2 at 0x2C166;
- ORs 0x70 into that byte at 0x2C168;
- branches to the shared loc_2C00E setup path at 0x2C16A, with the store to SCI_SMR1_B+2 in the branch delay slot at 0x2C16C.

It has no independent stack frame or local RTS. The shared setup path returns to the original caller, after which sub_2B4A4 commits state 2. The 0x70 bit mask is established as a register write; its live hardware effect is not tested.

### Shared loc_2C00E setup/reset body

The shared body begins at 0x2C00E and ends at its RTS at 0x2C0E6. It:
- switches GBR to FFFF82D4;
- clears/masks several parser and protocol flags in the FFFF82D4-based control block;
- zeros the word at FFFF8210;
- writes zero into the progression/count word at FFFF8440 and the adjacent status bytes at FFFF8444/45;
- clears the dword/word fields beginning at FFFF8448 and the comparison/reference word at FFFF8454;
- clears bit5 of FFFF99E9;
- zeroes multiple response/parser staging bytes, including the fields corresponding to the FFFF2F00 response workspace;
- updates FFFF8470 and status bytes in the FFFF82D4 control block;
- calls sub_2C0EA near 0x2C0DE to clear E0.bit2/bit3 and apply its E2/FFFF8220-dependent timeout/configuration update.

The body therefore performs a broad state/protocol workspace reset and clears the State-6 count/progression fields before returning. This is a static write-set observation, not proof that a live serial exchange is reinitialized or accepted.

## Consequence for V43 numeric-overlap producers

- Selector 0x21's explicit return 1, and selector 0x27 secondary-1's explicit return 1, enter the same sub_2C164/shared-reset sequence and then commit outer value 2.
- Selector 0x27 secondary-2's explicit return 0, and selector 0x34's count-other/fallback 0, enter the State-0 gate. Depending on FFFF82DC+4.bit5, they either remain at the no-advance exit or run sub_2C18A and commit 1.
- Selector 0x31 raw returns 2–8 enter the corresponding dedicated numeric consumer branches mapped in V44; these values do not all take the same path.

The return values are therefore actual outer-dispatch controls in the static flow. Their protocol meaning and reachability under a received message remain unproven. No success/failure label is inferred from a numeric state alone.

No live SCI register write, serial transmission/reception, runtime state transition, ECU fault, flash operation, ROM/calibration/XML/XDF/A2L/tooling change, or vehicle hardware test is claimed. RECORD_ONLY; full flash chain NO-GO.

## Exact listing anchors

- Outer value-0 State-0 gate: 0x2B6DA–0x2B6EE.
- Outer value-1 handler and forced store of 2: 0x2B66A–0x2B676.
- sub_2C18A register reads/writes and BRR selection: 0x2C18A–0x2C1BE.
- sub_2C164 SCR-byte OR and tail branch: 0x2C164–0x2C16C.
- Shared loc_2C00E reset body: 0x2C00E–0x2C0E8.
- Nested sub_2C0EA E0-bit and timeout handling: 0x2C0EA–0x2C10A.
- State-0/1 outer consumer context: sub_2B4A4, 0x2B4A4–0x2B732.

Disposition: numeric returns 0 and 1 invoke substantive static outer handlers. Value 1 triggers sub_2C164/shared reset then commits 2; value 0 is gated and may invoke sub_2C18A then commit 1. These effects clarify control flow but do not assign undocumented protocol semantics or prove live execution. RECORD_ONLY; full flash chain NO-GO.
