# EL19A A342/A382 output-boundary and VVT check — 2026-12-31

## Scope and pinned inputs

Bounded continuation of the open VVT investigation (WO90375). This note tests whether the target-side outputs of the selected 8×8 UBYTE pair at ROM `0x0A342` / `0x0A382` reach a cam-control function or the known Channel 7B PWM path. It also corrects one effective-address error in the closed WO65305 report. This is an additive evidence note; no closed work order is edited.

- Target: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N.
- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Pinned Stage16 listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## Result

**VVT is not established for either surface.** The target confirms a distinct, bit-7-selected pair of response surfaces and a real arithmetic result path, but the path currently terminates at internal state fields with no demonstrated cam-phase input, cam-angle error calculation, phaser command, or physical VVT output.

The previous neutral names remain appropriate:

- `0x0A342` — Paired Correction Response Surface A.
- `0x0A382` — Paired Correction Response Surface B.

Do not assign cam-angle, cam-setpoint, proportional-gain, actuator-duty, degrees, or donor symbols.

## Exact map output path

At `0x379C2–0x379C4`, the caller loads `0xFFFF1850` into GBR. At `0x37B88`, R10 is set to `0xFFFF8534`.

At the shared reader call `0x37BF8`:

- `U8[FFFF85FB].bit7 = 1` selects `0x0A382`; clear selects `0x0A342` (`0x37BE0–0x37BEA`).
- X is `U8[FFFF857A]` (`0x37B8E`, passed at `0x37BEE`).
- Y is `U16[FFFF85DA]` (`0x37BF0`).
- Axes are `0x0DFF2` and `0x0DFFA`.
- The selected UBYTE result is stored unconditionally at `FFFF1852` (`0x37C00)); it is also edge-latched to `FFFF185A` when `FFFF1E40.bit5` is set (`0x37C0C)).
- The result is combined with ROM byte `0x8F68`, the same `FFFF85DA` query and factor `0x37`, shifted right 16 and capped at `0x7FFF`. The resulting UWORD is written to `FFFF189C` and `FFFF18C4` (`0x37C3A`, `0x37C3E`).

A further gated stage follows. R12 is set to `FFFF861A` at `0x37B38`, so `0x37C40` reads `FFFF861F`. The branch polarity is **bit clear = retain the scaled map result** (the delay-slot `mov r6,r2` at `0x37C48`); **bit set = substitute the ROM UWORD at `0x92E4`** (`0x37C44` branches to `0x37C54–0x37C56`). The selected UWORD is stored at `FFFF8568` (`0x37C5C`). The routine then computes `max(0, 0x8000 - selected)` and stores the result at `FFFF18D8` (`0x37C6E`).

The periodic `0x60`-byte snapshot copy from `FFFF8534` to `FFFF84D4` mirrors `FFFF8568` to `FFFF8508` at the same structure offset. A direct consequential reader for `FFFF8568`, its mirror `FFFF8508`, or `FFFF18D8` has not been established in this bounded audit. Generic copy helpers and computed/indirect consumers are not globally excluded.

## Corrections to WO65305

WO65305 attributed the store at `0x37C6E` to `FFFF1960`. That effective address is incorrect.

