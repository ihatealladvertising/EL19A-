# WO90235 — C756/C956 +0x604 Post-Processing Sink Closure

**Date:** 2026-12-08  
**Work order:** CONTROL/WO90235.md — IN_PROGRESS  
**Parent:** WO90234 — Knock Slice and UWORD correction-surface dependency closure  
**Target ROM:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB  
**Target SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Pinned annotated LST:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst  
**Pinned LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Definition baseline:** V17 validated working XML. This is a record-only trace; no XML changes.

---

## 1. Scope and Objective

Trace the C756/C956 correction branch downstream from the +0x604/+0x5EE/+0x5F0 branch point (established in WO90234 V10/V9) to determine whether any path reaches a consequential engine-control command or output. The upstream chain is:

- 0x0C756 / 0x0C956 → +0x51C / +0x51E → blend/select +0x516 → +0x524 / +0x526 → +0x604 / +0x606 → +0xA2C → +0x5EE / +0x5F0 (V10 §3)

This trace follows only the downstream consumers of +0x5EE and +0x5F0 identified in V10, and their subsequent state paths.

---

## 2. +0x5EE Direct Consumers (V10 §3.2 confirmed)

Four target-base reads of FFFF1054+0x5EE were verified in the pinned listing:

| Consumer | PC | Action | Outputs |
|----------|-----|--------|---------|
| sub_660F2 | 0x66180 | reads +0x5EE → sub_22494/sub_21BE4 arithmetic | writes +0x4A6 |
| sub_661B0 | 0x661C6 | reads +0x5EE → computes +0x4A8 = +0x4A6 × 128; +0x4AC = sign(+0x5EE) ? 0x0F : 0xF0 | writes +0x4A8, +0x4AC |
| loc_66BB8 | 0x66BDC/0x66BDE | gated select between +0x5EE and +0x5E6 | writes FFFF1D12+0x5E, FFFF1054+0x5E8 |
| sub_C0608 (loc_C0608) | 0xC0632 | gated compare +0x5EE vs FFFF2150+0x30E; compare FFFF1054+0x5EC vs FFFF1D12+0x5E | updates GBR-relative qualification bits (+0x7B, +0x8B, +0x7B/+0x8B via AND/OR) |

---

## 3. +0x5EE → +0x4A8/+0x4AC → sub_6664A (the primary numeric state path)

### 3.1 sub_660F2 (0x660F2–0x661AE)

- GBR = FFFF1054
- Reads byte +0x4AC and +0x4E0; if equal, reads +0x4A6 and calls sub_22494 with R4=+0x4A6, R2=+0x4B8; result → +0x4A6
- If not equal, reads +0x4B8, adds to +0x4A6 via sub_22494, clamps to U32 max, stores to +0x4A6
- Also reads ROM 0xCD56, 0xE2C9, 0xFEC0, calls sub_22D68 with query +0x384, helper sub_21BE4, bounds check against 0xA
- Writes final +0x4A6 at 0x661A0
- Calls sub_22494 and sub_21BE4 on +0x5EE → writes bounded result to +0x4A6 (0x66180 entry)

### 3.2 sub_661B0 (0x661B0–0x661D4)

- GBR = FFFF1054
- Reads UWORD +0x5EE at 0x661B4, sign-extends and shifts left 8 (×256) → U32
- Writes U32 to +0x4A8 at 0x661C2
- Reads +0x5EE again at 0x661C6, tests sign (cmp/pz)
  - Negative: writes byte 0xF0 to +0x4AC
  - Non-negative: writes byte 0x0F to +0x4AC
- Result: +0x4A8 = sign-extended(+0x5EE) × 256; +0x4AC = sign flag byte

### 3.3 sub_6664A (0x6664A–0x668CE) — main downstream processor of +0x4A8/+0x4AC

**Entry gate:** FFFF1D99+0x54 bit 7 must be set (0x6665C–0x66662). If clear, exits to loc_66A84.

**Base:** R11 = FFFF1054 (GBR base)

**Inputs read:**
- U32 +0x4A8 (0x6666C)
- UWORD +0x230 (0x66670)
- U32 +0x317 (0x6667A)
- Byte +0x4AC (0x666DC)

**Computation flow:**

1. **+0x4C0 path (0x6669A–0x666DA):**
   - U32 +0x4A8 × UWORD +0x230 (mul.l, macl → r4)
   - U32 +0x317 × byte +0x4AC (mul.l, macl → r7)
   - Combine with sign handling: if +0x4AC negative (exts.b), calls sub_22180 with negated; else sub_220C0
   - Result → U32 +0x4C0 (0x666AC/0x666D4/0x666DA)

2. **Byte +0x704 = +0x4AC (copy) at 0x666E2**

3. **+0x4B0 / +0x22E path (0x666E4–0x66712):**
   - Reads U32 +0x4B0 and UWORD +0x22E
   - mul.l → macl (r7)
   - Reads UWORD +0x316, multiplies with +0x4B0 >> 16
   - Combines with previous, sign-handling via sub_22180/sub_220C0
   - Result → U32 +0x4C4 (0x6676C/0x66772)

