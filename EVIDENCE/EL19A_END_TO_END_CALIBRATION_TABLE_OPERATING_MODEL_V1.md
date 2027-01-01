# EL19A end-to-end calibration-table operating model V1

Status: working integration pass for WO90390. No ROM, XML/XDF, or calibration values were changed.

## Scope and evidence boundary

Target: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB. The current V23 XML is treated as a structural inventory; target-side evidence and the pinned Gemini operating notes are used for runtime claims. A path is called end-to-end only when the table is joined to a target reader/query, a runtime result, and a consequential consumer. Physical units, connector identity, timer timebase, and pin/cylinder assignment remain open unless target evidence establishes them.

## Integrated operating model

### Airflow, load, and operating reference

`0x0FEE0` is a 64-entry big-endian UWORD lookup. The ADC4-derived query enters the lookup through `sub_369D0`/`sub_22E98`; the result contributes through `FFFF1810`, `sub_36E02`, `FFFF1814`, and `FFFF183C`. `0x094EE` is a Q15 gain (`27891/32768 = 0.85116577`) on the running/main branch, with a distinct ECT fallback at `0x10FEA`. `0x097F4` changes load normalization and the associated `0x0D8D6` query, rather than directly being a TP quantity. The resulting operating-model branch reaches `FFFF84AC`; this must remain separate from `FFFF8496`/`FFFF8494` calculated-load paths.

`0x0A552` is a 16x16 UBYTE multiplicative correction, neutral at raw 128. One confirmed route is `loc_379B0 → FFFF18DC → sub_37424 → FFFF84AC`, with the common output stage represented as `min(65535, floor(r6 * U8[FFFF18DC] / 128))`. A separate A552 consumer contributes to the normal calculated-load/per-channel path. Therefore an edit can affect two distinct operating branches.

### Fuel correction and per-channel calculation

`0x0AB22` is a rich-operation/state contour with a 129/130 hysteresis boundary. Its established route through `FFFF1C9C` and `FFFF1C9A` changes fuel correction and branch selection; it is not promoted as a continuous AFR target.

`0x0F050` is a four-byte Q7 correction-weight vector. `sub_478D4` calculates a channel-0-derived shared reference in `FFFF1598`; `sub_47988` reuses that reference for channels 0–3 and applies each byte as a per-channel weight before the later `sub_543CC` and `FFFF1D24 + 2*channel` staging family. Stock 128 is unity for the positive-delta scaling step. The subsequent minimum, qualification, and timer stages are separate edges.

`0x09796` has multiple target-observed roles: lower-floor contribution into the shared-reference construction, an ADC0-derived timer-offset calculation in `sub_4D33C`, and additional multiplier/inverse uses. It is not a single-purpose injector dead-time or minimum-pulsewidth parameter.

### Closed-loop O2/A/F and trims

The adopted control architecture is `sub_553B8` permission evaluation → `sub_56B3C` PI update/controller → STFT/integrator state including `FFFF2118` → `sub_55518` open-/closed-loop arbitration → normal fuel correction. Corrected typed RAM map: `FFFF1C6C` is the sole Bank 1 STFT word; `FFFF1C6E` is alignment, not a Bank 2 field. `FFFF1C82` is the Bank 1 LTFT factor; `FFFF1C84` is an inactive channel-1 slot, not Bank 2 LTFT. `sub_55518` writes two channel-arbitration words to `FFFF33CC/FFFF33CE`; the second snapshots to `FFFF33D2` and has channel-1 fuel/monitor consumers, but it is not a second adaptive bank. The ordinary LTFT writer is `sub_50888(0)` in periodic `sub_51BF8`; KAM learning/retention, qualification, clamps/resets and fuel consumers are traced. `sub_915A4` is not the LTFT writer. OBD PID copies remain reporting endpoints, not substitutes for controller state.

The A/F target and sensor objects (`0x09106`, `0x0910C`, `0x0F692`, `0x0F6B2`, `0x0F6D2`, `0x0F7F2`, `0x102FC`) belong to this larger feedback architecture. Source-selection and physical sensor conversion details remain bounded open items where the target trace does not establish them.

### Torque, QH0, ETC, and idle

