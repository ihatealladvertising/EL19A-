# WO90234 — Transition-dispatch follow-through V3

**Date:** 2026-12-08  
**Work order:** CONTROL/WO90234.md — IN_PROGRESS  
**Target ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Annotated listing SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

## 1. New result: sub_71F74 is a state-transition dispatcher at the current evidence boundary

The path previously recorded from FFFF1054+0x73C reaches sub_82D82. When the signed/absolute difference against U16 FFFF1D12+0x60 exceeds 0x64 and the FFFF38DF+0x12C gate is clear, sub_82D82 branches to sub_71F74.

The entry of sub_71F74 at 0x71F74:
- receives a state/event selector in R4 (0xFFFFFFFF bypasses the normal dispatch);
- switches GBR to FFFFA074;
- obtains an event/state descriptor using sub_802BE;
- indexes ROM descriptor data at 0x12E38 and ROM function-pointer data at 0x13780;
- tests per-event and shared gate flags;
- calls handler/qualification routines including sub_227E4, sub_2272E, sub_72884, sub_72A2A, sub_72676 and sub_72480;
- sets and clears flag bits in the FFFFA074-based event records and FFFF34C1/FFFFB605 related state;
- in some branches invokes further routines through ROM function pointers at 0x8085E, 0x8081C and 0x80884.

This is consistent with a generic event/state-transition dispatcher, not a direct spark/torque/throttle actuator writer. The callback target and later state effects remain to be traced before classifying the physical consequence. Do not infer a control function from the event ID or state flag names.

## 2. Bounded negative / positive distinction

Positive: the +0x73C result participates in a thresholded state-transition decision and can cause a state dispatcher invocation under the recorded flag conditions.

Not established: that sub_71F74 or its selected callbacks directly writes ignition timing, VTC command, torque request/limit, throttle target or an actuator register. The current checkpoint stops at the callback/descriptor boundary.

The RAM addresses FFFF2150+0xB2E and FFFF2150+0x2D4 are stage/state destinations, not proof that the underlying value is physically meaningful. Static LST labels show these areas as reserved/undefined RAM rather than a physical unit declaration.

## 3. Next discriminators

1. Resolve the actual descriptor entry selected by R4 in the sub_71F74 dispatch and its function pointer from 0x13780.
2. Trace each callback invoked by the relevant 0x73C-derived event ID through its terminal writes, but only for the selected runtime branch.
3. Inspect whether the FFFF2150+0xB2E and +0x2D4 staged values are subsequently read by a concrete control/actuator path.
4. Keep the separate 0x11FC4 reads at 0x6978E (+0x732) and 0x6A6F2 (+0x73C); do not collapse them.
5. Preserve the existing C0D6 FFFF2936 indirect/computed-pointer gap; it is not discharged by this dispatcher finding.

**Disposition:** WO90234 remains IN_PROGRESS. This finding narrows the known path to a state/event dispatcher but does not prove a terminal physical sink or global consumer completeness.