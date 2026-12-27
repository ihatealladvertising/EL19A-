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

### Normal-control APS signal inside the same periodic snapshot

The APP interpretation is strengthened by an independently established operational consumer, while keeping its field separate from the P212x diagnostic pair operands:

- `sub_65174` runs from `loc_64CC4` at PC `0x64CDE`. It reads the prior UWORD state at `FFFF9858`, reference/limit UWORD `ROM[0x942E]`, mode flags `FFFF1E47` and `FFFF35CE/FFFF361B`, and calibration/limit data around `0x8380`, `0x071A`, `0x09196`, and `0x0918E`. It forms a bounded normalized value and writes UWORD `FFFF9916+0x18 = FFFF992E` at PC `0x65226`; it writes a related threshold/range value at `FFFF9916+0x16 = FFFF992C` at PC `0x65240`. No volts or percent conversion is assigned here.
- At the start of `sub_20DCE`, `R12` is initialized to `0xF0` at `0x20DEA`. The `0x20F48` call to `sub_2245C` receives `R0 = R12 - 0x3A = 0xB6` (delay slot at `0x20F4A`). `sub_2245C` copies through the inclusive end pointer, so it copies `0xB7` bytes from `FFFF9916..FFFF99CC` to `FFFF9860..FFFF9916`, same offset.
- Therefore `FFFF9860+0x18 = FFFF9878` is the periodic snapshot of `FFFF9916+0x18 = FFFF992E`, the normalized APS output produced by `sub_65174`.
- That query is consumed by the pedal-progression path: ROM 16×U16 curves `0x10206` and `0x10CC2` are called at PCs `0x6F778` and `0x6F6FE` through `sub_22F80`, axis `0x109B4`. Branch state `FFFF1D99+0x7A.bit3` selects bypass/blend handling; the non-bypass path applies Q15 weighting with map `0x0C3D6`. Results stage through `FFFF2150` and form internal pedal demand at `FFFF1000`. This is an operational APP-to-pedal-demand path, not a proven motor drive.
- This operational field is at offset `+0x18`; it is **not** one of the P2122/P2123 field at `+0x06`, P2127/P2128 field at `+0x0A`, or P2135 correlation fields at `+0x10..+0x1A`. The broad block relationship supports the APP-family interpretation, but no direct equality or shared sensor-track mapping between those diagnostic operands and the normalized APS query is asserted.

The earlier `sub_20DCE` copy-length interpretation is confirmed: it is the full `0xB7`-byte block copy. A five-byte interpretation would incorrectly carry `R12` from the preceding routine across the `sub_20DCE` function boundary.

### Dual-track accelerator-pedal candidate from P212x / P2135

The DTC pattern supports a dual redundant analog-input interpretation more strongly than any one code in isolation:

- `sub_9838C` brackets U16 snapshot field `FFFF9866` between ROM limits at `0x91C2/0x91C6`. Its low/high DTC outcomes are P2122 slot 167 and P2123 slot 166.
- `sub_98442` similarly brackets the separate U16 field `FFFF986A` against its ROM limit pair based at `0x91C4`. Its low/high outcomes are P2127 slot 169 and P2128 slot 168.
- `sub_988DE` (P2135 slot 176) examines a related set of U16 words at snapshot offsets `+0x10,+0x12,+0x16,+0x1A`, derives signed/absolute differences, and uses the byte at `+0x14` through a small lookup at ROM `0x154D8`. This is structurally consistent with an inter-track correlation / rationality test rather than a simple one-track electrical threshold.
- The periodic snapshot copy maps `FFFF9866 <- FFFF991C`, `FFFF986A <- FFFF9920`, and the P2135 vector fields `FFFF9870/72/76/7A <- FFFF9926/28/2C/30` (same source-to-destination offsets). Those source-side cells remain to be traced to acquisition producers.

The M4R A2L uses distinct function/measurement descriptions for accelerator-pedal track 1 voltage, track 2 voltage, filtered track voltages and their supply-failure counters. Combined with the paired low/high P2122/23 and P2127/28 checks and P2135 cross-value test, this is a reasonable relaxed-threshold label: `[P] redundant APP/accelerator-pedal tracks (two raw/snapshot UWORD channels)`. Do not yet call the fields TPS1/TPS2, assign the D/E sensor circuits to track 1/2, or transfer the donor's units/scaling.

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
- masks then conditionally sets Port-F data bit `0x0400` (PF10DR), and commits the PFDR word only when `FFFF3632.bit3` is clear. (The SH `tst #8` followed by `bf` skips the store when the bit is set.)

