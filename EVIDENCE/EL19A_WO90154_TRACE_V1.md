# WO90154 — Trace 0x0E590 V7 Unresolved Dynamic Surface

**WO_ID:** WO90154  
**Target:** 0x0E590 — RAW_0x0E590_2D_IMPL_uint8_8x1 [RAW] (2D; uint8; ?×8)  
**ROM:** VERSA f501.bin, SHA-256 bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Date:** 2026-12-06  
**Worker:** aistudio-sh705x-worker3  

---

## 1. Target Geometry Revalidation

| Property | Value | Evidence |
|----------|-------|----------|
| ROM Address | 0x0000E590 | LST line 18386: `0000E590 0F 0F 0F 0F 0F 0A 00 00...` |
| Element Width | 8-bit (uint8) | Helper reads via `mov.b @r4, r1` at 0x23534 |
| Dimensions | 8×1 (8 rows, 1 column) | 8 bytes of data; helper uses byte indexing |
| Endianness | Big-endian (SH-2) | Native SH-2; sequential bytes |
| Raw Bytes | 0F 0F 0F 0F 0F 0A 00 00 | 5×0x0F, 1×0x0A, 2×0x00 |

**Conclusion:** Geometry confirmed as 2D uint8 8×1 implementation table. Resolver "no_exact_map_and_callsite_row" is correct — this is a direct helper call with table address passed in r4, not a lookup helper with axis metadata.

---

## 2. Call Chain Reconstruction

```
sub_46744 (0x46744)  [GBR=0xFFFF1EBD]
  └─ jsr @r3 → sub_44FDA (0x44FDA)  [GBR=0xFFFF84B4]
       └─ jsr @r2 → sub_22DF8 (0x22DF8)  [2D_IMPL helper]
            └─ (if r5 < 0xE0) jmp → loc_23508 (0x23508)
                 └─ Table lookup at r4 + r5 (byte read)
```

### Caller Argument Setup (sub_44FDA)

