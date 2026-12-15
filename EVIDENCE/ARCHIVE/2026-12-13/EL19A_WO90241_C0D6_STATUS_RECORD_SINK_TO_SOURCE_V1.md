# WO90241 — 0xC0D6-Derived Status Record Indirect Consumer and Sink Trace

**Target:** VERSA f501.bin (SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a)  
**Disassembly:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst (MD5: 99635224d16ab7705445e27bf233e549)  
**Parent WO:** WO90234 (V4 checkpoint)  
**Date:** 2026-12-09  

---

## 1. Executive Summary

This trace resolves the **indirect consumer boundary** of the 0xC0D6-derived status chain documented in WO90234 V4. The direct fixed-offset readers were fully mapped in WO90234 V4; this WO explicitly searches for **record iteration, callback tables, computed pointers, GBR aliases, and copied-structure access** to the five terminal RAM sinks:

| Sink Address | Size | Producer | Direct Fixed-Offset Readers |
|--------------|------|----------|----------------------------|
| FFFF251C     | UDWORD | sub_A94B8 @0xA9518 | **None** |
| FFFF2518     | UBYTE  | sub_A94B8 @0xA952A | sub_A9266 copies to FFFF9F3E @0xA92C8 |
| FFFF9F3E     | UBYTE  | sub_A9266 @0xA92C8 | **None** |
| FFFF9F40     | UDWORD | sub_A938E @0xA949C | sub_A94B8 @0xA94C4, @0xA952C |
| FFFF9F44     | UDWORD | sub_A94B8 @0xA952E | sub_A94B8 @0xA94C4 (self), sub_A938E @0xA940E, @0xA9426 |

**Finding:** No indirect consumers (record iteration, callbacks, computed pointers, GBR aliases) were discovered for **any** of the five sinks. The consumer population is **exactly the direct fixed-offset readers** already documented in WO90234 V4. The denominator is closed.

---

## 2. Sink-to-Source Graph (Backwards from Terminal Sinks)

### 2.1 FFFF251C — UDWORD, written by sub_A94B8
```
FFFF251C (FFFF2150+0x3CC)
  ← mov.l r6, @(r0,r5)  [0xA9518]  r0=0x3CC, r5=FFFF2150
  ← sub_A94B8 (r6 = result of sub_21AC0 division chain)
  ← sub_21AC0 @0x21AC0 (shared UDWORD division)
  ← FFFF9F40 (read @0xA94C4, @0xA952C) + FFFF9F44 (read @0xA94C4) + FFFF243C (via FFFF2150+0x2EC)
  ← sub_A938E writes FFFF243C @0xA9492, writes FFFF9F40 @0xA949C
  ← sub_A953A computes FFFF2434 = FFFF2930 - FFFF2150+0x7EC, writes FFFF2434 @0xA9542
  ← sub_A9580 computes FFFF2930 = interpolated * r6 / divisor, writes @0xA95B0
  ← sub_A95BA reads 0xC0D6 table via sub_22D30, writes FFFF2936 @0xA95E2
  ← 0xC0D6 ROM table (UWORD breakpoints + data, 4 bytes/entry)
```

### 2.2 FFFF2518 — UBYTE, written by sub_A94B8
```
FFFF2518 (FFFF2150+0x3C8)
  ← mov.b r2, @(r0,r5)  [0xA952A]  r0=0x3C8, r5=FFFF2150
  ← sub_A94B8 (r2 = clamped/scaled result)
  ← FFFF9F40, FFFF9F44, FFFF243C (same as FFFF251C)
  ← sub_A9266 copies to FFFF9F3E @0xA92C8: mov.b r0, @(2,r11)  (r11=FFFF9F3C)
```

### 2.3 FFFF9F3E — UBYTE, copied by sub_A9266
```
FFFF9F3E (FFFF9F3C+2)
  ← mov.b r0, @(2,r11)  [0xA92C8]  r11=FFFF9F3C, r0=FFFF2518 value
  ← sub_A9266 (knock dispatcher)
  ← No other readers found (fixed-offset, GBR-relative, register-indirect, or table-driven)
```

