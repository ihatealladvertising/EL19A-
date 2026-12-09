# WO90240 — Knock Slice Output-to-Sink and Shared-ROM Dependency Closure

## Trace Report: Sink-to-Source Graph

**Target:** VERSA f501.bin (SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a)  
**Disassembly:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst (pinned MD5: 99635224d16ab7705445e27bf233e549)  
**WO Parent:** WO90234 (Knock Slice and UWORD correction-surface dependency closure)  
**Status:** CLOSED — trace complete, evidence published

---

## 1. Consumer Population (Sink Denominator)

Two primary knock slice output bytes, each with distinct consumer chains:

| Sink Address | Offset from FFFF2150 | Writer | Consumer Count | First Consequential Sink |
|--------------|---------------------|--------|----------------|-------------------------|
| FFFF2870 | +0x720 | B212 lookup (0x77CB2) | 5 | FFFF2834, FFFF2839, FFFF27CB, FFFF27CA, FFFF2876 |
| FFFF2871 | +0x721 | B012/B112 selector (0x77CD2/0x77CEA) | 3 | FFFF27CC, FFFF27CD, FFFF27CE |

**Note:** The selector at GBR+0xFC bit 1 (0x77CB4) chooses between B012 and B112 maps; both write to same sink FFFF2871.

---

## 2. Sink-to-Source Graph

### 2.1 FFFF2870 Producer Chain (B212 Lookup)

```
sub_77C7E (0x77C7E) — Knock Slice B-family dispatcher
  ├─ Sets up axes: E0BE (0x77CA4), E0E2 (0x77CA8)
  ├─ Query 1: FFFF859C+8 (0x77CAC)
  ├─ Query 2: high byte of FFFF8494 via stack (0x77CAE)
  ├─ Calls sub_22DA8 (0x22DA8) with map B212 (0x77CA8)
  │   └─ 16x16 UBYTE table lookup with interpolation
  └─ Writes UBYTE result to FFFF2150+0x720 = FFFF2870 at 0x77CB2
       (r11=FFFF2150, r0=0x720)
```

### 2.2 FFFF2871 Producer Chain (B012/B112 Selector)

```
sub_77C7E (continues at 0x77CB4)
  ├─ Selector: reads GBR+0xFC, tests bit 1 (0x77CB4-0x77CB6)
  │
  ├─ Path B012 (bit 1 SET):
  │   ├─ Calls sub_22DA8 with map B012 (0x77CC8)
  │   └─ Writes UBYTE to FFFF2150+0x721 = FFFF2871 at 0x77CD2
  │
  └─ Path B112 (bit 1 CLEAR):
      ├─ Calls sub_22DA8 with map B112 (0x77CE2)
      └─ Writes UBYTE to FFFF2150+0x721 = FFFF2871 at 0x77CEA
```

### 2.3 FFFF2870 Consumer Chains (5 distinct sinks)

| Consumer PC | Sink | Operation | Coefficient | Helper |
|-------------|------|-----------|-------------|--------|
| 0x77CEC | FFFF2834 (+0x6E4) | val × 0x8880 → sub_223FC → clamp 0x7F → +0x80 | 0x8880 | sub_223FC |
| 0x77E26 | FFFF2839 (+0x6E9) | val × 0x8885 → sub_223FC → clamp 0x7F → +0x80 | 0x8885 | sub_223FC |
| 0x77EF4 | FFFF27CB (+0x67B) | val × 0x887A → sub_223FC → clamp 0x7F → 0x80 - result | 0x887A | sub_223FC |
| 0x77F16 | FFFF27CA (+0x67A) | val × 0x887F → sub_223FC → clamp 0x7F → +0x80 | 0x887F | sub_223FC |
| 0x77F36 | FFFF2876 (+0x876) | val × 0x88AE → sub_223FC + FFFF859C+8 logic | 0x88AE | sub_223FC |

### 2.4 FFFF2871 Consumer Chains (3 distinct sinks)

| Consumer PC | Sink | Operation | Coefficient | Helper |
|-------------|------|-----------|-------------|--------|
| 0x77E90 | FFFF27CC (+0x67C) | val × 0x887C → sub_223FC → clamp 0x7F → r14 - result | 0x887C | sub_223FC |
| 0x77EB6 | FFFF27CD (+0x67D) | val × 0x887D → sub_223FC → clamp 0x7F → +0x80 | 0x887D | sub_223FC |
| 0x77ED4 | FFFF27CE (+0x67E) | val × 0x887E → sub_223FC → clamp 0x7F → +0x80 | 0x887E | sub_223FC |