4. **+0x4D4 path (0x6678A–0x667DC):**
   - Reads current U32 +0x4C0
   - If r14 byte (from +0x704 processing) == 0xF0, adds r7 (from +0x4C4 calc) to +0x4C0, stores → +0x4D4
   - Bounds check: if +0x7 < +0x4D4 (unsigned), caps to 0xFFFFFFFF
   - Else if +0x4C0 == +0x4D4, sets +0x709 = 0xF0
   - Else if +0x7 > +0x4C0, subtracts → +0x4D4, sets +0x709 = 0xF0
   - Else subtracts with negate → +0x4D4

5. **+0x4B4 / +0x22C path (0x667DC–0x6683E):**
   - Reads U32 +0x4B4, UWORD +0x22C, UWORD +0x315
   - mul.l chain → macl
   - Sign handling via sub_22180/sub_220C0
   - Result → U32 +0x4C8 (0x66842)

6. **Byte +0x4AE / +0x706 processing (0x66844–0x668CE):**
   - Reads byte +0x4AE, compares with r14 (from +0x704)
   - If equal, sets +0x706 = 0xF0
   - Else sets +0x706 = 0x0F (via AND/OR with 0xF7/0x08)

**Outputs written by sub_6664A (all base FFFF1054):**
| Offset | Name | Type | Description |
|--------|------|------|-------------|
| +0x4C0 | — | U32 | Primary accumulator from +0x4A8×+0x230 + +0x317×+0x4AC |
| +0x4C4 | — | U32 | Secondary accumulator from +0x4B0×+0x22E + +0x316×(+0x4B0>>16) |
| +0x4D4 | — | U32 | Bounded combination of +0x4C0 and +0x4C4 with saturation |
| +0x4B4 | — | U32 | Tertiary accumulator (input, also updated) |
| +0x4C8 | — | U32 | Fourth accumulator from +0x4B4×+0x22C + +0x315×byte |
| +0x704 | — | UBYTE | Copy of +0x4AC sign flag |
| +0x705 | — | UBYTE | Comparison result of +0x4AE vs +0x704 |
| +0x706 | — | UBYTE | Comparison result of byte +0x4AE vs +0x704 (0xF0/0x0F) |
| +0x709 | — | UBYTE | Status flag from +0x4D4 bounding logic |
| +0x70A | — | UBYTE | Status flag from +0x4D8 bounding logic |

---

## 4. +0x5EE → Status/Qualification Paths (separate from numeric path)

### 4.1 loc_66BB8 (0x66BB8–0x66BF2)

- Gated by FFFF1D99+0x54 bit 7 (same gate as sub_6664A)
- If FFFF1D99+0x54 bit 7 set:
  - Reads +0x5EE, compares with +0x5E6, selects smaller
  - Reads +0x30E from FFFF1D12, compares with FFFF1054+0x5EC, compares FFFF1D12+0x5E
  - Writes selected to FFFF1D12+0x5E (0x66BEC) and FFFF1054+0x5E8 (0x66BF2 RTS delay slot)
- If FFFF1D99+0x54 bit 7 clear or FFFF1F9A+0xBA gate: alternate path reads +0x5E6, compares with +0x5EE, selects smaller → same outputs
- This is a gated correction blend between +0x5EE and +0x5E6 into two state slots

### 4.2 sub_C0608 / loc_C0608 (0xC0608–0xC06CE) — GBR qualification state

- GBR = FFFF1000 (different base than FFFF1054 paths)
- Gate: FFFF1D99+0x40 bit 4, FFFF861A+5 bit 7, FFFF861A+5 bit 1
- Reads +0x5EE (0xC0632), compares with FFFF2150+0x30E
- Reads +0x5EC (0xC0642), compares with FFFF1D12+0x5E (from loc_66BB8)
- If both comparisons pass (unsigned >=):
  - Reads FFFF860B, tests bit 3
  - If set: tests FFFF3628+0xB bit 6; if set, clears GBR+0x8B bit 6; else sets GBR+0x7B bit 3
  - If clear: clears GBR+0x7B bit 3
  - Tests FFFF861A+5 bit 7 and bit 3 for GBR+0x8B bit 7 and GBR+0x7B bit 7 updates
- These are internal qualification/status flag updates, not physical outputs

---

## 5. +0x5F0 Bounded Negative (V10 §3.4 confirmed)

Exact h'5F0 displacement search in pinned LST: only access resolving to FFFF1054+0x5F0 is the store at 0x67460. Other code hits resolve against FFFF2150 base (e.g., 0x8F014 → FFFF2150+0x5F0 = FFFF2740). **No direct later reader of target FFFF1054+0x5F0 found in fixed-displacement pass.** This is a bounded direct-reference negative; computed pointers, alternate bases, and runtime record iteration are not globally excluded.

---

## 6. Downstream Consumers of sub_6664A Outputs (bounded search)

The following RAM fields written by sub_6664A were searched for direct readers in the pinned listing:

| Field | Effective address | Direct reader found? |
|-------|-------------------|---------------------|
| +0x4C0 | FFFF1054+0x4C0 | No (allocation only) |
| +0x4C4 | FFFF1054+0x4C4 | No (allocation only) |
| +0x4D4 | FFFF1054+0x4D4 | No (allocation only) |
| +0x4B4 | FFFF1054+0x4B4 | Read by sub_6664A itself (input) |
| +0x4C8 | FFFF1054+0x4C8 | No (allocation only) |
| +0x704 | FFFF1054+0x704 | Read by sub_6664A itself |
| +0x705 | FFFF1054+0x705 | No (allocation only) |
| +0x706 | FFFF1054+0x706 | No (allocation only) |
| +0x709 | FFFF1054+0x709 | No (allocation only) |
| +0x70A | FFFF1054+0x70A | No (allocation only) |
| FFFF1D12+0x5E | FFFF1D12+0x5E | No direct reader in exact-offset sweep |
| FFFF1054+0x5E8 | FFFF1054+0x5E8 | No direct reader in exact-offset sweep |
| GBR+0x7B | GBR+0x7B | Read by sub_C0608 (writer), no other direct reader found |
| GBR+0x8B | GBR+0x8B | Read by sub_C0608 (writer), no other direct reader found |

All are bounded direct-reference negatives; no global absence claims.

---

## 7. ROM Sources Contributing to This Branch (from upstream + sink-side trace)

| ROM address | Role | Access form | Classification |
|-------------|------|-------------|----------------|
| 0x0C756 | C756 map data | direct lookup (sub_230E8) | variant-specific (differs in EL13A) |
| 0x0C956 | C956 map data | direct lookup (sub_230E8) | variant-specific |
| 0x0CD56 | CD56 map data | direct lookup (sub_22D68) in sub_660F2 | shared (signed-offset-binary per WO90231) |
| 0x0E2C9 | constant | immediate/load in sub_660F2 | constant |
| 0x0FEC0 | constant | immediate/load in sub_660F2 | constant |
| 0x22494 | helper | jsr | shared helper |
| 0x21BE4 | helper | jsr | shared helper |
| 0x22D68 | helper | jsr | shared helper |
| 0x22180 | helper | jsr | shared helper |
| 0x220C0 | helper | jsr | shared helper |
| 0x0316 | constant | immediate/load in sub_6664A | constant |
| 0x0315 | constant | immediate/load in sub_6664A | constant |
| 0x0230 | vector/table | indexed in sub_6664A | shared |
| 0x022E | vector/table | indexed in sub_6664A | shared |
| 0x022C | vector/table | indexed in sub_6664A | shared |
| 0x0317 | vector/table | indexed in sub_6664A | shared |

**Classification basis:** Only after the sink-to-source graph was established. Variant-specific = appears in EL13A diff (0x0C0D6 sister surface implies C756/C956 family may differ). Shared = same address/geometry across SH7058 ROMs. Constant = immediate value or ROM constant table.

---

## 8. Disposition and Stop Boundary

**Trace complete for this bounded branch.** The C756/C956 +0x604 post-processing chain:

1. Splits at +0xA2C → +0x5EE (active) and +0x5F0 (bounded writer-only)
2. +0x5EE feeds four distinct consumers:
   - **Numeric state path:** sub_660F2 → +0x4A6 → sub_661B0 → +0x4A8/+0x4AC → sub_6664A → +0x4C0/+0x4C4/+0x4D4/+0x4B4/+0x4C8 + status bytes
   - **Correction blend path:** loc_66BB8 → FFFF1D12+0x5E / FFFF1054+0x5E8
   - **Qualification path:** sub_C0608 → GBR+0x7B / GBR+0x8B flag updates
3. All downstream state fields (+0x4C0, +0x4C4, +0x4D4, +0x4C8, +0x5E, +0x5E8, GBR flags) have **no verified direct physical consumer** (spark command, VTC actuator, throttle command, knock retard output, fuel pulse, MMIO write, or DTC trigger) in the pinned listing exact-displacement sweeps.
4. No engineering units, physical quantities, or actuator endpoints are established for any field in this chain.

**Unresolved stops (exact, bounded):**
- Direct readers of +0x4C0, +0x4C4, +0x4D4, +0x4C8, +0x5E8, FFFF1D12+0x5E, GBR+0x7B, GBR+0x8B
- +0x5F0 direct consumer (bounded negative)
- Computed-pointer, callback, DMA, and alternate-base accesses not exhaustively surveyed

**No XML, ROM, LST, A2L, manifest, Findings, or tooling changes.** V17 remains the validated working XML baseline. WO90235 closes this bounded branch only; WO90234 remains IN_PROGRESS for other branches.

---

## 9. Deliverables Published

- `EVIDENCE/EL19A_WO90235_PLUS604_POSTPROCESS_SINK_TO_SOURCE_V1.md` (this report)
- `EVIDENCE/EL19A_WO90235_PLUS604_POSTPROCESS_PATH_MATRIX_V1.tsv` (path matrix)
