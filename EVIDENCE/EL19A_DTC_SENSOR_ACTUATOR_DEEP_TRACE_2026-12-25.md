# EL19A DTC Sensor / Actuator Deep Pass — 2026-12-25

## Scope and method

Target is the pinned VERSA f501 / FID 8CMCKRN5 SH7058 listing. This is a target-side DTC navigation pass, not a physical harness verification or calibration change. A2L function names are used only as semantic cross-checks. Keep three relations separate:

1. diagnostic relation — a sensor/state participates in a monitor that can set a DTC;
2. operational relation — the signal participates in normal engine control;
3. response relation — a monitor/fault state changes an actuator or fallback output.

No XML/XDF/ROM bytes were changed. Existing work-order ownership remains intact.

## 1. ETC / pedal / throttle monitor cluster

### APP/TPS-like signal records

- DTC slots 166/167: P2123 / P2122. `sub_9838C` reads U16 at `FFFF9866` (GBR base `FFFF9860` + 6) and compares it with the two-sided calibration thresholds around ROM `0x91C2` / `0x91C6`. The monitor includes global status, engine/temperature gates and writes the separate DTC slots at PCs `0x983FC` (slot `0xA6`) and `0x9841A` (slot `0xA7`).
- DTC slots 168/169: P2128 / P2127. `sub_98442` reads U16 at `FFFF986A` (base + 0x0A) and uses the separate threshold pair based at ROM `0x91C4`; writes occur at `0x984B4` (slot `0xA8`) and `0x984D2` (slot `0xA9`).
- P2135 slot 176 is in the same FFFF9860 sensor-state family. The comparison routine beginning at `0x988DE` reads multiple U16 values from offsets `+0x10,+0x12,+0x14,+0x16,+0x1A`, forms deltas/range comparisons, and calls the DTC provider at `0x989DC` with slot `0xB0`.
- P0120 has duplicate slots 71/73/74; P0121 has one indexed slot (129); P0122 and P0123 each have a second monitor route (slots 175 and 174 respectively). P0222/23 have separate writers in `sub_816FE` and `sub_98758`. These are not one interchangeable “throttle fault” path. The earlier P012x/P022x routines mostly gate on operating state and shared flags; they are not themselves raw ADC acquisition routines.
- In the M4R A2L the analogous function descriptions include “ETC control APS/TPS diagnosis”, “APO input value mismatch diagnosis”, “TPS1 4 times input signal”, “motor relay diagnosis” and “ETCACTR mechanical failure diagnosis”. These descriptions support the family interpretation only; they do not assign target RAM fields to physical APP/TPS tracks.

### FFFF9860 DTC operands are periodic snapshot fields

The monitor-visible FFFF9860 words are not necessarily the live producer cells. In `sub_20DCE`, after the callback sweep, PC `0x20F40` loads source `FFFF9916`, PC `0x20F42` loads destination `FFFF9860`, and PC `0x20F48` calls `sub_2245C`. The delay-slot instruction at `0x20F4A` sets the copy length register to `0xB6`. `sub_2245C` performs a forward byte copy through the inclusive end pointer, so the operation copies `0xB7` bytes, source offsets `0x00..0xB6`, to the matching destination offsets.

Consequential aliases:
- `FFFF9866` (+0x06), used by P2122/P2123, mirrors source `FFFF991C`.
- `FFFF986A` (+0x0A), used by P2127/P2128, mirrors source `FFFF9920`.
- P2135 reads `FFFF9870/+0x10`, `FFFF9872/+0x12`, `FFFF9874/+0x14`, `FFFF9876/+0x16` and `FFFF987A/+0x1A`; corresponding source cells are `FFFF9926`, `FFFF9928`, `FFFF992A`, `FFFF992C` and `FFFF9930`.

This is a scheduled mirrored snapshot between the `FFFF9916` and `FFFF9860` blocks. It does not yet prove the physical sensor identity, the individual source-field writers, or the time lag relative to a particular ADC event. Producer tracing must continue from the source-side addresses, not from the snapshot aliases.