| PC | Instruction | Operands | Comment |
|----|-------------|----------|---------|
| 0x44FE2 | mov.w | word_4506C, r0 | r0 = 0xFFFF84B4 |
| 0x44FE4 | ldc | r0, gbr | **GBR = 0xFFFF84B4** |
| 0x44FE8 | mov.b | @((dword_84B4+4 - h'84B4),gbr), r0 | **r0 = [0xFFFF84B8] (X-axis input)** |
| 0x44FEA | mov.l | off_45090, r4 | **r4 = 0x0E590 (table address)** |
| 0x44FEC | mov.l | off_45094, r2 | r2 = 0x22DF8 (helper address) |
| 0x44FEE | jsr | @r2 | **Call sub_22DF8** |
| 0x44FF0 | extu.b | r0, r5 | r5 = helper result (zero-extended) |

### SH-2 Delay Slot Handling
- 0x44FEA `mov.l` loads 0x0E590 into r4; delay slot at 0x44FEC executes `mov.l off_45094, r2` (independent)
- 0x44FEE `jsr @r2` calls helper; delay slot at 0x44FF0 executes `extu.b r0, r5` (uses helper return value in r0)

---

## 3. Helper sub_22DF8 / loc_23508 — 2D_IMPL Table Lookup

### Entry Check (0x22DF8–0x22E06)
| PC | Instruction | Operands | Comment |
|----|-------------|----------|---------|
| 0x22DF8 | mov.w | word_22E0A, r0 | r0 = 0xE0 (224) |
| 0x22DFA | extu.b | r5, r5 | Zero-extend X index |
| 0x22DFC | cmp/hs | r0, r5 | if X >= 224 |
| 0x22DFE | bt | locret_22E06 | Return 1 (IVECT1) |
| 0x22E00 | mov.l | off_22E0C, r6 | r6 = loc_23508 |
| 0x22E02 | jmp | @r6 | **Jump to table lookup** |
| 0x22E04 | mov | #IVECT1, r3 | Delay slot: r3 = 1 |
| 0x22E06 | rts | | Return 1 (delay slot: mov.b @(7,r4), r0) |

### Table Lookup (loc_23508–0x2353C)
| PC | Instruction | Operands | Comment |
|----|-------------|----------|---------|
| 0x23508 | shlr | r5 | Shift index (×4 bit shifts + rotcr) |
| 0x2350A–0x2351A | shlr/rotcr | r5, r3 | 6× shift-right with carry into r3 |
| 0x2351C | swap.w | r3, r3 | Swap r3 halves |
| 0x2351E | shlr8 | r0 | Shift r0 |
| 0x23520 | tst | r0, r0 | Test flag |
| 0x23522 | bt | loc_23532 | If flag set → byte read path |
| 0x23524 | shll | r5 | Double index |
| 0x23526 | add | r5, r4 | **r4 = table_base + index×2** |
| 0x23528 | mov.w | @r4, r1 | Read word (16-bit) |
| 0x2352A | mov.w | @(2,r4), r0 | Read next word |
| 0x2352C | extu.w | r0, r2 | Zero-extend |
| 0x2352E | bra | loc_2353C | |
| 0x23530 | extu.w | r1, r0 | Delay slot |
| **0x23532** | **add** | **r5, r4** | **r4 = table_base + index** |
| **0x23534** | **mov.b** | **@r4, r1** | **Read table byte ← TARGET READ** |
| 0x23536 | mov.b | @(1,r4), r0 | Read next byte |
| 0x23538 | extu.b | r0, r2 | Zero-extend |
| 0x2353A | extu.b | r1, r0 | Zero-extend result → r0 |
| 0x2353C | mov.l | off_23544, r6 | r6 = sub_231C8 (interpolation) |
| 0x2353E | jmp | @r6 | Jump to interpolation |

**Key Finding:** The table at 0x0E590 is read at **0x23534** via `mov.b @r4, r1` where r4 = 0x0E590 + r5 (X index). The helper uses byte reads (8-bit elements), consistent with uint8 geometry.

---

## 4. Result Stores, Clamping, First Consumers (sub_44FDA post-helper)

| PC | Instruction | Destination | Value | Comment |
|----|-------------|-------------|-------|---------|
| 0x44FF0 | extu.b | r0, r5 | — | Helper result zero-extended to r5 |
| 0x45000–0x4501C | cmp/gt, mov | r5 | Clamp r5 ≤ 8 → 0x7F | If r5 > 8, set r5 = 0x7F |
| 0x45022–0x4502C | cmp/ge, mov | r5 | Clamp r5 ≥ 0x7F | If r5 ≥ 0x7F, set r5 = 0x7F |
| 0x45030 | mul.l | r2, r5 | MAC = r2 × r5 | r2 from table interpolation |
| 0x45034–0x4503E | sts/shar | r2 | r2 = (MAC >> 24) & 0xFFFF | Extract high word, shift right 3× |
| 0x4503E | cmp/gt | r5, r2 | If r5 > r2 | |
| 0x45042 | mov | #h'7F, r2 | r2 = 0x7F | Clamp |
| 0x45044 | mov.l | off_45078, r7 | r7 = 0xFFFF1054 | RAM base |
| 0x45046 | bra | loc_45104 | | |
| 0x45104 | mov.w | r2, @(r0,r7) | **[0xFFFF1054+0x29E] = r2** | **Final store** |

**Dead Stores / Branch-Bounded No-Read Paths:**
- Path at 0x4504A–0x450D8: Alternative branch (gb r4 bit 4 set) calls sub_22E60/sub_22E7C, computes different result, stores to same 0xFFFF1054+0x29E
- Path at 0x450EE–0x45104: Another alternative with mul/shift/clamp, stores to same location
- All paths converge at writing 16-bit result to **0xFFFF1054+0x29E**

---

## 5. Query / Axis Producer Provenance

| Source | Address | Role | Producer |
|--------|---------|------|----------|
| X-axis input | 0xFFFF84B8 (GBR+4) | Byte index into table | Unknown (not traced upstream) |
| Table data | 0x0E590 (ROM) | 8-byte lookup table | ROM constant |
| Y-axis / scale | sub_231C8 interpolation | 16-bit interpolated result | Helper internal |
| Clamp threshold | 0xE0 (224) | Early return if X ≥ 224 | Helper constant |
| Output clamp | 0x7F (127) | Max output value | Caller constant |

**Resolver Cross-Check:** Resolver reports call 0x44FEE, caller 0x44FDC, helper 0x22DF8, kind 2D_IMPL. Actual:
- Caller is sub_44FDA (0x44FDA), not 0x44FDC (resolver off by 0x1E = caller entry vs call site)
- Pre-reads: resolver says 0xFFFF84B8 (width b) — matches GBR+4 read at 0x44FE8
- Post-writes: resolver says none — actual write at 0xFFFF1054+0x29E (not captured)

---

## 6. Unresolved Boundary

1. **X-axis producer**: 0xFFFF84B8 — upstream not traced; could be sensor input or computed value
2. **Table physical meaning**: Values 0x0F×5, 0x0A, 0x00×2 — no units, no scaling, no donor correlation
3. **Interpolation (sub_231C8)**: Called at 0x2353E with r0/r1/r2 set; not traced
4. **Alternative branches**: Two other paths in sub_44FDA write to same output (0xFFFF1054+0x29E) via different helpers (sub_22E60, sub_22E7C) — not fully traced
5. **Caller sub_46744 context**: GBR=0xFFFF1EBD, checks 0xFFFF99F0, 0xFFFF1D99 — broader context not established

---

## 7. Checkpoint

**Commit:** (to be filled after push)  
**Remote Readback:** (to be verified after push)

---

## 8. TSV Reference

See `EVIDENCE/EL19A_WO90154_TRACE_V1.tsv` for per-path row breakdown.