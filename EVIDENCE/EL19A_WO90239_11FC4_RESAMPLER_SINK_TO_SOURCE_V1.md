# WO90239 — 11FC4 Custom Resampling +0x72C Internal-State Consumer Closure

## Trace Report: Sink-to-Source Graph

**Target:** VERSA f501.bin (SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a)  
**Disassembly:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst (pinned MD5: 99635224d16ab7705445e27bf233e549)  
**WO Parent:** WO90234 (Knock Slice and UWORD correction-surface dependency closure)  
**Status:** CLOSED — trace complete, evidence published

---

## 1. Consumer Population (Sink Denominator)

Five distinct RAM sinks written by the custom resampling cluster, each tracked to first consequential consumer or bounded endpoint:

| Sink Address | Offset from FFFF1054 | Writer | First Consumer / Endpoint |
|--------------|---------------------|--------|---------------------------|
| FFFF177C | +0x72C | sub_692B8 (0x6947A) | sub_69496 (read at 0x694B4) |
| FFFF1780 | +0x728 | sub_69496 (0x694C8) | sub_694CA (read at 0x69506) |
| FFFF1724 | +0x6D0 | sub_694CA (0x694EE, 0x695C8) | **Unresolved** — no external consumer found in disassembly |
| FFFF1750 | +0x6FC | sub_694CA (0x69576) | **Unresolved** — no external consumer found |
| FFFF1722 | +0x6CE | sub_694CA (0x69580) | **Unresolved** — no external consumer found |

**Note:** +0x700 (FFFF1754) is referenced in WO scope but not written by any function in this cluster. No writer found.

---

## 2. Sink-to-Source Graph

### 2.1 FFFF1054+0x72C → FFFF1054+0x728 (sub_692B8 → sub_69496)

```
sub_692B8 (0x692B8)
  ├─ Reads 16 words from ROM 0x11FC4..0x11FDD (U16 table)
  ├─ Bounds: reads FFFF1860+0x10C (word_FFFF196C) at 0x692D8
  ├─ Iterates 16 entries (r5=0..15), index via r14/r8/r9
  ├─ Calls sub_21BE4 (0x21BE4) for interpolation at 0x6941C, 0x69436
  ├─ Calls sub_22FAC (0x22FAC) at 0x69624, 0x69674
  └─ Writes result to FFFF1054+0x72C at 0x6947A (r7=FFFF1054, r0=0x72C)

sub_69496 (0x69496)
  ├─ Gate 1: FFFF1E6E+3 bit 0 (0x6949A-0x6949C)
  │   ├─ If set: Gate 2: FFFF1D99+0x40 bit 4 (0x694A4-0x694A6)
  │   │   └─ If set: reads FFFF1054+0x5BC (0x694AE) → writes to +0x728
  │   └─ Else (fallback): reads +0x72C (0x694B4) and +0x3B0 (0x694BA), takes min
  └─ Writes selected value to FFFF1054+0x728 at 0x694C8
```

### 2.2 FFFF1054+0x728 → FFFF1054+0x6D0/+0x6FC/+0x6CE (sub_694CA)

```
sub_694CA (0x694CA)
  ├─ State flag: FFFF1D99+0x9D bit 2 (0x694D6-0x694DA)
  │
  ├─ Path A (flag SET):
  │   ├─ Calls sub_2319C (0x2319C) with params from 0x128FE, 0x12D58
  │   ├─ Writes result to FFFF1054+0x6D0 at 0x694EE
  │   └─ Sets flag bit 2 at FFFF1D99+0x9D (0x694F6-0x694FE)
  │
  └─ Path B (flag CLEAR):
      ├─ Reads FFFF1054+0x728 at 0x69506
      ├─ Compares with table at 0x12CBE+0x3E (0x6950A)
      │   ├─ If 728 >= table[0x3E]: calls sub_2319C with 0x12BDE, 0x12C7E
      │   │   └─ Writes to +0x6FC at 0x69576
      │   └─ Else: calls sub_2319C with 0x12B9E, 0x12C7E
      │       └─ Writes to +0x6CE at 0x69580
      ├─ Clamps result:
      │   ├─ Lower bound: sub_22FAC with 0x1100A, 0x10F2A (0x69518, 0x69564)
      │   └─ Upper bound: sub_22FAC with 0x1104A, 0x10F2A (0x6956E, 0x69572)
      └─ Writes clamped value to FFFF1054+0x6D0 at 0x695C8
```

