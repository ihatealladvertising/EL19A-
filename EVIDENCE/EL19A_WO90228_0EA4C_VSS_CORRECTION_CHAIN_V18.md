# WO90228 V18 — 0x0EA4C VSS-Conditioned Correction Chain and Copy-Out Erratum

**Date:** 2026-12-08  
**Work order:** WO90228 (IN_PROGRESS; bounded checkpoint, not a closeout)  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## Executive result

The paired `0x0EA4C` 8-entry UBYTE lookup also feeds an internal fixed-point correction path. Its result is consumed by a weighted accumulator helper, two separate accumulator states are combined, the combined value is further corrected and stored to an internal byte, and a gated tail copies that byte to `FFFF2875`. A separate routine later reads `FFFF2875` and copies it to `FFFFAD12`.

This establishes a second VSS-conditioned internal correction/qualification path, parallel in broad shape to the `0x0EA54` chain from V17, but with distinct query/accumulator/output addresses. It does **not** establish a vehicle-speed limiter, engine cut, fuel cut, or physical actuator. Keep the `0x0EA4C` data cells raw-scaled; retain the V15 physical VSS axis.

## 1. Table query and result store

- WO90167 identifies the target call in `sub_9652C` at `0x96570`, helper `sub_22DF8`, and the result store at `0x9657A`.
- The caller reads `U8[FFFF8531]` and `U8[FFFF85A9]`; a threshold byte at ROM `0x89E4` participates in the gate. The exact target listing uses the caller's stack/query processing and helper `sub_22DF8`.
- The target listing establishes base `r5=FFFF2150` at `0x96546`; the offset literal `h'608` is loaded at `0x9654A`. The `0x9657A` delay-slot store therefore writes `U8[FFFF2150+0x608] = U8[FFFF2758]`.
- This corrects WO65488's unrelated `h'608` effective-address arithmetic for this exact access: `FFFF2150+h'608=FFFF2758`, not `FFFF2B58`. The corrected result address also matches WO90167's independent target trace.

## 2. First consumer and fixed-point accumulator pair

The first consumer is `sub_96258`, called by two separate local update routines:

1. **First accumulator — `sub_966EE`:**
   - The caller loads `U16[FFFF2150+0x916] = U16[FFFF2A66]` into `r4`.
   - It loads caller weighting parameter `U16[FFFF2150+0x622] = U16[FFFF2772]` and supplies the weighting argument in `r5`.
   - It calls `sub_96258` at `0x96710`.
   - Within `sub_96258`, `U8[FFFF2150+0x920] = U8[FFFF2A70]` and the `0x0EA4C` result `U8[FFFF2150+0x608] = U8[FFFF2758]` are read. The two bytes are multiplied; the caller's UWORD weight and prior UWORD accumulator take complementary weighted terms; the result is bounded/saturated and returned.
   - The updated UWORD is written back to `FFFF2A66` at `0x9672E`.

2. **Second accumulator — `sub_96736`:**
   - The caller loads prior `U16[FFFF2150+0x91A] = U16[FFFF2A6A]` into `r4`.
   - It loads `U16[FFFF2150+0x626] = U16[FFFF2776]` as the second weighting parameter.
   - It calls the same helper `sub_96258` at `0x96758`, using the same query/result bytes `FFFF2A70` and `FFFF2758`.
   - It writes the updated UWORD to `FFFF2A6A` at `0x967A8`.

These are separate accumulators with separate caller weights; do not collapse them into one map or one result.

## 3. Combination, further correction and gated output

The parent `sub_968B6` dispatches the two accumulator updates along with its sibling processing routines:

1. `sub_967B0` reads `U16[FFFF2A66]` and `U16[FFFF2A6A]`, weights them with the ROM byte at `0x8839`, and writes the combined UWORD to `U16[FFFF2150+0x914] = U16[FFFF2A64]` at `0x967F2`. The path has a sentinel/fallback branch when the relevant status bit is set.
2. `sub_96802` is gated by `U8[FFFF864A].bit6`. On the active path it reads `U16[FFFF2A64]`, compares/corrects it using ROM byte `0x8847` and `U8[FFFF9860+0x91]`, applies bounds, and writes a byte to `U8[FFFF3454+0x40] = U8[FFFF3494]` at `0x9687A`.
3. The tail at `0x96882` checks `U8[FFFF856E].bit0`. When clear, it reads `U8[FFFF3494]` and stores it to `U8[FFFF2150+0x725] = U8[FFFF2875]` in the `rts` delay slot at `0x96898`. When set, this copy is skipped.
4. The complete dispatcher calls `sub_968B6` from `sub_70620` according to the repository function-call summary. This establishes service-dispatch membership, not a vehicle-speed-limiter actuator.

