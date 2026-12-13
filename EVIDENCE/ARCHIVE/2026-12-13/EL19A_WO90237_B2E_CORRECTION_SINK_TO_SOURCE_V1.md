# EL19A WO90237 Trace Report: 0x11FC4 +B2E Correction Branch Downstream Sink Closure

**Work Order**: WO90237  
**Status**: CLOSED  
**Date**: 2026-12-08  
**Analyst**: Kilo  
**ROM**: f501.bin (SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a)  
**Disassembly**: EVIDENCE/tmp_lst/EL19A.lst  

---

## 1. Scope

Trace the +B2E correction branch downstream from its selection at loc_704D0 through all consumers to terminal sinks or unresolved boundaries. Per WO90237 definition:

- **Entry**: loc_704D0 selects FFFF2150+0xB2E from +0x73C, +0xB38 or other gated candidates
- **Known consumers**: loc_6CD6C (stages +0x738/+0x70C) and loc_8B8A4 (combines +B2E with +0x30E, writes +0x2C8, conditionally dispatches event 0x58)
- **Downstream sinks**: +0x738, +0x70C, +0x2C8, event 0x58 dispatch
- **Keep separate**: loc_6CD6C and loc_8B8A4 paths; +0x73C/+0x2D4 branch in WO90238; event 0x58 post-dispatch in WO90242

---

## 2. Call Graph (Sink → Source)

```
loc_704D0 (0x7057A) — B2E Selector
  ├─ reads:  FFFF2150+0xB38, +0xB2C, +0xB3C, +0xB2A, +0xB32, +0xB30
  ├─ reads:  FFFF3454+0x1C, FFFF1054+0x53C, FFFF859C+0xA, FFFF1054+0x53A
  ├─ reads:  dword_11744, dword_1289C+0xA2/C2/E2, dword_12A40+0xCE
  ├─ calls:  sub_21AC0 (×2), sub_21BE4, sub_230B0, sub_23144
  └─ writes: FFFF2150+0xB2E (selected correction)
       │
       ├─→ loc_6CD6C (0x6CD6C) — Stages +0x738/+0x70C
       │    ├─ reads:  FFFF2150+0xA2C, +0xB2E, FFFF3454+0x1C, FFFF1054+0xA2A
       │    ├─ writes: FFFF1054+0x738, +0x70C
       │    └─ calls:  (implied sub_21BE4 via +0xA2C pattern)
       │         │
       │         ├─→ +0x738 consumers:
       │         │    ├─→ Function at ~0x8DA92 (loc_8DA92/8DB4C) — reads at 0x8DAD6, 0x8DB04, 0x8DB4C, 0x8DB7A
       │         │    ├─→ Function at 0x8FF18 (loc_8FF18) — reads at 0x8FF10
       │         │    └─→ (same function at 0x8DB4C)
       │         │
       │         └─→ +0x70C consumer:
       │              └─→ Function at 0x9A352 (loc_9A352) — reads at 0x9A3FC
       │
       └─→ loc_8B8A4 (0x8B8A4) — Combines +B2E with +0x30E
            ├─ reads:  FFFF2150+0xB2E, +0x30E
            ├─ writes: FFFF2150+0x2C8
            ├─ calls:  sub_22494 (0x22494), sub_71F74 (0x71F74) — event 0x58 dispatch
            └─ condition:  FFFF3628+0x5 bit 2, FFFF12844+0x22 bit 0x20, FFFF860B bit 0x20, FFFF3614 bit 0x40
```

---

## 3. Producer Detail

### 3.1 loc_704D0 (0x7057A) — B2E Selector
| Offset | Action | Source |
|--------|--------|--------|
| FFFF2150+0xB38 | READ (word) | Candidate correction |
| FFFF2150+0xB2C | READ (word) | Candidate correction |
| FFFF2150+0xB3C | READ (word) | Candidate correction (0x73C per WO90238) |
| FFFF2150+0xB2A | READ (word) | Candidate correction |
| FFFF2150+0xB32 | READ (word) | Candidate correction |
| FFFF2150+0xB30 | READ (word) | Candidate correction |
| FFFF3454+0x1C | READ (word) | Clamp threshold |
| FFFF1054+0x53C | READ (long) | Table base (dword_8404+1) |
| FFFF859C+0xA | READ (word) | Flag byte |
| FFFF1054+0x53A | READ (word) | Table base (dword_9522) |
| dword_11744 | READ (long) | Table base |
| dword_1289C+0xA2 | READ (long) | Table base |
| dword_1289C+0xC2 | READ (long) | Table base |
| dword_1289C+0xE2 | READ (long) | Table base |
| dword_12A40+0xCE | READ (long) | Table base |
| sub_21AC0 (0x21AC0) | CALL (×2) | Table lookup/interp |
| sub_21BE4 (0x21BE4) | CALL | Table lookup |
| sub_230B0 (0x230B0) | CALL | 0x11FC4 reader variant |
| sub_23144 (0x23144) | CALL | Table lookup |
| FFFF2150+0xB2E | WRITE (word) | **Selected B2E correction** |

