# EL19A — TP initial-value / fuel-correction reconciliation V1

**Date:** 2026-12-23  
**Disposition:** additive RECORD_ONLY target/A2L reconciliation; no XML or lifecycle change  
**Target:** VERSA f501.bin, FID 8CMCKRN5, SH7058/SH705822N, BE, 1 MiB  
**ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Pinned annotated LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

## 1. Result

The strongest current interpretation is:

- **0x10FEA** — coolant-temperature-indexed initial TP curve; strong donor/A2L correspondence to mTTPINT, “TP initial value table.”
- **0x0A552** — multiplicative correction surface applied to the 0x10FEA TP base; target multiplier mechanics are now explicit.
- **FFFF8496 / FFFF8494** — corrected TP-like working quantity and its periodic snapshot, consumed by the normal per-channel fuel calculation.
- This is a strong TP / pulse-width-equivalent-to-cylinder-air path. It is **not yet proven to be an MAF-derived BFS in the strict MAF × K sense**, because the target MAF transfer and global airflow-to-load K remain unlocated.

No calibration XML was edited and no physical injector on-time is claimed from the RAM TP quantity alone.

## 2. Target-side production equation

In sub_28C36, the two source lookups are distinct:

1. 0x2916C–0x29182: U8[FFFF84BF] << 8 is queried against 0x10FEA via sub_22E60; the interpolated UWORD is stored at U16[FFFF1848].
2. 0x29184–0x29194: U8[FFFF857A] and U16[FFFF85DA] query 0x0A552 via sub_22C78; the result is zero-extended as an unsigned byte.

The combined arithmetic at 0x29286–0x29302 is:

- W = U16[FFFF1848] (the 0x10FEA interpolation result).
- M = U8(result of 0x0A552).
- P = W × M in MACL.
- Fixed-point extraction produces N = floor(P / 512) for the observed unsigned operands. Since W <= 0xFFFF and M <= 0xFF, P <= 0x00FEFE01; the sign-test rounding branch is not taken for this product.
- U16[FFFF84AC] = N at 0x292BC.
- U16[FFFF8496] = min(4 × N, 0xFFFF) at 0x29302.

Therefore:

    FFFF8496 = min(4 × floor((W × M) / 512), 0xFFFF)

For the current 0x10FEA payload range and 0x0A552 byte values, the final UWORD clamp does not bind. At M = 128, this returns W apart from truncating its lowest two bits. This confirms that 0x0A552 is a multiplicative TP correction surface, not a separate base schedule and not a global MAF K scalar.

### Value-scale cross-check

The target 0x10FEA payload is eight UWORD_BE values:

26624, 25006, 23654, 22323, 20890, 19640, 18514, 17531.

The M4R A2L defines mTTPINT as an eight-point UWORD curve with coolant knots -40..+100°C, and COMP_0052 is 1/2048 ms. The resulting donor-scale values for the target payload are approximately:

13.00, 12.21, 11.55, 10.90, 10.20, 9.59, 9.04, 8.56 ms.

The same A2L defines function KF7-304.2[21] as **“Pulse width equivalent to cylinder air quantity / TP”**. This is a materially better semantic match than a generic “fuel enrichment curve”: it describes a TP quantity representing pulse-width-equivalent cylinder air charge. The target reader, AN27 temperature source and eight-knot shape independently support that correspondence.

**Boundary:** 1/2048 ms remains a donor/A2L scale candidate, not an EL19A target-verified timer conversion. Do not apply it as a proven physical unit in XML yet.

## 3. What 0x0A552 changes

The existing target payload range is approximately raw 112..138, with raw 128 as the neutral point under the current percentage display (raw × 0.78125%).

That corresponds to an inferred multiplier span of:

- raw 112: 112/128 = 0.875 (87.5%)
- raw 128: 1.000 (100%)
- raw 138: 138/128 = 1.078125 (107.8125%)

The Y query uses the established RPM axis at 0x0E291 (×50 presentation). The X query comes from FFFF857A, a curve-shaped state byte whose physical domain remains unresolved. Thus the table is well-supported as an RPM/state-dependent TP correction surface; the X axis must remain raw rather than be called load, airflow or throttle.

## 4. TP working quantity into the four-channel fuel calculation

The periodic update in sub_20DCE copies:

    U16[FFFF8496] -> U16[FFFF8494]
    old U16[FFFF8494] -> U16[FFFF8498]

at 0x20E24–0x20E34. In sub_5425C, selector FFFF8613+2.bit0 chooses between this TP-like U16[FFFF8494] word and the alternate U16[FFFF1024].

The active calculation then uses:

- L = U16[FFFF1C9A] (target word operand; physical normalization unresolved).
- F = U8[FFFF1471] (dynamic byte multiplier; its selected update path can write 0x80, but it is not a proven fixed cylinder trim or global K).
- sub_223FC performs six arithmetic right shifts (>> 6) on the first product L × F.
- The result is multiplied by the selected TP word; the following SHLR8, three SHLR2 and one SHLR perform a total >> 15, followed by a UWORD clamp.
- The result is stored at U16[FFFF1D66 + 2×channel] (0x5430A).

