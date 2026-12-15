# WO90178 Trace Report — Root 0X0EFFC (V7 unresolved dynamic surface)

**Work order:** WO90178 — Trace 0X0EFFC in V7 unresolved dynamic surfaces  
**Status:** CLOSED — trace complete (RECORD_ONLY disposition)  
**Owner:** kilo-worker-wo90178-20261206  
**Parent:** WO90043  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Claim commit:** 19b269a9 (origin/main)  
**Listing:** `EVIDENCE/tmp_lst/EL19A.lst`

## Objective

Independent root 0X0EFFC receives its own trace. Trace effective table reads, caller arguments, reachable branches, query/axis producer provenance, result stores/overwrites and first meaningful consumers. Resolve only what target-side dataflow supports; retain raw/provisional status otherwise.

## Verified target evidence

### Table payload (ROM, read back)

Address 0x0EFFC, 8 bytes uint8 (dim1=8, dim2=1, kind 2D_IMPL):

| Offset | Value | Hex |
|--------|-------|-----|
| 0x0EFFC | 34 | 0x22 |
| 0x0EFFD | 18 | 0x12 |
| 0x0EFFE | 6 | 0x06 |
| 0x0EFFF | 2 | 0x02 |
| 0x0F000 | 0 | 0x00 |
| 0x0F001 | 0 | 0x00 |
| 0x0F002 | 0 | 0x00 |
| 0x0F003 | 0 | 0x00 |

Bytes read back from `C:\rom\f501.bin` at file offset 0x0EFFC: `22 12 06 02 00 00 00 00`. Element width uint8, extent 8 bytes, geometry 8×1. Exact address and extent structurally supported from target ROM bytes. Decreasing ramp to zeros.

### Resolver / lookup calls (all three verified in target disassembly)

| # | call_pc | caller | helper | kind | pre-reads (verified) |
|---|---------|--------|--------|------|---------------------|
| 1 | 0x3F408 | sub_3F3FC (0x3F3FC) | sub_22DF8 | 2D_IMPL | 0x3F404 → RAM 0xFFFF84B8 (b) |
| 2 | 0x647B8 | sub_647A4 (0x647A4) | sub_22DF8 | 2D_IMPL | 0x647AA → RAM 0xFFFF8600 (b); 0x647B4 → RAM 0xFFFF84B8 (b) |
| 3 | 0x647D6 | sub_647A4 (0x647A4) | sub_22DF8 | 2D_IMPL | 0x647AA → RAM 0xFFFF8600 (b); 0x647B4 → RAM 0xFFFF84B8 (b); 0x647D2 → RAM 0xFFFF84B8 (b) |

All `jsr @r2 ; sub_22DF8` confirmed in target ROM. All three use helper sub_22DF8, kind 2D_IMPL, table 0x0EFFC, 8×uint8.

### Callsite 1 detail (0x3F408, sub_3F3FC)

- 0x3F400: `mov.w word_3F458, r5` — r5 = h'FFFF84B4
- 0x3F402: `mov.l off_3F460, r4` — r4 = h'EFFC (table base)
- 0x3F404: `mov.b @(4,r5), r0` — **PRE-READ**: r0 = RAM[0xFFFF84B8] (query value)
- 0x3F406: `mov.l off_3F464, r2` — r2 = h'22DF8 (helper)
- 0x3F408: `jsr @r2` — call sub_22DF8
- After: 0x3F40A: `extu.b r0, r5` — r5 = result; result consumed in further math, no persistent RAM post-write

Resolver post-writes=[] correct for callsite 1.

### Callsite 2 detail (0x647B8, sub_647A4, path A)

- 0x647AA: `mov.b @(1,r6), r0` — r6 = h'FFFF85FF, **PRE-READ**: r0 = RAM[0xFFFF8600]
- 0x647AC: `tst #h'40, r0` — test bit 6
- 0x647AE: `bt loc_647C0` — branch if set (takes path B, skips callsite 2)
- Path A (bit not set):
  - 0x647B0: `mov.w word_6489C, r5` — r5 = h'FFFF84B4
  - 0x647B2: `mov.l off_64980, r4` — r4 = h'EFFC (table base)
  - 0x647B4: `mov.b @(4,r5), r0` — **PRE-READ**: r0 = RAM[0xFFFF84B8] (query value)
  - 0x647B6: `mov.l off_64984, r2` — r2 = h'22DF8 (helper)
  - 0x647B8: `jsr @r2` — call sub_22DF8
