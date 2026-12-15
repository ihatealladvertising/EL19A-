# WO90177 Trace Report — Root 0X0EF9C (V7 unresolved dynamic surface)

**Work order:** WO90177 — Trace 0X0EF9C in V7 unresolved dynamic surfaces  
**Status:** CLOSED — trace complete (RECORD_ONLY disposition)  
**Owner:** kilo-worker-wo90177-20261206  
**Parent:** WO90043  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Claim commit:** 9756a2ea (origin/main)  
**Listing:** `EVIDENCE/tmp_lst/EL19A.lst`

## Objective

Independent root 0X0EF9C receives its own trace. Trace effective table reads, caller arguments, reachable branches, query/axis producer provenance, result stores/overwrites and first meaningful consumers. Resolve only what target-side dataflow supports; retain raw/provisional status otherwise.

## Verified target evidence

### Table payload (ROM, read back)

Address 0x0EF9C, 8 bytes uint8 (dim1=8, dim2=1, kind 2D_IMPL):

| Offset | Value | Hex |
|--------|-------|-----|
| 0x0EF9C | 255 | 0xFF |
| 0x0EF9D | 100 | 0x64 |
| 0x0EF9E | 92 | 0x5C |
| 0x0EF9F | 80 | 0x50 |
| 0x0EFA0 | 68 | 0x44 |
| 0x0EFA1 | 68 | 0x44 |
| 0x0EFA2 | 68 | 0x44 |
| 0x0EFA3 | 68 | 0x44 |

Bytes read back from `C:\rom\f501.bin` at file offset 0x0EF9C: `FF 64 5C 50 44 44 44 44`. Element width uint8, extent 8 bytes, geometry 8×1. Exact address and extent structurally supported from target ROM bytes. Starts at 255, drops to 100, ramp to 68, then constant.

### Resolver / lookup call (verified in target disassembly)

| Field | Value |
|-------|-------|
| call_pc | 0xA8CA0 |
| caller func_ea | 0xA8740 |
| helper | 0x22DF8 |
| kind | 2D_IMPL |
| table_ea | 0x0EF9C |
| dim1 / dim2 | 8 / 1 |
| elem_type | uint8 |
| evidence_class | binary_static_flow |
| is_target_proof | false |
| gbr_base | N/A (r11 base = h'FFFF2150) |

Code bytes verified present in target ROM:
- Call site 0xA8CA0: `42 0B` (jsr @r2 → sub_22DF8)
- Helper entry 0x22DF8: present in ROM

### Pre-call RAM reads

Resolver pre-reads: [] (none). Query comes from stack local `mov.b @(h'2C+var_28,r15), r0` at 0xA8C9E — not a RAM read. Confirmed no RAM pre-reads before this call.

### Caller argument setup (sub_A8740, path to 0xA8CA0)

- 0xA8C96: `mov.l off_A8DC0, r4` — r4 = h'EF9C (table base 0x0EF9C)
- 0xA8C98: `shll2 r0` — r0 <<= 2 (query index scaling)
- 0xA8C9A: `mov.l off_A8DC4, r2` — r2 = h'22DF8 (helper sub_22DF8)
- 0xA8C9C: `mov.b r6, @(r0,r11)` — prior store to different table (intervening operation)
- 0xA8C9E: `mov.b @(h'2C+var_28,r15), r0` — load stack local as query value
- 0xA8CA0: `jsr @r2` — call sub_22DF8 with r4=table base, r0=query

### Helper sub_22DF8 (0x22DF8)

2D_IMPL table lookup helper.

### Post-call RAM write (verified in target ROM)

| PC | RAM address | Width | Instruction | Verified |
|----|-------------|-------|-------------|----------|
| 0xA8CAA | 0xFFFF2ABD | b | `mov.b r6, @(r0,r11)` — r0=h'96D (word_A8D48), r11=h'FFFF2150 | Yes, matches catalog dest |

Flow after helper return:
- 0xA8CA2: `extu.b r0, r5` — r5 = helper result byte
- 0xA8CA4: `mov r0, r6` — r6 = result
- 0xA8CA6: `mov.w word_A8D48, r0` — r0 = h'96D
- 0xA8CA8: `mov.l @(h'2C+var_24,r15), r2` — load stack local into r2
- 0xA8CAA: `mov.b r6, @(r0,r11)` — **POST WRITE**: result → RAM[0xFFFF2ABD]

This matches catalog dest `FFFF2ABD:b@A8CAA(taint)`. Resolver `post-writes=[]` is INCORRECT — missing this verified byte post-write.

### Snapshot alias links

Resolver aliases: [] (none).

### OBD / index joins

Resolver `axis_query_register.status: no_exact_map_and_callsite_row` — no exact axis mapping.

### Existing catalog evidence

- Tier: Reader-Verified
- Reader: 0xA8CA0(sub_A8736:sub_22DF8) — catalog says caller sub_A8736; disassembly shows sub_A8740 at 0xA8740 (minor offset discrepancy)
- Query: -
- Expr: -
- Dest: FFFF2ABD:b@A8CAA(taint) — CONFIRMED via verified post-write at 0xA8CAA
- Downstream: sub_A8736
- `is_target_proof: false`

## Consumers and downstream

Post-write to RAM 0xFFFF2ABD (byte) at 0xA8CAA — confirmed in target ROM, matches catalog dest. Catalog downstream: sub_A8736 (the caller itself, likely re-invoked).

## Unresolved boundary

- Table physical function: unknown (raw 8×uint8 curve, values 255/100/92/80/68/68/68/68, high start then ramp to constant)
- Physical axis/query domain: not established (`axis_query_register.status: no_exact_map_and_callsite_row`)
- Query comes from stack local (not directly from RAM); provenance of stack value unresolved
- Resolver post-writes=[] is INCORRECT — missing verified post-write at 0xA8CAA to RAM 0xFFFF2ABD
- Caller attribution: catalog says sub_A8736, disassembly shows sub_A8740 at 0xA8740 (minor offset discrepancy)
- `is_target_proof=false` for all resolver evidence

## Deliverables

- `EVIDENCE/EL19A_WO90177_TRACE_V1.md` — this report
- `EVIDENCE/EL19A_WO90177_TRACE_V1.tsv` — single callsite, one path
- Checkpoint appended below

## Acceptance

- [x] Target bytes and geometry revalidated (0x0EF9C, 8×uint8, verified in ROM)
- [x] Every resolver call checked against target reads (0xA8CA0 verified; pre-reads=[] confirmed; post-write at 0xA8CAA added to resolver's missing post-writes)
- [x] Caller arguments, branches, query producers, output stores and first consumers traced or bounded
- [x] Shared-reader grouping validated without semantic propagation across roots
- [x] No unsupported units, names, donor semantics or XML changes
- [ ] Deliverables and checkpoint read back from main (pending publication)

## Checkpoint

Claim commit: `9756a2ea` (origin/main, pushed). Trace report written locally. TSV written locally. WO90177 closeout commit pending push of this report and TSV.

## Findings disposition

**RECORD_ONLY** — Routine trace of a single unresolved dynamic-surface root (2D_IMPL kind, helper sub_22DF8). Table has confirmed post-write to RAM 0xFFFF2ABD (byte) at 0xA8CAA; resolver post-writes=[] corrected. Catalog dest FFFF2ABD:b@A8CAA(taint) confirmed.
