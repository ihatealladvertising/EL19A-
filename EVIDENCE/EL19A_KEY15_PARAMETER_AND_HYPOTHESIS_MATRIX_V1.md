# EL19A KEY-15 Parameter and Hypothesis Matrix V1

This matrix is the completion layer for gaps that cannot be uniquely resolved from the ROM/XML. It records the parameter, the strongest target constraint, and the permitted alternatives.

| Gap | Parameter / hypothesis | Target constraint | Working treatment |
|---|---|---|---|
| Injector clock | `f_EXTAL` | Timer8 path proves `32/f_EXTAL` seconds per DCNT count; common SH7058 reference clocks are only candidate priors | keep symbolic; numerical scenarios must name assumed clock |
| Injector edge | rising/falling/interval | `DCNT8A–D` and `PKIOR` are proven, output mode is not | rank active-duration interpretation first; retain inverted-edge alternative |
| Injector channels | A–D → cylinders | four software channels and firing-mask state are proven | preserve all permutations consistent with firing order |
| Coil channels | PULS0–3 → cylinders | PULS mask ring `0→2→3→1→0` is proven as ECU channel sequence | preserve a cylinder permutation set |
| Ignition phase | CKP tooth/offset | Timer11 uses ATU-II tooth/time scheduling | express spark angle as command plus unknown fixed phase offset |
| Dwell edge | Timer1A event role | Timer1A/Port-D path is separate from Timer11 spark scheduling | model dwell start/release as two edge hypotheses |
| ETC output | post-TPS controller sink | `FFFF1810` versus `FFFF1820` comparison is proven; final motor/PWM write is not | represent controller as a parameterized correction block with unknown output register |
| MAF/airflow units | physical sensor conversion | `0x0FEE0` query and fixed-point path are proven | retain internal counts; expose g/s only as conditional conversion |
| Torque units | QH0/torque scale | forward/inverse surfaces and `0x8000` centering are proven | use signed internal torque coordinate, not Nm |
| Idle actuator | target-to-actuator conversion | `0x0EDF0` is ECT-indexed idle target | keep target exact and actuator response inferred |
| `0x095D8/DA/E0/E2` | neighboring scalar fields | no independent reader promoted | raw structural members; no edit semantics |

## Completion rule

For calibration analysis, a surface is considered functionally closed when its raw equation, runtime consumer, directional effect, and parameter/hypothesis set are recorded. Physical uniqueness is not required for this project; unsupported uniqueness is prohibited.

## Result

All KEY-15 surfaces now have either exact target closure or an explicit parameterized/inferred continuation. The remaining work is refinement of hypotheses, not discovery of an unclassified calibration chain.