The bounded target chain is therefore:

`0x0EA4C -> FFFF2758 -> sub_96258 -> FFFF2A66/FFFF2A6A -> FFFF2A64 -> FFFF3494 -> FFFF2875`.

## 4. Separate copy-out routine and correction to WO65052

The target listing shows `sub_9689E` is separately called by `sub_7432C` at `0x74336` (repository call-summary corroboration). Its actual source selection is:

- At `0x9689E–0x968A2`, it reads `U8[FFFF84B4+6] = U8[FFFF84BA]` and stores this byte to `U8[FFFFA378+0xEE3] = U8[FFFFAD5B]` at `0x968AA`.
- It then loads base `r6=FFFF2150` at `0x968A4` (the base remains available), reads `U8[FFFF2150+0x725] = U8[FFFF2875]` at `0x968AE`, and writes that byte to `U8[FFFFA378+0xE9A] = U8[FFFFAD12]` in the `rts` delay slot at `0x968B4`.

This corrects the older sentence in WO65052 that attributes both copy-out destinations to `FFFF84BA`. The first copy at `0x968AA` is from `FFFF84BA`; the second copy at `0x968B4` is from `FFFF2875`. WO65052 is a closed historical worker report and is not edited here. No downstream reader or actuator effect for `FFFFAD12` is established by this checkpoint.

## 5. Functional boundary and definition disposition

- **Established:** `0x0EA4C` is an 8-entry UBYTE lookup driven by a VSS-related caller/query path and its result feeds two separate fixed-point UWORD accumulators.
- **Established:** the accumulators are combined, bounded and staged through `FFFF3494` to the internal state byte `FFFF2875`; a separate routine copies this state byte to `FFFFAD12`.
- **Not established:** road-speed threshold or limiter function, engine RPM cut, fuel cut, injector suppression, or any terminal physical actuator.
- **Definition disposition:** keep `0x0EA4C` data cells raw; retain the physical VSS axis promoted in V15. No data-cell scaling, speed-limiter title or category promotion is justified.
- **No false merge:** the `0x0EA4C` path (`FFFF2758`, accumulators `FFFF2A66/2A6A`, output `FFFF2875`) is distinct from the `0x0EA54` path (`FFFF2759`, accumulators `FFFF2A68/2A6C`, output `FFFF2876`) documented in V17. Their similar helper arithmetic is not enough to assume identical semantics or control purpose.

## Pinned evidence and no-repeat inputs

- Target listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`; extracted from `EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip` (blob `d07ae7727a23b6781cfcae7babcbd448f8429d20`) and independently hash-matched.
- WO90167 / `0x0EA4C`: `CONTROL/WO90167.md` (blob `f8ddca2db32ba0d65885fe0cd061793b4ca83a23`); target store `FFFF2758` and first reader `sub_96258`.
- WO90168 / `0x0EA54`: `CONTROL/WO90168.md` (blob `b22278074b8bdec85bef3e2e5af615d1592b40e6`); separate adjacent root and result `FFFF2759`.
- WO65488 / prior `h'608/h'609` arithmetic: `CONTROL/WO65488.md` (blob `6d496a18cc2d3965338f2237dfd9e80ec35c1278`); this report corrects the base-plus-offset arithmetic for the two specific table result accesses.
- WO65052 / `sub_9689E` prior copy-out attribution: `CONTROL/WO65052.md` (blob `80d4a0fdfa11bc98e26e09a284ab1dc9aa1aa27b`); correction above is based on direct listing operands.
- Function-call summary: `EVIDENCE/WO65120_function_call_summary.tsv` (blob `1bd318b15fa540ed5b629723c7f4618517db302f`); `sub_70620 -> sub_968B6` and `sub_7432C -> sub_9689E`.
- V15 axis evidence: `EVIDENCE/EL19A_V15_AXIS_AND_TEMP_COMPLETION_V1.md`; V15 XML remains unchanged.

## Disposition

No calibration XML, ROM, A2L, LST, global RAM xref, Findings index, or other work order was modified. WO90228 remains **IN_PROGRESS**. The paired 0x0EA4C/0x0EA54 result chains are now bounded through internal correction-state and record-copy paths, but no physical vehicle-speed limiter endpoint is proven and the 43-root vector cohort remains incomplete.
