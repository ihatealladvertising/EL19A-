# WO90169 Trace Report — Root 0X0EA90 (V7 unresolved dynamic surface)

**Work order:** WO90169 — Trace 0X0EA90 in V7 unresolved dynamic surfaces  
**Status:** CLOSED — trace complete (RECORD_ONLY disposition)  
**Owner:** kilo-worker-wo90169-20261206  
**Parent:** WO90043  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Claim commit:** bc1d3165 (pushed to origin/main)  
**Listing:** `EVIDENCE/tmp_lst/EL19A.lst`

## Objective

Independent root 0X0EA90 receives its own trace. Trace effective table reads, caller arguments, reachable branches, query/axis producer provenance, result stores/overwrites and first meaningful consumers. Resolve only what target-side dataflow supports; retain raw/provisional status otherwise.

## Verified target evidence

### Table payload (ROM, read back)

Address 0x0EA90, 8 bytes uint8 (dim1=8, dim2=1, kind 2D_IMPL):

| Offset | Value | Hex |
|--------|-------|-----|
| 0x0EA90 | 0 | 0x00 |
| 0x0EA91 | 0 | 0x00 |
| 0x0EA92 | 0 | 0x00 |
| 0x0EA93 | 4 | 0x04 |
| 0x0EA94 | 7 | 0x07 |
| 0x0EA95 | 10 | 0x0A |
| 0x0EA96 | 13 | 0x0D |
| 0x0EA97 | 16 | 0x10 |

Bytes read back from `C:\rom\f501.bin` at file offset 0x0EA90: `00 00 00 04 07 0A 0D 10`. Element width uint8, extent 8 bytes, geometry 8×1. Exact address and extent structurally supported from target ROM bytes. Monotonically increasing (0→16).

### Resolver / lookup call (verified in target disassembly)

| Field | Value |
|-------|-------|
| call_pc | 0x4DED2 |
| caller func_ea | 0x4DDF6 |
| helper | 0x22DF8 |
| kind | 2D_IMPL |
| table_ea | 0x0EA90 |
| dim1 / dim2 | 8 / 1 |
| elem_type | uint8 |
| evidence_class | binary_static_flow |
| is_target_proof | false |
| gbr_base | 0xFFFF1D99 |

Code bytes verified present in target ROM:
- Caller entry 0x4DDF6: `4F 22 4F 12 4F 13 D0 6A 40 1E`
- Call site 0x4DED2: `42 0B 65 5C 66 03 D5 3A 45 08 D2 3A DC 32`
- Helper entry 0x22DF8: `90 07 65 5C 35 02 89 02 D6 02 46 2B`

### Pre-call RAM reads

| PC | RAM address | Width | Mode | Verified addressing |
|----|-------------|-------|------|---------------------|
| 0x4DE72 | 0xFFFF1DF1 | b | GBR-relative | GBR=0xFFFF1D99, disp=0x58 → 0xFFFF1DF1 |
| 0x4DE9C | 0xFFFF860B | b | direct | r6=0xFFFF860B from word_4DF8A |
| 0x4DEA6 | 0xFFFF1DF0 | b | GBR-relative | GBR=0xFFFF1D99, disp=0x57 → 0xFFFF1DF0 |
| 0x4DEB4 | 0xFFFF84B8 | b | indexed | r2=0xFFFF84B4 from word_4DF8C, +4 → 0xFFFF84B8 |

### Caller argument setup and branch reconstruction

Caller sub_4DDF6 (0x4DDF6) performs a multi-stage computation:

1. Saves r10–r14, PR, MACL, GBR to stack; loads GBR = 0xFFFF1D99 (from off_4DFA8)
2. r10 = 0xFFFF859C (word_4DE88); reads r13 = RAM[0xFFFF85A9] via `mov.b @(0xD,r10)` (0x4DE04)
3. Reads r0 = RAM[0xFFFF1DF0] via GBR-relative disp 0x57 (0x4DE08); tests bit 2 (`tst #4,r0` at 0x4DE0A)
4. If bit 2 set → loc_4DE10; else r13 += 2 (0x4DE0E)
5. **loc_4DE10:** r11 = 0x00008861 (off_4DFAC); r2 = RAM[0x00008861] (direct read); cmp/hs r2,r13 — if RAM[0x8861] >= r13 → loc_4DE20
6. If not: sets/clears flag byte at RAM[0xFFFF1DF0] via GBR-relative (and.b #0xFB at 0x4DE1E — clears bit 2)
7. **loc_4DE20:** or.b #4, @(r0,GBR) at 0x4DE20 — sets bit 2 at RAM[0xFFFF1DF0]
8. **loc_4DE22:** r2 = 0xFFFF84D4 (word_4DE92); r12 = RAM[0xFFFF8529] via `mov.b @(r0,r2)` where r0=0x55 (0x4DE26)
9. Reads r0 = RAM[0xFFFF1DF1] via GBR-relative disp 0x58 (0x4DE28); tests bit 5 (`tst #0x20,r0` at 0x4DE2C)
10. If bit 5 set → loc_4DE3A; else r13 = r12
11. **loc_4DE3A:** r6 = 0x000087AA (off_4DFB0); r2 = RAM[0x000087AA] (direct); r13 = r13 + r2 (0x4DE38)
12. r0 = RAM[0x00008865] via `mov.b @(4,r11)` (0x4DE3A); cmp/hi r2,r13 — if RAM[0x8865] > r13 → loc_4DE48
13. If not: clears bit 5 at RAM[0xFFFF1DF0] (and.b #0xDF at 0x4DE46)
14. **loc_4DE48:** or.b #0x20, @(r0,GBR) at 0x4DE48 — sets bit 5 at RAM[0xFFFF1DF0]
15. **loc_4DE4A:** re-reads RAM[0xFFFF1DF1]; tests bit 7 (`tst #0x80,r0` at 0x4DE4C)
16. If bit 7 set → loc_4DE58; else adds RAM[0x000087AA] to r12 (0x4DE54–0x4DE56)
17. **loc_4DE58:** r0 = RAM[0x00008864] via `mov.b @(3,r11)`; cmp/hs r2,r12 — if RAM[0x8864] >= r12 → loc_4DE66
18. If not: clears bit 7 at RAM[0xFFFF1DF0] (and.b #0x7F at 0x4DE64)
19. **loc_4DE66:** or.b #0x80, @(r0,GBR) at 0x4DE66 — sets bit 7 at RAM[0xFFFF1DF0]
20. **loc_4DE68:** r0 = RAM[0xFFFF1DF0]; tests bit 2 (`tst #4,r0` at 0x4DE6C); r12 = r0
21. If bit 2 set → loc_4DE7C; else checks RAM[0xFFFF1DF1] bit 7; if clear → loc_4DE80, if set → loc_4DE94
22. **loc_4DE7C:** tests RAM[0xFFFF1DF1] bit 5; if set → loc_4DE94
23. **loc_4DE80:** r0 = r12; bra loc_4DE98; delay slot `or #1,r0` — sets bit 0
24. **loc_4DE94:** r0 = r12; `and #0xFE,r0` — clears bit 0
25. **loc_4DE98:** r6 = 0xFFFF860B (word_4DF8A); stores r0 back to RAM[0xFFFF1DF0] (0x4DE9A); r0 = RAM[0xFFFF860B] (direct)
26. Tests bit 3 of RAM[0xFFFF860B]; if set → loc_4DEA6; else → loc_4E010 (exit path, no table read)
27. **loc_4DEA6:** re-reads RAM[0xFFFF1DF0]; tests bit 0; if clear → loc_4DEB0; else → loc_4E010
28. **loc_4DEB0:** r2 = 0xFFFF84B4 (word_4DF8C); r5 = 0xFFFFFF40 (-64) (word_4DF8E); r0 = RAM[0xFFFF84B8] via `mov.b @(4,r2)`; r6 = r0 (extu.b); r2 = r6 - 64; clamps to >= 0; r5 = clamped byte
29. r4 = 0x0EA90 (off_4DFB4 — table base); r5 = r5 << 2 (index*4, shll2 at 0x4DECC); r2 = 0x22DF8 (off_4DFB8 — helper); r12 = 0xFFFF1054 (off_4DF9C)
30. `jsr @r2` at 0x4DED2 — calls sub_22DF8 with r4=table base, r5=index

### Helper sub_22DF8 (0x22DF8)

Same helper as WO90168: validates index < 224, performs bit-transformed indexed lookup (5× shlr/rotcr on low 5 bits), optional interpolation via sub_231C8, returns byte in r0.

### Post-call RAM writes

| PC | RAM address | Width | Instruction | Verified |
|----|-------------|-------|-------------|----------|
| 0x4DEDE | 0xFFFF12FD | b | `mov.b r6,@(r0,r12)` — r0=0x02A9, r12=0xFFFF1054 → 0xFFFF1054+0x02A9=0xFFFF12FD | Yes, in target ROM |

Catalog evidence confirms `dest: FFFF12FD:b@4DEDE(taint)`.

### Snapshot alias links

Resolver aliases (all derived from RAM[0xFFFF860B]):
- 0xFFFF84BF ← 0xFFFF84B8
- 0xFFFF860D ← 0xFFFF860B
- 0xFFFF860F → 0xFFFF860B
- 0xFFFF8AC8 → 0xFFFF860B
- 0xFFFF8D7C → 0xFFFF860B
- 0xFFFF9278 → 0xFFFF860B
- 0xFFFF9468 → 0xFFFF860B
- 0xFFFF9497 → 0xFFFF860B
- 0xFFFF9F3A → 0xFFFF860B

Shared RAM aliases do not establish physical units.

### OBD / index joins

Resolver `axis_query_register.status: no_exact_map_and_callsite_row` — no exact axis mapping. No OBD PID or DTC joins attached to this call record.

### Existing catalog evidence

- Tier: Reader-Verified
- Reader: 0x4DED2(sub_4DDEC:sub_22DF8)
- Query: -
- Expr: -
- Dest: FFFF12FD:b@4DEDE(taint)
- Downstream: -
- `is_target_proof: false`

## Consumers and downstream

Post-call RAM write to 0xFFFF12FD (byte) at 0x4DEDE — confirmed in target ROM. Catalog lists downstream as "-" (no consumer identified). No further stores, DMA, or MMIO writes observed within traced window for the table-result path. The function continues after the store with additional processing (loop over a byte array at 0xE066, comparison, call to sub_22494 at 0x4DF58) but those operate on separate data, not the table lookup result.

## Unresolved boundary

- Table physical function: unknown (raw 8×uint8 curve, values 0/0/0/4/7/10/13/16, monotonically increasing)
- Physical axis/query domain: not established (`axis_query_register.status: no_exact_map_and_callsite_row`)
- Downstream consumer: none cataloged ("-")
- RAM source cells 0xFFFF1DF1, 0xFFFF860B, 0xFFFF1DF0, 0xFFFF84B8 live in runtime RAM; values not present in ROM image
- `is_target_proof=false` for all resolver evidence
- Table read path uses bit-transformed indexing (not linear); exact entry selected by index cannot be determined without runtime index value

## Deliverables

- `EVIDENCE/EL19A_WO90169_TRACE_V1.md` — this report
- `EVIDENCE/EL19A_WO90169_TRACE_V1.tsv` — single callsite, one path
- Checkpoint appended below

## Acceptance

- [x] Target bytes and geometry revalidated (0x0EA90, 8×uint8, verified in ROM)
- [x] Every resolver call checked against target reads (0x4DED2 verified, GBR-relative reads match evidence RAM addresses)
- [x] Caller arguments, branches, query producers, output stores and first consumers traced or bounded
- [x] Shared-reader grouping validated without semantic propagation across roots
- [x] No unsupported units, names, donor semantics or XML changes
- [ ] Deliverables and checkpoint read back from main (pending publication)

## Checkpoint

Claim commit: `bc1d3165` (origin/main). Trace report written locally. TSV written locally. Remote readback verification pending push of this report and TSV.

## Findings disposition

**RECORD_ONLY** — Routine trace of a single unresolved dynamic-surface root. Table has a confirmed post-write to RAM 0xFFFF12FD but no downstream consumer cataloged; physical axis and function remain unresolved.
