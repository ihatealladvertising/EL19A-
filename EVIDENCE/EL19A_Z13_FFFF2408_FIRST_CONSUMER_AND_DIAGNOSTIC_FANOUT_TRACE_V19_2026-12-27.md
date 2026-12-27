# EL19A Z13 FFFF2408 first consumer and diagnostic fanout — V19

Date: 2026-12-27  
Disposition: RECORD_ONLY / bounded target-LST trace from the FFFF2408 byte through its first direct consumer, derived FFFF8E72 field, monitor qualification and DTC slot-update call. No ROM, LST, calibration definitions, XML/XDF, A2L, scalings, scanner/tool source, zone boundaries or work-order lifecycle changed.

**Target:** Nissan VERSA `f501.bin`, 1 MiB, FID `8CMCKRN5`, SH7058 / SH705822N.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Result

The first direct consumer of `U8[FFFF2408]` is in the same Z13 routine `sub_5FA70`, at ROM `0x6411A`. It multiplies that byte by 128 and stores the UWORD at `FFFF8E72`.

The derived word then has at least two distinct downstream roles:

1. **Diagnostic monitor gate:** the low byte `FFFF8E73` is staged at `FFFF3712`; `sub_95D62` consumes that staging byte as part of a qualification chain and, only when all gates pass, sets `FFFFB5F2.bit6`. The shared monitor completion block tests that bit. When it remains clear, it calls the known DTC three-byte slot updater `sub_71F74` with slot selector `0x8F` (143). The slot's third-byte address is `FFFFA223`. This is an indirect diagnostic-state convergence, not a direct write from `FFFF2408` to the DTC array.
2. **Record staging:** the high byte `U8[FFFF8E72]` is copied into `FFFF1E7C+0x34` by a separate record-building path. A later record-building block also copies the adjacent `FFFF8E70–FFFF8E72` bytes into `FFFF1E7C+0x32–0x34`. The external meaning of that record is not assigned here.

The earlier V17/V18 convergence result remains correct for the direct Z13 paths those passes examined; V19 adds a deeper, indirect DTC path from the later `FFFF2408 -> FFFF8E72` state consumer.

## 2. Writer and first direct consumer

In `sub_5FA70`, `GBR = FFFF8E54`. At `0x62BD2–0x62BE4`:
- `0x62BD2` reads `U16[GBR+0xD8] = U16[FFFF8F2C]`.
- `r5` is reduced to a UBYTE, multiplied by that word, and the product is shifted right 13 bits.
- `0x62BD6` selects offset `0x2B8`; `0x62BE4` writes the result byte to `FFFF2150+0x2B8 = FFFF2408`.

At the first direct read, the routine has re-established `r3 = FFFF2150`. The sequence at `0x64118–0x64128`:
- reads `U8[FFFF2150+0x2B8] = U8[FFFF2408]`;
- zero-extends it;
- shifts left seven bits;
- stores the UWORD at `GBR+0x1E = FFFF8E72`.

Thus the exact transform is:

`U16[FFFF8E72] = U8[FFFF2408] * 128`

No physical sensor, actuator, or engineering-unit identity follows from this transform alone.

## 3. Byte layout and separate consumers

Because the stored word is the original UBYTE multiplied by 128, its big-endian bytes have distinct information:

- `U8[FFFF8E72]` (high byte) equals the original `FFFF2408` byte shifted right one bit.
- `U8[FFFF8E73]` (low byte) is `0x00` when the original byte is even and `0x80` when it is odd. Its bit 7 therefore carries the original byte's least-significant bit.

This distinction matters. The diagnostic monitor uses the low byte; the record-building path copies the high byte.

### Low-byte diagnostic staging

`sub_95D62` establishes `GBR=FFFF84B4`. At `0x95DA2–0x95DAA`, one guarded path reads `U8[FFFF8E73]` and stores it to `FFFF363C+0xD6 = FFFF3712`. The alternate path at `0x95E20–0x95E2A` performs the same read and staging.

The routine reads `FFFF3712` again at `0x95DBC–0x95DC6`. If that byte is zero, it sets bit 3 in `U8[FFFF34C1+0xCF]` at `0x95DE0–0x95DEA`. Later, `0x95EC2–0x95EC6` tests that bit; when set, the path branches to the non-qualified exit. The rest of the qualification chain checks the static support mask at `0x12844+0x36`, helper results from `sub_224EC` (arguments `0xC7` and `0xCB`), and several target RAM/ROM threshold comparisons.

Only after those checks pass does `0x95EF4–0x95EFA` set bit 6 in `U8[FFFFB5E6+0x0C] = U8[FFFFB5F2]`. Failure leaves this pass's bit 6 clear. The physical meaning of the predicates and the UBYTE at `FFFF2408` remains OPEN.

