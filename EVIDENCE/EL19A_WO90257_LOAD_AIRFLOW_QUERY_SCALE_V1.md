# WO90257 — FFFF8494 / FFFF84A0 load and airflow query scale closure

**Status:** CLOSED — BOUNDED COMPLETE (RECORD_ONLY)
**Owner:** local-worker-wo90257-2026-12-09
**Parent:** WO90232
**Target:** `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**Pinned LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## 1. Method

Pinned annotated listing only. Reused V18/sub_20DCE mirror facts. No XML/A2L/ROM/LST/finding/tool changes. No physical-unit labels unless target arithmetic proves them.

## 2. Rolling update at sub_20DCE (verified)

At `0x20E1E`–`0x20E34`, `r14 = 0xFFFF8494`:

```
0x20E24  mov.w  @r14, r0        ; r0 = U16[FFFF8494] (old)
0x20E26  r2 = r14               ; r2 = FFFF8494
0x20E28  r1 = r14               ; r1 = FFFF8494
0x20E2A  r1 += 6                ; r1 = FFFF849A
0x20E2C  mov.w  r0, @(4,r14)    ; U16[FFFF8498] = old U16[FFFF8494]  (prior saved)
0x20E2E  r2 += 0x10             ; r2 = FFFF84A4
0x20E30  mov.w  @(2,r14), r0    ; r0 = U16[FFFF8496]
0x20E32  r9 = sub_21F3C          ; copy_longwords_by_size
0x20E34  mov.w  r0, @r14        ; U16[FFFF8494] = U16[FFFF8496]
```

Plus `sub_2245C` called with `r1 = FFFF849A`, `r2 = FFFF84A4`, `r0 = 10`: copies 10 bytes `FFFF84A4..FFFF84AD` → `FFFF849A..FFFF84A3`. Direction and count verified. Prior value preserved at `FFFF8498`.

## 3. FFFF8496 writer (corrected function identity)

The WO's "sub_292B2" premise is inaccurate: `0x292B2` is an address *inside* `sub_28C36`, not a function. The actual writer function is `sub_28C36`; the final store is at `0x29302`:

```
0x292FA  mov     r6, r2          ; r2 = clamped candidate
0x292FC  mov.w   word_293EC, r6  ; r6 = 0xFFFF8496 (base)
0x29302  mov.w   r2, @r6         ; U16[FFFF8496] = r2
```

r2 at that point is the result of a clamp (`cmp/hi r4, r2` at `0x292F2`; `bf/s` selects r4 when r4 ≤ r2, else r2), where r4 = 0xFFFF. The computation feeding r2 includes a `mul.l` of `U16[FFFF182C+0x1C]` × `extu.b(r6)` (from `0x29286`–`0x29290`), a fixed-point extraction (`shlr8`/`swap.w`/`xtrct`/`shar`), saturation to 0xFFFF, and a `shll2`/compare path that also stores derived values to `FFFF84A4` (`0x292BC`: `mov.w r0, @(8,r6)` with r6=FFFF84A4) and to `FFFF180C`/`FFFF181C` words. `FFFF84A4` is written as part of the same computation (not a separate source). Physical units for the FFFF8496 result are not established by this trace (no proven airflow/mass/percent conversion); keep raw.

## 4. PID-10 computation at 0xB918E (verified)

At `0xB918E`–`0xB91B0`, base `r3 = 0xFFFF84A4`:

```
0xB918E  mov.w  word_B91FC, r3   ; r3 = FFFF84A4
0xB9194  mov.w  @(4,r3), r0      ; r0 = U16[FFFF84A8]
0xB9196  mov.b  @r1, r6          ; r6 = U8[0x00008438] (ROM const)
0xB9198  extu.w r0, r5           ; r5 = U16[FFFF84A8]
0xB919C  extu.b r6, r2           ; r2 = U8[0x8438]
0xB919E  mul.l  r5, r2           ; 32-bit product
0xB91A8  sts    macl, r2
0xB91AC  shlr16 r4              ; r4 = high word of product (r4 from shlr16 of r2's high)
0xB91AE  mov.b  r4, @(r0,r14)    ; store high byte to output buffer
```

Effective formula: output byte = `(U16[FFFF84A8] * U8[0x8438]) >> 16` (high word), then low byte stored. `FFFF84A8` is a U16 load/airflow-related value scaled by ROM constant `U8[0x8438]`; exact physical units not established here.

## 5. PID-04 calculation at 0x75C3A (verified)

At `0x75C3A`–`0x75C44`:

```
0x75C3A  mov.w  word_75CCC, r5   ; r5 = FFFF8494
0x75C3C  extu.w r0, r0           ; r0 = result of prior 0x0F406 lookup (query)
0x75C3E  mov.l  off_75D9C, r4    ; r4 = sub_21BE4 (32/16 divide)
0x75C40  mov.w  @r5, r2          ; r2 = U16[FFFF8494]
0x75C42  extu.w r2, r1
0x75C44  shll8  r1               ; r1 = U16[FFFF8494] << 8
0x75C44  jsr    @r4              ; sub_21BE4: r0 = r1 / r0 (32/16)
```

So PID-04 = `(U16[FFFF8494] << 8) / U8_result(0x0F406 lookup on U8[FFFF8588])`. The query to `0x1033C` (V15 context) uses `U8[FFFF85A9] << 8` with `U16[FFFF8494]` as axis. Physical units not promoted.

## 6. FFFF84A0

Literal/code references to `FFFF84A0`: 0 code lines (only `.res.b` definition). No direct reader located in the pinned listing by symbol/literal search. Any access would be via base+displacement from an unresolved base; not established here. The WO's "FFFF84A0 as separate query source for 0x0AC62/0x0ACE2" is not verified by direct reference; `0x0AC62`/`0x0ACE2` (viewed) are unrelated loop/index code, not proven FFFF84A0 consumers. Marked unresolved.

## 7. Addressing-form counts (target-specific)

| Cell | Literal refs | Direct store writers found | Notes |
|---|---:|---:|---|
| FFFF8496 | 4 (as base load) | 1 (0x29302 in sub_28C36) | clamped value; raw |
| FFFF84A4 | several | written at 0x292BC (same computation) | derived, not independent source |
| FFFF84A8 | 0 direct | 0 (read by PID-10 at 0xB9194) | consumed, not written here |
| FFFF8494 | rolling update | updated by sub_20DCE (0x20E34) from FFFF8496 | prior saved to FFFF8498 |
| FFFF84A0 | 0 | 0 | unresolved |

## 8. Stop boundary

- No XML/A2L/ROM/LST/finding/tool changes.
- No physical-unit claims (mg/stk, ms, percent) for FFFF8494/FFFF8496/FFFF84A8/FFFF84A0.
- FFFF84A0 consumer claim not verified; left unresolved.
- sub_292B2 premise corrected to sub_28C36.

## 9. Deliverables

- `EVIDENCE/EL19A_WO90257_LOAD_AIRFLOW_QUERY_SCALE_V1.md`
- `EVIDENCE/EL19A_WO90257_LOAD_AIRFLOW_SCALE_MATRIX_V1.tsv`

*Generated by local-worker-wo90257-2026-12-09. RECORD_ONLY.*
"