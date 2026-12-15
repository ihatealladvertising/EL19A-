# WO90233 Fuel / MAF / Injector Dependency Checkpoint V1

Date: 2026-12-08  
Work order: CONTROL/WO90233.md — IN_PROGRESS  
Target: VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB  
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
Annotated listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
V16 XML blob: 5a6da00a23d96820f6fed34569925f075b8dcf15  
V16 reader-source blob: e4f0c28933aedbc7805ee0f6f8cf060fcb9aa1cd

## 1. Discovery basis

This is a consumer-first checkpoint, not a repeat of WO90221 or WO90227 candidate census. It starts from the per-cylinder fuel calculation and injector timer consumer path, the derived U16 FFFF1C9A, and the separate ADC0-derived U16 FFFF1D04 path into sub_28794.

Reuse:
- WO90221 CLOSED: CONTROL/WO90221.md, blob 000b9a1cdd0363b1a4c36fa661e482bf0b8293a1.
- WO90227 CLOSED: CONTROL/WO90227.md, blob bf984917fdf312ad16f06036db1e0e6274697508.
- WO90228 V14 target timer/pulsewidth trace: EVIDENCE/EL19A_WO90228_REV_LIMIT_IGNITION_FUEL_V14.md, blob 60a105d3f9607301b4f68f6e9f2c0272e4c7db5a.
- WO90228 V11 ADC0 timer-offset producer: EVIDENCE/EL19A_WO90228_INJECTOR_OFFSET_PRODUCER_V11.md, blob 8b82eddbb9698dff152e154aa340603be38ee47b.
WO90228 is still IN_PROGRESS and was not modified or claimed.

## 2. Confirmed injector timer-command path

At 0x4ACF4 the caller iterates four channels (0..3). sub_220C0 at 0x4AD00 derives a channel mask from the channel index and a helper table at 0x220A0; it is a digital channel selector, not a physical quantity. The loop calls sub_5425C (entry 0x5425C) for the per-channel intermediate.

sub_5425C reads U16 FFFF1C9A at 0x542C8 and U8 FFFF1471 (FFFF1054+0x41D) at 0x542CE, multiplies them, calls sub_223FC, applies a selected UWORD factor (active branch U16 FFFF8494 at 0x542BE; alternate branch U16 FFFF1024), shifts/scales, and stores U16 FFFF1D66+2*ch. FFFF1471 is dynamic branch-dependent RAM, not a separately proven K multiplier. FFFF8494 is an A552-derived periodic shadow of FFFF8496; its physical unit is not established.

The same four-cylinder loop calls sub_4A784 (entry 0x4A784; callsite around 0x4AD28). It produces:
- first-stage U16 FFFF126E+2*ch (FFFF1054+0x21A+2*ch);
- after sub_543CC at 0x4A85E, shaped U16 FFFF1276+2*ch (FFFF1054+0x222+2*ch).

sub_543CC uses the four UWORD coefficients at ROM 0x093DA..0x093E1 (WO90228 V14 records 0x3614, 0x2B8E, 0x0F7A, 0x1D46) in piecewise-linear shaping. Their physical timebase/unit is not proven here.

sub_4A876 at 0x4A876 passes R4=U8[FFFF100E] channel/enable mask and R5=pointer FFFF1276 into sub_28794 at 0x4A8B2. sub_28794 reads the four UWORD values and programs ATUII DCNT8x compare/timer state. Thus the target proves a per-cylinder timer-command path:
FFFF1D66 / other channel inputs -> sub_4A784 -> FFFF126E -> sub_543CC -> FFFF1276 -> sub_4A876 -> sub_28794 -> ATUII DCNT8x.
This does not alone prove milliseconds, fuel mass, target AFR, MAF transfer or battery-dependent dead time.

## 3. Separate sub_28794 offset input: ADC0 -> FFFF1D04

