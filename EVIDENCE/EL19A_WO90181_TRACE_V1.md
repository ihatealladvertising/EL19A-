# WO90181 Trace Report — Root 0X0F0E6 (V7 unresolved dynamic surface)

**Work order:** WO90181 — Trace 0X0F0E6 in V7 unresolved dynamic surfaces  
**Status:** CLOSED — trace complete (RECORD_ONLY disposition)  
**Owner:** kilo-worker-wo90181-20261206  
**Parent:** WO90043  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Claim commit:** 090609bf (origin/main)  
**Listing:** `EVIDENCE/tmp_lst/EL19A.lst`

## Objective

Independent root 0X0F0E6 receives its own trace. Trace effective table reads, caller arguments, reachable branches, query/axis producer provenance, result stores/overwrites and first meaningful consumers. Resolve only what target-side dataflow supports; retain raw/provisional status otherwise.

## Verified target evidence

### Table payload (ROM, read back)

Address 0x0F0E6, 8 bytes uint8 (dim1=8, dim2=1, kind 2D_IMPL):

| Offset | Value | Hex |
|--------|-------|-----|
| 0x0F0E6 | 180 | 0xB4 |
| 0x0F0E7 | 120 | 0x78 |
| 0x0F0E8 | 60 | 0x3C |
| 0x0F0E9 | 20 | 0x14 |
| 0x0F0EA | 20 | 0x14 |
| 0x0F0EB | 20 | 0x14 |
| 0x0F0EC | 20 | 0x14 |
| 0x0F0ED | 20 | 0x14 |

Bytes read back from `C:\rom\f501.bin` at file offset 0x0F0E6: `B4 78 3C 14 14 14 14 14`. Element width uint8, extent 8 bytes, geometry 8×1. Exact address and extent structurally supported from target ROM bytes. High start (180), rapid decay to 20 constant.

### Resolver / lookup call (verified in target disassembly)