- The active GBR for this call path is `FFFF1850`, established at `0x379C2–0x379C4`.
- The instruction at `0x37C6E` is `mov.w r0,@(0x88,gbr)`.
- Therefore the effective destination is **`FFFF18D8`** (`FFFF1850 + 0x88)), not `FFFF1960`.
- `FFFF1960` is separately written at `0x35A14) with GBR-relative base `FFFF1860). It is not the A342/A382 complement destination.

This correction is recorded here rather than editing closed WO65305.

The same WO also gives the `FFFF861F.bit4` fallback polarity backwards. The exact caller setup at `0x37B38` loads R12=`FFFF861A`; `0x37C40` reads byte `FFFF861F`. If bit4 is **clear**, the `0x37C46` branch delay slot at `0x37C48` carries the map-derived value in R6 to R2. If bit4 is **set**, `0x37C44` branches to `0x37C54–0x37C56` and loads ROM UWORD `0x92E4`. Thus clear = retain map result; set = ROM fallback. This polarity correction is also additive and does not edit the closed WO.

## Selector-loop distinction

The pair is selected by `FFFF85FB.bit7`, whose producer is the comparison `4 × U16[FFFF84AC]` against `U16[FFFF180E]` at `0x37930–0x3794A`.

The `FFFF84AC` calculation reads `FFFF18DC` at `0x375AA`. In the `0x37CC4–0x37CD4` branch, `FFFF18DC` is written from the separate `0x0A552` lookup (or, on the alternate ROM-gated branch, a separately selected byte). It is **not** computed from the `0x0A342/0x0A382` result. Thus the nearby status/correction logic does not prove that the two surfaces are a self-feedback VVT controller. The selector is a correction/threshold state, not a demonstrated cam mode.

## Check against the Channel 7B PWM path

The independently traced BFR7B writer reads the prior-sweep snapshot `U8[FFFF1D0A]` and writes `ATUII_BFR7B` at `FFFFF592`. Its upstream slot-0 path runs through `FFFF1700`, `FFFF16E0`, `FFFF1D74`, and the scheduler mirror `FFFF1D0A`.

No operand-level dependency was found from the A342/A382 result fields (`FFFF1852`, `FFFF185A`, `FFFF189C`, `FFFF18C4`, `FFFF8568`, or `FFFF18D8`) to that BFR7B calculation. The known `GBR=FFFF1850` contexts were checked: `sub_28BAC` uses offsets `+0x7E/+0x04`; `loc_35AE8` uses a register base for `+0x0E/+0x06`; `loc_37EE8` uses `+0x7E/+0x0C`; `sub_39962` uses `+0xCE..+0xD4`; and the `0x83C62` routine reads byte offsets `+3) from `FFFF1850` and `FFFF1858`. None reads the A342/A382 result fields.

Other code contains unrelated `GBR+0x88` accesses. For example, `0x572C4` reads `GBR+0x88` while its enclosing routine has explicitly set GBR to `FFFF8B64` at `0x56B50`; that read is not `FFFF18D8`. This note does not claim a global exclusion of all possible computed-pointer or callback-mediated aliases.

The BFR7B route reaches the MCU's PB5/TO7B PWM path, but the board-level load and actuator identity remain unresolved. Its existence does not make A342/A382 VVT tables.

## Confidence and disposition

- **High confidence:** reader, bank selector, query operands, axes, immediate output stores, gated fallback, complement arithmetic, and effective destination `FFFF18D8), based on the pinned listing.
- **High confidence:** no direct A342/A382-to-BFR7B operand edge in the traced command chain.
- **Unresolved:** any unindexed/computed-pointer consumer of the staged state; physical role of `FFFF1852/185A/189C/18C4/8568/8508/18D8`; whether another untraced actuator or external controller consumes any of them.
- **VVT disposition:** **not supported by current target-side evidence; not proven impossible.** Keep both tables stock and keep the neutral response-surface labels. Do not allocate them as VTC/VVT controls.

## Change boundary

Documentation only. No ROM, XML/XDF, calibration values, closed WO, LST, A2L, or tooling was changed. WO90375 remains OPEN.

## 2027-01-01 distinction — feed-forward BFR7B chain is separate

The newer WO90375 result joins `0x0ADF2/0x0AF72` through the Channel 7B feed-forward chain to the MCU BFR7B compare and PB5/TO7B output. This does **not** alter the negative result for `0x0A342/0x0A382`: their `FFFF1852/185A/189C/18C4/8568/8508/18D8` outputs still have no operand-level edge to BFR7B or an established cam-feedback path.

The two findings coexist: a distinct feed-forward path reaches the MCU's Channel 7B PWM pin, while `0x0A342/0x0A382` remain Paired Correction Response Surface A/B, not VVT maps. PCB load, solenoid wiring and cam feedback remain open. Full current trace: `EVIDENCE/EL19A_WO90375_CHANNEL7B_PWM_AND_VVT_BOUNDARY_CLOSURE_V1_2027-01-01.md`.
