# EL19A BFR7B PWM control-path update — 2026-12-31

## Scope and source identity

This is a target-side continuation of WO90375. It uses the stock `VERSA f501.bin` image (FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`) and the pinned annotated SH-2 listing (SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`). No ROM, calibration, XML, XDF or hardware changes were made.

## Result

**Confirmed:** the stock ROM configures, starts and writes the SH7058 ATU-II Channel 7B compare-buffer path, with the MCU port mux selecting PB5/TO7B.

**Not confirmed:** the external board circuit/load, a VVT/IVT actuator identity, cam-angle feedback semantics, or a complete closed-loop cam controller.

## 1. MCU timer and pin path

The setup sequence is reached through `sub_24D98` → `sub_246EC`. Within `sub_246EC`:

- `sub_243AE` zeroes `TCNT7A..7D` and `CYLR7A`, initializes `CYLR7B=ROM[0x8FD7]×125=4125`, clears `BFR7A..7D` and `DTR7B..7D`, sets `TCR7B=0x55` and `TCR7A=0x35`, clears `TSR7`, and writes `TIER7=0` (Channel 7 interrupts disabled).
- `sub_258A4` writes `PBCRL=0x0445` at PC `0x258DA`. PB5 mode bits 11:10 are `01`, selecting the ATU-II `TO7B` peripheral function.
- `sub_246B4` writes `TSTR1=0x73` at PC `0x246C8` and `TSTR2=0x2F` at PC `0x246CC`. TSTR2 bit 5 (`STR7B`) is set, starting Channel 7B.

The order matters: the mux is configured before the timer-start write. This corrects the older timer-writer summary that attributed the `0x246CC` store to TSTR1.

The SH7058 hardware manual identifies PB5/TO7B as the Channel 7B PWM output function (FP-256H package pin 152, V14) and defines TSTR2 bit 5 as STR7B. This establishes the MCU-side output route only; it does not identify the ECU board net, driver stage, harness pin or attached load.

## 2. Dynamic BFR7B writer and arithmetic

The scheduled callback path remains:

`sub_20DCE` callback sweep → `sub_AE670` → `sub_AF410` / `sub_AF484` → `loc_AF538`.

The write at PC `0xAF592` is a 16-bit store to `ATUII_BFR7B` at `FFFFF592`. It is not a write to `TCNT7A` at `FFFFF580`.

The calculated branch supplies a selected byte `x`, multiplies it by ROM byte `[0x8FD7]=0x21=33`, then by `0x27=39`, and calls `sub_21AC0` with divisor 80 and the product as the numerator. For the nonnegative byte inputs in this path, the compare value is:

`BFR7B = floor(x × 33 × 39 / 80)`.

The period is `CYLR7B = [0x8FD7] × 125 = 33 × 125 = 4125`.

Source selection in `loc_AF538` is:

- `FFFF3620.bit3 = 0`: calculated branch.
  - `FFFF85F4.bit6 = 0`: use the previous-sweep RAM snapshot `U8[FFFF1D0A]`.
  - `FFFF85F4.bit6 = 1`: use `ROM[0x8F2C]=0xFF`.
- `FFFF3620.bit3 = 1`: fallback branch.
  - If `U8[FFFF85D0] > 0`, write `0x0339 = 825`.
  - Otherwise write zero.

Consequences of the exact stock constants:

- `x=0xFF` produces `BFR7B=4102` (integer quotient), about 99.44% of the 4125-count period.
- The fallback `0x0339=825` is exactly 20% of that period.
- These ratios are compare-range arithmetic, not a claim about physical output polarity or energized/de-energized state; those depend on the configured timer output behavior and the external circuit.

## 3. FFFF85F4.bit6 selector state

`sub_AF484` maintains `U8[FFFF1798+0x32]=FFFF17CA` as a short state counter:

1. It detects a 0→1 rising edge on `FFFF1E6C.bit5` relative to previous-scan `FFFF1E39.bit7`.
2. On that edge it seeds `FFFF17CA` from `ROM[0x8FC8]=7`.
3. While the countdown is nonzero it asserts `FFFF85F4.bit6` and decrements the counter; when it reaches zero it clears bit6.
4. It mirrors the current `FFFF1E6C.bit5` state into `FFFF1E39.bit7`.

Thus bit 6 is a stateful, scan-updated source selector with a ROM-seeded countdown. It is compatible with a short hold/off-delay or mode-transition latch, but the exact meaning and producer of `FFFF1E6C.bit5` have not been established. The countdown should not be called a cam-position error accumulator or PI integrator.

## 4. Snapshot timing and upstream boundary

The existing scheduler trace establishes that `sub_AF17A` writes `U8[FFFF1D74]` during callback 83, while `sub_20DCE` copies the working block `FFFF1D12` to `FFFF1CA8` only after all callbacks. Consequently `FFFF1D0A` is the previous completed sweep's mirror of `FFFF1D74`, not the same-sweep value.

The value-producing path now joins the feed-forward candidates `0x0ADF2/0x0AF72` through `sub_AE9EA/sub_AE942` and `FFFF1CA5`, the `0x0A452/0x0E12C` stage through `sub_AEC4A/sub_AEE10`, the `0x0F48E` query conditioning through `sub_AF014`, `sub_AF17A(R4=0)`, `FFFF1D74` and post-sweep `FFFF1D0A`. `FFFF85D0` is derived as `min(U16[FFFF8596]>>6,255)`. The producer of `FFFF3620.bit3` and ordinary producer of `FFFF1E6C.bit5` remain open.

The separate `0x0EEDE` diagnostic/threshold-clamp candidate remains unjoined; do not merge it with BFR7B by shared scheduling or donor naming.

## 5. Corrections to earlier summaries

Correct source selection for current use:

- `FFFF3620.bit3=0` selects the calculated branch; bit3=1 selects fallback.
- In the calculated branch, `FFFF85F4.bit6=0` selects `FFFF1D0A`; bit6=1 selects `ROM[0x8F2C]=0xFF`.
- The TCR setup is `TCR7B=0x55`, `TCR7A=0x35) (not both 0x55); `TIER7=0`.
- `TSTR1=0x73` is at PC `0x246C8`; `TSTR2=0x2F` is at PC `0x246CC`.

These are corrections to interpretation notes; the pinned ROM bytes and annotated instructions are unchanged.

## 6. Disposition and remaining questions

**Strongest supported classification:** a timer-backed, state-gated Channel 7B compare/PWM command reaching PB5/TO7B at the MCU.

**Still open under WO90375:**

1. Identify the producer and functional meaning of `FFFF3620.bit3); `FFFF1E6C.bit5` still has no demonstrated ordinary runtime writer (the Path-B packet copy is only a conditional capability).
2. Establish the physical ECU board/driver/polarity route from PB5/TO7B to ECM terminal 73 and the MR18DE intake-cam solenoid.
3. Establish whether a real cam-phase signal is captured and whether a target-vs-actual or PI control loop exists; the current BFR7B path is feed-forward.
4. Resolve slot-1 `FFFF16E4/FFFF1D75/FFFF1D0B` if relevant; no direct caller/consumer is established.
5. Continue the separate `0x0EEDE` query/consumer investigation.

No VVT/IVT solenoid label is assigned. WO90375 remains OPEN.

## 2027-01-01 superseding closure note

The authoritative current trace is `EVIDENCE/EL19A_WO90375_CHANNEL7B_PWM_AND_VVT_BOUNDARY_CLOSURE_V1_2027-01-01.md`. It resolves the feed-forward candidate-to-BFR7B compare chain, both selector polarities, local seven-sweep latch, `FFFF85D0` derivation, Channel 7B startup configuration and PB5/TO7B output pin. Only the board-level PB5-to-MR18 intake-solenoid join and any closed-loop cam-phase algorithm remain unproven. This supersedes the incorrect bit3/bit6 polarity and TCR statements above.