This is a real target-side Port-F data-latch update coupled to the P2103/ETC diagnostic routine; it is the strongest present candidate for a motor-relay / throttle-actuator enable-state output. It is **not yet a proven external actuator drive**: this listing pass finds no PF10 direction bit setup in PFIOR and no PFCRH/PFCRL configuration reference; the board trace, pin mux and vehicle harness destination remain unknown. Do not name PF10 as the throttle motor, relay, or a specific solenoid yet.


### P0643 / shared reference-voltage status branch

`sub_A979C` has a P0120 branch and a separate P0643 provider call in its caller `sub_A985C -> loc_A97D8`:

- The local P0120 bit calculation uses thermal byte `FFFF84D4+0x56 = FFFF852A` as a `>=0x64` operating gate, then reads U8 `FFFF9860+0x2E = FFFF988E` and sets/clears bit7 of `FFFF35DB` based on a raw comparison against `0x8C` (and the lower `0x73` boundary). This is not a voltage calculation in engineering units.
- The subsequent P0643 slot171 call at PC `0xA982E` is reached when the separate status byte `FFFF12844+0x3A` has bit0 clear, under other global/status gates in `loc_A97D8`. It does not pass a measured voltage value directly to `sub_71F74`; it is reporting a pre-existing status condition.
- The M4R A2L does contain a measurement named `vAVCC` (“Sensor reference power supply voltage”), and APP supply-failure counters/flags. This makes sensor-reference supply diagnosis a plausible semantic lead for P0643, but no target-side numeric reference-voltage read or producer for `FFFF12844+0x3A` has been joined to it.

**Disposition:** do not yet label a target 5-V reference-voltage RAM object or a specific APP supply rail from P0643 alone. The confirmed fact is a gated P0643 report based on a previously computed status bit, separate from the direct P0120 threshold logic.

## 2. Temperature-sensor families

- Coolant circuit high/low diagnostics P0117/P0118 use `FFFF84D4+0x54 = FFFF8528`, compared against raw byte limits `2` and `0xF2`. Keep it as a circuit-state byte until its ADC producer/scaling is proven.
- P0125 uses `sub_974D0`: operating gates include `FFFF84D4+0x56 = FFFF852A` at or above `0x89`; it also takes `FFFF84B4+4` through the UWORD interpolation helper with ROM curve `0x10B64`, stores the resulting model value under `FFFF2150+0x7F2`, and compares it to `FFFF9860+0x7C`. This is a coolant warm-up/plausibility path; no Celsius conversion is asserted.
- `FFFF852A` is also used as a thermal/operating qualification gate by several unrelated ETC, knock, and heater diagnostics. It is not evidence of a throttle-position input.
- Likely intake-air-temperature diagnostics P0112/P0113/P0127 are grouped in `sub_959DC`. The family checks `FFFF84D4+0x5D = FFFF8531` against ROM `0x8CF2`, checks `FFFF9860+0x8C` against raw threshold `0x03C8`, and cross-checks `FFFF84B4+6`, `FFFF9860+0x8F`, `FFFF84D4+0x54` and ROM values `0x8CE6/0x8EB0/0x8EAF`. Treat IAT semantics as probable, raw values/scales and source ADC as unresolved.

## 3. MAF and oxygen / A/F sensor branches

- MAF acquisition remains the corrected path: `loc_252A0 -> sub_2AA64(4) -> ADC0 ADDR4 (FFFFF808) -> FFFF17B6 -> FFFF848E`; the snapshot copy makes the corresponding value appear at `FFFF8484`. P0102/P0103 monitor this signal. P0101 remains a distinct model-based monitor path. No direct connection from P0101 to normal fuel/ignition command is asserted.
- The O2/A/F diagnostic state is read by other monitor/state routines, including callsites that use generic interpolation and status helpers. The current trace does not prove that `sub_5293C` or `sub_543CC` are normal closed-loop fuel-control functions. Raw O2/A/F sensor acquisition → closed-loop correction → injector command remains a separate path to prove.
- P0031 and P0032 are both written in `sub_86900`: P0031 slot 186 uses `r4=0xBA` at `0x86AAE`; P0032 slot 187 uses `r4=0xBB` at `0x86AF2`. The existing DTC crosswalk's P0032 writer count is therefore stale/under-counted; the writer was missed because the call is reached through a branch to the shared `jsr` site. The routine uses engine/temperature/status gates and ROM thresholds; no heater PWM/timer/driver endpoint has yet been followed from it.