### ADC0 acquisition inside the P2103 monitor

The `sub_AA824` periodic diagnostic path is called from `sub_70988` at `0x7098A`. It calls `sub_AA36C` / `sub_AA3E8` under a state gate, then `sub_AA460`; the tail branches to `loc_AA78A`.

- `sub_256B2` calls `sub_2AA64` with selectors 1, 2, 3 and 4. The conversions use ADC0 control registers `ADCSR0_B=FFFFF818` and `ADCR0_B=FFFFF819`, and return result words at `ADDR1..ADDR4 = FFFFF802, FFFFF804, FFFFF806, FFFFF808`. The helper accumulates the four scaled results.
- `sub_25732` calls `sub_2AA64` four times with selector 0 (not 0xFF and not ADC2-B). It repeatedly samples ADC0 channel 0 at `ADDR0=FFFFF800` and scales the accumulated result.
- `sub_AA460` compares the two scaled aggregates in its mode-5 and mode-E branches and in additional mode ranges. Its difference checks include raw thresholds `0x25` and `0x64`; these are raw comparator constants, not physical volts or percentages.
- The P2103 DTC slot 180 is written by `sub_AA460` through `sub_71F74` at PCs `0xAA5EC` / `0xAA6B4` with `r4=0xB4`. Other branches also update shared status via `sub_72A2A`.
- ADC0 channel 4 is the already established MAF acquisition channel (`sub_2AA64(4)`, `ADDR4=FFFFF808`). Therefore the channels 1–4 aggregate includes that MAF channel; it must not be relabelled as an exclusively pedal or throttle vector. Channels 0–3 still need individual producer/connector attribution.

### GPIO state change in the same periodic diagnostic tail

At `0xAA846`, `sub_AA824` branches directly to `loc_AA78A`. That tail:

- derives `FFFF360C.bit4` from `FFFF360C.bit3` and `FFFF3638.bit1`;
- loads the pointer labelled `PFIOR_W` at `FFFFF748`, but reads/writes offset +6, effective address `PFDR_W=FFFFF74E`;
- masks then conditionally sets Port-F data bit `0x0400` (PF10DR), and commits the PFDR word only when `FFFF3632.bit3` is set.

This is a real target-side Port-F data-latch update coupled to the P2103/ETC diagnostic routine; it is the strongest present candidate for a motor-relay / throttle-actuator enable-state output. It is **not yet a proven external actuator drive**: this listing pass finds no PF10 direction bit setup in PFIOR and no PFCRH/PFCRL configuration reference; the board trace, pin mux and vehicle harness destination remain unknown. Do not name PF10 as the throttle motor, relay, or a specific solenoid yet.

## 2. Temperature-sensor families

- Coolant circuit high/low diagnostics P0117/P0118 use `FFFF84D4+0x54 = FFFF8528`, compared against raw byte limits `2` and `0xF2`. Keep it as a circuit-state byte until its ADC producer/scaling is proven.
- P0125 uses `sub_974D0`: operating gates include `FFFF84D4+0x56 = FFFF852A` at or above `0x89`; it also takes `FFFF84B4+4` through the UWORD interpolation helper with ROM curve `0x10B64`, stores the resulting model value under `FFFF2150+0x7F2`, and compares it to `FFFF9860+0x7C`. This is a coolant warm-up/plausibility path; no Celsius conversion is asserted.
- `FFFF852A` is also used as a thermal/operating qualification gate by several unrelated ETC, knock, and heater diagnostics. It is not evidence of a throttle-position input.
- Likely intake-air-temperature diagnostics P0112/P0113/P0127 are grouped in `sub_959DC`. The family checks `FFFF84D4+0x5D = FFFF8531` against ROM `0x8CF2`, checks `FFFF9860+0x8C` against raw threshold `0x03C8`, and cross-checks `FFFF84B4+6`, `FFFF9860+0x8F`, `FFFF84D4+0x54` and ROM values `0x8CE6/0x8EB0/0x8EAF`. Treat IAT semantics as probable, raw values/scales and source ADC as unresolved.

