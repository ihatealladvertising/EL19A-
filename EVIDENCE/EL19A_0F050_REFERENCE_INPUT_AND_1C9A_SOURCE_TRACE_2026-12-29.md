# EL19A 0x0F050 — shared-reference inputs and FFFF1C9A producer trace (2026-12-29)

**Disposition:** RECORD_ONLY. This follows the channel-0 reference at `FFFF1598` one layer upstream. It resolves the producer and branch role of `FFFF1C9A`, corrects two inverted `TST/BT` polarity descriptions in earlier evidence, and leaves the physical meaning of the channel-0 RAM operands open.

**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, big-endian, 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned annotated listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Main result: FFFF1C9A is a derived control word

`sub_4E144` writes `U16[FFFF1C9A]` at PC `0x4E1F8`. The value is not copied directly from an ADC, sensor, or external data field. It is computed from three internal inputs:

- `U16[FFFF1C9E]`, produced by `sub_4E034`;
- `U16[FFFF1054+0x4F4]`, produced by the separate `sub_4E076` path;
- `U16[FFFF1C9C]`, produced by `sub_4E0E4`.

The routine also applies status/mode gates and ROM corrections. Its output is consumed by several distinct routines, including `sub_478D4`, `sub_5425C`, `sub_4AE58`, and `sub_706B6`. This confirms an internal derived control/factor role, but does not establish physical units or prove that the value is lambda, load, torque, or a raw sensor reading.

## 2. Producer inputs

### A. FFFF1C9E — bounded sum state

At `0x4E034–0x4E072`, `sub_4E034` forms its candidate from:

```
U32[FFFF1054+0x2BC]
+ 0x4000
+ U16[FFFF1C8C]
+ U16[FFFF1054+0x2A6]
```

The routine caps the positive result at `0xFFFF`; a negative result is replaced with `IVECT1` (whose stored low UWORD is `0xFFFF`). It stores the resulting UWORD at `FFFF1C9E` (PC `0x4E070`). The source domains of the longword and the two UWORD operands remain unresolved.

### B. FFFF1C9C — mode-selected coefficient

At `0x4E0E4–0x4E142`, `sub_4E0E4` writes `U16[FFFF1C9C]` and clamps the selected value to `0x1000..0x6000`.

- If `ROM[0x8CD6].bit0` is set, it reads `U8[FFFF84D4+0x32] = U8[FFFF8506]`, zero-extends it, and shifts left seven (×128).
- Otherwise, it tests `ROM[0x87B3].bit1`. **When bit 1 is clear**, the `TST #2` sets T and the following `BT` selects `U16[FFFFA378+0xF40]`. **When bit 1 is set**, execution falls through and selects `U16[ROM 0x92F2]`.

The last polarity is explicitly based on SH-2 `TST` semantics and the branch at `0x4E0F2`; it corrects the reversed bit description in the earlier WO90233 V2 text. The external/physical meaning of all three source alternatives remains unassigned.

### C. FFFF1054+0x4F4 — gated lookup result

`sub_4E076` can populate `FFFF1054+0x4F4` when its `FFFF1D7C` and `FFFF1C9C` state gates pass. It derives a query from `U32[FFFF2118+8]`, calls `sub_22F54` with ROM pointers `0x10E8A` and `0xFAA2`, bounds the returned value, and stores it through the RTS delay-slot write at `0x4E0E2`. The query's physical domain and the two lookup functions remain unresolved. If the gates fail, the routine follows its alternate sentinel path.

## 3. Exact FFFF1C9A construction in sub_4E144

Let `S` be the unsigned sum of `U16[FFFF1C9E]` and `U16[FFFF1054+0x4F4]`, capped at `0xFFFF`. The main product is:

```
base = floor(S * U16[FFFF1C9C] / 2^14)
```

At `0x4E174–0x4E182`, the routine tests `FFFF99F0.bit6`:

- If bit 6 is **set**, the base is retained (subject to the UWORD cap).
- If bit 6 is **clear**, the base is multiplied by `U8[ROM 0x83DC]` and shifted right six; that result is capped at `0xFFFF`.

A further conditional upper limit is applied only when all of these target conditions pass: `FFFF1C76 != 0x0F`, `FFFF1C70 != 0x0F`, `FFFF99F2.bit6` set, `FFFF1D81.bit5` set, and `U16[FFFF1054+0x13C] == 0x8000`. Under that conjunction, the value is capped to `U8[ROM 0x8D3A] << 8`.