### P0031 / P0032: selected measurement and source boundary

The caller at `0x86718` invokes `sub_86900` with delay-slot `mov #IVECT1,r4` at `0x8671A`, so the only static call uses index zero. The listing has no other static callsite to `sub_86900`.

- `sub_86900` sets `R8=FFFF9860`; the first selected record word at `0x86924` is `U16[FFFF9864 + 2*index]`, therefore `U16[FFFF9864]`.
- It later adds byte offset `0x30` to that same base at `0x8698E` and reads `U16[FFFF9890 + 2*index]`, therefore `U16[FFFF9890]`.
- `sub_20DCE` copies the same-offset block from `FFFF9916` to `FFFF9860` (length 0xB7 bytes). Consequently `FFFF9890` is the periodic snapshot of `U16[FFFF9946]`. This is a snapshot-source address only; a direct source-side writer to offset +0x30 has not yet been identified.
- The reader applies the `0x913C=78` and `0x913A=956` UWORD boundaries to the selected value. Under its temperature and state gates, a value below the active `FFFF84D4+0x56` threshold for index zero reaches `sub_71F74` at `0x86AAE` with `r4=0xBA` (P0031 slot 186). A value at or above 956 reaches the shared `0x86AF2` helper site with `r4=0xBB` (P0032 slot 187). The same PC can also be reached with `r4=0xFF` on a non-DTC branch; the callsite alone is not enough without the register setup.
- In the qualified in-range branch, the selected UWORD can be stored to `FFFFB536` at `0x86A6A`; a separate status byte at `FFFFB612` has bit `0x10` set at `0x86A7C`. These are monitor/state products, not heater output registers.
- The M4R A2L provides a plausible functional cross-check: `vAVGAFH` is described as “Heater electric current value A/D value weighted average value” and belongs to `KF7-378.3B[5]`; `vADFHS1` and `vADFHS1ON` are heater-current A/D measurements. Those M4R ECU addresses are not transferred. The EL19A target sample remains a raw UWORD feedback candidate, with no proven amp/current conversion.

**Important xref correction:** `WO65118_ram_byte_bit_xref.tsv` contains three rows labelled `FFFF9946` at PCs `0x65226`, `0x6F0E2` and `0xB34F6`. All three instructions use a MOV.W displacement `h'18`, whose encoded raw displacement is `0x0C` and whose byte effective displacement is `0x18`; they resolve to `FFFF992E`, not `FFFF9946`. They are not writers/readers for the heater field at +0x30. The existing unresolved index file still has 64 base-`FFFF9916` indexed accesses (35 store-form rows); the bounded census does not globally exclude an unproved computed-index writer to +0x30.

**Disposition:** `[P] front A/F heater electrical-feedback monitor candidate at U16 FFFF9890 (snapshot source U16 FFFF9946), raw boundary values 78/956`. This is a stronger diagnosis-side label than before, but sensor ADC producer, current scaling, heater-duty command and physical driver remain open.

## 4. EVAP, knock, cam/crank and ignition

### EVAP DTC state flow and sampled downstream readers

The EVAP monitor path is now better bounded at the RAM-state level:

- P0443 slot 38 is reached in `sub_9D390` through `sub_9E420`: caller gate is `U8[FFFF12844+0x0F].bit2 == 0` at `0x9D678–0x9D67C`; `sub_9E420` is called at `0x9D682` with `R12=FFFF1D99`. The caller reads `U8[FFFF1D99+0x26] = U8[FFFF1DBF]` at `0x9D688`; when bit `0x10` is clear it calls `sub_71F74` with `r4=0x26` at `0x9D696`. It then clears that bit in the same state byte at `0x9D6C2–0x9D6C8` and updates related monitor status flags.
- P0447 slot 41 is reached after `sub_9C194` when bit `0x04` in `U8[FFFF1D99+0x16]` is clear; DTC provider call at `0x9D86C` passes `r4=0x29`, then clears the bit at `0x9D874–0x9D87E`.
- P0448 slot 39 is reached when bit `0x08` in the same `FFFF1D99+0x16` byte is clear; call at `0x9D888` passes `r4=0x27`, then clears that bit at `0x9D890–0x9D898`. A second P0448 provider path is in `sub_9C194` at `0x9CC42`, also passing `r4=0x27`.
- The inspected `sub_9E420` body updates internal `FFFF1D99`, `FFFF2150`, `FFFF34C1` and related monitor state. Its visible call path does not write ATUII compare/timer registers, GPIO data, output mux or another identified purge-valve driver.

P0443 also has a composite status fan-out outside the direct monitor:

- **Corrected caller attribution:** the P0443-containing multi-check chain is in `INT_ATU31_IMI3B` (entry `0x5F766`, return `0x5FA4E`), not `sub_5F5A8` (a separate helper). Selector `0x26` is supplied for the P0443 slot-38 check at `0x5F9D6` and `0x5F9E0`; it is one predicate among many. The routine aggregates the checks and writes `U8[FFFF1054+0x1A5] = U8[FFFF11F9]` at `0x5FA08`, updates status bits in `FFFF34C1`, then calls `sub_5FA70` at `0x5FA28`.
- `sub_5FA70` reads the composite byte at `0x60012` and `0x61DEE`. The first read gates a `sub_644FE` calculation and related state updates. At `0x61DEE`, value 1 takes the branch to `0x61E3E`, stores `r14` to `FFFF9258`, and writes 1 to `FFFF9234`. That value then blocks the fresh-state branch at `0x62554–0x62568`, causing retained `U16[FFFF8E22]` rather than fresh `U16[FFFF8F2E]` to be staged at `FFFF28D4`. This is diagnostic-to-state-refresh eligibility fan-out, not a purge-specific actuator command; FFFF11F9 summarizes several predicates and must not be labelled “purge inhibit” from P0443 alone.
- Other sampled P0443 readers (`sub_7C136`, `sub_896EE`, `sub_91AD0`, `sub_952EC`) are diagnostic or idle-monitor predicates. The bounded sample does not show a purge duty or valve-output write. This is not a claim that every one of the 14 indexed readers has been exhaustively followed.

The M4R A2L further clarifies what a normal purge controller would be expected to contain: `KF7-371.1E[15]` is “Canister purge control (model based)”; its measurements distinguish basis duty (`vEVPS`), model duty (`vEVPSM`), purge output pulse width (`vEVPOUT`), drive period (`vEVOUTT`), coil current (`vEVPION`) and weighted current (`vEVPR`). The separate diagnostic function is `KF7-500.30[8]`. These are semantic road signs only—the M4R addresses do not map onto EL19A RAM, and this target trace has not found corresponding duty/pulse/current fields.

**Disposition:** P0443/P0447/P0448 DTC and diagnostic-state flow is target-confirmed; a composite DTC status flag reaches two internal consumers. Normal canister-purge command, coil-current feedback, timer/GPIO output and fault-response shutdown remain **unresolved**. Do not assign any timer channel, pin or EVAP solenoid from the present monitor evidence.

- EVAP P0443/P0447/P0448 (and neighbouring P0444/P0445/P0452/P0453 monitors) are branches in the long periodic diagnostic routine `sub_9D390`, with helper participation from `sub_9C194` and other state routines. The inspected monitor/helper paths do not write an ATUII compare, timer channel or clear output-register sink. Purge/vent valve command provenance remains open; the DTC writer is not the solenoid driver.
- Knock P0327/P0328 are separate slots 127/128 in `sub_9580C`. The routine is gated by operating conditions including `FFFF84D4+0x56 >= 0x7D`, `FFFF860B.bit5`, `FFFF1E6F.bit0`, ROM `0x8CD1` and thresholds `0x88A2/0x88A1`; it updates status bytes and calls the DTC provider. A raw knock ADC/pin producer and the normal spark-retard response have not been closed by this DTC trace.
- Cam/crank DTC families P0335/P0340 remain connected to the established synchronization/capture and ignition-scheduling investigation. Normal spark command sinks are already confirmed at TCNT5/TCNT11 compare registers GR5A/B and GR11A/B; physical crank/cam sensor pin identity and coil-channel-to-cylinder mapping remain open.
- P0350 is a separate ignition-circuit monitor in `sub_95208` / `sub_95268`; it does not itself establish the coil output driver. Injector pulse commands and ignition compare outputs are already confirmed in their existing work orders.