## 3. MAF and oxygen / A/F sensor branches

- MAF acquisition remains the corrected path: `loc_252A0 -> sub_2AA64(4) -> ADC0 ADDR4 (FFFFF808) -> FFFF17B6 -> FFFF848E`; the snapshot copy makes the corresponding value appear at `FFFF8484`. P0102/P0103 monitor this signal. P0101 remains a distinct model-based monitor path. No direct connection from P0101 to normal fuel/ignition command is asserted.
- The O2/A/F diagnostic state is read by other monitor/state routines, including callsites that use generic interpolation and status helpers. The current trace does not prove that `sub_5293C` or `sub_543CC` are normal closed-loop fuel-control functions. Raw O2/A/F sensor acquisition → closed-loop correction → injector command remains a separate path to prove.
- P0031 and P0032 are both written in `sub_86900`: P0031 slot 186 uses `r4=0xBA` at `0x86AAE`; P0032 slot 187 uses `r4=0xBB` at `0x86AF2`. The existing DTC crosswalk's P0032 writer count is therefore stale/under-counted; the writer was missed because the call is reached through a branch to the shared `jsr` site. The routine uses engine/temperature/status gates and ROM thresholds; no heater PWM/timer/driver endpoint has yet been followed from it.

## 4. EVAP, knock, cam/crank and ignition

- EVAP P0443/P0447/P0448 (and neighbouring P0444/P0445/P0452/P0453 monitors) are branches in the long periodic diagnostic routine `sub_9D390`, with helper participation from `sub_9C194` and other state routines. The inspected monitor/helper paths do not write an ATUII compare, timer channel or clear output-register sink. Purge/vent valve command provenance remains open; the DTC writer is not the solenoid driver.
- Knock P0327/P0328 are separate slots 127/128 in `sub_9580C`. The routine is gated by operating conditions including `FFFF84D4+0x56 >= 0x7D`, `FFFF860B.bit5`, `FFFF1E6F.bit0`, ROM `0x8CD1` and thresholds `0x88A2/0x88A1`; it updates status bytes and calls the DTC provider. A raw knock ADC/pin producer and the normal spark-retard response have not been closed by this DTC trace.
- Cam/crank DTC families P0335/P0340 remain connected to the established synchronization/capture and ignition-scheduling investigation. Normal spark command sinks are already confirmed at TCNT5/TCNT11 compare registers GR5A/B and GR11A/B; physical crank/cam sensor pin identity and coil-channel-to-cylinder mapping remain open.
- P0350 is a separate ignition-circuit monitor in `sub_95208` / `sub_95268`; it does not itself establish the coil output driver. Injector pulse commands and ignition compare outputs are already confirmed in their existing work orders.

## Current disposition

**Stronger target evidence:** ADC0 channel group 0–4 is sampled by the P2103 diagnostic family; that family has an immediately following PFDR PF10 data-latch update. P2122/23 and P2127/28 inspect two separate words in the FFFF9860 sensor block, while P2135 compares a wider set of words. P0121 has one indexed slot; P0122 and P0123 each have duplicate slots. P0032 has a concrete writer in `sub_86900`.

**Still open:** writers and physical identity for source fields FFFF991C/FFFF9920/FFFF9926/FFFF9928/FFFF992A/FFFF992C/FFFF9930; ADC0 channels 0–3 connector mapping; PF10 direction/mux/board route; purge/vent command output; O2 heater command output; raw knock acquisition and its spark response; exact sensor-to-fuel correction data path.

Next useful bounded work is to trace writers/producers for the FFFF9860 structure and the PF10 direction/mux setup, then continue the EVAP and heater command-side searches. Do not restart broad ADC or MMIO scans; reuse the identified routines and exact callsites.
