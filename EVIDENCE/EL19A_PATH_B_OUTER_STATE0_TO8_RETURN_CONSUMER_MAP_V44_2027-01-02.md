# Path-B outer-state 0–8 return consumer map — V44

Date: 2027-01-02
Status: RECORD_ONLY; full flash chain remains NO-GO.
Target: stock VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.
Primary listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## Entry contract

At sub_2B4A4 entry, the function loads U32[FFFF821C] into R0 at 0x2B4AE, copies it to R2 in the delay slot at 0x2B4B4, and dispatches based on that value. This confirms the child return is consumed as a raw outer-state candidate; subsequent logic may accept, transform, defer, or reject it.

## Numeric consumer map

| Incoming value | Consumer path | State-machine action |
|---|---|---|
| 0 | Falls through the non-2/non-4/non-1/non-3/non-8 compares to loc_2B6DA | State-0 gate tests FFFF82DC+4.bit5. If clear, exits without advancing. If set, calls sub_2C18A and commits outer word 1. |
| 1 | loc_2B66A–0x2B676 | Calls sub_2C164, then overwrites R0 with 2 and stores U32[FFFF821C]=2. It is a transition request, not a stable state-1 value after this pass. |
| 2 | Early dedicated branch at 0x2B4B0–0x2B562 | Applies E0/E1 and parser/phase/header/checksum gates, including sub_2BD18. Failure exits via the dedicated reset/no-op path; accepted phase/header paths advance into later progression handling. |
| 3 | Common state-3 gate at 0x2B678–0x2B6B8 | Checks U32[FFFF8220], FFFF8444.bit7:6, FFFF82DC+6.bit4, U32[FFFF8224], and FFFF82DC+0x0B. Depending on gates, it can retain 3, set 5, set 6, or set 8. |
| 4 | Dedicated loc_2B570 | Calls sub_2CFB8, then evaluates status bytes/bits in FFFF82DC and related protocol state before choosing a later branch. |
| 5 | loc_2B6F0–0x2B70E | Calls sub_2C220. If its staged result byte equals 0xA1, commits state 0; otherwise commits state 4. |
| 6 | loc_2B710–0x2B71E | Loads argument 4 and calls sub_2C2C0; the call delay slot stores the child's R0 directly back into U32[FFFF821C]. |
| 7 | loc_2B720–0x2B728 | Calls sub_31354, the previously identified IMASK15 terminal-spin path. |
| 8 | loc_2B6BA–0x2B6D8 | Checks U32[FFFF8440]. Count 3 or 4 advances to state 7; other counts call sub_2B268 and commit state 0. |

## Exact handling of the numeric-overlap selector returns

V43 identified four count-below-2 child selectors with numeric overlap against 0–8:

- Selector 0x21, explicit R0=1: if consumed by the next outer pass, it enters the value-1 compare at 0x2B66A, calls sub_2C164, then stores state 2. The child branch that returns 1 is a validation-error route; this outer consequence does not reclassify it as success.
- Selector 0x27, explicit 0 / 1 / possible 8: 0 takes the State-0 gate, 1 takes the sub_2C164 then state-2 transition, and 8 enters the progression-count gate that chooses state 7 or a reset to 0.
- Selector 0x34, explicit 0 on its count-other/fallback route: 0 takes the State-0 gate. This does not establish that every secondary-0x83 call reaches that exact subroute; the child status gates still qualify reachability.
- Selector 0x31, raw byte 2–12: raw values 2–8 enter the corresponding numeric consumers above. Values 9–12 do not match any explicit 0–8 branch and reach the outer no-match exit. The selector-0x31 child returns raw 2–12 only after range/table validation and response work.

## What the map proves — and what it does not

The code uses the raw child R0 as a control value for the next sub_2B4A4 pass. Some in-range values cause immediate state transformations (notably 1→2 and 5→0/4); others enter distinct gate logic. Value 0 can remain at the State-0 gate or move to 1; value 3 may fan out to 5/6/8; value 8 advances to 7 or resets to 0.

This establishes control-flow consequences of numeric returns, not their intended semantic names. A raw return numerically equal to 2–8 is not, by itself, proof that a transaction was accepted or that the associated work completed. Likewise, a no-match exit for 9–12 or an out-of-domain generic message-state byte is not proof of a runtime fault. A response-complete/idle sentinel convention remains possible for the out-of-domain classes.

No live selector receipt, message transmission, runtime state transition, ECU fault, flash erase/program operation, ROM/calibration/XML/XDF/A2L/tooling change, or vehicle hardware test is claimed. RECORD_ONLY; full flash chain NO-GO.

## Exact listing anchors

- Outer-state word load and first state-2 compare: 0x2B4AE–0x2B4B4.
- State-2 dedicated admission gates: 0x2B4B6–0x2B564.
- State-4 handler call: 0x2B566–0x2B57C.
- State-1 handler and forced transition to 2: 0x2B66A–0x2B676.
- State-3 progression gates and 5/6/8 selection: 0x2B678–0x2B6B8.
- State-0 gate and sub_2C18A transition to 1: 0x2B6DA–0x2B6EE.
- State-5 sub_2C220 and result 0/4 commit: 0x2B6F0–0x2B70E.
- State-6 sub_2C2C0 dispatch and returned-state store: 0x2B710–0x2B71E.
- State-7 sub_31354 call: 0x2B720–0x2B728.
- State-8 progression-count gate and 7/reset-to-0 result: 0x2B6BA–0x2B6D8.
- Outer no-match exit: V19 sub_2B4A4 admission map.

Disposition: numeric overlap values from selectors 0x21/0x27/0x34/0x31 are not ignored; they feed specific outer-state branches. Their intended protocol semantics remain unassigned. RECORD_ONLY; full flash chain NO-GO.
