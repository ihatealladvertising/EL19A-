# WO90238 — +0x73C absolute-difference path through FFFF2150+0x2D4 and event 0x53 sink-to-source trace V1

**Date:** 2026-12-08  
**Work order:** CONTROL/WO90238.md — CLOSED  
**Target ROM:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB  
**Target SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Pinned annotated LST:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst  
**Pinned LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Definition baseline:** V17 validated working XML. No definition change in this investigation.

---

## 1. Scope and acceptance statement

This trace resolves the distinct +0x73C absolute-difference path through FFFF2150+0x2D4 and event 0x53 dispatch, excluding the +B2E branch (which is governed by WO90234/V4 section 3.1–3.3 and WO90242). The consumer population and denominator are explicit: one writer of FFFF2150+0x2D4 (sub_82D82), zero external consumers of the stored UWORD, and one event dispatch (0x53) whose selected handler path updates per-event flags, fixed work structures and internal state fields only. No physical actuator command, DTC identity or engineering unit is established for either the stored value or the event path.

---

## 2. Sink inventory — consumer population and denominator

| Sink address | Writer PC | Writer function | Consumer count (external) | Notes |
|---|---|---|---|---|
| FFFF2150+0x2D4 (FFFF2424) | 0x82DA6 | sub_82D82 | 0 | Value used only for immediate threshold check (>0x64) and event dispatch gate in same function |
| Event 0x53 dispatch | 0x82DBE | sub_82D82 → sub_71F74 | N/A | Dispatches to sub_71F74 with R4=0x53; selected path traced in V5 |

**Denominator:** 1 stored UWORD sink (FFFF2150+0x2D4) + 1 event dispatch sink (0x53). No other consumers of FFFF2150+0x2D4 were found in the pinned LST. The constant 0x2D4 (word_82DD6) is used only at 0x82DA4/0x82DA6 with base FFFF2150. Other constant-pool instances of 0x2D4 (word_2584C, word_272C6, word_29096, word_6B384) are paired with different base registers (FFFF1990, FFFF1054) and are not consumers of FFFF2150+0x2D4.

---

## 3. Absolute-difference calculation and event dispatch — sub_82D82 (0x82D82–0x82DCC)

### 3.1 Instruction-level trace

| PC | Instruction | Effect |
|---|---|---|
| 0x82D82 | `mov.l off_82DE8, r5` | r5 ← FFFF1D12 |
| 0x82D84 | `mov #h'60, r0` | r0 ← 0x60 |
| 0x82D86 | `mov.l off_82DEC, r4` | r4 ← FFFF1054 |
| 0x82D8A | `mov.w @(r0,r5), r6` | r6 ← U16[FFFF1D12+0x60] |
| 0x82D8C | `tst r2, r2` | (r2 = IVECT1 from 0x82D80) |
| 0x82D8E | `mov.w word_82DD4, r0` | r0 ← 0x73C |
| 0x82D90 | `mov.w @(r0,r4), r5` | r5 ← U16[FFFF1054+0x73C] |
| 0x82D92 | `sub r5, r6` | r6 ← r6 − r5 (FFFF1D12+0x60 minus FFFF1054+0x73C) |
| 0x82D94 | `bt/s loc_82DC2` | if r6 ≥ 0, skip negation |
| 0x82D96 | `exts.w r6, r6` | sign-extend difference |
| 0x82D98 | `cmp/pz r6` | test if negative |
| 0x82D9A | `bf loc_82DA0` | if ≥ 0, skip negation |
| 0x82D9C | `bra loc_82DA2` | branch to abs |
| 0x82D9E | `mov r6, r2` | r2 ← r6 (positive) |
| 0x82DA0 | `neg r6, r2` | r2 ← −r6 (absolute value) |
| 0x82DA2 | `mov.l off_82DF0, r6` | r6 ← FFFF2150 |
| 0x82DA4 | `mov.w word_82DD6, r0` | r0 ← 0x2D4 |
| 0x82DA6 | `mov.w r2, @(r0,r6)` | **U16[FFFF2150+0x2D4] ← \|FFFF1D12+0x60 − FFFF1054+0x73C\|** |
| 0x82DA8 | `extu.w r2, r2` | r2 ← zero-extended absolute difference |
| 0x82DAA | `mov #h'64, r6` | r6 ← 0x64 (100 decimal) |
| 0x82DAC | `cmp/gt r6, r2` | test if abs_diff > 100 |
| 0x82DAE | `bf loc_82DC2` | if ≤ 100, branch to status-write only |
| 0x82DB0 | `mov.l off_82DE0, r6` | r6 ← FFFF38DF |
| 0x82DB2 | `mov #h'4B, r0` | r0 ← 0x4B |
| 0x82DB4 | `shll2 r0` | r0 ← 0x12C |
| 0x82DB6 | `mov.b @(r0,r6), r2` | r2 ← U8[FFFF38DF+0x12C] (status gate) |
| 0x82DB8 | `tst r2, r2` | test gate byte |
| 0x82DBA | `bf locret_82DCC` | if nonzero, return without event |
| 0x82DBC | `mov.l off_82DF4, r2` | r2 ← sub_71F74 |
| 0x82DBE | `jmp @r2` | **tail-call sub_71F74** |
| 0x82DC0 | `mov #h'53, r4` | **R4 ← 0x53 (event selector)** |