APP acquisition and normalization are joined to the software-commanded-throttle path: ADC2 AN22 APS2 and ADDR1 APS1 → `sub_6502C` plausibility/fault arbitration → `sub_65174` 0..800 normalization → `FFFF9878` → `sub_6F230/sub_6F69E` progressivity/ratio selection (`0x0C3D6`, `0x10206/0x10226` or `0x10CC2/0x10CE2`, conditional `0x10246`, and `0x10A34` ramp/scalar) → `FFFF1000`. Primary demand maps `0x0D456/0x0D656` blend through `0x10286` into `FFFF158C`; mirror path uses `0x11944` and `0x121C4/0x123C4`. `0x0C756/0x0C956` form the driver-torque pair, `0x0D8D6` is the operating torque map, and stock torque arbitration includes `0x102E6` into `FFFF2B8C` before `FFFF2B7C/FFFF1642/FFFF1644`. The QH0 PI-like block `0x09746..0x09753` in `sub_6B484` writes `FFFF1658`; filtering/target processing produce `FFFF14C8/FFFF150C/FFFF163A`. Software command outputs are `FFFF33EC` and `FFFF33EA` (`FFFF33E2`, PID 0x4C); actual TPS states and command/monitor discrepancy are separately traced. This is end-to-end to software command/monitor state, not to a proven motor/H-bridge/pin. Stock `0x102E6` is all `0xFFFF` (no-cap) and is not the 7,000-rpm soft limiter. `0x0D856` remains gated/stock-neutral; `0x09700` participates in torque-reserve engagement and initializes `FFFF145A`; `0x0EDF0` is the ECT-indexed idle target.

### Ignition and diagnostics

The cold/high-octane/regular maps at `0x09B2E`, `0x09C2E`, and `0x09DAE` join the coolant/mode selection and final timing path: `FFFF1324 → FFFF1D13 → FFFF14BC/FFFF1D4C → FFFF1CE2 → FFFF1088 → FFFF1992 → FFFF85CB → Timer11`. `0x0A0F2` and `0x0E850` remain separate ceiling/limit and mode-gating surfaces. Rotational-roughness/misfire objects (`0x0B012`, `0x0B112`, `0x0B212`, and the `0x77C90–0x7AE20` cluster) must not be represented as combustion-knock retard.

Enrichment objects (`0x09B1E`, `0x0EA90`, `0x0A652`, `0x0EBC8`, `0x0EBD8`, `0x0EBE8`) remain distinct warm/high-ECT and gated-cold branches. Injector latency/voltage-offset candidates (`0x08578`, `0x08E64`) join the `sub_4D33C → sub_4A784` staging path, but target evidence does not yet justify donor-derived milliseconds or battery-voltage semantics.

## Edit-effect rules

Use `EXACT_ARITHMETIC` only for the equations and fixed-point operations explicitly established above. Use `TARGET_PATH_RELATIVE` where the table-to-output route is target-backed but a full physical conversion is not. Use `DIRECTIONAL_ONLY` for contour, selector, hysteresis, or branch movement. Use `PHYSICAL_EFFECT_UNRESOLVED` where the software endpoint is known but the physical actuator or unit conversion is not.

The most important coupling constraints are: preserve paired forward/inverse torque maps; treat `0x0FEE0`, `0x094EE`, and `0x097F4` as a coupled operating-model group; keep `0x0AB22`, `FFFF1C9C`, `FFFF1C9A`, and `0x0F050` separate but connected; and treat every `0x09796` consumer independently in an edit prediction.

## Remaining closure work

The V23 XML inventory is now expanded into the companion register: 721 address-bearing table nodes are listed, including nested axis declarations. Known target-backed surfaces retain their runtime classifications; every remaining node is explicitly marked `TARGET_STRUCTURE_ONLY` with a next discriminator. This closes the coverage accounting gap, but not the semantic/runtime gap for those rows. The next discriminator is therefore bounded per object—locate the target reader/query and downstream consumer—rather than an unqualified claim that the table is unused.

## Reader/query pass 1: ambient and barometric conditioning

Existing target evidence promotes six surfaces from structure-only to `TARGET_READER_AND_PARTIAL_PATH`: `0x0F062` reaches `sub_AAAE0` through the `0x22F28` lookup helper; `0x0E904` and `0x0E914` are called through the `sub_86D9C`/`sub_22FD8` family; `0x0C2D6` is read through `sub_6FADC`/`sub_22CF8` with tainted destinations including `FFFF28D8`; `0x10D7A` is a constant Q12 object read at `0x6FC98` with axis `0x1005E` and query sourced from `FFFF9860+0x871`; and `0x0EE96` is called from `sub_76736` at `0x768B6`, with query input `FFFFB5AE` and a staged byte at `FFFF13A2`. These are reader/query promotions, not full physical endpoint closures: exact branch ordering, complete downstream propagation, and engineering units remain open.