- After: 0x647BA: `extu.b r0, r5` — r5 = result; `bra loc_64802`; no persistent RAM post-write

Resolver post-writes=[] correct for callsite 2.

### Callsite 3 detail (0x647D6, sub_647A4, path B)

- Path B (from loc_647C0, when bit 6 test at 0x647AC was set):
  - 0x647CE: `mov.w word_6489C, r5` — r5 = h'FFFF84B4
  - 0x647D0: `mov.l off_64980, r4` — r4 = h'EFFC (table base)
  - 0x647D2: `mov.b @(4,r5), r0` — **PRE-READ**: r0 = RAM[0xFFFF84B8] (query value)
  - 0x647D4: `mov.l off_64984, r2` — r2 = h'22DF8 (helper)
  - 0x647D6: `jsr @r2` — call sub_22DF8
- After: 0x647D8: `extu.b r0, r5` — r5 = result; `extu.b r0, r6` — r6 = result; consumed in further math, no persistent RAM post-write

Resolver post-writes=[] correct for callsite 3.

### Snapshot alias links

Resolver aliases (all callsites):
- 0xFFFF84BF ← 0xFFFF84B8 (RAM 0xFFFF84B8 aliased from 0xFFFF84BF)
- For callsites 2–3 additionally: 0xFFFF8603 ← 0xFFFF8600, 0xFFFF8606 → 0xFFFF8600, 0xFFFF8ABC → 0xFFFF8600, 0xFFFF946A → 0xFFFF8600

### OBD / index joins

Resolver `axis_query_register.status: no_exact_map_and_callsite_row` — no exact axis mapping for any callsite.

### Existing catalog evidence

- Tier: Reader-Verified
- Reader: 0x3F408(sub_3F3FC:sub_22DF8); 0x647B8(sub_647A4:sub_22DF8); 0x647D6(sub_647A4:sub_22DF8)
- Query: r5<-FFFF84B8
- Expr: -
- Dest: -
- Downstream: -
- `is_target_proof: false`

### Resolver accuracy assessment

- Pre-reads: All three callsites' pre-reads verified correct in target disassembly.
- Post-writes: `post-writes=[]` correct for all three callsites — results go to registers, consumed in further math, no persistent RAM post-write.
- No post-write corrections needed for WO90178.

## Consumers and downstream

No persistent RAM post-writes for any callsite. Results consumed in register-level math. Catalog downstream null (no consumer identified). Downstream sub_647A4 is itself a caller (callsite 2 and 3 share this caller).

## Unresolved boundary

- Table physical function: unknown (raw 8×uint8 curve, values 34/18/6/2/0/0/0/0, decreasing ramp to zeros)
- Physical axis/query domain: not established (`axis_query_register.status: no_exact_map_and_callsite_row`)
- Query sources RAM 0xFFFF84B8 and RAM 0xFFFF8600 live in runtime RAM; values not present in ROM image
- Path B (callsite 3) is conditionally reached based on RAM[0xFFFF8600] bit 6 test
- Downstream consumer: none cataloged (null)
- `is_target_proof=false` for all resolver evidence

## Deliverables

- `EVIDENCE/EL19A_WO90178_TRACE_V1.md` — this report
- `EVIDENCE/EL19A_WO90178_TRACE_V1.tsv` — three callsites, one row per path
- Checkpoint appended below

## Acceptance

- [x] Target bytes and geometry revalidated (0x0EFFC, 8×uint8, verified in ROM)
- [x] Every resolver call checked against target reads (all 3 callsites verified; all pre-reads confirmed)
- [x] Caller arguments, branches, query producers, output stores and first consumers traced or bounded
- [x] Shared-reader grouping validated without semantic propagation across roots
- [x] No unsupported units, names, donor semantics or XML changes
- [ ] Deliverables and checkpoint read back from main (pending publication)

## Checkpoint

Claim commit: `19b269a9` (origin/main, pushed). Trace report written locally. TSV written locally. WO90178 closeout commit pending push of this report and TSV.

## Findings disposition

**RECORD_ONLY** — Trace of a single unresolved dynamic-surface root (2D_IMPL kind, helper sub_22DF8) with three callsites (0x3F408, 0x647B8, 0x647D6) in two callers (sub_3F3FC, sub_647A4). No persistent RAM post-writes for any callsite; physical axis and function remain unresolved. Resolver pre-reads and post-writes=[] all confirmed correct.