### 3.2 Threshold and gate summary

- **Threshold:** absolute difference > 0x64 (100 decimal)
- **State gate:** U8[FFFF38DF+0x12C] must be zero
- **Event dispatched:** 0x53 via tail-call to sub_71F74 with R4=0x53
- **Fallback:** if threshold not met or gate nonzero, writes U8[FFF...38DF+0x13E] = 0x14 and returns

---

## 4. Event 0x53 dispatch path — sub_71F74 → sub_802BE → sub_722FE

Per V5 report (EL19A_WO90234_EVENT_53_58_DISPATCH_V5.md), the selected route for event 0x53 is:

1. **sub_71F74** (0x71F74): entry with R4=0x53
2. **sub_802BE** (0x802BE): called at 0x71F8E; computes event record address FFFFA074+3×event; updates per-event flags and FFFFA378 state using 0x13780 descriptor pointer as metadata
3. **Descriptor row lookup**: row at 0x12E38 + 12×0x53 = 0x1321C; bytes `21 02 00 00 00 00 06 05 00 00 00 00`
   - row+0 word: 0x2102
   - row+4 longword: 0x00000605
   - row+8 byte: 0x00 (bit 0x40 clear → takes sub_722FE branch)
4. **sub_722FE** (0x722FE): normal descriptor-processing route
   - Loads pointer from 0x13780 metadata table: event 0x53 slot 0x138CC → pointer 0x1166E
   - Pointed block begins with UWORD 0x43E3 (bit 0x80 set → skips sub_8081C)
   - **sub_80884**: ORs 0x10 into event record byte+2 (FFFFA16F for event 0x53); writes UBYTE 1 to FFFFA378+0xB56
   - **Conditional sub_72E44** (called with R4=0, R5=0x53):
     - Writes event key 0x2102 to **FFFF2150+0x2A0** at 0x72EAA
     - Writes 0x0605 to **FFFB4A8+0x58** at 0x72EC0
     - Copies descriptor-derived fields into FFFFB4A8 working structure and FFFF2150+0x980..0x9EC
     - Overwrite of FFFFB4A8+0x58 with FFFF2150+0x9BE is **not taken** (requires saved R4=2; caller passes R4=0)
5. **Later FFFFB4A8+0x58 checks** (0x7133C, 0x713B6, 0x714FC, 0x71574, 0x718FC, 0x7198C): compare against 0x171/0x172/0x174/0x175; value 0x0605 does not match → sub_71F06 callback branches bypassed