In compact form, the target performs:

    Q = arithmetic_shift_right(L × F, 6)
    channel_base = min(0xFFFF, (TP × Q) >> 15)

This is a TP-like base quantity combined with a second dynamic operand and factor. **Do not rename FFFF1C9A “lambda” solely because it is also an operand in the Mode 01 PID 0x44 diagnostic calculation.** The PID handler uses U16[FFFF33DE] and U16[FFFF1C9A] with divisor 0x0E5B; the physical meaning and normalization of FFFF1C9A are not established by that diagnostic association.

After the channel base is computed:

- FFFF15C8 + 2×channel is conditionally latched as a reference/baseline from FFFF1D66 + 2×channel at 0x5433C.
- 0x5433E–0x5436A computes a signed, clamped difference between the new channel base and that reference, storing it at S16[FFFF119C + 2×channel].
- sub_4A784 consumes the signed delta and additional correction/state inputs, including FFFF124C, FFFF1247, FFFF12F8, FFFF127E, FFFF134E and FFFF1D6E.
- sub_543CC shapes the per-channel intermediate using ROM coefficients 0x093DA..0x093E1; FFFF1276 + 2×channel is then passed to sub_28794, which writes the ATUII DCNT8A..D compare bank at FFFFF640..FFFFF646.

Thus FFFF119C is a signed channel delta input to the timer builder, **not** the unmodified initial TP curve result. The timer scheduling endpoint is verified; the final timer clock, prescaler and conversion from compare counts to injector on-time remain unproven.

## 5. Corrections and guardrails

1. The earlier phrase “0x0A552 contributes to FFFF8496” is now resolved into the exact staged expression: 0x10FEA result × 0x0A552 multiplier, quarter-scaled at FFFF84AC, then four-times/clamped into FFFF8496.
2. Older summary wording that sub_5425C multiplies a “PID 0x44 Lambda” is too strong. FFFF1C9A is a target word operand with a verified writer and diagnostic co-use, but physical lambda scale is unresolved.
3. The A2L's TP scale describes a **pulse-width-equivalent cylinder-air quantity**; it does not mean the RAM word is already the final injector hardware pulse width.
4. The signed FFFF119C difference and timer-builder output remain separate from the TP base.
5. No EL19A physical MAF voltage-to-airflow curve or global airflow-to-load K is identified. 0x0FEE0 remains in the ETC throttle-target conditioning path, and 0x8438 remains a PID 0x10 reporting factor.

## 6. Disposition / next discriminator

- 0x10FEA: **strong provisional mTTPINT-family candidate** — ECT-indexed initial TP / pulse-width-equivalent cylinder-air curve.
- 0x0A552: **target-confirmed multiplicative TP correction surface** — neutral at raw 128; not BFS and not global K.
- FFFF8496/FFFF8494: **strong TP-like base working quantity candidate** consumed by the normal per-channel fuel calculation.
- FFFF1C9A, FFFF1471, FFFF134E, FFFF1D6E: retain distinct arithmetic roles and unresolved physical identities/units.
- Global airflow-to-load K and physical MAF transfer remain NOT LOCATED.

Next high-value discriminator: find a target-side connection from verified physical MAF/airflow into the TP calculation or another load-normalization path, then establish the target timer clock/prescaler. Do not repeat the completed 0x10FEA / 0x0A552 reader arithmetic or reopen a broad scanner-development exercise.

## 7. Sources

- EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst (pinned target SHA above): 0x29168–0x29302, 0x20E24–0x20E34, 0x5425C–0x54388, 0x4A784–0x4A8B4, 0x543CC–0x54462, 0x28794–0x288A8.
- EVIDENCE/EL19A_WO90257_LOAD_AIRFLOW_QUERY_SCALE_V1.md — FFFF8496 writer and rolling snapshot; physical domain still not target-calibrated.
- EVIDENCE/WO90366_OPEN_EDGE_RESOLUTION_V1.md — exact FFFF15C8 / FFFF119C dual-write and consumer edges.
- EVIDENCE/EL19A_WO90233_FUEL_TIMER_SINK_TRACE_V1.md — FFFF119C into FFFF1276 / ATUII DCNT scheduling path.
- M4R A2L 64811000p2_m.a2l / 64811000p2_m(1).a2l: mTTPINT, COMP_0052, and function KF7-304.2[21]. Donor semantics/units are comparative evidence only.
- CONTROL/WO90094.md — FFFF1C9A writer and PID 0x44 operand boundary.
- EVIDENCE/EL19A_MAF_AND_K_MULTIPLIER_RECONNAISSANCE_2026-12-23.md — remaining MAF/K no-match.