## 5. Absolute-pressure / manifold-pressure sensor candidate

This is a new, bounded target-side sensor lead and should remain provisional.

### Acquisition and derived signal

- `loc_252E4` is referenced by a callback/function pointer at ROM `0x21768`. At PCs `0x252F0–0x2530C` it calls `sub_2AA64` with selector `5`; the helper's selector range 0–0x0B maps to ADC0, so this is ADC0 channel 5 / `ADDR5 = FFFFF80A` (not the MAF channel 4 at `FFFFF808`).
- The returned UWORD is shifted right three places and stored at `FFFF1798+0x10` and `FFFF1798+0x16`. It is also stored at `FFFF1798+0x14` only when `byte_8A88.bit7` is clear. This is a raw/conditioned ADC sample, not an established volt or pressure scale.
- `sub_3850E` reads `U16[FFFF17AC]` (the conditional `FFFF1798+0x14` cell) at PC `0x38520`, plus `U16[FFFF1966]` and `U16[FFFF1964]`. It calls `sub_366A4` at `0x38542` with `R7=0x20` and additional stack arguments; the result is transformed by repeated left shifts and stored at `FFFF8534+0x58 = FFFF858C` at `0x3855A`. Keep the formula/result in raw target units; `sub_366A4` is a range/qualification helper rather than a direct engineering-unit conversion proven here.
- The same callback sequence `loc_38882` calls `sub_3850E` followed by `sub_38592`. The latter filters/slews the value using `FFFF8534+0x58`, `FFFFB2E0+0x56`, ROM byte `0x8367`, ROM data around `0x8AC2`, and mode flags. It writes its smoothed state at `FFFFB2E0+0x56` (PC `0x38632`). Under an additional `FFFF38DF+0x91 == 0` gate, it computes/stages a difference through `sub_22494` and writes `FFFF9916+0x5C` at PC `0x38738`. This gives the candidate path a state/snapshot consequence beyond simple ADC sampling.

### DTC and A2L cross-check

- In `sub_9D390`, P0107 slot 155 is called at PC `0x9D52E` if bit `0x20` is set in `U8[FFFF1E08]`; P0108 slot 156 at `0x9D55A` if bit `0x08` is set; P0106 slot 154 at `0x9D586` if bit `0x10` is set. These branches consume a shared diagnostic flag byte, not the ADC value directly.
- `sub_9D390` calls `sub_9D230` earlier in the same monitor pass, but the inspected call path does not establish the producer of those three bits. The one direct read of `FFFF1E08` elsewhere in the listing is `sub_415CC@0x4167C`, which tests bit 0 under coolant/temperature/status gates; no clear ADC5→P010x flag edge has been proven.
- The M4R A2L function group `KF7-500.51[3]` is explicitly “Absolute pressure sensor diagnosis for both intake manifold inner pressure/atmospheric pressure”; `KF7-301.19[8]` is “Absolute pressure sensor voltage”. The A2L also distinguishes a separate “Pd pressure sensor” function group `KF7-301.13[1]`. These names make a MAP/absolute-pressure interpretation a good semantic hypothesis for this ADC5 + P010x cluster, but they do not transfer M4R RAM addresses, scaling, or pin assignments into EL19A.

**Disposition:** `[P] Absolute-pressure / MAP-BARO sensor signal candidate — ADC0 channel 5, raw ADC-derived path.` Evidence is stronger than a code-name-only guess because there is a dedicated ADC0 channel 5 acquisition, a follow-on processed/smoothed signal, and matching P0106/P0107/P0108 monitor slots plus the M4R absolute-pressure function group. Still unproven: physical connector/MCU pin path, engineering transfer curve, whether ADC5 is manifold pressure or atmospheric-pressure input on this exact ECU, and the explicit producer/consumer join from the ADC5 chain to `FFFF1E08` bits.

### P0106 / P0107 / P0108 pressure-monitor flag production

