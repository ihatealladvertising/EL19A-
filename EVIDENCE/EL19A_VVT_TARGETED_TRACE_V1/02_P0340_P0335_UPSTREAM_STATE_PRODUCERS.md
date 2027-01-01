# EL19A VVT investigation — P0340/P0335 upstream state producers (2027-01-01)

## Scope and pinned target

Bounded continuation of OPEN `WO90375`. The aim is to trace the P0340-specific diagnostic state backwards and compare the corresponding P0335 monitor paths. The previously established ICR0A-to-RPM arithmetic is reused, not repeated.

- Target: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, big-endian, 1 MiB.
- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Pinned annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`.
- Listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## Executive result

**No separate physical cam PHASE capture or input pin is established by this trace.** The P0340/P0335 monitor state examined here is generated inside the target's ATU02 ICI0A interrupt-service / phase-classification path, and then consumed by periodic DTC monitor routines. The state fields are not direct captured timestamps or raw input levels.

The best next unresolved software discriminator is the producer of `U8[FFFF9860+0x6E]` (`FFFF98CE)), which is used as a P0340-specific qualification input. The pinned-listing read sites show it being compared with ROM thresholds, but this bounded source trace did not identify its writer. Do not label it as cam angle, phase, or an external sensor.

## 1. Monitor layout and trip sites

The target has six related cam/crank monitor slots:

| Family | Slot | Status/monitor record | Function | Trip site |
|---|---:|---|---|---|
| P0340 | 56 | `FFFFA11C..A11E` | `sub_84FB2` | `0x85062`, `r4=0x38` |
| P0340 | 57 | `FFFFA11F..A121` | `sub_85190` | `0x85218`, `r4=0x39` |
| P0340 | 58 | `FFFFA122..A124` | `sub_8531E` | `0x853AC`, `r4=0x3A` |
| P0335 | 59 | `FFFFA125..A127` | `sub_84FB2` | `0x850B4`, `r4=0x3B` |
| P0335 | 60 | `FFFFA128..A12A` | `sub_85190` | `0x852A2`, `r4=0x3C` |
| P0335 | 61 | `FFFFA12B..A12D` | `sub_8531E` | `0x8545E`, `r4=0x3D` |

The periodic coordinator in the `0x861xx–0x862xx` region calls the paired monitor routines. Thus the DTC code is a downstream evaluator of diagnostic state, not itself the edge-acquisition point.

## 2. Shared prerequisites are not the PHASE input

Several fields appearing in both families are operating/monitor qualifications:

- `FFFF852A` is the AN0-derived battery/system-voltage image, approximately 0.08 V/count. The P0340/P0335 routines compare it against ROM thresholds (including `0x8F1F`). This is a supply-voltage gate, not a cam-sensor reading.
- `FFFF850E` is the copied image of `FFFF856E` status. The related VSS correction-chain evidence associates this status with vehicle-speed processing; its use in these monitor functions is a qualification, not proof of a PHASE input.
- `FFFF3628+6.bit7`, `FFFF12844+0x18` bits, `FFFF1F9A` status bytes and `FFFF38DF` monitor marker bytes gate monitor eligibility. Several values at `FFFF38DF+0x2F/+0x31` are populated from fixed ROM thresholds by `sub_852F4`; they are not sensor samples.
- `sub_224EC` performs existing-DTC/status qualification for sibling slots. It is a monitor-state test, not a sensor acquisition routine.

These gates matter to false-trip behavior but do not identify the missing cam PHASE wire.

## 3. P0340/P0335 pair comparison

### Pair 56 / 59 — `sub_84FB2`

The shared routine evaluates both slot 56 (P0340) and slot 59 (P0335) under voltage, status and enable gates. The selected trip branch supplies slot ID 56 or 59 to `sub_71F74`. The path consults the copied `FFFF850E` status and the cached voltage value `FFFF2150+0xAAE`, among other monitor state. No direct read of `FFFF14E0`, `FFFF85E4`, `FFFF1C64`, ICR0A or an additional GPIO input appears in the inspected trip branch.

