# TRAPA62 snapshot freshness and IAT-retard input trace

**Date:** 2026-12-27  
**Target:** VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N  
**Pinned ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Pinned annotated LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Disposition:** RECORD_ONLY. No ROM, LST, A2L, XML/XDF, axis/scaling, calibration-value, tool, or work-order lifecycle changes.

## Question

Does the high-IAT-retard candidate routine consume a stale snapshot, or does it read the live filtered sensor result in the same state-update pass? Is INT_TRAPA62 a periodic timer interrupt?

## 1. Sensor acquisition and filtered NTC value

The resolved acquisition path is:

1. The INT_ATU31_IMI3A callback at loc_252E4 reads the ADC result from U16 FFFFF84A (ADDR29H_B / ADC2 channel 0x1D).
2. Three SH-2 shift-right-by-two instructions produce the ADC count divided by 64; the result is written to FFFF17B0.
3. In the same 62-entry callback group, loc_390D8 invokes sub_38BD4 followed by sub_38C30.
4. sub_38BD4 uses FFFF3601 as a two-phase latch. On a processing invocation, it seeds FFFF99A2 from FFFF17B0 when its initialization bit is clear; subsequent processing invocations apply (3 × old + new) / 4. The alternate invocation clears the phase bit and skips the sample update. Thus the filter is deliberately updated on alternate executions of this callback, not on every execution.
5. sub_38C30 converts FFFF99A2 >> 2 through the NTC lookup at ROM 0x0F406 and writes the result to FFFF99A5.

A separate direct reporting path, sub_38D5E, converts FFFF17B0 through the same NTC curve and writes FFFF99A4 for the Mode 01 PID 0F path. FFFF99A4 is not the filtered retard-path byte.

The curve/output relationship is consistent with the target NTC temperature representation, but this trace does not establish the physical sensor element or connector wiring independently of the ECU's AN/ADC naming.

## 2. TRAPA entry and loop behaviour

INT_TRAPA62 is entered through the software TRAPA #0x3E vector; it is not itself a hardware timer interrupt.

The handler initially polls FFFF8641.bit0. Its producer is the INT_ATU31_IMI3A event counter path: the ISR sets this bit after the counter reaches 10. The bit behaves as a readiness latch; the examined references do not show it being cleared once set.

After the readiness gate opens, the handler repeatedly invokes sub_20DCE and its callback dispatch. The FFFFF430 counter reads in this loop provide elapsed-counter instrumentation, but the examined code does not establish a fresh fixed-period tick wait on every pass. Therefore the loop must not be described as a proven fixed-frequency timer task.

## 3. Snapshot-to-consumer ordering

Within each sub_20DCE state-update pass:

1. Maskable interrupts are masked.
2. The copy helper sub_2245C copies 0xB6 bytes from live state block FFFF9916 to snapshot block FFFF9860.
3. Source byte FFFF9916+0x8F (FFFF99A5) therefore becomes FFFF9860+0x8F (FFFF98EF).
4. The callback dispatch then reaches entry 73, loc_467CE, which calls sub_463E4.
5. sub_463E4 reads FFFF98EF while still within that protected update sequence.

This establishes that sub_463E4 reads the snapshot copied earlier in the same foreground state-update pass. It does not read a snapshot left over from the previous pass, and the sensor ISR cannot change the source in the middle of the protected copy-and-consume sequence.

The age of the underlying ADC sample in milliseconds remains unknown. The foreground loop has no proven fixed cadence, the ADC acquisition is independently interrupt-driven, and the filter deliberately skips alternate callback invocations. The exact sample-to-consumer latency and worst-case age are therefore not bounded here.

## 4. What sub_463E4 does and does not establish

sub_463E4 reads FFFF98EF and applies the A2L-aligned calibration parameters:

- ROM 0x8CF3: mTAOFST candidate, high-intake-air-temperature retard reference.
- ROM 0x8CF9: mTARTDMX candidate, high-IAT-retard threshold / maximum-related parameter used in the routine's state comparison.
- ROM 0x88BF: mKTRTD1 candidate, low-rotation gain.
- ROM 0x88C0: mKTRTD2 candidate, high-rotation gain.

The RPM-side branch compares the RPM/400 bucket FFFF85A4 with ROM threshold 0x8A2D (16, approximately 800 RPM). The stock low- and high-rotation gain bytes are both 77, so that branch selects equal numerical gains in the stock image.

When the routine's multiple state gates permit the correction, it subtracts the 0x8CF3 reference from the filtered temperature input, clamps negative values, applies the selected gain and divides by 0x280 before clamping to the configured output ceiling. It writes the result to FFFF1D39.

This is strong evidence for a thresholded, scaled, IAT-dependent internal correction candidate. It is not yet a proven crank-angle quantity, and no direct dataflow from FFFF1D39 to the final FFFF85CB / ATU-II Timer11 command is established by this trace. Do not translate the raw result into degrees or claim a specific spark-timing change without that missing consumer chain.

## 5. Conclusions and limits

- Same-pass freshness: CONFIRMED for the snapshot read by sub_463E4.
- Fixed foreground update period: NOT ESTABLISHED.
- Exact ADC-to-consumer age in milliseconds: NOT ESTABLISHED.
- Sensor filtering: CONFIRMED as seed-then-(3 × old + new)/4 on alternate callback invocations.
- High-IAT-dependent internal correction: STRONGLY SUPPORTED by the input, A2L-aligned parameters, gates and arithmetic.
- Physical correction units / final spark degrees: NOT ESTABLISHED.
- Direct join from FFFF1D39 to the established final timing byte and ATU-II Timer11 path: NOT ESTABLISHED.

This is a bounded scheduling/freshness result. It does not supersede the separate Z08 finding that the 0x09B2E-family staged correction branch and the independently established 0x0A0F2 → FFFF1992 → Timer11 path are distinct in the inspected local dataflow.

## Evidence boundary

The trace is based on the pinned stock f501.bin and annotated LST. It records target instruction relationships, not live ECU telemetry. No runtime timing, actual IAT sensor voltage, measured spark angle, or installed-MOD behaviour is claimed from this static trace.
