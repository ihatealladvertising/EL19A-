# EL19A WO90375 — PHASE input and 0x0AF72 tuning-readiness reconciliation V1

**Date:** 2027-01-01  
**Disposition:** `RECORD_ONLY` — bounded target-side signal and calibration-path reconciliation.  
**Target:** stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, big-endian.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned annotated listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Executive result

The trace does **not** establish an intake-cam PHASE measurement or a closed-loop cam-phase controller.

It does establish a more complete **state-gated feed-forward calculation** from the paired `0x0ADF2/0x0AF72` lookups, through temperature-dependent selection and additional correction/conditioning stages, into the Channel 7B compare/PWM path and the SH7058 PB5/TO7B MCU output.

The physical connection from PB5/TO7B through the ECU PCB driver to ECM terminal 73 / the intake-cam solenoid remains unresolved. Therefore the software endpoint is proven, but the actuator identity is not.

**Tuning disposition:** `0x0AF72` remains the highest-priority calibration input on this feed-forward path, but it is not yet a proven cam-angle target or direct duty table. Do not edit its cells, convert raw values to degrees or duty, or alter its axes until the physical output and all query/value domains are resolved.

## 2. PHASE / cam-feedback discriminator

### 2.1 Active capture path

The active input-capture route is ATU-II Channel 0 / ICI0A:

- PA0 is configured as an input; TI0A capture is configured for a falling edge.
- `INT_ATU02_ICI0A` reads `ICR0A` at PC `0x268B2` and stores the captured longword to `FFFF14E0` at PC `0x268BA`.
- `sub_257AC` compares the current capture `FFFF14E0` with previous sample `FFFF8650`, producing interval state `FFFF85E4`. Its reciprocal/derived path reaches `FFFF8596`, `FFFF85DA`, and the engine-speed/PID 0x0C path.
- `sub_25804` uses the same current sample but the separate previous-sample field `FFFF8654`, producing `FFFF1C64` and downstream state including `FFFF85EA`, `FFFF85C2`, and `FFFF196C`. No cam-angle error or BFR7B command dependency is established for this separate branch.

The active capture path is consequently a strong crank/POS interval candidate, not a demonstrated intake-cam PHASE capture. The physical harness-to-PA0 assignment is also not established by the MCU configuration alone.

### 2.2 P0340/P0335 state is not a second cam sample

P0340/P0335 monitor counters and validity/status bits are derived in the ICI0A interrupt and its diagnostic consumers. They do not establish a second captured edge stream.

The previously unresolved `FFFF98CE` field is read at two pertinent sites as `U8[FFFF9860+0x6E]`:

- PC `0x4F682` compares it with the fixed threshold `0x20` and affects a subsequent diagnostic/control limit path.
- PC `0x851D2` compares it with ROM threshold `0x89F0` in a P0340 monitor qualification path.

These uses support a P0340-associated threshold/qualification role, not an actual cam-phase angle. No writer that establishes it as a measured PHASE signal was identified in the bounded trace.

**Result:** the software still lacks a proven PHASE-input → measured cam position → target/error → correction chain. The MR18 connector reference to a PHASE sensor at terminal 65 does not identify which SH7058 pin receives it.

## 3. Exact 0x0ADF2 / 0x0AF72 lookup behavior

### 3.1 Reader and query arguments

Callback `loc_AE670` calls `sub_AE8CE` at PC `0xAE680`. The routine installs GBR=`0xF49E` and performs two separate `sub_22C00` lookups:

| ROM object | Call PC | Axis vectors | Query / result |
|---|---:|---|---|
| `0x0ADF2` | `0xAE910` | Y `0x0F4AE`; X `0x0F4CA` | Y `U8[FFFF85A4]`; X query is the high byte of `U16[FFFF8494]` when enabled, otherwise `0xFF`; result `U8[FFFF1708]` |
| `0x0AF72` | `0xAE928` | Y `0x0F4AE`; X `0x0F50A` | Same Y and X query selection; result `U8[FFFF1707]` |

The X-query condition is explicit:

- If `FFFF1D80.bit5` is set **or** `FFFF922E.bit0` is set, the high byte of `U16[FFFF8494]` is used.
- If neither is set, the routine forces the X query to `0xFF`.

Thus the table is not a simple unconditionally queried RPM × load surface. Its X input is a raw internal query with a sentinel override; its physical meaning is not established.