### Pair 57 / 60 — `sub_85190`

P0340 slot 57 and P0335 slot 60 share the same routine but have different branch-specific prerequisites.

P0340 slot 57:
1. Requires `U8[FFFF84D4+0x56]` (`FFFF852A)) to meet ROM threshold `0x8F1F`.
2. Requires `FFFF3628+6.bit7` and `sub_224EC(-1)` eligibility.
3. Uses `U8[FFFF9860+0x6E]` (`FFFF98CE`) compared with ROM byte `0x89F0`.
4. Requires sibling P0335 slots 59/60/61 to be absent through `sub_224EC), `FFFF1F9A+0x65=0`, `FFFF3370+4=1`, and `FFFF38DF+0x2F=0`.
5. The trip call is at `0x85218` with slot 57.

P0335 slot 60 instead uses the `FFFF12844+0x18.bit2` branch, `FFFF1F9A+0x69), `FFFF3370+0x1E), and `FFFF38DF+0x31). The trip call is at `0x852A2) with slot 60.

**Unresolved P0340-only operand:** `FFFF98CE). The listing confirms the P0340 read/compare at `0x851CC–0x851D8`, and another read at `0x4F682` in an unrelated correction/lookup path. The bounded literal/offset search did not identify its writer. Computed-pointer, indexed, whole-block and other indirect writer possibilities were not globally excluded. Keep this query raw and unclassified.

### Pair 58 / 61 — `sub_8531E`

This pair supplies the most useful connection to phase-classifier state.

Common qualification:
- `FFFF852A` versus ROM `0x8F1F);
- `FFFF3628+6.bit7`;
- `sub_224EC(-1)`;
- `FFFF8682.bit7) clear;
- monitor/enable flags in `FFFF12844+0x18).

P0340 slot 58:
- Requires `FFFF2150+0x25B=0` at `0x85382–0x8538A`.
- Requires `U8[FFFF9860+0x6E]` (`FFFF98CE`) to meet ROM threshold `0x8C28` at `0x8538C–0x85398`.
- Requires `U8[FFFF2150+0x259]` to meet ROM threshold `0x842E) at `0x8539A–0x853A8`.
- Trips slot 58 at `0x853AC`.

P0335 slot 61:
- Uses the sibling enable branch and checks `FFFF1F9A+0x66).
- Compares `U8[FFFF2150+0x25B]` with ROM byte `0x842F` at `0x8544C–0x85458).
- Trips slot 61 at `0x8545E).

Both fields `FFFF2150+0x259` and `+0x25B` are invalidated together in the early-fail path at `0x85482–0x8548E). The P0340 branch uses `+0x259) as its threshold input and requires the P0335 sibling field `+0x25B) to be zero; `+0x25B) is the P0335-side comparison field.

## 4. Upstream state writers: both fields belong to the ATU02 classifier path

The two RAM counters are updated inside `INT_ATU02_ICI0A`, whose handler begins at `0x25D5A`. This is the same existing channel-0 capture interrupt context already covered by the prior ICR0A report. This section records only the monitor-state writes; it does not re-open the capture-to-RPM calculation.

### `FFFF2150+0x25B` — P0335 slot-61 comparison field

At `0x25E22–0x25E3E`, the handler increments a UBYTE counter at `FFFF1054+0x21A` (with saturation handling) and writes the updated byte back.

When the counter reaches at least four, the handler tests `FFFF8626+1.bit7`:
- If clear, it increments `FFFF2150+0x25B` at `0x25E54–0x25E74`.
- If set, it writes `0xFF` to `FFFF2150+0x25B` at `0x25E7C–0x25E82`.

This is a state/counter update in the ATU02 interrupt path, not a direct sample of a PHASE sensor. The source of the `FFFF8626+1.bit7` validity/control flag is not resolved by this bounded pass.

### `FFFF2150+0x259` — P0340 slot-58 comparison field

At `0x26B4A–0x26B68`, the handler increments the byte at `FFFF1990+0x25` and stores the updated counter.

