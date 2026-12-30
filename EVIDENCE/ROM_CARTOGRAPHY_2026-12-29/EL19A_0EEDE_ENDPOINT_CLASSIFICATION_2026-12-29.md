# EL19A `0x0EEDE` endpoint classification

**Date:** 2026-12-29  
**Disposition:** RECORD_ONLY / bounded endpoint trace  
**Target:** `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N

## 1. Result

The `0x0EEDE` curve is a target-confirmed eight-point UBYTE lookup with axis `0x0E04A`. Its query is derived from `FFFF8E22`, and its return value is written to `FFFF28E8` and `FFFF9026` (`GBR+0x1D2`) before comparison/qualification logic.

The available target evidence does not establish a later reader that carries either destination into a normal actuator, fuel, ignition, or timer endpoint. The correct current classification is therefore:

**MONITOR / QUALIFICATION-STATE CANDIDATE — endpoint unresolved**

This is stronger than a generic unknown-use classification, but it is not sufficient to promote the donor label `mTPDNSLIM` or any EVAP/VTC physical identity.

## 2. Bounded path

```text
FFFF8E22
    → shift-derived query at sub_5FA70 0x62652–0x626A2
    → sub_22EFC(0x0EEDE, axis 0x0E04A)
    → return value
    → U16[FFFF28E8] at 0x626B0
    → U16[FFFF9026] at 0x626D0
    → comparisons at 0x626B8 and 0x626DE
    → no later control endpoint proven in the reviewed evidence
```

The same routine contains state-refresh eligibility logic in which retained `FFFF8E22` can be used instead of fresh `FFFF8F2E`. That supports a lifecycle/state interpretation, but does not identify the physical signal.

## 3. Branch behavior

- The first branch compares the curve result, shifted by the reader’s return handling, against a GBR-relative threshold at `+0x1AE`.
- The second branch compares the curve-derived value against `FFFF1234`-derived state.
- The writes at `FFFF28E8` and `FFFF9026` are state handoffs; the current evidence does not show a direct write to an ATU timer, GPIO/output register, injector command, or ignition command.

## 4. Calibration disposition

Keep `0x0EEDE` structurally represented only with:

- 8-point UBYTE geometry;
- raw axis `0x0E04A`;
- raw UBYTE values;
- query source `FFFF8E22` with the documented shift sequence;
- explicit MONITOR/QUALIFICATION-STATE candidate status;
- no physical-unit conversion.

The same-payload V6 symbol `mTPDNSLIM` is a donor hypothesis and remains non-authoritative for EL19A.

## 5. Next useful discriminator

The next pass should search for later reads of `FFFF28E8` and `FFFF9026` across the complete listing, including GBR-relative aliases and structure-offset accesses. If no reader is found, the negative result should close this branch as internal qualification/state machinery rather than a practical calibration control.

## 6. Non-changes

No ROM bytes, listing, calibration XML/XDF, axes, scalings, zone boundaries, or work-order lifecycle was changed. No donor semantics were promoted.
