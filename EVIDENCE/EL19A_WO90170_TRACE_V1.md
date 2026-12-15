# WO90170 Trace Report — Root 0X0EB30 (V7 unresolved dynamic surface)

**Work order:** WO90170 — Trace 0X0EB30 in V7 unresolved dynamic surfaces  
**Status:** CLOSED — trace complete (RECORD_ONLY disposition)  
**Owner:** kilo-worker-wo90170-20261206  
**Parent:** WO90043  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Claim commit:** a3680423 (pushed to origin/main)  
**Listing:** `EVIDENCE/tmp_lst/EL19A.lst`

## Objective

Independent root 0X0EB30 receives its own trace. Trace effective table reads, caller arguments, reachable branches, query/axis producer provenance, result stores/overwrites and first meaningful consumers. Resolve only what target-side dataflow supports; retain raw/provisional status otherwise.

## Verified target evidence

### Table payload (ROM, read back)

Address 0x0EB30, 16 bytes uint8 (dim1=16, dim2=1, kind 2D_IMPL):

| Offset | Value | Hex |
|--------|-------|-----|
| 0x0EB30 | 128 | 0x80 |
| 0x0EB31 | 128 | 0x80 |
| 0x0EB32 | 128 | 0x80 |
| 0x0EB33 | 130 | 0x82 |
| 0x0EB34 | 131 | 0x83 |
| 0x0EB35 | 131 | 0x83 |
| 0x0EB36 | 134 | 0x86 |
| 0x0EB37 | 134 | 0x86 |
| 0x0EB38 | 134 | 0x86 |
| 0x0EB39 | 134 | 0x86 |
| 0x0EB3A | 138 | 0x8A |
| 0x0EB3B | 142 | 0x8E |
| 0x0EB3C | 255 | 0xFF |
| 0x0EB3D | 255 | 0xFF |
| 0x0EB3E | 255 | 0xFF |
| 0x0EB3F | 255 | 0xFF |

Bytes read back from `C:\rom\f501.bin` at file offset 0x0EB30: `80 80 80 82 83 83 86 86 86 86 8A 8E FF FF FF FF`. Element width uint8, extent 16 bytes, geometry 16×1. Exact address and extent structurally supported from target ROM bytes. Monotonically non-decreasing, clamps at 0xFF for indices 12–15.

### Resolver / lookup call (verified in target disassembly)

| Field | Value |
|-------|-------|
| call_pc | 0x48120 |
| caller func_ea | 0x480A4 |
| helper | 0x22E10 |
| kind | 2D_IMPL |
| table_ea | 0x0EB30 |
| dim1 / dim2 | 16 / 1 |
| elem_type | uint8 |
| evidence_class | binary_static_flow |
| is_target_proof | false |
| gbr_base | 0xFFFF1D99 |

Code bytes verified present in target ROM:
- Caller entry 0x480A4: `4F 22 4F 13 D0 3B 40 1E`
- Call site 0x48120: `42 0B 65 5C 62 0C D4 27 90 2D 72 80 06 4D`
- Helper entry 0x22E10: `90 07 65 5C 35 02 89 02 D6 02 46 2B`

### Pre-call RAM reads

| PC | RAM address | Width | Mode | Verified addressing |
|----|-------------|-------|------|---------------------|
| 0x480C2 | 0xFFFF8600 | b | indexed | r6=0xFFFF85FF (word_48180), +1 → 0xFFFF8600 |
| 0x480CE | 0xFFFF860B | b | direct | r7=0xFFFF860B (word_48182) |
| 0x480FE | 0xFFFF85B2 | w | indexed | r4=0xFFFF859C (word_48184), +0x16 → 0xFFFF85B2 |

All three resolver pre-reads match target disassembly.

### Caller argument setup and branch reconstruction

Caller sub_480A4 (0x480A4):