The same pass found bounded reader/query evidence for MAF startup/rationality surfaces: `0x0F2A6` and `0x0F39E` are reached from `sub_36A80` through `sub_22EFC`, with query/state bytes staged at `FFFF2ED8–FFFF2EDB`; `0x0E9FC` is reached from `sub_76736` at `0x7688A` and stages a result at `FFFF12C0`; and `0x10AF4`/`0x10B14` are used as the paired P0101 ceiling tables in the established `0x22F80` family. They are promoted only to partial paths because the complete branch-specific downstream effect is not yet reconstructed.

## Reader/query pass 2: downstream closures

Existing WO90228/WO90232 evidence closes several of the pass-1 rows beyond the lookup itself. `0x0E904` and `0x0E914` share the producer `min((U8[FFFF85A9]*U16[FFFF8494])>>4, 0xFFFF)` and feed immediate multiplies into `sub_223FC`. `0x0F062` joins `0x1033C` in `sub_75BF8` and reaches OBD PID `0x04` calculated engine load at `FFFF341C`. `0x0E9FC` stages its result at `FFFF12C0` in the MAF/rationality path. `0x100BE` and `0x12A0E` each have immediate ECT-indexed consumers and paired base-area additions/clamps. These rows are promoted to `END_TO_END_TARGET_PATH` in the register, while the physical load/airflow units remain open.

The same evidence closes three torque/load dependencies: `0x0C0D6` is queried by RPM (`U16[FFFF85B2]`, 12.5 RPM/count) and load (`U16[FFFF8494]`), producing `FFFF2936 → FFFF2930 → FFFF2434`; `0x10266` and `0x10D42` share the `FFFF1000` producer, store `FFFF10F6`/`FFFF1486`, and feed the interpolation at `0x66D48–0x66D64`. They are promoted to end-to-end software paths, with torque units and final actuator interpretation still bounded open.

## Reader/query pass 3: QH0/ETC vectors and throttle maps

The QH0/ETC vector paths now join the software-command outputs. `0x1100A/0x10EEA` and `0x1104A/0x10F2A` are consumed by the target-TVO/inverse-QH0 path; `0x0CD56/0x11FC4` participate in the paired forward/inverse model and downstream QH0 calculations. The `sub_6B484` decoder point at `0x6B49E` is resolved as `tst #h'80,r0` (`f501.bin[0x6B49E:0x6B4A0] = C8 80`), with its PI-like state update to `FFFF1658` proven. The complete APP-to-command trace is recorded in `EVIDENCE/EL19A_APP_TO_COMMANDED_THROTTLE_FULL_CHAIN_TRACE_V1_2027-01-01.md`.

The primary throttle-flow pair `0x10F8A/0x0F712` now joins explicit software command production: `loc_67070` maps `FFFF14C8` and writes `FFFF33EC`; `loc_65724` maps the secondary target and writes `FFFF33EA`, copied to `FFFF33E2` / OBD PID 0x4C. The mirror pair `0x12D58/0x128FE` remains separate. Physical flow units and motor/bridge/pin interface are unresolved; the software command endpoint is not.

## ETC sink boundary

The APP-to-command trace now establishes software-command endpoints and TPS monitor/reconciliation states. The previously reported `0xC880` backend gap was an incorrect decoder boundary: bytes `C8 80` at `0x6B49E` decode as `tst #h'80,r0`. The physical throttle-actuator boundary remains unresolved because no direct SH7058 motor/H-bridge/PWM/GPIO or external-controller command has been joined from `FFFF14C8`, `FFFF33EC`, or `FFFF33EA/FFFF33E2`. Do not use `FFFF1820` as TPS feedback; it belongs to the MAF lead/lag path. The separate 7,000-rpm soft-throttle limiter remains open.

## Fuel/A/F-to-injector closure boundary

The fuel-side evidence confirms the upstream architecture—A/F permission and PI routines, STFT/LTFT state, arbitration, per-channel correction, and injector-related staging—but the current static corpus does not provide a single proven chain from `FFFF2118`/`FFFF33CC` through the final pulsewidth calculation and into `sub_28794`. Existing reader traces show `sub_543CC` and `sub_4D33C` participating in correction/offset staging, while donor XML descriptions of injector latency, K-value, and pulsewidth scales remain non-target priors. The unresolved join is:

