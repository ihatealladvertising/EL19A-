# Path-B outer State-2 admission and checksum/phase gates — V47

Date: 2027-01-02  
Status: RECORD_ONLY; full flash chain remains NO-GO.  
Target: stock VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.  
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
Primary listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## Entry and early flags

When U32[FFFF821C] is 2, sub_2B4A4 takes the dedicated early State-2 branch at 0x2B4B0–0x2B4C8.

It reads:
- FFFF82DC+5 and tests mask 0xA0 at 0x2B4B8–0x2B4BC. Any of those masked bits set takes loc_2B562, which commits outer value 0.
- FFFF82DC+4 and tests bit2 at 0x2B4BE–0x2B4C4. If bit2 is clear, the branch skips the deeper admission work and reaches the common continuation with outer value 2 unchanged. If bit2 is set, the phase/checksum/header admission sequence begins.

## U32[FFFF8220] == 0 path

The zero path is selected at 0x2B4C8–0x2B4D0 and calls sub_2BD18 at 0x2B4D0.

- If sub_2BD18 returns zero, the branch at 0x2B4D6 takes loc_2B562 and commits outer value 0.
- If it returns nonzero, FFFF8001 must be one of 0x10, 0x11 or 0x01 (0x2B4D8–0x2B4E8).
- FFFF8002 must equal 0xFD (0x2B4EA–0x2B4F4).
- FFFF8003 must equal 0x81 (0x2B4F6–0x2B500).

When all these gates pass, the child sets U32[FFFF821C]=3 at 0x2B502–0x2B504, updates the phase/status field at FFFF82DC+3, and reaches loc_2B678 with state 3. The State-3 consumer therefore runs in the same sub_2B4A4 invocation after the admission sequence, rather than waiting for a wholly separate callback.

Any failed phase/header comparison branches to loc_2B562, where R0=0 is loaded in the delay slot and then stored to U32[FFFF821C].

## U32[FFFF8220] nonzero path

If U32[FFFF8220] is nonzero, loc_2B514 accepts only values 1 or 3 at 0x2B514–0x2B51C. Other values branch to loc_2B562 and commit outer value 0.

For accepted dword values 1 or 3, sub_2BD18 is called at 0x2B51E:
- If its return is zero, loc_2B552 resets U32[FFFF8224] to zero and clears FFFF82DC+4.bit5. It does not write a new outer-state word, so the current outer value remains 2 through the common continuation.
- If its return is nonzero, FFFF8001 must equal 0x10 or 0xFE (0x2B526–0x2B53A), and FFFF8003 must equal 0x81 (0x2B542–0x2B54C). Any failed check takes loc_2B552 and retains outer value 2 while resetting the progression field.
- When all gates pass, loc_2B54E branches to loc_2B662, which explicitly loads and stores outer value 3.

The return from sub_2BD18 is used as a predicate; the parent does not propagate the helper's R0 as an outer-state value.

## State-2 outcome summary

The dedicated State-2 consumer therefore has three principal outcomes:

1. **Stay at 2:** FFFF82DC+4.bit2 is clear, or the nonzero-U32[FFFF8220] subpath clears the progression field after a failed checksum/phase/header gate.
2. **Advance to 3:** the applicable U32[FFFF8220] branch passes sub_2BD18 and the phase/header comparisons; state 3 is stored and then processed by the common State-3 gate in the same invocation.
3. **Reset to 0:** the early FFFF82DC+5 mask is nonzero, the zero-U32[FFFF8220] checksum test fails, the zero-path phase/header checks fail, or U32[FFFF8220] is neither 0, 1 nor 3.

The incoming numeric value 2 is thus an admission into a gated parser/progression path. It is not equivalent to an unconditional successful transaction. For selector 0x31's table-resolved raw return value 2, these are the static downstream branches if that value reaches the next outer pass.

No live checksum calculation, selector reception, transaction acceptance, runtime state transition, ECU fault, flash operation, ROM/calibration/XML/XDF/A2L/tooling change or vehicle hardware test is claimed. RECORD_ONLY; full flash chain NO-GO.

## Exact listing anchors

- Dedicated State-2 compare and early status gates: 0x2B4AE–0x2B4C8.
- Zero-U32[FFFF8220] branch and sub_2BD18 call: 0x2B4C8–0x2B4D6.
- Zero-path phase/header checks: 0x2B4D8–0x2B500.
- Zero-path explicit state-3 commit: 0x2B502–0x2B512.
- Nonzero-U32[FFFF8220] selector values 1/3: 0x2B514–0x2B51C.
- Nonzero-path sub_2BD18 and phase/header checks: 0x2B51E–0x2B54C.
- Nonzero-path explicit state-3 commit: 0x2B662–0x2B676.
- Nonzero-path progression reset / retain-state-2 route: 0x2B552–0x2B560.
- State-2 caller / common outer continuation: 0x2B678–0x2B6BA.

Disposition: outer numeric value 2 is a gated admission state. It may remain 2, advance to 3 for same-invocation State-3 handling, or reset to 0; sub_2BD18 contributes a predicate, not a returned state. RECORD_ONLY; full flash chain NO-GO.