1. Saves PR and GBR to stack; loads GBR = 0xFFFF1D99 (from off_48198)
2. Allocates 4 bytes stack space (`add #-4, r15` at 0x480AC)
3. r0 = RAM[0xFFFF1DC0] via GBR-relative disp 0x27 (0x480AE); r5 = r0 zero-extended (0x480B2)
4. r6 = 0xFFFF84D4 (word_4817E); r2 = RAM[0x55 + 0xFFFF84D4] = RAM[0xFFFF8529] (0x480B6); `tst r2,r2` (0x480B8)
5. If r2 != 0 → bt loc_480C0; else → loc_48206 (exit, no table read)
6. **loc_480C0:** r6 = 0xFFFF85FF (word_48180); r0 = RAM[0xFFFF8600] via `mov.b @(1,r6)` (0x480C2); `tst #0x80, r0` (0x480C4)
7. If bit 7 set → bt loc_480CC; else → loc_48206 (exit)
8. **loc_480CC:** r7 = 0xFFFF860B (word_48182); r0 = RAM[0xFFFF860B] via `mov.b @r7` (0x480CE); `tst #8, r0`
9. If bit 3 set → bt loc_480D8; else → loc_48206 (exit)
10. **loc_480D8:** r0 = r5 (index); `tst #8, r0`
11. If bit 3 of index set → bf loc_480F0 (skip flag write); else:
12. r7 = 0xFFFF1F9A (off_481B8); r2 = 0x64 ('d'); r0 = 0x41 ('A'); RAM[0x41 + 0xFFFF1F9A] = RAM[0xFFFF1FDB] = 0x64 ('d') (0x480E4)
13. r0 = r5 | 8; `exts.b r0, r5` (sign-extend index with bit 3 set) (0x480EA–0x480EE)
14. bra loc_48156
15. **loc_480F0:** r7 = 0xFFFF1F9A; r2 = RAM[0x41 + 0xFFFF1F9A] = RAM[0xFFFF1FDB] (0x480F4); `tst r2,r2`
16. If r2 == 0 → bf loc_48156 (skip table read); else continue
17. r4 = 0xFFFF859C (word_48184); r6 = IVECT1 (invalid sentinel)
18. r0 = RAM[0xFFFF859C + 0x16] = RAM[0xFFFF85B2] via `mov.w @(h'16,r4)` (0x480FE); r2 = r0 zero-extended (0x48100)
19. r2 += -96 (`add #-96, r2` at 0x48102); `cmp/gt r2, r6` (r6=IVECT1); `addc r6, r2` (0x48106); `shar r2` (arithmetic shift right, divide by 2) (0x48108)
20. `cmp/pz r2`; if positive/zero → loc_48110; else r2 = IVECT1 (0x4810E)
21. **loc_48110:** r6 = 0xFFFFFFFF; `extu.b r6, r6` (= 0xFF); `cmp/gt r6, r2`; if r2 > 0xFF → r2 = 0xFF (0x48118); clamp upper
22. r5 = r2 (clamped index 0–255) (0x4811A)
23. r4 = 0x0EB30 (off_481BC — table base); r2 = 0x22E10 (off_481C0 — helper)
24. `jsr @r2` at 0x48120 — calls sub_22E10 with r4=table base, r5=index

### Helper sub_22E10 (0x22E10)

Different from sub_22DF8 (used in WO90168/WO90169):
1. `mov.w word_22E22, r0` at 0x22E10 — r0 = 0xF0 (240, max valid index)
2. `extu.b r5, r5` at 0x22E12 — zero-extend index byte
3. `cmp/hs r0, r5` at 0x22E14 — if index >= 240, return invalid
4. `bt locret_22E1E` at 0x22E16 — return rts
5. `mov.l off_22E24, r6` at 0x22E18 — r6 = address of loc_2350C (0x0002350C)
6. `jmp @r6` at 0x22E1A — jump to table lookup at loc_2350C

loc_2350C applies the same bit-reversal/rotation index transform as sub_22DF8's loc_23508, then reads a table byte (or word) and optionally interpolates via sub_231C8.

### Post-call processing (after helper returns at 0x48122)

25. r5 = r5 zero-extended (index); r2 = r0 (helper result byte) zero-extended (0x48124)
26. r4 = 0xFFFF1054 (off_481C4); r0 = 0x032E (word_48186); r2 += -128 (`add #-128, r2` at 0x4812A) — adjust helper result by -128
27. r6 = RAM[0xFFFF1054 + 0x032E] = RAM[0xFFFF1382] via `mov.w @(r0,r4)` (0x4812C) — read existing word value
28. r0 = RAM[0xFFFF1DC0] via GBR-relative disp 0x27 (0x4812E); r6 = r6 zero-extended (0x48130); r6 = r6 + r2 (0x48132) — add adjusted result to existing value
29. r5 = r0 (save RAM[0xFFFF1DC0]) (0x48134); `cmp/pz r6`; if r6 positive/zero → loc_4813E; else r6 = IVECT1 (0x4813C)
30. **loc_4813E:** r2 = 0xFFFFFFFF; `extu.w r2, r2` (= 0xFFFF); `cmp/gt r2, r6`; if r6 > 0xFFFF → r6 = 0xFFFF (0x48146); clamp upper
31. **loc_48148:** r4 = 0xFFFF1054; r2 = 0x64 ('d'); r0 = 0x032E; r7 = 0xFFFF1F9A
32. `mov.w r6, @(r0,r4)` at 0x48150 — **RAM[0xFFFF1382] = r6** (word store of adjusted helper result + existing value)
33. r0 = 0x41 ('A'); RAM[0x41 + 0xFFFF1F9A] = RAM[0xFFFF1FDB] = 0x64 ('d') (0x48154)
34. Falls through to loc_48156 for further processing (comparison against word at off_481C8=0x9318, etc.)

