# EL19A WO90375 — Channel 7B PWM path and intake-cam boundary closure V1

**Date:** 2027-01-01  
**Disposition:** `RECORD_ONLY` — target-side software/MCU peripheral closure; physical actuator identity remains open.  
**Target:** stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned annotated listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Executive disposition

The stock target's **Channel 7B timer/PWM configuration, compare-register update, and MCU pin mux are proven**. The dynamic feed-forward path now joins from the candidate lookup/conditioning network through `FFFF1D74`, its post-sweep snapshot `FFFF1D0A), `loc_AF538), and `ATUII_BFR7B_W` (`FFFFF592)) to the MCU's PB5/TO7B output function.

That is a stronger result than “internal BFR7B state only”, but it does **not** prove that PB5 is wired through the ECU board's driver and polarity stage to ECM terminal 73 or the MR18DE intake-cam solenoid. Nor does it establish a closed-loop cam-phaser controller.

**Classification:**
- `CHANNEL7B_PWM_COMPARE_AND_PB5_TO7B_MCU_OUTPUT = TARGET_CLOSED_END_TO_END`
- `PB5_TO_ECM_TERMINAL_73_OR_MR18DE_INTAKE_CAM_SOLENOID = UNRESOLVED`
- `CAM_PHASE_TARGET_VS_ACTUAL_OR_PI_CONTROL_LOOP = NOT_ESTABLISHED`

## 2. Feed-forward command path

The target-side candidate chain is:

```text
sub_AE8CE: 0x0ADF2 / 0x0AF72 lookup pair
  -> sub_AE9EA / sub_AE942
  -> FFFF1CA5
  -> sub_AEC4A
  -> FFFF1012
  -> sub_AEE10: 0x0A452 / 0x0E12C and FFFF1700
  -> sub_AF014: 0x0F48E, slot-0 FFFF16E0
  -> sub_AF17A(R4=0)
  -> FFFF1D74
  -> post-sweep snapshot FFFF1D0A
  -> loc_AF538
  -> ATUII_BFR7B_W at FFFFF592
```

The active direct caller of `sub_AF17A` supplies `R4=0`. Its slot-0 result is `FFFF1D74), which is copied into `FFFF1D0A` by the post-sweep snapshot after the callback sweep. BFR7B therefore consumes the previous completed sweep's snapshot, not a same-sweep `FFFF1D74` value. The generic slot-1 state `FFFF16E4/FFFF1D75/FFFF1D0B` has no established direct caller or consequential consumer in this path; do not fold slot 1 into the BFR7B output claim.

The refresh path is state-gated:
- If `FFFF3508.bit5 == 1`, `sub_AE670` skips the `sub_AE942..sub_AF014` refresh work and proceeds directly to `sub_AF17A(R4=0)`.
- Otherwise, `sub_AE6D6` evaluates `FFFF99F0.bit6`, `sub_22918()==0`, `sub_228F0(0xE1)==0`, `FFFF852A` within `ROM[0x8FDC..0x8FDD]`, `FFFF860B.bit5==0`, `FFFF34C1+0xEC.bit3==0), and the additional `FFFF860B/FFFF34C1+0x57/+0x36` status checks. It updates `FFFF1D87.bit2`; the qualification is captured into R14 in the delay slot at `0xAE67A`.
- When R14 is zero, the `loc_AE6B4` refresh still requires both `FFFF1DE4.bit4==1` and `FFFF356B.bit6==1`.

## 3. Correct BFR7B source-selection polarity

The SH-2 `TST`/ `BT` sequence in `loc_AF538) (`0xAF53E..0xAF56E)) gives the following actual source-selection rules. These supersede the inverted polarity in the earlier 2026-12-31 BFR7B prose.

### 3.1 `FFFF3620.bit3`

- **bit3 = 0:** calculated branch. The selected input is either `0xFF` or the prior-sweep snapshot `U8[FFFF1D0A]), according to `FFFF85F4.bit6`.
- **bit3 = 1:** fallback branch. If `U8[FFFF85D0] > 0`, the compare value is `0x0339); otherwise it is zero.