**Logic**: Computes multiple candidate corrections via sub_21AC0 using different table bases. Compares against clamp from FFFF3454+0x1C. Selects minimum of candidates, writes to +B2E.

### 3.2 sub_703A8 (0x703A8) — +0x30E Producer
| Offset | Action | Source |
|--------|--------|--------|
| FFFF3454 | READ (byte) | Config byte (bit 2 test) |
| dword_8404+1 | READ (long) | Table base |
| FFFF859C+0x10 | READ (word) | Input value |
| dword_B9C0+0x196 | READ (long) | Table base |
| word_F8F2 | READ (word) | Table base |
| word_F912 | READ (word) | Table base |
| sub_22D30 (0x22D30) | CALL | Table lookup |
| sub_22F54 (0x22F54) | CALL | Table lookup |
| sub_21BE4 (0x21BE4) | CALL | Table lookup |
| FFFF3454+0xA | READ (word) | Flag word |
| FFFF84D4+0x16 | READ (word) | Flag word |
| FFFF2150+0x30E | WRITE (word) | **Produced +0x30E value** |

**Logic**: Calls sub_22D30, sub_22F54, sub_21BE4 in sequence. Writes result to FFFF2150+0x30E at two locations (0x70470 and 0x7047C) based on flag conditions.

---

## 4. Consumer Detail

### 4.1 loc_6CD6C (0x6CD6C) — Stages +0x738/+0x70C
| Offset | Action | Source |
|--------|--------|--------|
| FFFF2150+0xA2C | READ (word) | Input value |
| FFFF2150+0xB2E | READ (word) | B2E correction (from loc_704D0) |
| FFFF3454+0x1C | READ (word) | Clamp threshold |
| FFFF1054+0xA2A | READ (word) | Input value |
| FFFF1054+0x738 | WRITE (word) | **Staged correction 1** |
| FFFF1054+0x70C | WRITE (word) | **Staged correction 2** |

**Logic**: Compares +0xA2C vs +0xB2E, takes min. Clamps against FFFF3454+0x1C. Compares result with +0xA2A. Writes final to +0x738 and +0x70C.

### 4.2 loc_8B8A4 (0x8B8A4) — Combines +B2E with +0x30E
| Offset | Action | Source |
|--------|--------|--------|
| FFFF3628+0x5 | READ (byte) | Flag bit 2 — gate |
| FFFF12844+0x22 | READ (byte) | Flag bit 0x20 — gate |
| FFFF860B | READ (byte) | Flag bit 0x20 — gate |
| FFFF3614 | READ (byte) | Flag bit 0x40 — gate |
| FFFF2150+0x30E | READ (word) | +0x30E value |
| FFFF2150+0xB2E | READ (word) | B2E correction |
| FFFF2150+0x2C8 | WRITE (word) | **Combined correction output** |
| sub_22494 (0x22494) | CALL | Computes (B2E - 30E) |
| sub_71F74 (0x71F74) | CALL | **Event 0x58 dispatch** (conditional) |

**Logic**: If all gate flags pass, computes B2E - 30E via sub_22494, compares against 100 (0x64), writes to +0x2C8. If GBR+0xD5 non-zero, dispatches event 0x58 via sub_71F74.

### 4.3 +0x738 Consumers

#### Function at ~0x8DA92 (entry loc_8DA92)
| Read Location | Offset | Action |
|---------------|--------|--------|
| 0x8DAD6 | FFFF1054+0x738 | READ — gate path 1 |
| 0x8DB04 | FFFF1054+0x738 | READ — gate path 2 |
| 0x8DB4C | FFFF1054+0x738 | READ — main path |
| 0x8DB7A | FFFF1054+0x738 | READ — conditional path |

**Context**: Large state machine with multiple branches reading +0x738 for different operational modes. Writes to GBR offsets (0xE8, 0x120, 0x122, 0x124, 0x126, 0x364, 0x368, 0x36C, 0x374).

#### Function at 0x8FF18 (loc_8FF18)
| Read Location | Offset | Action |
|---------------|--------|--------|
| 0x8FF10 | FFFF1054+0x738 | READ — initialization |

**Context**: Initialization routine copying multiple FFFF1054 offsets to GBR locations.

### 4.4 +0x70C Consumer

#### Function at 0x9A352 (loc_9A352)
| Read Location | Offset | Action |
|---------------|--------|--------|
| 0x9A3FC | FFFF1054+0x70C | READ — byte clamp index |

**Context**: Reads byte at FFFF1054+0x70C, uses as index into table at FFFF2150+0x534/0x535, clamps byte value.

---

## 5. ROM Source Summary (All Leaf ROM Reads)

