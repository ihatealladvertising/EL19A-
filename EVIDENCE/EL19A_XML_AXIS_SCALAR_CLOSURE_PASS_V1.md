# EL19A XML Axis/Scalar Closure Pass V1

## Scope

This pass separates what the curated V23 XML can establish from what still requires target-code or hardware evidence. The XML inventory contains 721 address-bearing calibration nodes in the operating register; the independent root-axis inventory contains 758 records, including root entries and nested axis declarations. These are presentation-node counts, not counts of independent calibrations.

## XML-solvable definition facts

The XML can safely establish, when explicitly declared:

- storage address, extent, dimensions, endian, and UBYTE/UWORD type;
- root versus nested/static axis structure;
- raw scalar width and value;
- explicit display expression and inverse `to_byte` expression;
- table pairing and shared-axis reuse;
- whether a definition is raw-only, target-backed, or donor/provisional.

These facts should be retained even when runtime semantics or physical units remain open.

## Promotable target-backed coordinates

The following classes can be represented as target-backed axis/scalar definitions because the repository contains a ROM query or consumer trace in addition to the XML:

| Class | XML-side result | Remaining boundary |
|---|---|---|
| Ignition maps `0x09B2E/0x09C2E/0x09DAE` | 16×16 UBYTE surfaces with load axis `0x0E4AC` and RPM×50 axis `0x0E4BC` | physical crank phase and plug timing |
| MAF/internal airflow `0x0FEE0` | 64-entry UWORD lookup and 0..63 static index; target-side query and fixed-point conversion documented | connector/reference voltage and physical MAF identity |
| APS progressivity family | shared internal APS-count axis `0x109B4`, 0..840 target domain | pedal-angle/driver-demand physical interpretation |
| RPM-indexed TVO limits | query axis proven at 25 RPM/count for the referenced schedules | throttle-angle and motor-output conversion |
| torque/load query families | target query expressions and interpolation domains available in the axis matrix | final torque/actuator units |
| NTC curves | raw-minus-offset expressions where target arithmetic is established | physical sensor wiring and exact sensor assignment |
| timer-domain scalars | raw timer quantity and prescaler equations can be recorded | EXTAL frequency, pin mux, driver polarity |

## Scalars requiring classification, not blind promotion

The scalar alignment files contain many donor-aligned candidates. They can be included in the XML register as raw scalar definitions, but should only receive engineering units when one of these is true:

1. the target instruction sequence applies the conversion;
2. a target query/consumer establishes the domain and sign;
3. an ECU hardware reference validates the physical meaning.

Donor symbol names, matching values, or plausible screenshot values alone are insufficient. This is especially important for ignition limits, injector latency candidates, throttle reduction rates, and voltage/temperature-looking scalars.

## Axis anomalies that remain open

Some XML axes cannot be promoted beyond raw structure because the target helper width and stored bytes disagree. The known example is the alternating `[value, 0]` axis pattern used by the `0x0E904/0x0E914` family. Preserve the raw bytes and helper expectation; do not silently reinterpret the axis as a physical UWORD or UBYTE domain until the reader behavior is reconciled.

## Result

The XML can close the coordinate-definition layer for a substantial subset of the register, especially table geometry, shared axes, target query domains, and exact raw scalar expressions. It cannot close runtime reachability for XML-only rows or physical actuator mappings. The correct next action is to add these fields to the register and promote only the rows with target-backed query/consumer evidence; all other rows remain `TARGET_STRUCTURE_ONLY` or `TARGET_READER_AND_PARTIAL_PATH` with an explicit discriminator.