`A/F trim state → final base/per-channel pulsewidth → voltage/latency correction → timer compare → injector channel/pin`.

No physical injector pin or cylinder assignment is promoted. The next discriminator is a target-specific trace of the final pulsewidth RAM/register into the injector timer programming routine, with the latency/offset equation carried alongside it. This is the natural stopping point for the present evidence pass because further semantic labeling would rely on donor scaling rather than target proof.

## Injector timer closure update

The sink-first evidence closes the software command path farther than the earlier summary: the four-channel loop at `0x4ACF4–0x4AD3A` calls `sub_5425C`, `sub_4A912`, `sub_4A9C8`, `sub_4A3C4`, `sub_4A784`, and `sub_4B498`; `sub_4A876` then passes `r4=U8[FFFF100E]` and the per-channel buffer at `FFFF1276` to `sub_28794`. `sub_28794` iterates four channels and writes the ATUII `DCNT8A–D` compare bank at `FFFFF640–FFFFF646`. Its accepted-value branch adds `floor(value × 25 / 8)` timer counts to the channel down-counter; the conditional `FFFF1D04` branch is an alternate compare/offset path, not proven battery-voltage dead time. Injector firing-mask behavior is also joined through `FFFF100E` and the cylinder-cut request path.

This closes the target software chain to the timer compare registers. The remaining boundary is now narrower: timer clock/EXTAL conversion, output pin mux, channel-to-cylinder mapping, and measured electrical injector on-time remain unproven. Donor millisecond labels must not be applied to `FFFF1276` or the `floor(value × 25 / 8)` result without that timer crosswalk.

## Injector timer hardware update

The hardware crosswalk is now partially closed. Target startup writes `PSCR1=0x01` at `FFFFF404` and `TCR8=0x55` at `FFFFF668`. For the ATUII channel-8 group this selects the documented `Pφ/2` clock followed by `/32`, so the DCNT8 tick rate is `EXTAL/32` and one timer count is `32/EXTAL` seconds. Combined with the `sub_28794` accepted-value branch, the local timer-domain contribution is `floor(value×25/8) × 32/EXTAL` seconds, subject to the current down-counter state and branch conditions.

The remaining hardware gap is not the prescaler: the target EXTAL frequency is unidentified, and the evidence does not establish the output mode/pin mux, external injector driver polarity, or mapping of DCNT8A–D to physical cylinders. Therefore the chain is closed to a target timer-domain quantity, but not to measured electrical injector-on time or cylinder-specific wiring.

## Hardware-output stop point

The peripheral census does not add a target-specific output closure. Existing bounded audits found no proven Timer 8 output-mode/pin-mux configuration or direct port-data write that maps `DCNT8A–D` to injector connector pins. The evidence does establish the compare-register bank and its timer clock selection, but channel order `A–D` remains an ECU timer-channel order, not a proven cylinder/firing-order mapping. The target XTAL/EXTAL frequency is likewise not identified in the ROM evidence. This is the natural hardware stop point: the end-to-end software/timer chain is complete, while board-level electrical validation requires ECU hardware documentation, measured waveforms, or an external pinout/bench trace.

## Ignition chain closure update

The ignition path is now closed through the target's final software timing command. The three 16×16 UBYTE surfaces at `0x09B2E`, `0x09C2E`, and `0x09DAE` are selected/blended by coolant and `FFFF1D7D.bit7`, interpolated with their numeric payload limited to the low seven bits, and staged at `FFFF1324/FFFF1325`. The numeric path is:

`map payload → FFFF1D13 → selected FFFF14BC/FFFF14BD → FFFF1D4C → FFFF1CE2 → FFFF1088 → FFFF1992 → FFFF85CB → sub_27720 ATU-II scheduling / Timer11 programming`.

The normal branch arithmetic is established as `FFFF1D13 = max((U8[FFFF1324] & 0x7F) - U8[FFFF85A5], 0)` followed by the signed, clamped `FFFF14BC` composition. `FFFF1CE2` is the copied working state consumed by the bounded correction routine; `FFFF1C79`, optional `0x0A0F2`/`0x0E850` limits, state-dependent terms, and explicit output overrides can limit, delay, or replace a map delta. In the ordinary un-overridden branch, `FFFF85CB = 112 - S8[FFFF1992]`, so a +1 state correction produces a -1 command byte and +1 decoded degree BTDC at PID 0x0E, subject to the documented clamp.