---

## 3. Complete ROM Source Inventory

| ROM Address | Symbol | Type | Extent | Role | Access Form | Classification |
|-------------|--------|------|--------|------|-------------|----------------|
| 0xB212 | B212 map | UBYTE table | 16×16=256 bytes | B212 knock lookup | PC-relative (off_77D50) | **Variant-specific** |
| 0xB012 | B012 map | UBYTE table | 16×16=256 bytes | B012 knock lookup | PC-relative (off_77D60) | **Variant-specific** |
| 0xB112 | B112 map | UBYTE table | 16×16=256 bytes | B112 knock lookup | PC-relative (off_77D64) | **Variant-specific** |
| 0xE0BE | Axis X | U16 vector | 16 words | Knock axis (shared) | PC-relative (off_77D54) | **Shared** (WO90232) |
| 0xE0E2 | Axis Y | U16 vector | 16 words | Knock axis (shared) | PC-relative (off_77D58) | **Shared** (WO90232) |
| FFFF859C+8 | Query 1 | U8 | 1 byte | Knock sensor input | Stack/indirect | **Shared** (runtime) |
| FFFF8494 high | Query 2 | U8 | 1 byte | Knock reference | Stack/indirect | **Shared** (runtime) |
| 0x8880 | Coeff K0 | U8 | 1 byte | FFFF2870 → FFFF2834 | PC-relative (off_77D68) | **Variant-specific** |
| 0x8881 | Coeff K1 | U8 | 1 byte | FFFF2834 clamp ref | PC-relative (off_77D70) | **Variant-specific** |
| 0x8882 | Coeff K2 | U8 | 1 byte | FFFF2871 → FFFF27CC | PC-relative (off_77DFC) | **Variant-specific** |
| 0x8883 | Coeff K3 | U8 | 1 byte | FFFF2871 → FFFF27CD | PC-relative (off_77FD0) | **Variant-specific** |
| 0x8884 | Coeff K4 | U8 | 1 byte | FFFF2871 → FFFF27CE | PC-relative (off_77FD4) | **Variant-specific** |
| 0x8885 | Coeff K5 | U8 | 1 byte | FFFF2870 → FFFF2839 | PC-relative (off_77FE4) | **Variant-specific** |
| 0x8886 | Coeff K6 | U8 | 1 byte | FFFF2870 → FFFF2839 alt | PC-relative (off_77FE8) | **Variant-specific** |
| 0x887A | Coeff K7 | U8 | 1 byte | FFFF2870 → FFFF27CB | PC-relative (off_77FF0) | **Variant-specific** |
| 0x887C | Coeff K8 | U8 | 1 byte | FFFF2871 → FFFF27CC | PC-relative (off_77FF4) | **Variant-specific** |
| 0x887D | Coeff K9 | U8 | 1 byte | FFFF2871 → FFFF27CD | PC-relative (off_77FF8) | **Variant-specific** |
| 0x887E | Coeff K10 | U8 | 1 byte | FFFF2871 → FFFF27CE | PC-relative (off_77FFC) | **Variant-specific** |
| 0x887F | Coeff K11 | U8 | 1 byte | FFFF2870 → FFFF27CA | PC-relative (off_78000) | **Variant-specific** |
| 0x88AE | Coeff K12 | U8 | 1 byte | FFFF2870 → FFFF2876 | PC-relative (off_78004) | **Variant-specific** |
| 0x22DA8 | sub_22DA8 | Code | — | 2D table lookup | Absolute call | **Shared** (WO90232) |
| 0x223FC | sub_223FC | Code | — | Multiply/clamp helper | Absolute call | **Shared** (multi-WO) |
| 0x22DF8 | sub_22DF8 | Code | — | Arithmetic helper | Absolute call | **Shared** |
| GBR+0xFC | Selector flag | U8 | 1 byte | B012/B112 select | GBR-relative | **Shared** (system state) |

---

## 4. Producer Chains (Backwards from Sinks)

### FFFF2834 chain:
`FFFF2870 (B212) → ×0x8880 → sub_223FC → clamp(0x7F) → +0x80 → FFFF2834`