The calculated value is stored at `U16[FFFF1054+0x514]` (PC `0x4E1EC`). Finally, if `FFFF1C70 == 0x0F`, `FFFF1C9A` is written as the `IVECT1` sentinel (`0xFFFF)); otherwise it receives the calculated value (PC `0x4E1F8`). Thus `FFFF1C9A` can be a sentinel as well as a bounded computed value.

## 4. How this controls the channel-0 reference branch

The confirmed `sub_478D4` invocation passes channel index zero. At `0x478DC`, it reads `U16[FFFF1C9A]`; at `0x478FA`, it tests whether that value is strictly greater than `0x4000`. If so, it then tests `ROM[0x8A87].bit1` using `TST #2` at `0x47904`.

**Correct branch equations for channel zero:**

```
if U16[FFFF1C9A] > 0x4000 and ROM[0x8A87].bit1 is CLEAR:
    q0 = max(0,
             U16[FFFF1C6C]
           + U16[FFFF2236]
           - 0x6400)
else:
    q0 = max(0,
             U16[FFFF1C6C]
           + U16[FFFF1C82]
           + U16[FFFF2236]
           - 0xC800)
```

The polarity matters: `TST #2` followed by `BT` means the `0x6400` branch is selected when `ROM[0x8A87].bit1` is **clear**, not set. This corrects the polarity in the earlier channel-0 producer note. `FFFF2236` is `FFFF2150+0xE6`; `0xFFFF3800` is used as a numeric `-0xC800` term, not dereferenced as RAM.

The preliminary `q0) then feeds the multiply by `U16[FFFF1054+0x4EC] = U16[FFFF1540]`, and `U16[FFFF1D6E]` is added after high-word extraction. When the scale word is nonzero, the routine also applies the centered fractional correction derived from `U16[FFFF1C8E] - 0x8000`. The result is capped to UWORD and written to `FFFF1598`. The exact reference producer and its four-channel reuse are documented in [the channel-0 reference producer note](EL19A_0F050_CHANNEL0_REFERENCE_PRODUCER_TRACE_2026-12-29.md).

## 5. Source-field boundary and next discriminator

The channel-0 routine reads `U16[FFFF1C6C]`, `U16[FFFF1C82]`, `U16[FFFF2236]), and (for the nonzero-scale fractional correction) `U16[FFFF1C8E]`. The listing establishes these operands and their exact roles in the equations, but the present trace does **not** establish their physical source, units, or control-system names. `FFFF1C6C` is a multi-use RAM structure base in other routines; its appearance in diagnostic/query and state code is not sufficient to assign the channel-0 operand a physical identity. Keep all four inputs neutral/provisional until their producers are joined.

The next bounded step is to resolve the producer path for the channel-0 `FFFF1C6C` / `FFFF1C82` / `FFFF1C8E` fields and the separate `FFFF2236` word, beginning from their nearest target writers rather than broad-scanning unrelated calibration regions.

## 6. Disposition

- `FFFF1C9A` is a derived, bounded/sentinel-capable internal control word and a strict `>0x4000` branch selector in the `0x0F050) shared-reference producer.
- Corrected the two `TST/BT` polarity descriptions: `ROM[0x8A87].bit1 CLEAR` selects the `-0x6400` path; `ROM[0x87B3].bit1 CLEAR` selects `FFFFA378+0xF40` for `FFFF1C9C`.
- Keep `0x0F050` as `[P] Per-Channel Fuel-Loop Correction Weight Vector — Channel-0 Reference`; no label, scale, or payload change is warranted by this trace.
- Confidence is high for the listed target arithmetic, memory references, branch predicates and stores. Confidence remains medium for the broader functional description; physical units, source-field semantics and ultimate actuator remain unresolved.
- RECORD_ONLY. No ROM, XML/XDF, calibration payload, axes/scalings, or tooling changed.

## Addendum — Mode 01 identity of shared-reference trim operands (2026-12-29)

The target Mode 01 handler map provides the diagnostic identities of two RAM operands used by the channel-0 reference calculation:

- FFFF1C6C is the data source for PID 0x06, Short Term Fuel Trim — Bank 1 (K-line read at 0x32176; CAN read at 0xB8F28).
- FFFF1C82 is the data source for PID 0x07, Long Term Fuel Trim — Bank 1 (K-line read at 0x321A8; CAN read at 0xB8F60).
- The same map identifies FFFF1C6E as STFT Bank 2 (PID 0x08) and FFFF1C84 as LTFT Bank 2 (PID 0x09).

This crosswalk upgrades the names of the diagnostic data fields used in the equations in §§2–4. In the branch where FFFF1C9A > 0x4000 and ROM[0x8A87].bit1 is clear, sub_478D4 uses the Bank 1 STFT word FFFF1C6C; on the alternate branch it also includes Bank 1 LTFT word FFFF1C82. The resulting channel-0 reference is still reused across all four sub_47988 calculations.

The PID map identifies what these words report; it does not identify the code that updates them. In particular, this does not complete the O2 PI/STFT integrator or prove a direct selected-target/sensor-error → trim-writer join. The other operands FFFF1C8E and FFFF2236 retain their existing unresolved source/unit dispositions.

Source: target Mode 01 PID map extract `Pasted text(20261204-151318).txt`; handlers use sub_21AC0 for published trim formatting. RECORD_ONLY; no calibration or XML/XDF content changed.