# WO90364 — Consumer Scalar Census

**Target ROM:** VERSA f501.bin (FID 8CMCKRN5, SH7058/SH705822N BE, 1 MiB)
**ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
**Wall-clock runtime:** 0.0092 seconds
**Start (UTC):** 2026-12-19T22:53:45.218885+00:00
**End (UTC):** 2026-12-19T22:53:45.228636+00:00
**Total candidates:** 202

## Summary by Slice

- **MAF:** 22 candidates
- **Fuel:** 86 candidates
- **Ignition:** 94 candidates

## Summary by Classification

- **Fuel cut threshold operand:** 1
- **MAF first-order low-pass filter coefficient:** 1
- **calibration_scalar_candidate:** 99
- **calibration_table_or_curve_pointer:** 79
- **conversion_coefficient:** 15
- **firmware_architectural_constant:** 7

## WO90366 Cross-Reference

The following candidates correspond to WO90366 discoveries:

- **0x087C6:** MAF first-order low-pass filter coefficient — PROVISIONAL_SCALAR (WO90366 D1)
- **0x08811:** ADC selector / mux channel depth operand — PROVISIONAL_SCALAR (WO90366 D2)
- **0x088CE:** Fuel cut threshold operand — PROVISIONAL_SCALAR (WO90366 D3)
- **0x10AA4:** Missing-from-V22 16x1 UWORD BE lookup curve — MISSING_FROM_V22 (WO90366 D4)

## Existing Inventory Reconciliation

Addresses already catalogued in WO90222 or V22 inventory are tagged rather than counted as new discoveries:

- **0x087C8:** WO90222 UNM_021
- **0x08818:** WO90222 UNM_025
- **0x09B2E:** V22 inventory line 2
- **0x09C2E:** V22 inventory line 5
- **0x09DAE:** V22 inventory line 8
- **0x0FEE0:** V22 inventory line 469
- **0x10A84:** V22 inventory line 541

## Unresolved Boundaries

- Physical units and tunability for all raw scalar candidates remain unresolved.
- GBR-relative effective addresses depend on runtime GBR base; not resolved in this bounded scan.
- PC-relative literal pool targets may be code or data; further analysis needed.
- No whole-ROM sweep performed; bounded to confirmed consumer slices only.