Reuse WO90228 V11's static producer chain:
SH7058 ADDR0 / U16[FFFFF800] -> U16[FFFF17BA] -> U8[FFFF858A] (U8(U16(ADDR0) >> 7)) -> snapshot U8[FFFF852A] -> callback staging at FFFF1D6E -> later 0x6A-byte structure copy -> U16 FFFF1D04.

sub_28794 reads FFFF1D04 at 0x287E2 and 0x287F8 in a conditional offset/compare branch, distinct from the early R11 channel-skip path. sub_4D33C also reads FFFF1D04, combines it with ROM UWORD 0x9796, and publishes derived UWORD values at FFFF1990+0x220..+0x226.

This establishes an ADC0-derived, input-dependent timer-schedule offset. It does not identify the external sensor, board net, physical units, battery-voltage identity, MAF identity, milliseconds or a dead-time law. Keep this offset input separate from the per-cylinder FFFF1276 duration buffer and from WO90228's hard RPM-cut/channel-skip path.

## 4. Consumer-side ancestry of FFFF1C9A

FFFF1C9A is derived, not a direct PID-44 result. The service at 0x50374..0x503B8 invokes subsystem updates and finally jumps to loc_4E144 at 0x503B6.

### 4.1 FFFF1C9C via sub_4E0E4

sub_4E0E4 at 0x4E0E4 has conditional source branches. The active sensor-image branch reads U8[FFFF84D4+0x32] (numeric FFFF8506), scales by 128 and clamps to 0x1000..0x6000 before storing U16 FFFF1C9C. Selection is controlled by ROM byte 0x8CD6. The alternate path is selected through ROM byte 0x87B3 and reads either U16 ROM[0x92F2] or U16[FFFFA378+0xF40], then uses the same bounded scaling/store logic. The physical identity of FFFF8506 and both alternate sources remains unresolved. Do not label them MAF, ECT or voltage without producer proof.

### 4.2 FFFF1C9E via sub_4E034

sub_4E034 at 0x4E034 reads U32[FFFF1054+0x2BC], U16 FFFF1C8C and U16[FFFF1054+0x2A6], adds them with saturation at 0xFFFF, and stores U16 FFFF1C9E. The producers and units of all three inputs remain unresolved.

### 4.3 New ROM lookup from sub_4E076

sub_4E076 at 0x4E076 derives a signed-like query from U32[FFFF2118+8] using byte extraction/concatenation operations, clamps it to the signed 16-bit range, then calls sub_22F54 at 0x4E0C4 with ROM pointers 0x10E8A and 0xFAA2 and the derived query. The lookup result is capped at 0x0EB8 and stored at FFFF1054+0x4F4.

This is a newly discovered consumer-reachable ROM dependency outside the original candidate list. The call/helper relationship establishes that both ROM regions participate in this lookup. Their exact geometry, axis/data partition, query domain and physical role remain unresolved. Keep both as raw candidates; do not label them MAF.

### 4.4 Producer of FFFF2118+8

The writer path at 0x546B8..0x54730 is gated by FFFF34C1+0x7C.bit3 and FFFF38DF+0x9B. It compares U8[FFFFA378+0xEE3] with U8[FFFF84B4+3], using ROM threshold 0x8EDF; another branch compares U8[FFFFA378+0xE9B] with ROM thresholds 0x8D07 and 0x8EDB. It selects a dword at ROM 0x9914 or 0x9918 and stores it to FFFF2118+8. A companion dword at ROM 0x9928 or 0x992C is stored to FFFF2118+0x10. The source values and selector semantics remain unresolved. This is an additional producer chain to trace, not proof of MAF.

### 4.5 Final composition at loc_4E144

At 0x4E144 the code adds U16 FFFF1C9E to U16[FFFF1054+0x4F4] with saturation, multiplies that bounded sum by U16 FFFF1C9C, shifts/scales, and conditionally applies an additional U8 multiplier from ROM 0x83DC depending on FFFF99F0.bit6. Further gates/limits involve FFFF1C76, FFFF1C70, FFFF99F0 and FFFF1D80; a gated path compares against ROM UWORD 0x8D3A. It stores an intermediate at FFFF1054+0x514 and writes final derived U16 FFFF1C9A at 0x4E1F8.