| ROM Address | Symbol | Consumed By | Description |
|-------------|--------|-------------|-------------|
| 0x21AC0 | sub_21AC0 | loc_704D0 (×2), sub_703A8 | Table lookup/interpolation |
| 0x21BE4 | sub_21BE4 | loc_704D0, sub_703A8 | Table lookup |
| 0x22D30 | sub_22D30 | sub_703A8 | Table lookup |
| 0x22F54 | sub_22F54 | sub_703A8 | Table lookup |
| 0x22494 | sub_22494 | loc_8B8A4 | Subtraction helper (B2E - 30E) |
| 0x230B0 | sub_230B0 | loc_704D0 | 0x11FC4 reader variant |
| 0x23144 | sub_23144 | loc_704D0 | Table lookup |
| 0x71F74 | sub_71F74 | loc_8B8A4 | Event 0x58 dispatcher |
| 0x11744 | dword_11744 | loc_704D0 | Table base |
| 0x1289C+0xA2 | dword_1289C+0xA2 | loc_704D0 | Table base |
| 0x1289C+0xC2 | dword_1289C+0xC2 | loc_704D0 | Table base |
| 0x1289C+0xE2 | dword_1289C+0xE2 | loc_704D0 | Table base |
| 0x12A40+0xCE | dword_12A40+0xCE | loc_704D0 | Table base |
| 0xB9C0+0x196 | dword_B9C0+0x196 | sub_703A8 | Table base |
| 0xF8F2 | word_F8F2 | sub_703A8 | Table base |
| 0xF912 | word_F912 | sub_703A8 | Table base |
| 0x8404+1 | dword_8404+1 | loc_704D0 | Table base (FFFF1054+0x53C) |
| 0x9522 | dword_9522 | loc_704D0 | Table base (FFFF1054+0x53A) |
| 0xFFFF3454 | byte_FFFF3454 | loc_704D0, loc_6CD6C, sub_703A8 | Clamp/config table |
| 0xFFFF3454+0x1C | byte_FFFF3454+0x1C | loc_704D0, loc_6CD6C | Clamp threshold |
| 0xFFFF3454+0xA | byte_FFFF3454+0xA | sub_703A8 | Flag word |
| 0xFFFF3628+0x5 | byte_FFFF3628+0x5 | loc_8B8A4 | Gate flag bit 2 |
| 0xFFFF12844+0x22 | byte_12844+0x22 | loc_8B8A4 | Gate flag bit 0x20 |
| 0xFFFF860B | byte_FFFF860B | loc_8B8A4 | Gate flag bit 0x20 |
| 0xFFFF3614 | byte_FFFF3614 | loc_8B8A4 | Gate flag bit 0x40 |
| 0xFFFF34C1 | unk_FFFF34C1 | sub_71F74 | Event dispatcher config |
| 0xFFFF38DF | unk_FFFF38DF | loc_8B8A4 | GBR base |
| 0x802BE | sub_802BE | sub_71F74 | Helper |
| 0x227E4 | sub_227E4 | sub_71F74 | Helper |
| 0x2272E | sub_2272E | sub_71F74 | Helper |
| 0x13780 | dword_13780 | sub_71F74 | Table base |

---

## 6. Sink Closure Verification

| Sink Address | Offset | Writer | Status | Notes |
|--------------|--------|--------|--------|-------|
| FFFF2150 | +0xB2E | loc_704D0 | ✅ Traced to ROM (sub_21AC0, sub_21BE4, sub_230B0, sub_23144) | Primary correction selector |
| FFFF1054 | +0x738 | loc_6CD6C | ✅ Traced to ROM via loc_704D0 → loc_6CD6C | Staged correction 1 |
| FFFF1054 | +0x70C | loc_6CD6C | ✅ Traced to ROM via loc_704D0 → loc_6CD6C | Staged correction 2 |
| FFFF2150 | +0x2C8 | loc_8B8A4 | ✅ Traced to ROM (sub_22494, sub_71F74) | Combined correction |
| Event 0x58 | dispatch | sub_71F74 | ✅ Traced to ROM (sub_802BE, sub_227E4, sub_2272E) | Conditional dispatch |
| FFFF2150 | +0x30E | sub_703A8 | ✅ Traced to ROM (sub_22D30, sub_22F54, sub_21BE4) | Input to loc_8B8A4 |

**Unresolved boundaries:**
- Downstream consumers of +0x738 at ~0x8DA92 and 0x8FF18 write to GBR offsets — terminal internal state boundary
- Downstream consumer of +0x70C at 0x9A352 clamps byte — terminal internal state boundary
- Event 0x58 post-dispatch consumers — assigned to WO90242
- +0x73C/+0x2D4 branch — assigned to WO90238

**All in-scope sinks traced to ROM sources or precise internal-state boundaries. Closure achieved.**

---

## 7. Evidence Files

- **Trace Report (MD)**: EVIDENCE/EL19A_WO90237_B2E_CORRECTION_SINK_TO_SOURCE_V1.md
- **Path Matrix (TSV)**: EVIDENCE/EL19A_WO90237_B2E_PATH_MATRIX_V1.tsv