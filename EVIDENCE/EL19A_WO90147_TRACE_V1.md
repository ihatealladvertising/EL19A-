# WO90147 — Trace 0x083B8 V7 Unresolved Dynamic Surface

**WO_ID:** WO90147  
**Target:** 0x083B8 — Unknown Threshold 83B8 [SH7058-CONSENSUS] (1D; uint8; 1×1)  
**ROM:** VERSA f501.bin, SHA-256 bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Date:** 2026-12-06  
**Worker:** aistudio-sh705x-worker3  

---

## 1. Target Geometry Revalidation

| Property | Value | Evidence |
|----------|-------|----------|
| ROM Address | 0x000083B8 | LST line 14407: `000083B8 14 18 28 4B DATA .data.l h'1418284B` |
| Element Width | 8-bit (uint8) | Code uses `mov.b @r5, r2` at 0x9BF4C |
| Dimensions | 1×1 (scalar) | Single byte read; no indexing |
| Endianness | Big-endian (SH-2) | Native SH-2; value 0x14 at lowest address |
| Raw Bytes | 14 18 28 4B | First byte 0x14 = 20 decimal used as threshold |

**Conclusion:** Geometry confirmed as 1D uint8 scalar at 0x083B8. Resolver "no exact lookup_calls" is correct — this is a direct pointer load + byte read, not a helper-mediated table lookup.

---

## 2. Call Chain Reconstruction

```
sub_9D8C8 (0x9D8C8)
  └─ jsr @r2 → sub_9C194 (0x9C194)
       └─ bsr → sub_9C01A (0x9C01A)  [at 0x9C62A]
            └─ bsr → sub_9BF8C (0x9BF8C)  [at 0x9C05C]
                 └─ bra → loc_9BF08 (0x9BF08)  [at 0x9BFB0]
                      └─ reads 0x083B8 at 0x9BF4C
```

### Caller Argument Setup
- **sub_9D8C8**: No direct args for 0x83B8; establishes GBR=0xFFFF371E, checks ROM flags at 0x12844+0x17/0x36, RAM at 0xFFFF34C1+0x49, 0xFFFF84D4, 0xFFFF99F0, 0xFFFF9860
- **sub_9C194**: Sets GBR=0xFFFF34B3, initializes 0xFFFF2150+{0x3D2,0x52D,0x97D}=1 (IVECT1), sets GBR flags at 0xFFFF34B3+{0x20,0x5C,0x52,0x56}
- **sub_9C01A**: Sets GBR=0xFFFF34C1, checks 0xFFFF350F bit 2; if set, calls sub_9BF8C
- **sub_9BF8C**: Reads 0xFFFF34C1+0x44 (0xFFFF3505), tests bit 7; if set, reads 0xFFFF1D12 and compares with 0x8AD6; if equal, sets bit 7 in 0xFFFF3505; then **unconditionally branches to loc_9BF08**

---

## 3. loc_9BF08 — Threshold Comparison Function (0x9BF08–0x9BF88)

### Control Flow
```
loc_9BF08:
  r6 ← [0xFFFF1054 + 0x2A1]          ; RAM byte
  if r6 == 0x80: write IVECT1→[0xFFFF2150+0x97D]; return
  else:
    r6 ← [0xFFFF864A]                ; RAM byte
    if bit7(r6) set: goto loc_9BF44
    else:
      [0xFFFF2150+0x97D] ← 0xFF; inc; clamp; write back; goto loc_9BF44

loc_9BF44:
  r4 ← 0xFFFF2150
  r0 ← 0x97D
  r5 ← 0x083B8        ←── THRESHOLD TABLE ADDRESS LOADED HERE
  r6 ← [r4 + r0]      ; current value from RAM
  r2 ← [r5]           ; threshold byte (0x14)
  if r2 >= r6 (unsigned): return          ; threshold not exceeded
  else: continue to saturation/clamp logic
```

### Key Instructions (0x9BF44–0x9BF50)
| PC | Instruction | Operands | Comment |
|----|-------------|----------|---------|
| 0x9BF44 | mov.l | off_9C170, r4 | r4 = 0xFFFF2150 |
| 0x9BF46 | mov.w | word_9C066, r0 | r0 = 0x97D |
| **0x9BF48** | **mov.l** | **off_9C174, r5** | **r5 = 0x083B8 (threshold table)** |
| 0x9BF4A | mov.b | @(r0,r4), r6 | r6 = current value from RAM |
| **0x9BF4C** | **mov.b** | **@r5, r2** | **r2 = threshold (0x14) ← TARGET READ** |
| 0x9BF4E | cmp/hs | r2, r6 | if threshold >= current |
| 0x9BF50 | bf | locret_9BF88 | return if not exceeded |

