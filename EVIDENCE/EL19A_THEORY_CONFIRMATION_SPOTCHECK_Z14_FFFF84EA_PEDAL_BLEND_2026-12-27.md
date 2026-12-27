# Theory-led spot-check — Z14 pedal blend and the FFFF84EA cross-path

Date: 2026-12-27  
Disposition: RECORD_ONLY; read-only synthesis of existing target-side traces.  
Target: Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.  
ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
Pinned LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## Question

Does the 8×8 UWORD object at `0x0C3D6` function as a torque-compensation map, or does its target-side use support a different role? What can be inferred about the controlling query `FFFF84EA` by joining its producer and independent consumers?

## Theory and prediction

The working theory was that `0x0C3D6` is a Q15 weight surface used to blend two APS-progressivity curves, rather than a conventional torque-compensation surface. If so, its reader should stage a normalized weight that is used directly by a weighted blend, and its stock payload should behave like a blend ramp.

A second prediction was that the unresolved query `FFFF84EA` might have a meaningful non-APS source. Its direct writer / snapshot lineage and any independent consumers should help distinguish a pedal sensor, RPM, or another vehicle-state input.

## Target-side result: 0x0C3D6 is a pedal-curve blend-weight surface

The target reader at `0x6F6DC` calls `sub_22CF8` for `0x0C3D6`. It passes:

- row/Y query: unsigned UWORD `FFFF84EA`, with row axis at `0x0FE20`;
- column/X query: `UBYTE[FFFF2462] << 8`, with column axis at `0x0FE10`.

The reader orientation and stock payload are already documented in `CONTROL/ARCHIVE/2026-12-13/WO65193.md` and `FINDINGS/records/FND-000034.md`. The row axis is `[0,100,200,300,400,800,1200,1400]`; the column axis is `[0,8160,16320,24480,32640,40800,48960,65280]`. Every column within a given row has the same value: row zero is `0x0000`, and rows one through seven are `0x8000`.

Consequently, for the pinned stock payload, the column query has no numerical effect. The map output is a Q15 ramp from zero to `0x8000` over the first row-query interval `FFFF84EA = 0..100` (interpolator rounding details remain outside the reused trace). The result is staged as `FFFF28E6`.

The next consumer uses `FFFF28E6` as the Q15 blend weight between two 16-point UWORD curves, producing the blended value at `FFFF2286`. The curves are selected by `FFFF1E13.bit3`; their outputs are then scaled / bounded in a further calculation that ultimately writes `FFFF1000`. That value is subsequently used as an input to downstream demand/correction lookups.

This is direct target-side evidence for **pedal-progressivity curve blending**. The current V23 XML title, “TTEPTD Torque Compensation Map - Placement B”, does not describe the traced reader/consumer role. Treat that title as a definition-reconciliation candidate, not as a basis for changing calibration bytes.

## New cross-path interpretation of FFFF84EA

The direct query lineage is more informative than a RAM-address-only label:

1. `sub_20DCE` periodically copies a `0x60`-byte block from `FFFF8534` to `FFFF84D4`. At offset `+0x16`, this maps source `U16[FFFF854A]` to query `U16[FFFF84EA]`.
2. Three dispatch-key-selected target handlers populate `FFFF854A`. The source UWORD is assembled from work-buffer byte pairs `FFFF2FE3/FFFF2FE4`, `FFFF3029/FFFF302A`, or `FFFF30BB/FFFF30BC`; valid inputs pass through `sub_21AC0` with divisor `0x0A`. The handlers have separate guards; sentinel-to-zero behavior is not identical across all three.
3. Independently, a control/reporting path reads `FFFF854A`, filters it into `FFFF856A` (including a threshold check and 15:1 history filter), then converts that filtered word by 20 into byte `FFFF8591`.
4. Under additional state gates, `FFFF8591` contributes to the OBD distance accumulators exposed by Mode 01 PID `0x31` (distance travelled since codes cleared) and PID `0x21` (distance travelled with MIL on).