This is an end-to-end software and timer-scheduler closure, not a physical spark closure. `sub_27720` reaches the ATU-II scheduling calculation and Timer11 programming, but the exact CKP reference tooth, Timer11 compare-register identity at the final write, dwell/coil control phase, coil-channel assignment, output pin mux, driver polarity, and measured plug firing instant remain unproven. The ignition tables therefore retain `END_TO_END_TARGET_PATH` for the software command path, while physical effect remains `PHYSICAL_EFFECT_UNRESOLVED`.

The next discriminator is a Timer11 sink-first crosswalk: identify the final compare/control register writes after `sub_27720`, resolve the Port-L function-select state and any indirect dispatch, then join the timer event to coil output and CKP phase. Until that evidence exists, no donor-derived degrees-to-tooth, dwell, or coil-channel conversion should be added to the calibration register.

## Inference-bounded closure policy

Physical-test closure is not expected for this project. Remaining hardware edges are therefore handled as inference problems, but the inference must be typed and bounded rather than silently promoted to fact.

Use the following closure levels:

| Level | Meaning | Permitted basis |
|---|---|---|
| `EXACT_TARGET` | Target arithmetic or register behavior is directly established | disassembly, ROM constants, direct reader/consumer trace |
| `TARGET_TIMER_DOMAIN` | Timer-domain quantity is established, physical unit follows from documented peripheral behavior | timer register definitions plus target prescaler/clock equations |
| `INFERRED_HARDWARE_JOIN` | Most likely physical mapping, constrained by peripheral layout, channel order, and coherent system behavior | target register family, startup configuration, firing order, paired channels, cross-ROM evidence |
| `INFERRED_ENGINEERING_UNIT` | Engineering-unit conversion is estimated rather than proven | exact target arithmetic plus documented sensor/timer convention and bounded assumptions |
| `UNRESOLVED` | Multiple materially different interpretations remain plausible | insufficient target or hardware constraints |

For ignition, the working inferred model may join the Timer11 scheduler to a crank-synchronous spark event and preserve the software polarity already proven, but it must retain explicit uncertainty for absolute tooth phase, dwell/coil phase, and coil-channel assignment. For injection, the timer-domain duration may be reported using `32/EXTAL` seconds per count and a clearly stated assumed EXTAL value, but the electrical pulse polarity and cylinder mapping remain inferred rather than measured. For ETC, `FFFF14C8`, `FFFF33EC`, and `FFFF33EA/FFFF33E2` are exact target software-command endpoints; the motor/bridge/output-pin/external-controller connection remains `UNRESOLVED`.

Inference rules:

1. Keep the exact raw address and target equation alongside every inferred unit or physical label.
2. State the assumption that converts a target-domain value into a physical interpretation.
3. Prefer a range or alternative hypotheses when the evidence does not select one mapping.
4. Use cross-ROM or peripheral conventions as supporting evidence, never as a substitute for a target reader/consumer.
5. Do not call an inferred hardware join “validated”; use `INFERRED_HARDWARE_JOIN` or `INFERRED_ENGINEERING_UNIT`.

This policy changes the natural stopping point: the project can pursue a complete inferred end-to-end model, but the final report must distinguish exact target behavior, timer-domain closure, and hardware/engineering inference at every chain boundary.

## Scalar-block correction: 0x095D6–0x095E5

The apparent 16-byte scalar block at `0x095D6–0x095E5` is not one unresolved operating object. Target reader evidence separates the active members:

- `0x095D6`: normal hard-rev entry threshold, raw `0x020C = 524`, interpreted through the proven `12.5 RPM/count` domain as 6,550 RPM;
- `0x095DE`: normal hard-rev recovery threshold, raw `0x01F4 = 500`, or 6,250 RPM;
- `0x095DC`: alternate hard-rev entry threshold selected when `FFFF1D7C.bit5` is set; stock `0xFFFE` is a disabled sentinel;
- `0x095E4`: alternate hard-rev recovery threshold under the same gate; stock `0xFFFE` is disabled.

The normal entry path reaches the injector cut chain through `sub_48024 → sub_48876 → FFFF1C70 → sub_4A912 → FFFF100E → sub_4A876 → sub_28794 → DCNT8A–D`. Recovery clears the injection-cut state when the lower threshold is met. The other contiguous UWORD members remain structural neighbors with no individually promoted runtime meaning. This removes `0x095D6` from the primary unresolved scalar-block gap and reclassifies the live function as a rev-limiter/injector-cut control pair.
