# EL19A Inferred Calibration Closeout Index V1

The EL19A KEY-15 calibration set is closed at the target-relative and inference-bounded level. Physical testing is not required for the model to be usable, but non-unique hardware joins remain explicitly parameterized.

## Primary handoff

- `EL19A_KEY15_FUNCTIONAL_CLOSEOUT_V1.md` — per-surface functional status and equations.
- `EL19A_KEY15_PARAMETER_AND_HYPOTHESIS_MATRIX_V1.md` — finite hypotheses and parameterized physical joins.
- `EL19A_INFERRED_END_TO_END_COVERAGE_REGISTER_V1.md` — subsystem-level closure status.

## Chain records

- `EL19A_INFERRED_IGNITION_HARDWARE_JOIN_V1.md` — map-to-Timer11/APC, Timer1A dwell separation, PULS sequence, and phase hypotheses.
- `EL19A_INFERRED_INJECTOR_HARDWARE_JOIN_V1.md` — per-channel fuel-to-DCNT8, PKIOR gate, timer equation, and edge/channel hypotheses.
- `EL19A_INFERRED_ETC_HARDWARE_JOIN_V1.md` — QH0 inverse model, TVO/airflow conditioning, TPS target/feedback boundary, and unresolved controller sink.
- `EL19A_XML_AXIS_SCALAR_CLOSURE_PASS_V1.md` — XML-solvable axes, scalars, and promotion rules.

## Exact/parameterized/inferred boundary

| Boundary | Current disposition |
|---|---|
| Calibration reader and table geometry | exact where target-backed; raw-only otherwise |
| Fixed-point equations and branch gates | exact for documented paths |
| Timer-domain equations | parameterized by clock and edge interpretation |
| Sensor/engineering units | target-relative or parameterized |
| Channel/cylinder and pin mappings | finite inferred hypotheses |
| Final ETC motor output | unresolved post-feedback sink |

## Operating rule

No KEY-15 surface should be labeled with a physical unit, cylinder, pin, or actuator endpoint unless the target path supports it. Where it does not, the report must carry the raw equation and a finite alternative set.

## Closeout statement

The project has reached a natural stopping point for ROM/XML-only discovery. The remaining uncertainty is explicit and bounded; further work is refinement of the listed hypotheses or decoding of the specific backend paths, not an open-ended search for the basic function chain.