| Field | Value |
|-------|-------|
| call_pc | 0xAC654 |
| caller func_ea | 0xAC5E2 |
| helper | 0x22DF8 |
| kind | 2D_IMPL |
| table_ea | 0x0F0E6 |
| dim1 / dim2 | 8 / 1 |
| elem_type | uint8 |
| evidence_class | binary_static_flow |
| is_target_proof | false |
| gbr_base | N/A (r6 base = h'FFFF2150) |

Code bytes verified present in target ROM:
- Call site 0xAC654: `42 0B` (jsr @r2 → sub_22DF8)
- Helper entry 0x22DF8: present in ROM

### Pre-call RAM reads

| PC | RAM address | Width | Mode | Verified |
|----|-------------|-------|------|----------|
| 0xAC604 | 0xFFFF84B7 | b | indexed r6+3 (r6=h'FFFF84B4) | Yes, `mov.b @(3,r6), r0` |

Matches resolver pre-read at 0xAC604, RAM 0xFFFF84B7.

### Caller argument setup (sub_AC5E2, path to 0xAC654)

Multiple paths converge at loc_AC650:

Path via loc_AC63E:
- 0xAC63E: `mov r6, r1` — index setup
- 0xAC640: `shll2 r1` — index * 4
- 0xAC642: `mov.w word_AC67A, r6` — r6 = h'FFFFFF60
- 0xAC644: `shll2 r1` — index * 16
- 0xAC646: `add r6, r1` — offset calculation
- 0xAC648: `mov.l off_AC6B8, r6` — r6 = h'21AC0 (secondary helper)
- 0xAC64A: `jsr @r6` — call sub_21AC0
- 0xAC64C: `mov r5, r0`
- 0xAC64E: `mov r0, r5`
- Falls through to loc_AC650

At loc_AC650:
- 0xAC650: `mov.l off_AC6BC, r4` — r4 = h'F0E6 (table base 0x0F0E6)
- 0xAC652: `mov.l off_AC6C0, r2` — r2 = h'22DF8 (helper sub_22DF8)
- 0xAC654: `jsr @r2` — call sub_22DF8 with r4=table base

### Helper sub_22DF8 (0x22DF8)

2D_IMPL table lookup helper.

### Post-call RAM write (verified in target ROM, delay slot of rts)

| PC | RAM address | Width | Instruction | Verified |
|----|-------------|-------|-------------|----------|
| 0xAC664 | 0xFFFF2150 + 0x896 = 0xFFFF29E6 | w | `mov.w r2, @(r0,r6)` — delay slot of `rts` at 0xAC662; r2=result<<8, r0=h'896, r6=h'FFFF2150 | Yes, in target ROM |

Flow after helper return:
- 0xAC656: `extu.b r5, r5` — r5 = helper result byte
- 0xAC658: `extu.b r0, r2` — r2 = result
- 0xAC65A: `mov.l off_AC680, r6` — r6 = h'FFFF2150 (RAM base)
- 0xAC65C: `shll8 r2` — r2 = result << 8
- 0xAC65E: `mov.w word_AC67C, r0` — r0 = h'896
- 0xAC660: `lds.l @r15+, pr` — restore PR
- 0xAC662: `rts` — return
- 0xAC664: `mov.w r2, @(r0,r6)` — **DELAY SLOT**: result<<8 as word → RAM[0xFFFF29E6]

This post-write was NOT captured by the resolver (post-writes=[]). It is a word-width store of the helper result shifted left by 8, targeting RAM 0xFFFF29E6.

WO90181 is structurally identical to WO90180 (same caller code pattern, same helper sub_22DF8, same delay-slot post-write pattern). Differences: table address 0x0F0E6 vs 0x0F0DE, table values, RAM offset 0x896 vs 0x894 → RAM 0xFFFF29E6 vs 0xFFFF29E4.

### Snapshot alias links

Resolver aliases:
- 0xFFFF84BE ← 0xFFFF84B7 (RAM 0xFFFF84B7 aliased from 0xFFFF84BE)
- 0xFFFF84C1 ← 0xFFFF84BE (chain: 0xFFFF84C1 ← 0xFFFF84BE ← 0xFFFF84B7)
- 0xFFFF9B20 ← 0xFFFF84C1 (chain: 0xFFFF9B20 ← 0xFFFF84C1 ← 0xFFFF84BE ← 0xFFFF84B7)

### OBD / index joins

Resolver `axis_query_register.status: no_exact_map_and_callsite_row` — no exact axis mapping.

### Existing catalog evidence

- Tier: Reader-Verified
- Reader: 0xAC654(sub_AC5E2:sub_22DF8)
- Query: -
- Expr: -
- Dest: -
- Downstream: -
- `is_target_proof: false`

### Resolver accuracy assessment

- Pre-reads: 0xAC604 → RAM 0xFFFF84B7 verified correct.
- Post-writes: `post-writes=[]` is INCORRECT — missing verified word post-write at 0xAC664 (delay slot of rts) targeting RAM 0xFFFF29E6.

## Consumers and downstream

Post-write to RAM 0xFFFF29E6 (word) at 0xAC664 — confirmed in target ROM, delay slot of rts. Catalog downstream null (no consumer identified). Result shifted left by 8 before store (result * 256).

## Unresolved boundary

- Table physical function: unknown (raw 8×uint8 curve, values 180/120/60/20/20/20/20/20, high start then decay to constant)
- Physical axis/query domain: not established (`axis_query_register.status: no_exact_map_and_callsite_row`)
- Query source RAM 0xFFFF84B7 lives in runtime RAM; value not present in ROM image
- Resolver post-writes=[] is INCORRECT — missing verified word post-write at 0xAC664 to RAM 0xFFFF29E6
- `is_target_proof=false` for all resolver evidence

## Deliverables

- `EVIDENCE/EL19A_WO90181_TRACE_V1.md` — this report
- `EVIDENCE/EL19A_WO90181_TRACE_V1.tsv` — single callsite, one path
- Checkpoint appended below

## Acceptance

- [x] Target bytes and geometry revalidated (0x0F0E6, 8×uint8, verified in ROM)
- [x] Every resolver call checked against target reads (0xAC654 verified; pre-read at 0xAC604 confirmed RAM 0xFFFF84B7; post-write at 0xAC664 added to resolver's missing post-writes)
- [x] Caller arguments, branches, query producers, output stores and first consumers traced or bounded
- [x] Shared-reader grouping validated without semantic propagation across roots
- [x] No unsupported units, names, donor semantics or XML changes
- [ ] Deliverables and checkpoint read back from main (pending publication)

## Checkpoint

Claim commit: `090609bf` (origin/main, pushed). Trace report written locally. TSV written locally. WO90181 closeout commit pending push of this report and TSV.

## Findings disposition

**RECORD_ONLY** — Routine trace of a single unresolved dynamic-surface root (2D_IMPL kind, helper sub_22DF8). Structurally identical to WO90180 (same caller code pattern). Table has confirmed post-write to RAM 0xFFFF29E6 (word, result<<8) at 0xAC664 (delay slot of rts); resolver post-writes=[] corrected.
