# EL19A BFR7B PWM control-path update — 2026-12-31

## Scope and source identity

This is a target-side continuation of WO90375. It uses the stock `VERSA f501.bin` image (FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`) and the pinned annotated SH-2 listing (SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`). No ROM, calibration, XML, XDF or hardware changes were made.

## Result

**Confirmed:** the stock ROM configures, starts and writes the SH7058 ATU-II Channel 7B compare-buffer path, with the MCU port mux selecting PB5/TO7B.

**Not confirmed:** the external board circuit/load, a VVT/IVT actuator identity, cam-angle feedback semantics, or a complete closed-loop cam controller.

## 1. MCU timer and pin path

The setup sequence is reached through `sub_24D98` → `sub_246EC`. Within `sub_246EC`:

- `sub_243AE` configures the Channel 7 timer registers; the annotated listing shows `TCR7A=0x55`, `TCR7B=0x55`, and `TIER7=0` (Channel 7 interrupt disabled).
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

- `FFFF3620.bit3 = 1`: calculated branch.
  - `FFFF85F4.bit6 = 1`: use the previous-sweep RAM snapshot `U8[FFFF1D0A]`.
  - `FFFF85F4.bit6 = 0`: use `ROM[0x8F2C]=0xFF`.
- `FFFF3620.bit3 = 0`: fallback branch.
  - If `U8[FFFF85D0] > 0`, write `0x0339 = 825`.
  - Otherwise write zero.

Consequences of the exact stock constants:

- `x=0xFF` produces `BFR7B=4102` (integer quotient), about 99.44% of the 4125-count period.
- The fallback `0x0339=825` is exactly 20% of that period.
- These ratios are compare-range arithmetic, not a claim about physical output polarity or energized/de-energized state; those depend on the configured timer output behavior and the external circuit.

## 3. FFFF85F4.bit6 selector state

`sub_AF484` maintains `U8[FFFF1798+0x32]=FFFF17CA` as a short state counter:

1. If `FFFF1E39.bit7` is set while `FFFF1E6C.bit5` is clear, it loads `FFFF17CA` from `ROM[0x8FC8]=7`.
2. If the counter is nonzero, it sets `FFFF85F4.bit6`, decrements the counter, and stores it.
3. If the counter is zero, it clears `FFFF85F4.bit6`.
4. It then updates `FFFF1E39.bit7`: clear `FFFF1E6C.bit5` sets bit 7; set bit 5 clears bit 7.

Thus bit 6 is a stateful, scan-updated source selector with a ROM-seeded countdown. It is compatible with a short hold/off-delay or mode-transition latch, but the exact meaning and producer of `FFFF1E6C.bit5` have not been established. The countdown should not be called a cam-position error accumulator or PI integrator.

## 4. Snapshot timing and upstream boundary

The existing scheduler trace establishes that `sub_AF17A` writes `U8[FFFF1D74]` during callback 83, while `sub_20DCE` copies the working block `FFFF1D12` to `FFFF1CA8` only after all callbacks. Consequently `FFFF1D0A` is the previous completed sweep's mirror of `FFFF1D74`, not the same-sweep value.

The value-producing logic in `sub_AF17A` uses indexed state and RAM inputs including `U32[FFFF1054+0x68C]` and `U32[FFFF1054+0x690]`. Their functional units and semantic relationship to cam position remain unresolved. `FFFF85D0` and the mode inputs `FFFF3620.bit3` / `FFFF1E6C.bit5` also remain to be traced to their producers.

No instruction-level dataflow edge has been established from this BFR7B path to the paired `0x0ADF2/0x0AF72` lookups or the separate `0x0EEDE` diagnostic/threshold-clamp path. Do not merge those paths on the basis of shared scheduling or donor naming.

## 5. Corrections to earlier summaries

Use the instruction-level polarity below in preference to older synthesis prose:

- In `loc_AF538`, `FFFF3620.bit3=0` selects fallback; bit 3 set selects the calculated branch.
- In the calculated branch, `FFFF85F4.bit6=1` selects `FFFF1D0A`; bit 6 clear selects `ROM[0x8F2C]`.
- The prior note `EL19A_CHANNEL7_BFR7B_STATE_PATH_TRACE_2026-12-25.md` reversed the bit-6 source selection in its §5 summary.
- The `EL19A_TORQUE_THROTTLE_ETC_VTC_CLOSURE_2026-12-29.md` summary also reversed the bit-3 and bit-6 conditions at this boundary.
- The timer writer census should distinguish `TSTR1=0x73` at PC `0x246C8` from `TSTR2=0x2F` at PC `0x246CC`.

These are corrections to interpretation notes; the pinned ROM bytes and annotated instructions are unchanged.

## 6. Disposition and remaining questions

**Strongest supported classification:** a timer-backed, state-gated Channel 7B compare/PWM command reaching PB5/TO7B at the MCU.

**Still open under WO90375:**

1. Identify the producer and functional meaning of `FFFF1E6C.bit5`, `FFFF3620.bit3`, and `FFFF85D0`.
2. Continue the bounded producer trace for `FFFF1D74` / `FFFF1D0A`, including the indexed `0x68C/0x690` inputs.
3. Test whether those inputs have any demonstrated cam-reference/angle relationship.
4. Establish the external ECU circuit and board-level load, if suitable hardware evidence becomes available.
5. Keep the 0x0EEDE and 0x0ADF2/0x0AF72 questions separate unless an operand-level edge is found.

No VVT/IVT solenoid label is assigned. WO90375 remains OPEN.