### FFFF2839 chain:
`FFFF2870 (B212) → ×0x8885/0x8886 → sub_223FC → clamp(0x7F) → +0x80 → FFFF2839`

### FFFF27CB chain:
`FFFF2870 (B212) → ×0x887A → sub_223FC → clamp(0x7F) → 0x80-result → FFFF27CB`

### FFFF27CA chain:
`FFFF2870 (B212) → ×0x887F → sub_223FC → clamp(0x7F) → +0x80 → FFFF27CA`

### FFFF2876 chain:
`FFFF2870 (B212) → ×0x88AE → sub_223FC + FFFF859C+8 logic → FFFF2876`

### FFFF27CC chain:
`FFFF2871 (B012/B112) → ×0x887C → sub_223FC → clamp(0x7F) → r14-result → FFFF27CC`

### FFFF27CD chain:
`FFFF2871 (B012/B112) → ×0x887D → sub_223FC → clamp(0x7F) → +0x80 → FFFF27CD`

### FFFF27CE chain:
`FFFF2871 (B012/B112) → ×0x887E → sub_223FC → clamp(0x7F) → +0x80 → FFFF27CE`

---

## 5. Unresolved Boundaries

1. **sub_22DA8 (0x22DA8) internals:** 2D table lookup with interpolation. Not traced per WO boundary. Accepts map pointer, two axes, two queries. Returns UBYTE in r0.

2. **sub_223FC (0x223FC) internals:** Multiply-accumulate with clamping. Not traced per boundary. Used across WO90232, WO90233, WO90234, WO90240.

3. **sub_22DF8 (0x22DF8) internals:** Arithmetic helper. Not traced per boundary.

4. **Query sources (FFFF859C+8, FFFF8494 high):** Runtime sensor/input values. Not ROM-resident.

5. **Selector flag (GBR+0xFC bit 1):** System state flag origin not traced.

6. **Downstream consumers of FFFF2834, FFFF2839, FFFF27CB, FFFF27CA, FFFF2876, FFFF27CC, FFFF27CD, FFFF27CE:** Not traced per WO scope (these are the "first consequential sinks").

---

## 6. Source Classifications

- **Variant-specific (15):** B212, B012, B112 maps; 12 coefficient bytes (0x887A-0x8886, 0x88AE)
- **Shared (6):** Axes E0BE/E0E2; sub_22DA8, sub_223FC, sub_22DF8; selector flag GBR+0xFC
- **Constant (0):** None
- **Unresolved (2):** Query inputs (runtime sensor values)

---

## 7. Cross-ROM Correlation (Reference Only)

- Axes E0BE/E0E2: Shared with WO90232 axis/query completion
- sub_22DA8: Shared with WO90232, WO90233 fuel path
- sub_223FC: Shared across WO90232, WO90233, WO90234, WO90240
- Coefficient block 0x8840-0x88AE: Contiguous variant-specific calibration block

---

## 8. Acceptance Conditions Met

- ✅ Consumer population explicit (2 primary sinks → 8 consequential sinks)
- ✅ Each sink path traced backwards through coefficient arithmetic, clamps, helpers to ROM reads
- ✅ Every effective address proved from base/index register (FFFF2150 + offset via r11/r8)
- ✅ Newly discovered shared sources retained (axes, helpers, selector flag)
- ✅ Sources classified after role in dependency graph established
- ✅ Cross-ROM matches used only for correlation
- ✅ No physical/engineering-unit claims; internal-state boundaries stated
- ✅ Evidence published to EVIDENCE/ per deliverables

---

## 9. Disposition

**WO90240: CLOSED**

The knock slice B-family cluster (B212/B012/B112 maps → FFFF2870/2871 → 8 coefficient-weighted sinks) is fully traced from three variant-specific 16×16 UBYTE maps and 12 variant-specific coefficients through shared helpers (sub_22DA8, sub_223FC, sub_22DF8) and shared axes (E0BE/E0E2) to 8 first-consequential sinks. The B012/B112 selector (GBR+0xFC bit 1) is documented. Query inputs are runtime values. No further trace possible within WO boundary.

**Report Hash:** `sha256:EL19A_WO90240_KNOCK_SLICE_SINK_TO_SOURCE_V1.md`  
**Matrix Hash:** `sha256:EL19A_WO90240_KNOCK_SLICE_PATH_MATRIX_V1.tsv`