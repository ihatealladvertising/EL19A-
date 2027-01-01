# EL19A Inferred ETC/QH0 Hardware Join V1

## Proven target path

The established target-side chain is:

`QH0/torque maps and axes → sub_22FAC/sub_2319C lookup results → FFFF1054 staged vectors / FFFF1634/FFFF163E → FFFF1D72 torque state → sub_6B484 inverse QH0/torque solve → FFFF1614/FFFF161A airflow/ADNVPTD domain → downstream ETC routines`

The relevant surfaces include the paired QH0/torque maps at `0x0CD56` and `0x11FC4`, the QH0 vector families at `0x1100A/0x10EEA`, `0x1104A/0x10F2A`, and their mirror pairs, plus the throttle-flow/schedule families at `0x10F8A/0x0F712` and `0x12D58/0x128FE`.

## Inferred actuator join

| Join | Status | Basis | Residual uncertainty |
|---|---|---|---|
| staged QH0 state is an ETC/throttle demand or correction state | `EXACT_TARGET` for state path; `INFERRED_HARDWARE_JOIN` for actuator meaning | named target routines, QH0/torque consumers, schedule-state storage | exact command coordinate and sign |
| `sub_6B484` participates in final ETC control | `EXACT_TARGET` for inverse torque/QH0 processing | it consumes `FFFF1D72` and solves the `0x0CD56`/`0x11FC4` model through the `0x0FEC0` domain | backend gap at PC `0x6B49E`; final actuator sink not proven |
| downstream state eventually drives a motor/bridge or actuator scheduler | `INFERRED_HARDWARE_JOIN` | ETC architecture and target state topology | exact write/dispatch and peripheral endpoint |
| paired forward/inverse maps constrain command direction | `INFERRED_HARDWARE_JOIN` | `0x0CD56`/`0x11FC4` pairing and reciprocal lookup behavior | physical blade-angle scale and sign |
| feedback state closes the throttle loop | `INFERRED_HARDWARE_JOIN` | staged QH0/torque state is reused by feedback/control routines | exact feedback sensor and controller output register |

## Ranked output hypotheses

1. **Primary:** `sub_6B484` is an inverse model stage: it converts torque/QH0 state back into an airflow/ADNVPTD-domain value that later ETC routines use for target synthesis or limiting.
2. **Secondary:** the inverse result is also used as a torque-reserve or rate-limited correction, while the absolute throttle-position command is produced elsewhere in the `sub_36D80 → sub_36A26 → sub_36E02` target/feedback path.
3. **Residual alternative:** the unresolved backend instruction performs an indirect dispatch into a later motor-driver service, but no direct motor/MMIO sink is established at `sub_6B484` itself.

## Directional inference

The forward/inverse pairing means a map edit should be interpreted through the complete pair. A change that increases the forward QH0/air-charge result is expected to increase the corresponding internal demand, but the physical blade direction cannot be assigned from table monotonicity alone because motor polarity and feedback sign remain unresolved. The safe statement is therefore `DIRECTIONAL_ONLY` until the output-register family and feedback polarity are reconciled.

## ROM-only next steps

- Decode or obtain a backend definition for opcode `0xC880` at `0x6B49E`.
- Trace indirect calls/jumps immediately after `sub_6B484`.
- Census writes to timer, motor-driver, PWM, and port-function registers in the ETC routines.
- Match the feedback state used by `sub_690C6`, `sub_6A85C`, `sub_6B0EC`, and `sub_703A` to the likely throttle-position sensor path.
- Use paired-map inverse consistency and saturation behavior to infer the command coordinate.
- Rank motor polarity and channel hypotheses from startup initialization and controller sign conventions.

## Disposition

ETC/QH0 is **closed to an inverse torque/QH0-to-airflow/ADNVPTD model stage**, not to a motor-driver register. The physical actuator join remains downstream of this inverse stage. This is a stronger software interpretation and a weaker direct-actuator claim than the earlier version: it removes the unsupported assumption that `sub_6B484` itself is the final motor command sink.

## Target/feedback join update

The downstream target path is now better constrained by the `0x0FEE0` and TPS-state evidence:

`FFFF848E → FFFF184C → sub_22E98(0x0FEE0) → FFFF84A6 → FFFF1840 → sub_36A26 → FFFF1810 → sub_36E02 comparison against FFFF1820`.

The `0x0FEE0` lookup is a 64-entry UWORD conditioning curve. Its result is clamped into `FFFF1840`, then first-order filtered by `sub_36A26` into `FFFF1810`; `sub_36E02` compares that filtered target with the actual-TPS state at `FFFF1820`. This supports an inferred target/feedback throttle-control loop, but it does not prove that `FFFF1810` is the final blade-angle command: the XML/A2L-style labels for these RAM fields are not target proof, and the final motor/PWM write remains outside the established static path.

Accordingly, the most defensible ETC chain is now:

`pedal/torque/QH0 model → inverse airflow/ADNVPTD state → target-TVO/airflow conditioning → filtered TPS target → TPS feedback comparison → unresolved controller/output sink`.

The `0x10F8A/0x0F712` TVO-flow pair and `0x0F3D6/0x0F3DE` RPM-indexed TVO ceilings constrain the target side of this loop. The direction from target-TVO state to motor command remains `INFERRED_HARDWARE_JOIN`, not `EXACT_TARGET`.

## Final static boundary

The repository's latest ETC reconciliation explicitly keeps `FFFF1840` as a raw software target operand, `FFFF1810` as filtered state, and `FFFF1820` as an unresolved comparison/feedback operand. It does not prove a normal-fuel join, direct motor/PWM write, or final servo command after the comparison. The RPM×TVO arbitration results at `FFFF2BF7/FFFF2B4B` likewise lack an instruction-anchored consequential consumer into `FFFF1840`, `FFFF1810`, or an actuator sink.

Therefore the ROM-only ETC closure is:

`QH0/torque inverse model → target-TVO/airflow conditioning → filtered TPS target → feedback comparison`

with the post-comparison controller/output stage remaining an explicit `UNRESOLVED` branch. Further promotion would require decoding a new backend/indirect path rather than adding semantic labels to the existing QH0 tables.

## 2027-01-01 superseding correction — software command path and physical boundary

The earlier backend-gap statement for `sub_6B484` is superseded. Target bytes `f501.bin[0x6B49E:0x6B4A0] = C8 80` decode as `tst #h'80,r0` on `FFFF864A.bit7`; the QH0 PI-like update uses `0x09746..0x09753`, updates `FFFF165A), and writes `FFFF1658`. The APP-to-software-commanded-throttle chain continues through stock torque arbitration, target filtering, and software command states `FFFF33EC` and `FFFF33EA/FFFF33E2`. Full chain: `EVIDENCE/EL19A_APP_TO_COMMANDED_THROTTLE_FULL_CHAIN_TRACE_V1_2027-01-01.md`.

Do not describe the software chain as ending at `sub_6B484`, and do not treat `FFFF1810/FFFF1820` as a proven actual-TPS pair. Actual TPS conversion is separate. The physical actuator join remains **UNRESOLVED**: no proven target write from those command fields to PWM/GPIO/ATU, H-bridge, SCI/HCAN1 command, external controller, or throttle connector. The 7,000-rpm soft limiter is separate and open.