The three DTCs are not simply threshold comparisons against the ADC5-derived state above. In the long periodic diagnostic path `sub_9D390`, `FFFF1E08` is the flag byte consumed by the individual DTC branches:

- `FFFF1E08.bit5` (mask `0x20`) selects P0107 slot 155 at PC `0x9D52E` (`sub_71F74`, `r4=0x9B`).
- `FFFF1E08.bit3` (mask `0x08`) selects P0108 slot 156 at PC `0x9D55A` (`r4=0x9C`).
- `FFFF1E08.bit4` (mask `0x10`) selects P0106 slot 154 at PC `0x9D586` (`r4=0x9A`). The inspected producer `loc_9D054` sets bits 0x20 and 0x08, but not 0x10; the set producer for P0106 remains open.

The two confirmed flag producers are in `loc_9D054`:

- P0107 bit 0x20 is set at PCs `0x9D090–0x9D09E` when all of these are true: `FFFF34C1+0x49.bit3` is set; `FFFF99F0.bit6` is clear; `U8[FFFF12844+0x38].bit6` is clear; `U16[FFFF84D4+0x58]` is below U16 ROM value `0x98A8`; and the counter `U8[FFFF2150+0xA07]` is at least `0x32` (50 decimal). The counter is maintained in a separate branch and may be advanced under additional `FFFF34C1+0xA5.bit7` / `FFFF864A.bit7` state gates.
- P0108 bit 0x08 is set at PCs `0x9D150–0x9D15E` when `FFFF99F0.bit6` is clear; `U8[FFFF12844+0x38].bit5` is clear; `U16[FFFF84D4+0x58]` is at least `0xFE00`; and counter `U8[FFFF2150+0xA06]` is at least `0x32`. This is a separate high-end/saturation-style condition from the P0107 low-side gate.
- `sub_9D1E8` resets those monitor bits: its `AND #0xCF` at `0x9D1FA` clears bits 0x10 and 0x20; its `AND #0xF7` at `0x9D210` clears bit 0x08. The reset is called through `sub_9D230` under the `FFFF3628+5.bit1` mode gate.

**Important separation:** the DTC threshold field is `FFFF84D4+0x58 = FFFF852C`. The ADC0 channel-5 path described above produces `FFFF858C` and a smoothed state at `FFFFB2E0+0x56`. These are different addresses and this trace has not proved a dataflow edge between them. The P0107/P0108 monitor-flag production is proven, but the writer/producer of `FFFF852C` and any join to the ADC5 path are still unresolved. Do not claim a confirmed MAP input or transfer function yet.

## Current disposition

**Stronger target evidence:** paired P2122/23 and P2127/28 monitors bracket two separate snapshot UWORD fields and P2135 performs a multi-field correlation check, supporting a provisional dual-APP-track label; a distinct `FFFF9878` normalized APS snapshot value is read by the proven 0x10206/0x10CC2 pedal-progression and blend path into internal pedal demand; ADC0 channel group 0–4 is sampled by the P2103 diagnostic family; a separate ADC0 channel 5 pressure-sensor candidate feeds a raw conditioning/filter chain and matches the P0106/7/8 + A2L absolute-pressure hypothesis; that family has an immediately following PFDR PF10 data-latch update. P2122/23 and P2127/28 inspect two separate words in the FFFF9860 sensor block, while P2135 compares a wider set of words. P0107 and P0108 have confirmed monitor-flag producers tied to distinct low-side/high-side tests of FFFF852C; P0106's flag set path is still missing. P0121 has one indexed slot; P0122 and P0123 each have duplicate slots. P0032 has a concrete writer in `sub_86900`.

**Still open:** FFFF852C writer and its relationship, if any, to the separate ADC5/FFFF858C chain; P0106 flag producer; pressure engineering scale/physical pin; writers and physical identity for source fields FFFF991C/FFFF9920/FFFF9926/FFFF9928/FFFF992A/FFFF992C/FFFF9930; ADC0 channels 0–3 connector mapping; PF10 direction/mux/board route; purge/vent command output; O2 heater command output; raw knock acquisition and its spark response; exact sensor-to-fuel correction data path.

Next useful bounded work is to trace writers/producers for the FFFF9860 structure and the PF10 direction/mux setup, then continue the EVAP and heater command-side searches. Do not restart broad ADC or MMIO scans; reuse the identified routines and exact callsites.