The producer of `FFFF3620.bit3` remains open. The audited fixed, indexed and GBR-relative accesses found no ordinary direct writer to this bit. Do not reuse nearby `FFFF361F) or `FFFF3620) byte/bit references as proof of a setter.

### 3.2 `FFFF85F4.bit6`

Within the calculated branch:
- **bit6 = 0:** use the previous completed-sweep snapshot `U8[FFFF1D0A]`.
- **bit6 = 1:** use `ROM[0x8F2C]=0xFF`.

The local latch producer is proven in `sub_AF484`:
- It detects a 0→1 rising edge of `FFFF1E6C.bit5` relative to the previous-scan state `FFFF1E39.bit7).
- It seeds countdown `FFFF17CA` (`FFFF1798+0x32`) from `ROM[0x8FC8]=7).
- While the countdown is nonzero, it asserts `FFFF85F4.bit6` and decrements the counter.
- When the countdown reaches zero, it clears bit6.
- It mirrors the current `FFFF1E6C.bit5` state into `FFFF1E39.bit7`.

This is a seven-sweep edge latch/source selector, not a cam phase-error accumulator or PI integrator.

### 3.3 `FFFF1E6C.bit5` producer boundary

No ordinary fixed-address or normal runtime writer is established. The corrected RAM index contains eight exact effective-address reads and zero fixed-address writes. Known initialization paths include:
- `sub_24EA8` zero-fills `[FFFF1000, FFFF2118)`, which includes `FFFF1E6C).
- The conditional Path-B `0x80/0x08` setup selected when `FFFF860D.bit5==0` bulk-clears `[FFFF1000, FFFF3B86)`, also clearing the byte.
- The packet-directed Path-B copy capability (`sub_2C74E → sub_2C574 → sub_2BDA6`, selector `0x34` / `0x80+0x19`) can in principle write a supplied destination and payload. Its prerequisites include SCI1 receive framing-error recovery, `sub_2BEAC` phase progression and the outer state-4→3 route. No accepted transaction, destination of `FFFF1E6C`, payload setting bit5, or runtime bit5-set write is demonstrated.

Treat the packet copy as a conditional generic write capability, not as an established ordinary producer.

### 3.4 `FFFF85D0)

The fallback rate-presence input is derived as:

`U8[FFFF85D0] = min(U16[FFFF8596] >> 6, 255)`.

It is a timer-interval/rate-presence gate; do not assign it cam-angle or cam-phase meaning.

## 4. Channel 7B timer and MCU pin configuration

Boot initialization is reached through `sub_24D98 → sub_246EC`; the relevant order is:

1. `sub_243AE` zeroes `TCNT7A..7D) and `CYLR7A), loads `ATUII_CYLR7B_W` (`FFFFF58A)) from `ROM[0x8FD7]=33) times 125 = **4125**, clears `BFR7A..7D` and `DTR7B..7D), sets **`ATUII_TCR7B_B` (`FFFFF5A0`) = `0x55`**, sets **`ATUII_TCR7A_B` (`FFFFF5A1`) = `0x35`**, clears `TSR7`, and writes `TIER7=0` (Channel 7 interrupts disabled).
2. `sub_258A4` writes `PBCRL_W` (`FFFFF734`) = `0x0445`. PB5's mode bits 11:10 are `01`, selecting the peripheral `TO7B` function.
3. `sub_246B4` writes `TSTR1=0x73` and `TSTR2=0x2F`. TSTR2 bit 5 (`STR7B)) is set, starting Channel 7B after the pin mux has been configured.

This establishes the SH7058 MCU pin-function route as **PB5/TO7B, FP-256H pin 152 / V14**. It does not identify the PCB net, driver, polarity, harness conductor, ECM terminal, or connected load.

## 5. Compare-buffer arithmetic

`loc_AF538` writes `ATUII_BFR7B_W` (`FFFFF592`) using:

`BFR7B = floor(x × 33 × 39 / 80)`

for the calculated input byte `x).

With period `CYLR7B=4125`:
- `x=0xFF` gives compare 4102, or 99.44% of the period.
- Fallback `0x0339=825) is 20% of the period.
- The alternative fallback is zero.