When that counter reaches at least four, the handler tests `FFFF1E54+1.bit7`:
- If clear, it increments `FFFF2150+0x259` at `0x26B80–0x26B9C`.
- If set, it writes `0xFF` to `FFFF2150+0x259` at `0x26BA2–0x26BA8`.

This is another internal counter/validity update inside the same ATU02 handler. The source and complete lifecycle of `FFFF1E54+1.bit7` remain unresolved.

### `FFFF8682.bit7` — shared classifier/history latch

The same ATU02 path sets bit 7 at `0x26D3E–0x26D46` by reading `FFFF8682`, OR-ing `0x80`, and writing the byte back. P0340 slot 58 and P0335 slot 61 both test this bit at `0x8534E–0x85356`; when set, their common early-fail path invalidates both comparison fields.

This is strong evidence that the DTC routines depend on an ATU02-produced phase/classifier state latch. It is **not** evidence that the latch is a sampled cam PHASE edge or that the MCU receives a second sensor signal through another pin.

## 5. Evidence interpretation and stop boundary

What this trace establishes:
- The P0340 and P0335 DTC routines are paired, periodic monitor consumers.
- Their P0340-specific state `FFFF2150+0x259` and P0335 sibling state `FFFF2150+0x25B` are updated in the ATU02 ICI0A handler.
- P0340/P0335 slot 58/61 share the ATU02-set `FFFF8682.bit7` latch.
- P0340 slot 57/58 have an extra unclassified `FFFF98CE` threshold input.

What it does **not** establish:
- A separate PHASE/CKP edge capture register, dedicated cam GPIO interrupt, cam-angle measurement, desired-versus-actual phase error, VTC solenoid command or physical sensor connector mapping.
- That no other independent cam input exists anywhere in the firmware. The work is limited to these DTC state chains and the exact producers reached from their operands.
- That `FFFF98CE`, `FFFF8626+1.bit7` or `FFFF1E54+1.bit7` encode cam phase, sensor pulse count, degrees, or any physical quantity.

## 6. Next discriminator

The next bounded software step is to backtrace only the unresolved `FFFF98CE` producer and the two validity-bit lifecycles (`FFFF8626+1.bit7`, `FFFF1E54+1.bit7`), checking indexed/GBR-relative and block-copy paths. This may explain the monitor qualification, but it should not be called the PHASE sensor unless the producer reaches a distinct hardware input/capture source.

A second, genuinely independent physical discriminator remains the ECU board/part number, schematic or PCB continuity evidence mapping the fitted SH7058 pins to the ECM connector POS, PHASE and VTC terminals.

## Source evidence reused

- `CONTROL/WO90375.md` — open umbrella VVT investigation; not modified.
- `EVIDENCE/EL19A_VVT_TARGETED_TRACE_V1/01_ICR0A_CAPTURE_DISCRIMINATOR.md` — previous bounded capture investigation; reused.
- `EVIDENCE/EL19A_DTC_SIGNAL_ACTUATOR_ENDPOINT_PATHS_V1.tsv` — target DTC/control endpoint map and unresolved physical sensor/actuator pin mapping.
- `INDEX/dtc_198_crosswalk.tsv` and `INDEX/dtc_198_and_writers.tsv` — slot IDs, record offsets, trip sites and consumers.
- `EVIDENCE/EL19A_STATIC_QUERY_REGISTER_PRODUCER_MAP_V7.md` — RAM-domain/source cross-reference and prior producer findings.
- `EVIDENCE/EL19A_WO90228_0EA4C_VSS_CORRECTION_CHAIN_V18.md` — VSS status path, used only to keep `FFFF850E` distinct from a cam signal.
- Pinned annotated LST blocks: `0x25D5A–0x26D46`, `0x84FB2–0x8549E`, plus the monitor scheduler at `0x861xx–0x862xx`.

## Change boundary

Record-only evidence. No ROM, LST, A2L, XML/XDF, calibration values, scanner/tool, prior closed work order, or `CONTROL/WO90375.md` was modified. `WO90375` remains OPEN.
