# EL19A weighted XML-directed targeted trace V1

**Status:** Record-only static trace slice under WO90275. No ROM, XML or calibration data was changed.

**Pinned target:** `VERSA f501.bin`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

**Listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip`, archive SHA-256 `8f88f711a585afd56d0541f56c4bc6bb0a4c57a0d58016258fde5c2f1916cc42`; member SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

**Definition under test:** `out/el19a_autodef_2026-12-16/EL19A_primary_weighted.preview.xml`.

## Results

### Reciprocal TVO/flow curves

The full 32-word vectors at `0x0F712` and `0x128FE` are byte-identical; `0x10F8A` and `0x12D58` are also byte-identical. Target callers use the pairs in opposite orientations:

- At `0x68D58`, `0x128FE` is queried by `U16[FFFF2C92]`; the result is stored at `FFFF1784`.
- At `0x6810A`, `0x12D58` is queried by `FFFF1784`; the result is stored at `FFFF1756`.

The exchanged argument roles and matching vectors establish reciprocal target lookups, consistent with the existing EL19A ETC batch evidence. Engineering-unit scaling is not established by this trace. The preview XML's “Temperature Compensation Table” label for `0x128FE` conflicts with this target-side role and should not be used as evidence.

### Pedal-envelope curve/axis roles

The target ROM confirms exact twin pairs `0x10EAA == 0x12B3E`, `0x10ECA == 0x12B5E`, and `0x105DC == 0x12B7E`. The shared axis is `[0, 30, 60, 100, 150, 200, 240, 280, 350, 450, 500, 550, 800, 1000, 1400, 2000]`.

At `0x7006C` and `0x7007C`, `sub_7004E` passes `0x10ECA` and `0x10EAA` as separate curve inputs on axis `0x105DC`, queried with `U16[FFFF8534+0x16]` (`FFFF854A`). At `0x701AC` and `0x701BA`, `sub_70168` passes `0x12B5E` and `0x12B3E` as separate curve inputs on axis `0x12B7E`, queried with `U16[FFFF84D4+0x16]` (`FFFF84EA`). The target code therefore disproves treating `0x12B5E` as an axis.

This conflicts with the preview's “paired with 0x12B5E” note on `0x10EAA`; its exact mirror is `0x12B3E`. The preview includes `0x12B5E` as a separate curve with axis `0x12B7E`, but its generated `RAW_..._2D_AXIS...` name is misleading: the target passes `0x12B5E` as curve data (`R4`) and `0x12B7E` as the lookup axis (`R5`). Reuse WO90275's query-lineage result: `FFFF84EA` is a periodic mirror of `FFFF854A`, with guarded service-handler writers; the physical meaning and units of those inputs remain unresolved.

### Throttle-control output boundary

The existing target path conditions the throttle target through `0x0FEE0`, `FFFF1840`, `sub_36A26` and `FFFF1810`; `sub_36E02` reads the target and actual-position state (`FFFF1810` and `FFFF1820`). In the bounded downstream code, `sub_37074` writes internal states including `FFFF183C` and `FFFF84A8`. The Mode 01 map identifies `FFFF84A8` as the value serialized for PID `0x10` (MAF rate, g/s). That is a diagnostic airflow output, not proof of an actuator-drive endpoint. `FFFF183C` continues into the ETC task, but this slice does not establish a timer/PWM, H-bridge, pin/PFC or feedback-pin endpoint.

## Next bounded tests

1. **Close the actuator boundary:** continue from `FFFF183C` through the ETC task to the first exact timer/PWM/port write and its PFC/pin configuration; independently trace the feedback acquisition. Stop at internal state if no physical endpoint is statically supported. Reuse WO90265 sink evidence; do not broaden into a peripheral sweep.
2. **Resolve the mirror round-trip consumers:** follow `FFFF1784` and `FFFF1756` only to their first meaningful consumers and compare them with the main path. Do not rediscover the table readers.
3. **Test envelope contribution:** follow `FFFF345E` and the mirror envelope result into demand/throttle staging to determine whether each affects a command or only supervision. Keep `FFFF854A`/`FFFF84EA` source semantics unassigned absent new evidence.
4. **Keep a negative semantic control:** preserve `0x1031C` as provisional/raw until its target query and consumer support its donor label; its `0x0F962` Q16-ratio axis contradicts an ECT interpretation.

The next highest-information trace is item 1; it is the remaining boundary between the evidenced software control path and a proven physical throttle actuator.
