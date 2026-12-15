# WO90228 V11 — limiter status algebra and injector-timer offset producer

**Disposition:** RECORD_ONLY / RECONCILE. This checkpoint corrects the V9 status-mask formula and closes the static producer chain into U16 `FFFF1D04`. It does not identify a high-RPM hard limiter, battery-voltage pin, injector dead-time unit, or final fuel-pulse suppression mechanism.

**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058, 1 MiB.  
**Target MD5:** `46991697c502052752a2cabcb84c9e27`.  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`.  
**Listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Corrected FFFF1C70 writer algebra

The direct byte writer remains `sub_47988` at PC `0x47C5C` (store through GBR base `FFFF1C6C`, offset 4). Re-reading the complete call sequence and all SH-2 delay slots corrects the V9 formula.

At `0x47C3C–0x47C52`:
- `sub_497BC` runs first. Its delay slot `0x47C40` moves the accumulated `r13` status into `r4`.
- `sub_496FA` runs next. Its delay-slot store at `0x47C46` saves the earlier `sub_497BC` return; `0x47C48` moves the `sub_496FA` return into `r5`; `0x47C4A` restores the earlier return into `r4`.
- `r6` is zero. The helper bytes at `0x497D8` add `r6`, `r5`, and `r4`; its final `and #0x0F` is the RTS delay-slot instruction at `0x497E0`.

Therefore the writer computes:

`U8[FFFF1C70] = (return_497BC + return_496FA) & 0x0F`

It is **not** `2 * return_496FA`. The V9 doubled-return interpretation is withdrawn.

The nested `sub_496FA` result is itself a separate OR:
- It first validates DTC slot `0x5E` via `sub_228F0`.
- If the slot is not active, it returns zero.
- If active, it calls `sub_49722` and `sub_49764`; the BSR delay-slot store at `0x4970E` preserves the first result while the second helper runs. The return is `return_49722 | return_49764`.

`sub_49722` compares `U8[FFFF859C+0x0D] = U8[FFFF85A9]` against `0x2B..0x30`. The existing PID-0C-derived coordinate is approximately 25 RPM/count, so these are a low-speed status ladder around 1,075–1,200 RPM—not a high-RPM rev-limit band. `sub_49764` is a separate low-VSS/status qualifier using `U8[FFFF8531]` and bit 2 of `U8[FFFF850E]`.

`sub_497BC` is state-selected: if `FFFF356B.bit4` is set it returns the accumulated status passed in `r4`; otherwise it returns `U8[FFFF2150+0x1B8]`. `sub_49780` controls that state bit and can populate the alternate byte from `FFFF9B20+0x0B` under its selector gate.

**Actuator boundary:** V9's correction to `sub_28794` remains controlling. Its early loop skip at `0x287CA/0x287CC` uses the caller's `r11) channel-selection mask. `U8[FFFF1C70]` is tested separately at `0x287D0–0x287D4`; a matching bit selects the alternate compare arithmetic at `loc_287E2`, which reads `U16[FFFF1D04]` and marks per-channel state. This is not the early skip branch. ATUII DCNT8A–D compare-register activity is confirmed, but a hard-rev threshold and the terminal pulse-suppression effect are not.

No direct `FFFF85DA` / `FFFF85B2` high-RPM comparison was found in this six-helper writer chain. Keep WO90228 open.

## 2. Producer chain into U16 FFFF1D04

The earlier “no writer” conclusion is superseded. The field is fed through a derived structure member and a bulk-copy helper; the copy is not represented as a direct literal-address store in the byte/bit xref.

### 2.1 ADC0-derived source byte

- At `0x25226`, `INT_TRAPA62` reads the UWORD at `0xFFFFF800`; it zero-extends and shifts right five before writing UWORD to `FFFF1798+0x22 = FFFF17BA` at `0x25234`.
- `sub_35A02` reads UWORD `FFFF17BA` at `0x35A0E`, shifts right another two, truncates to UBYTE, and writes `FFFF8534+0x56 = FFFF858A` at `0x35A2C`.
- Thus the observed arithmetic is `U8[FFFF858A] = U8(U16[FFFFF800] >> 7)`. `0xFFFFF800` is the SH7058 ADC0 data-register address (ADDR0); this does **not** identify the external sensor, board net, or physical units.

### 2.2 Snapshot and callback calculation

- `sub_20DCE` calls `copy_longwords_by_size` at `0x20EF0`, with length `0x60), source `FFFF8534`, destination `FFFF84D4`. Therefore `U8[FFFF852A]` is the snapshot of `U8[FFFF858A]`.
- `sub_20DCE` dispatches 122 callback pointers from `0x2187C`. The entry at `0x21920` points to `loc_50088`.
- `loc_50088` reads `U8[FFFF852A]` at `0x50094`, forms `0xAF - sample`, multiplies by ROM byte `[0x8578] = 0x5C), and calls `sub_223FC` at `0x500AC). It then adds ROM byte `[0x8E64] = 0x4B), clamps nonnegative and caps to UWORD, and stores the result to `FFFF1D12+0x5C = FFFF1D6E` at `0x500CA`.
- `sub_223FC` executes seven arithmetic-right shifts: six consecutive `shar r0` instructions from `0x223FC` through `0x22406), plus the `shar r0` in the RTS delay slot at `0x2240A). The correct fixed-point divisor is therefore 128, not 64.

The callback arithmetic is:

`U16[FFFF1D6E] = clamp_u16(max(0, 0x4B + ASR7((0xAF - U8[FFFF852A]) * 0x5C)))`

For the full UBYTE input domain 0–255, the expression is monotonic decreasing and ranges from 200 down to 17. This is a computed compensation term, not a ROM lookup curve.

### 2.3 Structure copy into the timer-sink field

After the callback dispatch, `sub_20DCE` sets `r0=0x6A`, `r1=FFFF1CA8` (destination), and `r2=FFFF1D12` (source), then calls `sub_2245C` at `0x21234`. The helper copies the specified bytes from `@r2+` to `@r1`.

The `0x6A)-byte copy maps:

`FFFF1D12+0x5C (FFFF1D6E) -> FFFF1CA8+0x5C (FFFF1D04)`

This closes the static producer chain into the exact UWORD read by `sub_28794). The earlier `0x60)-byte snapshot copy and this later `0x6A)-byte structure copy are two distinct operations in `sub_20DCE`; conflating them caused the previous false negative.

### 2.4 Consumer and semantic boundary

- `sub_28794` reads U16 `FFFF1D04` in its per-channel compare calculation (including PCs `0x287E2` and `0x287F8`).
- `sub_4D33C` also reads this field. For selectors 1/2/4 it combines it with the ROM word `0x9796 = 0x00AC), fixed-point arithmetic and neighbouring UWORD bounds, then publishes four internal values at `FFFF1990+0x220..0x226`. This is not an axis lookup.
- The path establishes an ADC0-derived, decreasing input-dependent timer offset that participates in ATUII compare scheduling. It is **consistent with** a voltage-related injector-offset hypothesis, but does not prove ADC0 is battery voltage, identify the pin/net, establish milliseconds, or prove a specific dead-time law. Do not use `FFFF84BE` as the source for this path: WO90227 separately identifies that cell as an AN27/0x0F406 NTC-derived input with hold/alternate branches.
- WO90227's bounded closeout remains valid: no K multiplier, injector-flow, target AFR/lambda, pulse-width/fuel-quantity endpoint, or engineering-unit dead-time map has been proven.

## 3. Follow-on path (still open)

The next sink-first fueling step is the base-pulsewidth buffer passed into `sub_28794`:
- `sub_4A876` calls `sub_28794` at `0x4A8B2`.
- The BSR/JSR delay-slot arithmetic at `0x4A8B4` makes the caller's `r5` pointer `FFFF1054+0x222 = FFFF1276).
- `sub_28794` copies that pointer into `r14` at `0x287AE` and reads the per-channel UWORD through `@r14` at `0x287D6), stepping it by two for the four channels.

Trace writers and transformations for `FFFF1276` next, then join the proven MAF/PID-10 path and `FFFF33DE/FFFF1C9A) before proposing K, injector-flow or target-AFR labels. Do not infer a physical name from the pointer or arithmetic scale alone.

## 4. No promotion / scope changes

- No XML, ROM, LST, A2L, workbook, tool, Findings, or WO lifecycle change outside WO90228 was made.
- V13 remains unchanged. Keep `0x08B98/0x08B99` as raw thresholds; the prior “Injector-Cut Routine Control Scalar” wording remains unsupported by this new evidence.
- The V9 formula discrepancy is superseded by the exact delay-slot reconstruction above; preserve V9 as historical evidence and do not rewrite it.
- WO90228 remains **IN_PROGRESS**: the 43-root vector cohort is not closed as a set, and neither a high-RPM hard limiter nor terminal road-speed/fuel-cut actuator has been proven.

## 5. Reproducibility / evidence scope

All addresses and instruction effects above were re-read from the pinned target listing and reconciled with the pinned RAM cross-reference `EVIDENCE/WO65118_ram_byte_bit_xref.tsv` (SHA-1 Git blob `2665ee62669ddcc141c1f659c0a1d4ac2cdaf423`). Primary listing spans: `0x25220–0x25234`, `0x35A02–0x35A2C`, `0x20DCE–0x21234`, `0x223FC–0x2240A`, `0x47C3C–0x47C5C), `0x49722–0x497E0`, `0x50088–0x500CA`, `0x28794–0x28892), `0x4D3CA–0x4D460). This report is a bounded static trace, not a live vehicle or pin-level validation.