A separate earlier code block at `0x295AC–0x295B4`, with `GBR=FFFF3614`, also reads `FFFF8E73` and stores it at `GBR+0xFE = FFFF3712`. Both paths therefore share the staging byte; their runtime ordering is not established in this static trace.

### Common monitor completion and DTC slot selector

The parent monitor evaluator `sub_961E0` invokes `sub_95D62` at `0x96212` after its outer static-mask eligibility checks and other monitor children. It then tail-branches to the common completion block at `0x9613C`.

That block sets `GBR=FFFFB5E6` and tests the three monitor-result bits in byte `FFFFB5F2`:
- bit 7 clear calls `sub_71F74` with selector `0x90`;
- bit 5 clear calls `sub_71F74` with selector `0x91`;
- bit 6 clear calls `sub_71F74` with selector `0x8F`.

The bit-6 branch is explicit at `0x9617C–0x96186`: when `FFFFB5F2.bit6` is clear, the caller loads `0x8F`, zero-extends it into `r4` in the call delay slot, and invokes `sub_71F74`. If bit 6 is set, that call is skipped. The completion block then clears bit 6 at `0x9618C–0x96190`, making this a per-evaluation result latch rather than a permanently accumulated bit.

### What the slot updater receives

`sub_71F74` sets `GBR=FFFFA074` and receives the slot selector in `r4`. It preserves that selector as `r14`, uses a three-byte stride for the RAM slot state, and consults the target's per-slot record/pointer structures at ROM `0x12E38` and `0x13780`. Its update path is descriptor/state-qualified; it is not a blind unconditional store.

For selector `0x8F`:
- decimal slot index = `143`;
- three-byte slot stride = `3 * 143 = 429 = 0x1AD`;
- slot base = `FFFFA074 + 0x1AD = FFFFA221`;
- third-byte address = `FFFFA223`.

This proves a path from the Z13-derived value into the already classified DTC per-slot status updater for selector `0x8F`. It does **not** prove that every execution sets a current/confirmed DTC: the updater has descriptor- and state-dependent branches, and the monitor qualification may suppress the call entirely when bit 6 is set.

## 4. High-byte record staging

The separate routine `sub_75796` uses `GBR=FFFF34C1` and a pointer to `FFFF1E7C`. At `0x759B8–0x759C0` and its alternate block `0x759C6–0x759CE`, it reads `U8[FFFF8E72]` and copies that byte to `U8[FFFF1E7C+0x34] = U8[FFFF1EB0]`.

Another record-building block at `0x75F9E–0x75FB4` stages `U8[FFFF8E70]`, `U8[FFFF8E71]`, and `U8[FFFF8E72]` into record offsets `+0x32`, `+0x33`, and `+0x34`, respectively. This is a separate data-consumption path; its external/reporting meaning is not inferred.

## 5. Initialization, scope and endpoint disposition

- `sub_64594` clears `U16[FFFF8E72]` at `0x646BC`; its caller is at `0x29C0A`. The exact runtime reason/timing for this initializer is not assigned here.
- The V18 feedback route remains: the current-pass `FFFF8E72` value is read by the Z13 routine as the next query-builder input at `GBR+0x1E`, while `FFFF8E10` supplies the other prior-pass intermediate to the `sub_22F80` query-building path.
- No direct peripheral-register write, timer output, injector command, ignition-coil command, throttle actuator command, or other engine actuator sink was found in this bounded fanout.
- A concrete **indirect DTC slot-updater join** is now established through `FFFF8E73 -> FFFF3712 -> sub_95D62 -> FFFFB5F2.bit6 -> sub_71F74(selector 0x8F)`.

## 6. Confidence and remaining unknowns

- **HIGH:** `FFFF2408` first read at `0x6411A`; multiply-by-128 transform to `FFFF8E72`; high/low byte arithmetic; low-byte staging through `FFFF3712`; bit-6 qualification and the conditional `sub_71F74(0x8F)` call; slot-address arithmetic to `FFFFA223`; high-byte copy to `FFFF1E7C+0x34`.
- **MEDIUM:** complete runtime ordering of the alternate `FFFF3712` writer at `0x295B0` relative to `sub_95D62`, and the precise effect of the descriptor-dependent `sub_71F74` branches for this individual slot.
- **OPEN:** physical signal/function and engineering units of `FFFF2408`/`FFFF8E72`; meaning of the monitor thresholds and support-mask bits; exact external meaning of the `FFFF1E7C` record; whether slot 0x8F ultimately reports as pending/current/confirmed under a given vehicle operating condition.

**Disposition:** RECORD_ONLY. No ROM, LST, calibration, XML/XDF, A2L, scaling, tooling, zone boundary or work-order lifecycle changed.