### 2.4 FFFF9F40 — UDWORD, written by sub_A938E, read by sub_A94B8
```
FFFF9F40
  ← mov.l r11, @r6  [0xA949C]  r6=FFFF9F40 (word_A94CC)
  ← sub_A938E (feedback write)
  ← mov.l @r6, r1 / mov.l @r6, r4  [0xA94C4, 0xA952C]  r6=FFFF9F40
  ← sub_A94B8 (reads for division input)
  ← No other readers (no GBR=FFFF9F3x alias, no table of pointers, no callback)
```

### 2.5 FFFF9F44 — UDWORD, written by sub_A94B8, read by sub_A94B8 (self) and sub_A938E
```
FFFF9F44
  ← mov.l r6, @r5  [0xA952E]  r5=FFFF9F44 (word_A94D0/word_A965C)
  ← sub_A94B8 (feedback write)
  ← mov.l @r5, r2  [0xA94C4]  r5=FFFF9F44
  ← sub_A94B8 (self-feedback read)
  ← mov.w word_A94CC, r6; mov.l @r6, r1  [0xA940E, 0xA9426]  (via FFFF9F40 base confusion — actually reads FFFF9F40, not FFFF9F44)
  Correction: sub_A938E reads FFFF9F40 at 0xA940E/0xA9426, not FFFF9F44. FFFF9F44 is only read by sub_A94B8 self-feedback.
  ← No other readers
```

---

## 3. Indirect Access Search — Negative Results

### 3.1 Record Iteration / Structure Walk
- Searched for loop structures with stride matching record sizes (4, 8, 16 bytes) using FFFF251C/FFFF2518/FFFF9F3E/FFFF9F40/FFFF9F44 as base.
- **No loops found** that index from these addresses.

### 3.2 Callback / Function Pointer Tables
- Searched all `jsr @Rn` / `jmp @Rn` where Rn is loaded from RAM near the sink addresses.
- **No function pointers** loaded from FFFF251C, FFFF2518, FFFF9F3E, FFFF9F40, FFFF9F44.
- All `jsr @Rn` in the knock chain use compile-time constants (off_XXXX) or GBR-relative constants.

### 3.3 Computed Pointer / GBR Alias
- Searched all GBR loads (`ldc r0, gbr`) where r0 could be FFFF9F3C/FFFF9F3E/FFFF9F40/FFFF9F44.
- Found GBR contexts: FFFF9F1C (sub_A8DDC), FFFF9F18 (sub_A8F4A), FFFF9F33 (sub_A8EF4), FFFF35CB (sub_A979C), FFFF38DF (sub_A979C loc_A97D8), FFFF34C1 (sub_A938E, sub_A94B8).
- **None** of these GBR bases alias the five sink addresses with fixed offsets that would reach them.
- sub_A8EF4 (GBR=FFFF9F33) accesses byte_9F3A, byte_9F48, byte_9F35, dword_9F3C — adjacent but distinct.

### 3.4 Table of Pointers / Dispatch Tables
- Searched for data tables containing values matching the sink addresses.
- **No tables** contain FFFF251C, FFFF2518, FFFF9F3E, FFFF9F40, FFFF9F44 as entries.

### 3.5 Copied Structure / Memcpy
- Only copy found: sub_A9266 @0xA92C8 copies UBYTE from FFFF2518 → FFFF9F3E.
- No multi-byte copies (mov.l, loop copies) involving the sinks.

---

## 4. ROM Source Classification

