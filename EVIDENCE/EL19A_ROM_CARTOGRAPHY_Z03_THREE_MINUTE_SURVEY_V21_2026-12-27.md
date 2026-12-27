# EL19A Z03 three-minute reconnaissance survey — V21

Date: 2026-12-27  
Disposition: RECORD_ONLY / exploratory overview of one randomly selected functional zone. This is not a complete interrupt/task census, timer-channel mapping or semantic relabeling pass.

**Target:** Nissan VERSA `f501.bin`, 1 MiB, FID `8CMCKRN5`, SH7058 / SH705822N.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Selected zone and overall read

Randomly selected zone: **Z03, ROM `0x025D36–0x02A000`** (end-exclusive), 17,098 bytes. The current cartography classifies it as timer capture/compare interrupts, engine-event timing and phase-selector/event scheduling.

The quick pass supports that description and adds an important cross-zone view: Z03 contains common timer scheduling machinery used by callers in other engine-control zones. Its contents should not be interpreted as a single ignition-only or single-output subsystem.

## 2. Strongest observations

### A. Shared four-channel timer scheduler: `sub_28794`

Entry: `0x28794`.

The function:
- Saves incoming `r4` as a channel-selection mask and incoming `r5` as the base of a per-channel UWORD input sequence.
- Selects the ATU-II `DCNT8A` register as the first channel base and iterates four channels, advancing the channel register base by two bytes and the input pointer by two bytes per iteration.
- Tests one mask bit per channel and applies global/per-channel state gates before scheduling.
- Uses stored timing/state values (including GBR-relative state at `FFFF1CA8`, a reference word at `FFFF1D04`, and the per-channel status bits at `FFFF1054+0x55B`) to adjust the candidate channel value.
- Writes the selected/adjusted UWORD to the corresponding `ATUII_DCNT8A–D` register.
- Skips the four-channel loop when `FFFF99F0.bit7` is set.

Direct callsites establish that this is shared scheduling infrastructure:
- Z03 timer-side callers: `0x26256`, `0x26E8C`, and `0x2860E`.
- Z09 caller: `sub_4A876` at `0x4A8B0`.
- Z10 caller: `sub_4CF88` at `0x4D1BE` and again at `0x4D2F2`.

The Z09 and Z10 caller locations place this timer-channel scheduling service in the injector-calculation and fuel-enrichment parts of the application as well as the local timer subsystem. The call graph therefore demonstrates reuse; it does not prove that every caller is scheduling the same physical device or event class.

**Confidence:** HIGH for the four-channel register loop, selection mask/pointer shape, global inhibit and cross-zone call edges. OPEN for physical pin/output identity, exact timer timebase and the event semantics of each caller.

### B. Shared quotient/remainder helper: `sub_25D36`

Entry: `0x25D36`.

The helper loads the constant `0x199A`, multiplies it by the input in `r4), takes the high product word as a quotient candidate, multiplies that quotient by ten, then subtracts it from the input to form a remainder.

Its output contract is:
- `r4`: input value (observed callers pass bounded nonnegative values);
- `r5`: destination for a UWORD quotient;
- `r6`: destination for a UBYTE remainder;
- result: `U16[r5] = floor(input/10)`, `U8[r6] = input - 10*floor(input/10)`, for the observed bounded input domain.

This is integer divide-by-ten normalization, not a sensor conversion in itself.

Observed callers include:
- Z03 interrupt/task paths: `0x266C6` (`INT_ATU02_ICI0A`), `0x274EE` (`INT_ATU12_IMI1AE`), `0x27746` (`sub_27720`), `0x27C56` (`INT_ATU11_IMI11A`), and `0x2845A` / `0x284B0` (`sub_28400`).
- Z10 paths: `0x5018C` / `0x501FE` (`sub_4FF82`) and `0x502E2` (`sub_5028A`).

The reciprocal implementation is consistent with exact quotient/remainder-by-ten behavior for the bounded UWORD-scale inputs seen at these callsites. This pass does not claim that every possible 32-bit input to the helper is in that domain.

**Confidence:** HIGH for the instruction-level quotient/remainder construction and observed callsite spread; OPEN for the upstream physical quantity represented at each caller.

### C. Separate Timer11 compare path: `sub_27720`

`sub_27720` uses the same divide-by-ten helper but is a distinct scheduling routine from `sub_28794`. It reads and stages state in the `FFFF1054` / `FFFF1E63` area, evaluates additional state and mode gates, and writes a compare value through `ATUII_TCNT11_W` (including the compare register at offset `+4`).

A caller in Z08, `sub_471D4`, invokes `sub_27720` at `0x4717E–0x47180`. This is a separate cross-zone Timer11 route; it should not be collapsed into the four-channel `DCNT8A–D` path.

**Confidence:** HIGH for the timer-register access and Z08 caller edge; OPEN for external pin/event identity and the full runtime condition under which the compare is armed.

### D. Interrupt and capture structure remains mixed

The zone includes named ATU-II interrupt entries such as:
- `INT_ATU02_ICI0A` at `0x25D5A`;
- `INT_ATU12_IMI1AE` at `0x26F44`;
- `INT_ATU11_IMI11A` at `0x27978`;
- adjacent ATU11/ATU51 interrupt entries and the `sub_28400` helper path.

The known phase-selector path at `0x262D8–0x262E4` is retained: the selector byte from `0x13C0F` is indexed and stored to `FFFF3370+0x12`. This survey does not reopen the already documented lookup interpretation or infer a physical cylinder pin from the local timer code.

## 3. Scan disposition

- Z03's timer-capture/event-scheduling role is supported.
- `sub_28794` is a shared four-channel `DCNT8A–D` scheduling service, called from Z03, Z09 and Z10.
- `sub_27720` is a separate Timer11 compare path and has a Z08 caller.
- `sub_25D36` is a shared divide-by-ten quotient/remainder helper used by multiple timer paths and by Z10 routines.
- No physical injector/coil/pin mapping, hardware timebase, event units, calibration-table identity or zone-boundary change is promoted.

**Disposition:** RECORD_ONLY. No ROM, LST, calibration values, XML/XDF, A2L, axes/scalings, tooling, zone boundaries or work-order lifecycle changed.