This establishes that the source field is **service-fed and participates in the software path for OBD distance accumulation**. It is therefore not justified to call `FFFF84EA` a direct APS sensor value or an RPM value. A vehicle-speed / distance-related source is a useful hypothesis for the `0x0C3D6` ramp input, but it is not yet proven: the work-buffer field identities, external transport/source, physical units and update cadence remain unresolved. The fact that a field contributes to distance counters does not prove that the field itself is a speed, odometer or kilometres-per-tick value.

This cross-path makes a speed-/movement-conditioned pedal-blend hypothesis plausible, but does not yet establish whether the ECU uses vehicle speed, a distance increment, or another service-supplied quantity as the control coordinate.

## Selector polarity and record-quality cautions

The `FFFF1E13.bit3` selector is proven to choose between the two curve-placement pairs, but the inherited records conflict on polarity:

- `CONTROL/WO65305.md` records SET → `0x10206/0x10226` and CLEAR → `0x10CC2/0x10CE2`.
- `CONTROL/ARCHIVE/2026-12-13/WO65193.md` records the inverse.

No fresh disassembly was performed in this synthesis, and the pinned listing file was not present at the repository paths checked in this pass. Therefore the polarity is deliberately left **UNRESOLVED**; do not infer “normal”, “Trustful”, or a driving-mode meaning from either inherited statement until the instruction-level branch is rechecked.

A separate source-address inconsistency remains in the WO90275 outputs: the current atlas/report corrects the third `FFFF854A` writer input to `FFFF30BB/FFFF30BC`, while the corresponding path-ledger row still contains the older `FFFF30BF/FFFF30C0` text. This note follows the corrected report/atlas source pair and does not edit that existing ledger.

## Disposition

| Claim | Result | Confidence |
|---|---|---|
| `0x0C3D6` reader and stock ramp behavior | Q15 weight generated primarily from `FFFF84EA`; second query is inert with stock cells | HIGH |
| `0x0C3D6` first meaningful consumer | Weight blends the two APS-progressivity curve results | HIGH |
| `FFFF84EA` immediate source | Periodic mirror of `U16[FFFF854A]` | HIGH |
| `FFFF854A` writer family | Three guarded dispatch-key handlers; work-buffer word pairs divided by ten on valid paths | HIGH for software mechanics |
| Distance-counter relationship | Filtered source contributes to PID 0x31 / PID 0x21 accumulators | HIGH for software def-use |
| Physical source identity / units | Possible vehicle-speed or distance-related input; not established | LOW / OPEN |
| `FFFF1E13.bit3` polarity | Conflicting inherited traces | UNRESOLVED |

## Scope and next discriminator

This is a synthesis of existing pinned target-side traces; no new ROM/LST disassembly, payload census, scanner, XML/XDF/A2L edit, or work-order lifecycle change was performed. No calibration values or ROM bytes were changed.

The next decisive test is to identify the transport/producers of work-buffer pairs `FFFF2FE3/4`, `FFFF3029/2A`, and `FFFF30BB/BC` and establish the source field's physical unit / cadence. Separately, the selector-polarity conflict requires a fresh instruction-level check at the `0x6F6E8–0x6F6F0` branch.

## Evidence reused

- `CONTROL/ARCHIVE/2026-12-13/WO65193.md` — direct `0x0C3D6` reader, axes, stock payload behavior and Q15 blend consumer.
- `CONTROL/WO65305.md` — APS curve selection/blend calculation and the conflicting `FFFF1E13.bit3` polarity record.
- `EVIDENCE/EL19A_FFFF9878_ELEVEN_TABLE_GROUP_V1.md` — query, paired curve families, output staging and polarity record.
- `CONTROL/WO65739.md` — `FFFF854A -> FFFF84EA` periodic block-copy provenance.
- `EVIDENCE/EL19A_MR18_MR20_SIGNAL_PATH_ATLAS_V1.md` and `EVIDENCE/EL19A_MR18_MR20_ETC_TORQUE_AIRFLOW_IVT_SIGNAL_PATH_V1.md` — dispatch-handler writers and independent distance-counter consumer path.
- `EVIDENCE/EL19A_WO90258_PRECALL_QUERY_COHORT_ARGUMENT_AUDIT_V1.md` — direct query callsite contexts and unresolved physical-domain caution.
- `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml` — current V23 title / axis presentation for `0x0C3D6`; no XML change is authorized by this note.
