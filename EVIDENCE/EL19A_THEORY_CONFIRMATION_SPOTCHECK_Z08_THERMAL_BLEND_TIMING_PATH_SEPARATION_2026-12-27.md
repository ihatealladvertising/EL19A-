# Theory-confirmation spot-check — Z08 thermal blend versus timing-state path

**Date:** 2026-12-27  
**Target:** VERSA `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**Pinned ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Disposition:** RECORD_ONLY; no calibration/definition or work-order lifecycle change.

## 1. Question and initial theory

Z08 (`[0x040000, 0x04A784)`) was selected to test whether the temperature-conditioned `0x09B2E` / `0x09C2E` / `0x09DAE` lookup family contributes to the same consequential timing-state path as the separate `0x0A0F2` surface.

The initial hypothesis was that the thermal blend could be one input to the MBT-relative timing correction eventually consumed by the Timer11 scheduler. The discriminating prediction was a target-side join from the `0x09B2E` result (or its derived RAM state) into the `sub_46E42` → `FFFF1992` calculation.

## 2. Calibration-context clues

- The `0x09B2E` family uses three 16×16 UBYTE placements on the `0x0E4AC` / `0x0E4BC` axes. `0x09C2E` and `0x09DAE` are byte-identical in the target; `0x09B2E` is the distinct payload.
- Existing target trace work shows the `0x09B2E` route is conditionally blended using `U8[FFFF84BA]` and ROM breakpoints `0x8F0A=110` / `0x8F09=120`. This is a thermal-conditioned endpoint/variant, not proof that the table is a standalone cold, warm, regular-octane or high-octane map.
- WO90248 proves `FFFF84BA` is mirrored from an AN27 / ADC channel `0x1B` NTC-derived value through filtering, hold and failsafe logic. Its physical ECT-versus-IAT assignment remains open.

## 3. Target confirmation: staging consumer and exact effective addresses

The pinned LST resolves the previously disputed read edge in `sub_4410E`:

- `0x44110–0x44112`: load literal `off_44198 = FFFF1054` and set GBR to that base.
- `0x44114`: load the same literal into `r5`, explicitly establishing the register base for the following indexed reads.
- `0x44116`: load `word_44164 = 0x02D0`; `0x4411A`: read byte at `r5+r0 = FFFF1324`.
- `0x44122`: load `word_44166 = 0x02D1`; `0x44124`: read byte at `r5+r0 = FFFF1325`.
- `0x4411C` and `0x44126`: both values are masked with `0x7F`.

Therefore, the later reconciliation statement that the two staging cells are never read is contradicted by the exact target instructions. The base is not inferred from the displacement: it is loaded explicitly at `0x44114`. The table-result staging writers remain in the separate `sub_472DC` lookup family; no claim is made that the producer and consumer are a direct same-function call chain.

## 4. Exact arithmetic and downstream branches

Let `v1 = U8[FFFF1324] & 0x7F` and `v2 = U8[FFFF1325] & 0x7F`.

At `0x4412C–0x44144`, the routine reads ROM byte `0x8CD3` and tests bit 1:

- If bit 1 is **set**, branch to `0x44140` and write zero to `FFFF108E`.
- If bit 1 is **clear**, calculate `max(0, v2-v1)` and write it to `FFFF108E`.

The stock target byte at `0x8CD3` is `0x80`, so bit 1 is clear in the pinned ROM and the subtraction path is selected.

At `0x44146–0x44158`, the routine calculates `FFFF1D13 = max(0, v1-U8[FFFF85A5])`.

Existing target traces then establish two separate internal correction routes:

1. `FFFF1D13` is consumed by `sub_44E78` / `sub_59F46`, which produce `FFFF14BC` / `FFFF14BD`; `sub_45114` conditionally selects one into `FFFF1D4C`.
2. `FFFF108E` is consumed by `sub_5BFC8` / `sub_5C398), where it contributes to difference-driven lookup arithmetic producing `FFFF1554` / `FFFF154E`. Further consumers of those output words are not closed here.

The periodic `sub_46744` sequence calls `sub_4410E` at `0x46804` (literal `off_468C4 = 0x4410E`; delay slot `0x46806` is `nop`). This is a separate scheduled sequence from the `sub_472DC` table-producer routine and from the `sub_46E42` timing-state updater.

## 5. Comparison against the independently proven timing-state path

The `0x0A0F2` route remains:

`0x0A0F2` → signed-centred `FFFF1088` → `sub_46E42` → `FFFF1992` → `sub_470CC` → `FFFF85CB` → `sub_27720` → ATU-II Timer11 scheduling.

In the inspected `sub_46E42` code, the inputs include `FFFF1088`, `FFFFB374`, state/mode-dependent correction terms and the prior `FFFF1992` value. No read of `FFFF108D`, `FFFF108E`, `FFFF108F` or `FFFF1D13` is present in that routine. Conversely, the inspected `sub_4410E` path does not write `FFFF1088` or `FFFF1992`.

**Result:** the proposed direct join from the thermal-family result into the established `0x0A0F2 → FFFF1992` path is **not supported** by the inspected target dataflow. The thermal family instead feeds a distinct internal selector/correction branch. This is a bounded negative result, not proof that no indirect or later join can exist anywhere else in the firmware.

## 6. Scorecard and disposition

| Prediction / question | Result |
|---|---|
| `FFFF84BA` is the thermal blend input | CONFIRMED as an AN27 / NTC-derived, filtered/held/failsafe-conditioned input; physical ECT vs IAT unresolved |
| `sub_4410E` reads the staged `FFFF1324/1325` cells | CONFIRMED by explicit `r5=FFFF1054` and indexed reads at `0x4411A` / `0x44124` |
| `0x09B2E` family feeds internal state beyond lookup output | CONFIRMED to `FFFF108E`, `FFFF1D13`, `FFFF14BC/14BD`, `FFFF1D4C`, `FFFF1554/154E` |
| Thermal branch joins `sub_46E42` / `FFFF1992` | NOT OBSERVED in the inspected target chain |
| Thermal lookup output is direct degrees or MBT trim | NOT ESTABLISHED |
| `0x0A0F2` is a direct MBT-degree trim | NOT ESTABLISHED, despite its stronger Timer11 path |

Keep the three map placements and their current raw/internal scaling. Do not restore donor-derived `x-64` degree conversion or promote Cold/Octane/MBT names from this spot-check. The useful result is architectural separation: the thermal-conditioned lookup family and the `0x0A0F2` timing-state path are distinct in the confirmed local dataflow.

## 7. Evidence references

- [WO90248 — FFFF84BA source discrimination](EL19A_WO90248_FFFF84BA_SOURCE_DISCRIMINATION_V1.md)
- [WO65287 — ignition-family staging and consumers](../CONTROL/WO65287.md)
- [WO90063 — raw/internal lookup result disposition](../CONTROL/WO90063.md)
- [WO90274 — FFFF1992 timing-state path](../CONTROL/WO90274.md)
- [REC-000093 — MBT/ignition-candidate boundary](../FINDINGS/reconciliations/REC-000093.md)
- Pinned annotated LST: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip` (member SHA-256 recorded in WO90248); exact target PCs cited above.

No ROM, LST, A2L, XML/XDF, calibration values/scalings, tools, zone boundaries or work-order lifecycle were changed.
