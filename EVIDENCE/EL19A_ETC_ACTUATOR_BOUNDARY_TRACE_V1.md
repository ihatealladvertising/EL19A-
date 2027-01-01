# EL19A ETC actuator boundary trace V1

**Status:** Bounded target-side static trace. The control path reaches internal software state, but no physical throttle-actuator endpoint is established.

**Target:** `VERSA f501.bin`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

**Listing member:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## Trace result

1. Existing evidence traces the throttle-target conditioning path from `0x0FEE0` through `FFFF1840` and `sub_36A26` to `FFFF1810`.
2. `sub_36E02` reads the target `FFFF1810` at `0x36E52` and feedback state `FFFF1820` at `0x36E58`; it forms their difference at `0x36E5E` and applies gain/state gating. This proves a software feedback comparison, not the physical identity of the input pin.
3. `sub_37074` stores an internal result to `FFFF183C` at `0x37096` and another value to `FFFF84A8` through the `FFFF84A4` base at `0x3716C`. The Mode 01 PID map identifies `FFFF84A8` as the serialized value for PID `0x10` (MAF rate, g/s); it is not evidence of an actuator-drive register.
4. The ETC task `sub_3723C` consumes `FFFF183C` at `0x374C8` and continues through software calculations and RAM state. No direct timer/PWM/port/driver destination is established in this bounded path.
5. In the corrected RAM cross-reference, `FFFF1820` has a direct read at `0x36E58` but no direct target-code writer. The separate `JSR @FFFF1820` at `0x4BAE` is a control-flow reference, not a proved data write or sensor acquisition path; its address-space/runtime role is unresolved.

## Cross-check and boundary

The shared peripheral-sweep TSV lists `0x3757E` and `0x37AB0` as candidate pointer-load PCs for on-chip registers. In the pinned listing member these addresses are data words (`word_3757E` and `word_37AB0`, both containing `0x99F1`), not executable instructions. They do not prove an ETC hardware sink and should be reconciled before reuse.

The trace therefore stops at a target-side control/feedback state path. It does not establish a throttle-motor PWM/bridge output, timer compare write, output pin/PFC configuration, or the physical feedback pin/ADC channel. No live-vehicle test, ECU flashing, or hardware manipulation was performed.

## Next bounded investigation

Resolve the runtime meaning and initialization of the `FFFF1820` call/reference and identify the actual writer of the feedback state. Then trace the resulting ETC command state to a confirmed peripheral write and associated PFC/pin mapping. Reuse WO90265's sink inventory only after its candidate PCs are reconciled against the pinned listing; do not infer an actuator channel from unrelated timer activity.

## 2027-01-01 superseding update — full software command path joined

The bounded trace above is not the complete ETC software subsystem. The APP-to-commanded-throttle path is now joined in `EVIDENCE/EL19A_APP_TO_COMMANDED_THROTTLE_FULL_CHAIN_TRACE_V1_2027-01-01.md`.

The earlier next-step statements are superseded: APP1/APP2 capture, plausibility, 0..800 normalization, progressivity/ratio selection, primary and mirror demand maps, torque request/arbitration, throttle-state filtering, QH0 PI contribution and software command endpoints `FFFF33EC` and `FFFF33EA/FFFF33E2` are traced. The alleged `sub_6B484` backend gap at `0x6B49E` is resolved: bytes `C8 80` decode as `tst #h'80,r0`. Actual TPS acquisition is separate through AN23/ADDR1; `FFFF1820` in `sub_36E02` is MAF lead/lag state, not TPS feedback.

The remaining ETC boundary is physical/electrical output only. No proven path connects the software command words to an SH7058 ATU/PWM/GPIO output, H-bridge, SCI/HCAN1 command, external controller, or throttle connector. The independent 7,000-rpm soft limiter remains open. RECORD_ONLY.