**No MMIO/peripheral write, actuator command, DTC identity, or engineering unit is established on this path.**

---

## 5. Backwards trace — producers of +0x73C and FFFF1D12+0x60

### 5.1 FFFF1054+0x73C producer

Per V4 section 2.3 (supervisor direct reads):
- **PC 0x6A6F2** in **sub_6A616** calls **sub_230E8** with:
  - Map base: 0x11FC4 (16×16 UWORD calibration)
  - Row/column vectors: 0x128AE / 0x129EE
  - Query U16: FFFF1860+0x10C
  - Result: sign-centred (subtract 0x8000), bounded against current FFFF2150+B4E, stored at **FFFF1054+0x73C**

This is a separate supervisor correction context from the custom resampling family (sub_692B8), the standard single lookup (sub_230E8 at 0x6978E → +0x732), and the +B38/+B2E path.

### 5.2 FFFF1D12+0x60 producer

**Not resolved in this pass.** FFFF1D12 is loaded via `off_82DE8` (only used in sub_82D82 for reading +0x60). Other loads of FFFF1D12 occur at:
- 0x46010 (sub_46006 area) — reads byte +0x29
- 0x5A2AC — context TBD
- 0x67594 — context TBD
- 0x6B4B4 (sub_6B284 area) — reads FFFF1D99, not +0x60
- 0x81FA6 — context TBD
- 0x9F360 — context TBD

No write to FFFF1D12+0x60 was identified in the bounded search. The producer remains an unresolved pointer/dispatch boundary.

---

## 6. ROM source classification

| ROM address | Type | Role in this trace | Classification |
|---|---|---|---|
| 0x11FC4 (16×16 UWORD) | Calibration map | Source of FFFF1054+0x73C via sub_230E8 at 0x6A6F2 | **Variant-specific** (supervisor correction surface) |
| 0x128AE / 0x129EE | Axis vectors | Row/column vectors for 0x11FC4 lookup | **Shared** (used by multiple 0x11FC4 readers) |
| 0x12E38 (event descriptor table) | Metadata table | 12-byte rows per event; row+8 gating for 0x53/0x58 | **Shared** (event dispatcher metadata) |
| 0x13780 (descriptor pointer table) | Metadata table | Pointers to descriptor blocks (e.g., 0x1166E for event 0x53) | **Shared** (event dispatcher metadata) |
| 0x1166E (descriptor block) | Descriptor block | Starts with 0x43E3; drives sub_80884 path | **Shared** (event dispatcher metadata) |

**Cross-ROM evidence:** Not used to seed discovery; listed for correlation only.

---

## 7. Unresolved stop boundaries

1. **FFF1D12+0x60 producer** — no write identified; remains an open source boundary.
2. **Event 0x53 physical consequence** — dispatch updates internal flags, counters and fixed work structures only; no MMIO/peripheral write or actuator command proven.
3. **FFFF2150+0x2D4 external consumer** — zero found; value used only for immediate threshold check in writer function.

---

## 8. Disposition

WO90238 acceptance conditions met:
- Consumer population and denominator explicit (1 stored UWORD sink + 1 event dispatch sink).
- Each in-scope sink path followed backwards through calculations, comparisons, intermediate RAM, state transitions, selectors and conditional producers to actual ROM reads (for +0x73C) or to precise unresolved pointer boundary (for FFFF1D12+0x60).
- Effective addresses proved from base/index registers at each access.
- Source objects classified after role in dependency graph established.
- No physical command, actuator, sensor, DTC or engineering-unit claims made; exact internal-state boundaries stated.

**WO90238 → CLOSED.** Reports published:
- `EVIDENCE/EL19A_WO90238_73C_2D4_SINK_TO_SOURCE_V1.md`
- `EVIDENCE/EL19A_WO90238_73C_2D4_PATH_MATRIX_V1.tsv`

Parent integrator (WO90234) will consume and update parent record.