These are timer compare-range ratios, not a proven electrical duty polarity or solenoid energized/de-energized state. The output behavior depends on the timer output configuration and the external circuit.

The additional `0xBE000)-band diagnostic/monitor branches (`0xBE326`, `0xBE90C`) also write Channel 7B period/compare state, including zero and `0x0339/0x101D` values. They do not identify the load attached to PB5.

## 6. Intake-cam relationship: what is and is not proven

### 6.1 Candidate-map axis caveat

`0x0ADF2/0x0AF72` share Y axis `0x0F4AE), queried from `U8[FFFF85A4]` in the x400 RPM-bucket domain. Stored breakpoints 24..104 therefore correspond to 9,600..41,600 RPM in that query domain, not an ordinary engine-speed operating range. X is `U16[FFFF8494] >> 8`, an internal `0x0A552)-derived state. They must not be labelled as simple RPM×load VVT maps.

`0x0ADF2` is a constant `0x80) companion in the current stock image; `0x0AF72` is the non-constant feed-forward surface. Their reader/branch participation is distinct from proof of physical cam actuation.

### 6.2 No proven cam-phase feedback loop

The traced Channel 7B path is feed-forward lookup, state gating, temperature conditioning and supply-voltage normalization into a timer compare. There is no established cam-angle target minus actual calculation, phase-error signal, or PI/integrator loop in this path. `FFFF17CA` is the seven-sweep selector latch, not a controller integrator.

The separate lead candidates `0x0EEDE`, `0x1109A), and `0x0971A` have no instruction-level join to this BFR7B path within the audited `0xAE5C0..0xAF5B4` region. Keep their identities and paths separate.

### 6.3 ICR0A / P0340 / P0335 are not proof of a cam-phase sensor

Only `ATU02_ICI0A` is configured as an active input-capture route in this finding: PA0/TI0A falling edge with `TIER0=1`. ICI0B..ICI0D point to `alt_Poweron_Reset`, not parallel active capture handlers.

The ICI0A interrupt path feeds `FFFF14E0), then `sub_257AC) updates `FFFF85E4), `FFFF8596), `FFFF85DA` (the OBD PID 0x0C RPM path), and `sub_25804` updates `FFFF1C64) / `FFFF196C`. P0340 (status values 56..58), P0335 (59..61), and the seven-channel classifier (`FFFFA378+0x224..0x22A`) are computed within `INT_ATU02_ICI0A` from `TCNT1A` inter-arrival intervals/ratios (including offsets `+0x29E` and `+0x5A6`). This is not evidence of a separate cam-phase capture. `FFFF98CE` has no located writer; ECM terminals 61/65 to MCU pins remain unverified.

## 7. Unrelated correction-response surfaces

`0x0A342` and `0x0A382` are **Paired Correction Response Surface A/B**, selected by `U8[FFFF85FB].bit7` in `sub_37BF8`. They write the `FFFF1852/FFFF185A`, `FFFF189C/FFFF18C4`, `FFFF8568/FFFF8508`, and `FFFF18D8` state family. No operand-level edge joins these results to ATUII_BFR7B or an established cam-feedback path. Keep their neutral labels and do not define them as VVT maps.

## 8. Remaining boundaries and work-order disposition

Still open:
1. The producer/operating source of `FFFF3620.bit3`.
2. A normal or accepted runtime producer for `FFFF1E6C.bit5`; only reset/bulk-clear plus a conditional generic packet-copy capability are established.
3. Physical board/driver/polarity continuity from PB5/TO7B to ECM terminal 73 and the MR18DE intake-cam solenoid.
4. Any physical cam angle/reference input and closed-loop phase-control algorithm.
5. The separate `0x0EEDE` lookup and its first consequential consumer; `0x1109A` and `0x0971A` remain unjoined.
6. Slot-1 `FFFF16E4/FFFF1D75/FFFF1D0B` producer/consumer.

**Final boundary:** target feed-forward command → ATU-II Channel 7B compare → PB5/TO7B MCU output is proven. PB5-to-cam-solenoid wiring and cam closed-loop behavior are not. WO90375 remains OPEN. No ROM, calibration value, XML/XDF, or hardware was changed.