`0x0ADF2` is all `0x80` in the stock image. `0x0AF72` varies (approximately raw `128..188`). Both results are staged separately.

### 3.2 The pair is conditionally selected/interpolated, not an exclusive command source

The callback calls `sub_AE942` after the pair lookup. Its branch logic can use alternate request sources, including the `FFFF847A` path and the `FFFF85AC` / `FFFFA378` path, or a neutral `0x80) value. The pair's normal interpolation route is also subject to state flags in `FFFF8CC8`, `FFFF1D83), `FFFF1D99), and `FFFF34C1).

When the pair route is selected, the code at `0xAE9EA..0xAEA64` uses `U8[FFFF84BA]` and ROM bounds `0x8F09/0x8F0A` to select or linearly interpolate the two lookup outputs. The result is written to `FFFF1CA5). This is a temperature-indexed blend of a neutral companion and the varying `0x0AF72` surface; it is not proof that the resulting byte is cam degrees or solenoid duty.

The callback has another gate at `0xAE688..0xAE68C` on `FFFF34C1+0x47.bit5`. If the bit is clear, execution skips the `sub_AE942` / `sub_AEAE8) / `sub_AEB6C) sequence and proceeds to the later slot/output work. The lookup result therefore does not guarantee a refresh of the full feed-forward construction on every callback.

## 4. From the pair output to Channel 7B

The downstream sequence is materially more complicated than a table-to-duty conversion:

1. `sub_AEC4A` converts the `FFFF1CA5` request into `FFFF1012` around the neutral byte `0x80), using `FFFF1D76` as its reference.
2. `sub_AEE10` combines the centered `FFFF1012` state with additional lookups and correction terms. It reads `0x0A452` through `sub_22C00`, uses the separate `0x0E12C` curve through `sub_22EFC`, and writes intermediate state including `FFFF16FC` and `FFFF16DC`. Further gated corrections combine these into the 24-bit `FFFF1700) value at PC `0xAEFFA). The physical units of these internal values remain unknown.
3. `sub_AF014` derives a dynamic base from `FFFF1700):
   [
   B = clamp_{24}\left(0x800000 + trunc\left(\frac{(FFFF1700-0x800000)\times128}{80}\right)\right)
   ]
   It also queries `0x0F48E` using `U8[FFFF84B8]`; the curve bytes are `48 50 57 60 67 6B 71 83`. It combines that result with the dynamic base to form `FFFF16E0).
4. The active `sub_AF17A` call uses slot 0: `FFFF16E0` is supply-normalized using `FFFF852A` and coefficient 150, then stored in `FFFF1D74). The post-sweep snapshot copies `FFFF1D74` to `FFFF1D0A`.
5. `loc_AF538` selects its BFR7B input from that prior-sweep snapshot or from override/fallback branches, then writes `ATUII_BFR7B` at `FFFFF592). The timer is configured and PB5/TO7B is selected as the MCU output.

The BFR7B selection gates remain important:

- `FFFF3620.bit3` is a **post-callback snapshot mirror** of live `FFFF3632.bit3`: `sub_20DCE` copies 0x12 bytes from `FFFF3628` to `FFFF3616` after the callback sweep (call PC `0x21284`), so source offset +0x0A (`FFFF3632`) maps to destination offset +0x0A (`FFFF3620`). BFR7B therefore tests the prior completed-sweep copy, not an independently produced mode bit.
- `sub_BE2B8` explicitly clears live `FFFF3632.bit3` with `and #0xF7` / store at PCs `0xBE2C6–0xBE2CA`. Its known callers include `0x2B2D6`, `0x2D3F2`, and `0xBC9CC`; the broader lifecycle/setter semantics of the live bit remain open.
- `FFFF3620.bit3=0`: calculated branch; bit3=1: fallback branch.
- In the calculated branch, `FFFF85F4.bit6=0` selects `FFFF1D0A`; bit6=1 selects ROM `0x8F2C=0xFF`. The seven-sweep bit6 latch is driven by a rising edge of `FFFF1E6C.bit5), whose ordinary runtime producer is still unlocated.
- In the fallback branch, nonzero `FFFF85D0` selects compare `0x0339` (825 counts); zero selects zero. The ordinary setter/source of live `FFFF3632.bit3` remains unlocated; `FFFF3620.bit3` is its known post-callback mirror.
- The compare arithmetic is `floor(x×33×39/80)` with period 4125. This is a timer compare ratio, not a proven electrical duty polarity or physical actuator position.

## 5. Critical query-axis correction / unresolved physical domain

The direct `FFFF85A4` Y query must not currently be given a trusted RPM scaling.

The pinned instructions at `0x34780..0x34798` show:

- `0x34780` reads `U16[FFFF85CE]).
- `0x34782..0x3478C` derive the candidate `U16[FFFF85CE] >> 5).
- `0x34790` is opcode `8B 00`, **BF** (not BF/S). It has no delay slot. If the candidate is at or below 255, control branches to `0x34794); if it exceeds 255, `0x34792` executes `mov r5,r6` to clamp it to 255.
- The actual delay-slot store at `0x34798) writes the capped byte to `FFFF85CC). The scheduler snapshot then mirrors `FFFF85CC` to `FFFF85A4`.