This closes a material portion of the derivation of FFFF1C9A but leaves sensor identity, physical unit and important upstream producers open. Do not assign PID-44, target AFR, Load, MAF or fuel-mass meaning.

## 5. Four distinct high-level questions

| Question | Disposition | Boundary |
|---|---|---|
| MAF voltage-to-flow / air-mass transfer | NOT ESTABLISHED | ADC0/FFFF1D04 is timer-offset-related; 0x10E8A/0xFAA2 is reachable from FFFF1C9A but not tied to an air-mass sink. |
| Base fuel / target AFR / enrichment | NOT ESTABLISHED | Per-cylinder timer output exists; 0x0A552 remains provisional and has no proven AFR/fuel-quantity sink. |
| K multiplier | NOT LOCATED within WO90221/WO90227 reviewed cohorts | FFFF1471 is a dynamic RAM factor, not a proven K calibration. Broader consumer graph remains open. |
| Battery-voltage injector dead-time / latency | NOT ESTABLISHED | ADC0-derived FFFF1D04 is a timer offset, but sensor and units are unknown. FFFF84BE is AN27/NTC-derived, not battery-voltage proof. |

The closed WO90221/WO90227 negatives apply only to their actual reviewed populations. They do not establish system-wide absence. This checkpoint expands the source graph by 0x10E8A/0xFAA2 and its producer branch; it does not claim that MAF or injector calibrations have been found or ruled out.

## 6. Newly discovered sources and reusable evidence

New source leads reachable through FFFF1C9A:
- ROM 0x10E8A and 0xFAA2: paired lookup arguments passed to sub_22F54.
- ROM dword 0x9914/0x9918: branch-selected source copied into FFFF2118+8.
- ROM dword 0x9928/0x992C: companion branch-selected value copied into FFFF2118+0x10.
- ROM bytes 0x8EDF, 0x8D07 and 0x8EDB: branch-selection thresholds; 0x8D3A: gated limit.
Reusable target sources:
- ROM 0x093DA..0x093E1: sub_543CC shaping coefficients.
- ROM 0x9796: sub_4D33C offset coefficient.
- FFFF1471 is dynamic RAM in the per-channel path, not a table.
- FFFF8494 is a periodic shadow of A552-derived FFFF8496, not a general Load alias.

## 7. Exact unresolved dependencies / next actions

1. Trace the producer and domain of U8 FFFF1471, including FFFF1D7C, FFFF1F9A, ROM 0x8C95 and channel branch state.
2. Trace the producers of FFFF1C8C and FFFF1054+0x2BC/+0x2A6.
3. Trace the writer and physical lineage of U8 FFFF8506 and reconcile the 0x8CD6 selector.
4. Trace FFFF2118+8 source selection: FFFF A378+0xEE3, FFFF84B4+3, FFFF A378+0xE9B, thresholds and selected 0x9914/0x9918 values.
5. Inspect extents, geometry and raw bytes at 0x10E8A and 0xFAA2; trace all other consumers of these source objects and their common query domains.
6. Continue discovering all consequential fuel and injector consumers, including any shared/non-differing sources absent from prior variant-diff lists.
7. Keep ADC0-derived FFFF1D04 separate from any battery/deadtime hypothesis until the input net and units are independently proven.
8. Reuse WO90221/WO90227 bounded negative results; do not rerun their candidate census.
9. Do not take over or modify WO90228.

## 8. Checkpoint status

Read-only technical checkpoint. No XML, ROM, LST, tools or Findings records were modified. No MAF, AFR, K, deadtime or physical timer scaling was promoted. The target path FFFF1276 -> sub_28794 -> ATUII DCNT8x is confirmed, while physical time/quantity units remain unresolved. WO90233 remains IN_PROGRESS; no global negative is claimed.