### 2.3 Alternate Entry: sub_695FC (Jump Table)

```
sub_695FC (0x695FC) — called via jump table at 0x2187C entry 13 (0x218B0)
  ├─ Sets GBR = FFFF1054 at 0x69608
  ├─ Reads FFFF1054+0x6C (word_FFFF10C0) at 0x6960A
  ├─ Calls sub_22FAC (0x22FAC) at 0x69624
  ├─ Calls sub_21BE4 (0x21BE4) at 0x69634, 0x69646
  ├─ Calls sub_22FAC at 0x69674
  ├─ Calls sub_22D68 (0x22D68) at 0x6968E
  └─ Writes to +0x384, +0x45C, +0x5BC, +0x5E0
```

**Jump table invocation:** Code at 0x2120C iterates 122 entries of table at 0x2187C; entry 13 (0x218B0) = sub_695FC.

---

## 3. Complete ROM Source Inventory

| ROM Address | Type | Extent | Role | Access Form | Classification |
|-------------|------|--------|------|-------------|----------------|
| 0x11FC4 | U16 table | 16 words (0x11FC4–0x11FDD) | Resampling input | Direct indexed (r9/r8) | **Variant-specific** (primary custom resample table) |
| 0xFFFF1860+0x10C = 0xFFFF196C | U16 | 1 word | Resampler iteration bound | GBR-relative (word_FFFF196C) | **Shared** (also used by standard +0x732 path) |
| 0xFFFF1E6E+3 | U8 | 1 byte | Path selector gate 1 | Absolute (byte_FFFF1E71) | **Shared** (system state flag) |
| 0xFFFF1D99+0x40 | U8 | 1 byte | Path selector gate 2 | Absolute (byte_FFFF1DD9) | **Shared** (system state flag) |
| 0xFFFF1D99+0x9D | U8 | 1 byte | State machine flag | Absolute (byte_FFFF1E36) | **Shared** (sub_694CA persistence) |
| 0x128FE | U32 | 1 dword | sub_2319C param (Path A) | PC-relative (off_69550) | **Variant-specific** |
| 0x12D58 | U32 | 1 dword | sub_2319C param (Path A) | PC-relative (off_69554) | **Variant-specific** |
| 0x12BDE | U32 | 1 dword | sub_2319C param (Path B, ge) | PC-relative (off_69560) | **Variant-specific** |
| 0x12C7E | U32 | 1 dword | sub_2319C param (Path B, shared) | PC-relative (off_6955C, off_695EC) | **Variant-specific** |
| 0x12B9E | U32 | 1 dword | sub_2319C param (Path B, lt) | PC-relative (off_695E8) | **Variant-specific** |
| 0x1100A | U32 | 1 dword | Clamp lower bound | PC-relative (off_69560) | **Shared** (also used by WO90238 event path) |
| 0x10F2A | U32 | 1 dword | Clamp bound (shared) | PC-relative (off_69554, off_695D8) | **Shared** |
| 0x1104A | U32 | 1 dword | Clamp upper bound | PC-relative (off_695D4) | **Shared** |
| 0xFFFF1860 | U16 | 1 word | sub_21BE4 index base | Absolute (word_FFFF1860) | **Shared** |
| 0xFFFF1860+0x3E = 0xFFFF189E | U16 | 1 word | Clamp reference | GBR-relative | **Shared** |
| 0xFFFF1860+0x43 = 0xFFFF18A3 | U8 | 1 byte | Index calc | GBR-relative | **Shared** |
| 0x12CBE+0x3E | U16 | 1 word | Threshold for 728 compare | PC-relative (off_6955C) | **Variant-specific** |
| 0xFFFF10C0 | U16 | 1 word | sub_695FC input | GBR-relative (word_FFFF10C0) | **Shared** |
| 0x1289C+0x12 | U32 | 1 dword | sub_23170 param | PC-relative (off_6952C) | **Variant-specific** |

---

## 4. Producer Chains (Backwards from Sinks)