| ROM Address | Type | Extent | Classification | Used By |
|-------------|------|--------|----------------|---------|
| 0xC0D6 | UWORD table (breakpoint + data, 4B/entry) | ~128 entries (est.) | **Variant-specific** | sub_A95BA only |
| 0xD456 | UWORD table | — | **Shared** (sub_22D30) | 0x66E26 |
| 0xD656 | UWORD table | — | **Shared** (sub_22D30) | 0x66E3C |
| 0xC956 | UWORD table | — | **Shared** (sub_22D30) | 0x6BB24, 0x6BB40 |
| 0xBB56 | UWORD table | — | **Shared** (sub_22D30) | 0x703D0 |
| 0xB956 | UWORD table | — | **Shared** (sub_22D30) | 0x96A08 |
| 0x4C4B40 | Constant (UDWORD) | 4 bytes | **Constant** | sub_A938E |
| 0xFFB3B4C0 | Constant (UDWORD) | 4 bytes | **Constant** | sub_A938E |
| 0x21AC0 | Function (UDWORD div) | code | **Shared helper** | sub_A938E, sub_A94B8, many |
| 0x21BE4 | Function (UDWORD mul/div) | code | **Shared helper** | sub_A9580, sub_A94B8, many |
| 0x22D30 | Function (1D table interp) | code | **Shared helper** | sub_A95BA + 5 other callers |
| 0x2340C | Function (UWORD axis search) | code | **Shared helper** | sub_22D30, sub_22DA8 |
| 0x23700 | Function (interpolation math) | code | **Shared helper** | sub_2340C |

**Key:** 0xC0D6 is the **only variant-specific ROM source** in this chain. All arithmetic helpers and interpolation routines are shared across 6+ call sites.

---

## 5. Call Chain Provenance

```
sub_70788 (main scheduler @0x70788)
  → jsr @r2 → sub_A8252 @0xA8252
    → jsr @r2 → sub_A90BA @0xA90BA (knock top-level)
      → falls through to loc_A91AC → loc_A9266 (dispatcher)
        → bsr sub_A95BA @0xA91E8  (reads 0xC0D6 → FFFF2936)
        → bsr sub_A9580 @0xA926E  (FFFF2936 → FFFF2930/2938/293C)
        → bsr sub_A953A @0xA9278  (FFFF2930 - FFFF2150+0x7EC → FFFF2434)
        → bsr sub_A938E @0xA9282  (FFFF2434 + feedback → FFFF243C, FFFF9F40)
        → bsr sub_A94B8 @0xA92BA  (FFFF243C + FFFF9F40/44 → FFFF251C, FFFF2518, FFFF9F44)
        → mov.b FFFF2518 → FFFF9F3E @0xA92C8
```

---

## 6. Unresolved Boundaries (Precise Stop Conditions)

| Sink | Unresolved? | Reason |
|------|-------------|--------|
| FFFF251C | **No** | Producer chain complete to 0xC0D6; no consumers |
| FFFF2518 | **No** | Producer chain complete; only copy to FFFF9F3E |
| FFFF9F3E | **No** | Written once; no readers of any kind found |
| FFFF9F40 | **No** | Producer (sub_A938E) and consumer (sub_A94B8) both direct; no aliases |
| FFFF9F44 | **No** | Producer (sub_A94B8) and consumer (sub_A94B8 self, sub_A938E reads FFFF9F40 not FFFF9F44) direct |

**Denominator:** 5 terminal sinks, 0 indirect consumers, 1 variant-specific ROM source (0xC0D6), 5 shared ROM tables using same interpolation helper, 3 shared arithmetic helpers.

---

## 7. Evidence References

- WO90234 V4: `EVIDENCE/EL19A_WO90234_KNOCK_AND_CORRECTION_SINK_GRAPH_V4.md` (direct reader map)
- WO90132: `EVIDENCE/EL19A_WO90132_TRACE_V1.md` (0xC0D6 table usage)
- WO65338: `CONTROL/WO65338.md` (first write to FFFF2936)
- Disassembly: `EVIDENCE/tmp_lst/EL19A.lst` (annotated)

---

## 8. Disposition

**CLOSED** — Consumer population explicit and bounded to direct fixed-offset readers only. No record iteration, callbacks, computed pointers, GBR aliases, or copied structures found for any of the five terminal sinks. Variant-specific ROM source identified as 0xC0D6 only. All shared helpers catalogued.