### Discrepancy: resolver missed post-write

The resolver records `post-writes=[]` and catalog `dest: "-"`, but target disassembly confirms a **word write to RAM[0xFFFF1382] at PC 0x48150** (the helper result, adjusted by -128, is added to the existing RAM[0xFFFF1382] value and stored back). This is a read-modify-write, not a simple store.

### Snapshot alias links

Resolver aliases (from RAM[0xFFFF8600] and RAM[0xFFFF860B]):
- 0xFFFF85DA ← 0xFFFF85B2 (word read source)
- 0xFFFF8603 ← 0xFFFF8600; 0xFFFF8606 → 0xFFFF8600; plus 0xFFFF8ABC, 0xFFFF946A → 0xFFFF8600
- 0xFFFF860D ← 0xFFFF860B; 0xFFFF860F → 0xFFFF860B; plus 0xFFFF8AC8, 0xFFFF8D7C, 0xFFFF9278, 0xFFFF9468, 0xFFFF9497, 0xFFFF9F3A → 0xFFFF860B

Shared RAM aliases do not establish physical units.

### OBD / index joins

Resolver `axis_query_register.status: no_exact_map_and_callsite_row` — no exact axis mapping. No OBD PID or DTC joins attached to this call record.

### Existing catalog evidence

- Tier: Reader-Verified
- Reader: 0x48120(sub_480A4:sub_22E10)
- Query: -
- Expr: -
- Dest: -
- Downstream: -
- `is_target_proof: false`

**Note:** Catalog `dest: "-"` is incomplete — target code confirms post-write to RAM[0xFFFF1382] at 0x48150.

## Consumers and downstream

Post-call RAM word write to 0xFFFF1382 at 0x48150 — confirmed in target ROM. Catalog lists downstream as "-" (no consumer identified). No further stores, DMA, or MMIO writes observed within traced window for the table-result path. The function continues with comparison logic (0x48156+) against a value at off_481C8=0x9318 and branching to loc_481D0, but that operates on separate control data.

## Unresolved boundary

- Table physical function: unknown (raw 16×uint8 curve, values 128/128/128/130/131/131/134/134/134/134/138/142/255/255/255/255, monotonically non-decreasing, saturates at 0xFF)
- Physical axis/query domain: not established (`axis_query_register.status: no_exact_map_and_callsite_row`)
- Downstream consumer: none cataloged ("-")
- RAM source cells 0xFFFF8600, 0xFFFF860B, 0xFFFF85B2 live in runtime RAM; values not present in ROM image
- `is_target_proof=false` for all resolver evidence
- Table read path uses bit-transformed indexing (not linear); exact entry selected by index cannot be determined without runtime index value
- Helper 0x22E10 differs from 0x22DF8 (max index 240 vs 224); both share loc_2350x lookup core

## Deliverables

- `EVIDENCE/EL19A_WO90170_TRACE_V1.md` — this report
- `EVIDENCE/EL19A_WO90170_TRACE_V1.tsv` — single callsite, one path
- Checkpoint appended below

## Acceptance

- [x] Target bytes and geometry revalidated (0x0EB30, 16×uint8, verified in ROM)
- [x] Every resolver call checked against target reads (0x48120 verified, all 3 pre-reads match evidence)
- [x] Caller arguments, branches, query producers, output stores and first consumers traced or bounded
- [x] Shared-reader grouping validated without semantic propagation across roots
- [x] No unsupported units, names, donor semantics or XML changes
- [ ] Deliverables and checkpoint read back from main (pending publication)

## Checkpoint

Claim commit: `a3680423` (origin/main). Trace report written locally. TSV written locally. Remote readback verification pending push of this report and TSV.

## Findings disposition

**RECORD_ONLY** — Routine trace of a single unresolved dynamic-surface root. Table has a confirmed post-write to RAM[0xFFFF1382] (word, read-modify-write) but no downstream consumer cataloged; physical axis and function remain unresolved. Catalog `dest: "-"` corrected to `FFFF1382:w@48150` based on target disassembly.