On the known producer path, `FFFF85CE = U16[FFFF8596] >> 3), so the resulting byte is `min(U16[FFFF8596] >> 8, 255)). This is **not** the constant-255 result claimed by the earlier BF-delay-slot interpretation. That older interpretation is architecturally incorrect.

The related diagnostic path gives `FFFF85DA = U16[FFFF8596] >> 3), and PID 0x0C arithmetic makes the `FFFF85A4` producer-path value equivalent to a 400-RPM-per-count coordinate if the PID-derived physical conversion is applied. However, the stored `0x0F4AE` breakpoints are 24..104, which would represent 9,600..41,600 RPM under that interpretation. This is inconsistent with a useful normal MR18 operating schedule. Conversely, the earlier ×50 display is contextually plausible but is not demonstrated by the lookup helper or a proven alternative producer.

**Disposition:** neither ×400 nor ×50 should be promoted as the physical axis unit for `0x0AF72) at this stage. Keep the Y breakpoints raw/unresolved. The query helper performs no hidden ×50 scaling. A broader effective-address writer and call-time freshness/precedence closure is still required before a physical axis conversion can be approved.

## 6. Tuning-readiness conclusion

The evidence supports these statements, and no stronger ones:

- `0x0AF72` is a varying input to a temperature/state-conditioned feed-forward path that reaches the SH7058 Channel 7B PWM compare and PB5/TO7B MCU pin.
- It is **not** established as a cam-angle target table, measured-phase correction map, or direct solenoid-duty table.
- The actual PHASE input / measured cam angle has not been identified in the target's active capture path.
- PB5/TO7B has not been physically joined to the ECU board driver, ECM terminal 73, or the MR18 intake-cam solenoid.
- The path is feed-forward in the audited region; no cam target-minus-actual error or PI/integrator loop is established.
- The mirror lineage for `FFFF3620.bit3` is established (`FFFF3632.bit3` → post-sweep copy); `sub_BE2B8` provides a clear writer to the live source bit, but the source bit's complete setter/lifecycle remains open. An ordinary producer for `FFFF1E6C.bit5` remains unlocated.

Consequently, **no calibration-cell change is justified yet**. Keep `0x0AF72`, `0x0ADF2`, `0x0A452`, `0x0E12C`, and `0x0F48E` at their current values. Retain raw/provisional Z and unresolved axes. Do not relabel `0x0A342/0x0A382` as VVT; they remain Paired Correction Response Surface A/B with no operand-level edge to BFR7B.

## 7. Remaining discriminators

1. Establish the physical PB5/TO7B → ECU driver → ECM terminal 73 continuity and polarity.
2. Identify the actual terminal-65 PHASE sensor input and its MCU receive path; the existing ICI0A route is the crank/POS candidate.
3. Close the global/computed writer and snapshot-freshness audit for `FFFF85CC/FFFF85A4`, and reconcile the axis domain without relying on map-shape plausibility.
4. Complete the live `FFFF3632.bit3` setter/lifecycle trace beyond the known `sub_BE2B8` clear paths; retain `FFFF3620.bit3` as its post-callback mirror. Separately locate an ordinary producer for `FFFF1E6C.bit5` and determine when the seven-sweep latch is engaged.
5. Only after those boundaries close, determine whether the complete correction chain offers a stable, measurable command-to-cam-phase relationship suitable for calibration.

WO90375 remains OPEN. This report changes no ROM bytes, calibration cells, XML/XDF, A2L, ECU state, or hardware. It records target-side disassembly findings only.