### SH-2 Delay Slot Handling
- 0x9BF48 `mov.l` loads 0x083B8 into r5; delay slot at 0x9BF4A executes `mov.b @(r0,r4), r6` (independent)
- 0x9BF4C `mov.b @r5, r2` reads threshold; delay slot at 0x9BF4E executes `cmp/hs r2, r6` (uses r2 result)

---

## 4. Query / Axis Producer Provenance

| Source | Address | Role | Producer |
|--------|---------|------|----------|
| Threshold table | 0x083B8 (ROM) | Constant 0x14 | ROM data (no runtime producer) |
| Current value | 0xFFFF2150+0x97D | Runtime variable | Initialized to 1 by sub_9C194; updated by loc_9BF08 |
| Flag byte | 0xFFFF864A | Bit 7 gate | Unknown producer (not traced) |
| Status flag | 0xFFFF3629 | Bit 1 set on exceed | Written by loc_9BF08 at 0x9BF6A |
| Scaled value | 0xFFFF84D4+0x20 (0xFFFF84F4) | Shifted >>8 | Written to 0xFFFF2150+0x52D |

**Resolver Cross-Check:** Scalar resolver reports PC 0x9BF48 reads 0xFFFF3629 and 0xFFFF864A, writes 0xFFFF3629. Actual code at 0x9BF48 loads threshold address; the reads/writes occur at:
- 0x9BF22–0x9BF28: reads 0xFFFF864A (bit 7 test)
- 0x9BF60–0x9BF6A: reads 0xFFFF3629, OR #2, writes back
- 0x9BF48 is the **threshold address load**, not the RAM accesses — resolver PC mapping is approximate.

---

## 5. Result Stores, Overwrites, First Consumers

| Destination | PC | Width | Value | First Consumer |
|-------------|-----|-------|-------|----------------|
| 0xFFFF2150+0x97D | 0x9BF42, 0x9BF1A, 0x9BF3E | byte | Updated current value | Re-read at 0x9BF4A for next comparison |
| 0xFFFF3629 | 0x9BF6A | byte | OR #2 (bit 1 = threshold exceeded) | Unknown (not traced further) |
| 0xFFFF2150+0x52D | 0x9BF64 | byte | [0xFFFF84F4] >> 8 | Unknown |
| GBR 0xFFFF34C1+0x43 | 0x9BF74 | byte | OR #1 | Unknown |
| GBR 0xFFFF34C1+0x4E | 0x9BF84 | byte | OR #4 | Unknown |

**Dead Stores / Branch-Bounded No-Read Paths:**
- Path at 0x9BF16–0x9BF20: writes IVECT1 to 0xFFFF2150+0x97D and returns — no threshold read
- Path at 0x9BF2A–0x9BF40: initializes to 0xFF, increments, clamps — no threshold read
- These are gated by 0xFFFF1054+0x2A1 == 0x80 and 0xFFFF864A bit 7 respectively

---

## 6. Bounded Negative Coverage

| Condition | Coverage | Status |
|-----------|----------|--------|
| Threshold table read at 0x083B8 | **Covered** — direct `mov.b @r5, r2` at 0x9BF4C | ✅ |
| Resolver "no exact lookup_calls" | **Confirmed** — not a helper call; direct pointer load | ✅ |
| Scalar compare at 0x9BF48 | **Partial** — PC maps to address load; actual compare at 0x9BF4E | ⚠️ |
| Producer of 0xFFFF864A bit 7 | **Bounded** — not traced; external to this call chain | ❌ |
| Producer of 0xFFFF2150+0x97D initial | **Bounded** — initialized to 1 by sub_9C194 | ✅ |
| Physical units of threshold (0x14) | **Unresolved** — raw value 20; no donor semantics | ❌ |

---

## 7. Unresolved Boundary

1. **Threshold physical meaning**: Value 0x14 (20) — no units, no scaling, no donor correlation
2. **0xFFFF864A bit 7 producer**: Upstream not traced; gates whether threshold comparison runs
3. **0xFFFF3629 bit 1 consumer**: Written on exceed; downstream not traced
4. **0xFFFF84F4 source**: Shifted >>8 to 0xFFFF2150+0x52D; producer unknown
5. **sub_9D8C8 entry condition**: ROM flag checks at 0x12844+0x17/0x36 — context not established

---

## 8. Checkpoint

**Commit:** (to be filled after push)  
**Remote Readback:** (to be verified after push)

---

## 9. TSV Reference

See `EVIDENCE/EL19A_WO90147_TRACE_V1.tsv` for per-path row breakdown.