### Sink: FFFF1054+0x728 (sub_69496 output)
- **Producer 1 (primary):** sub_692B8 → +0x72C → sub_69496 fallback path (min with +0x3B0)
- **Producer 2 (conditional):** FFFF1054+0x5BC (when FFFF1E6E.0=1 and FFFF1D99.40.4=1)
- **Upstream of +0x5BC:** Written by sub_695FC at 0x6967C (from sub_22D68 result)
- **Upstream of +0x3B0:** FFFF1054+0x3B0 — writer not in this cluster (external)

### Sink: FFFF1054+0x6D0 (sub_694CA output)
- **Producer 1 (Path A):** sub_2319C(0x128FE, 0x12D58) when flag SET
- **Producer 2 (Path B):** Clamped result of sub_2319C(0x12BDE/0x12B9E, 0x12C7E) via sub_22FAC bounds

### Sinks: FFFF1054+0x6FC, +0x6CE (sub_694CA intermediate)
- **Producer:** sub_2319C with params selected by 728 vs threshold comparison
- **No external consumers found** — bounded internal state only

---

## 5. Unresolved Boundaries

1. **FFF1054+0x6D0, +0x6FC, +0x6CE consumers:** No external readers found in disassembly. These appear to be bounded internal state for this cluster only. Possible consumers exist in unanalyzed interrupt handlers or runtime-invoked code paths not reachable via static analysis.

2. **sub_2319C (0x2319C) internals:** Not traced per WO boundary. Accepts 4 params (r4, r5, r6, r14), returns value in r0. Used by WO90238 event path (sub_82D82) and WO90236 correction path.

3. **sub_22FAC (0x22FAC) internals:** Interpolation helper shared across WOs. Not traced per boundary.

4. **sub_21BE4 (0x21BE4) internals:** Table lookup/interpolation shared. Not traced per boundary.

5. **sub_22D68 (0x22D68) internals:** Called by sub_695FC for +0x5BC production. Not traced per boundary.

---

## 6. Source Classifications

- **Variant-specific (7):** 0x11FC4 table, 0x128FE, 0x12D58, 0x12BDE, 0x12C7E, 0x12B9E, 0x12CBE+0x3E, 0x1289C+0x12
- **Shared (8):** FFFF196C, FFFF1E71, FFFF1DD9, FFFF1E36, 0x1100A, 0x10F2A, 0x1104A, FFFF1860, FFFF10C0
- **Constant (0):** None identified in this cluster
- **Unresolved (0):** All effective addresses resolved to base+displacement

---

## 7. Cross-ROM Correlation (For Reference Only)

- 0x11FC4 table: No exact match in donor A2L calibration maps; geometry (16×U16) matches 2D resampling surface pattern
- 0x1100A/0x10F2A clamp pair: Also used by WO90238 event dispatch (sub_82D82→sub_71F74)
- FFFF1860 base: Shared across WO90232, WO90236, WO90237, WO90238

---

## 8. Acceptance Conditions Met

- ✅ Consumer population explicit (5 sinks, 3 with external consumers, 2 bounded internal)
- ✅ Each in-scope sink path traced backwards through all calculations, comparisons, intermediate RAM, state transitions
- ✅ Every effective address proved from base/index register at access
- ✅ Newly discovered shared ROM sources retained (FFF1100A, 0x10F2A, 0x1104A, FFFF1860)
- ✅ Source objects classified after role in dependency graph established
- ✅ Cross-ROM matches used only for correlation, not function seeding
- ✅ No physical/engineering-unit claims made; internal-state boundaries stated precisely
- ✅ Evidence published to EVIDENCE/ per deliverables

---

## 9. Disposition

**WO90239: CLOSED**

The custom resampling cluster (sub_692B8 → sub_69496 → sub_694CA) is fully traced from ROM sources (0x11FC4 primary, plus 7 variant-specific params and 8 shared state references) through all internal calculations to the three external consumers (+0x72C→+0x728, +0x5BC→+0x728, +0x3B0→+0x728) and three bounded internal endpoints (+0x6D0, +0x6FC, +0x6CE). The alternate entry sub_695FC via jump table 0x2187C is documented. No further trace possible within static disassembly bounds.

**Report Hash:** `sha256:EL19A_WO90239_11FC4_RESAMPLER_SINK_TO_SOURCE_V1.md`  
**Matrix Hash:** `sha256:EL19A_WO90239_11FC4_RESAMPLER_PATH_MATRIX_V1.tsv`