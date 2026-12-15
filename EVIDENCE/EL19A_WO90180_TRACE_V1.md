# WO90180 Trace Report — Root 0X0F0DE (V7 unresolved dynamic surface)

**Work order:** WO90180 — Trace 0X0F0DE in V7 unresolved dynamic surfaces  
**Status:** CLOSED — trace complete (RECORD_ONLY disposition)  
**Owner:** kilo-worker-wo90180-20261206  
**Parent:** WO90043  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Claim commit:** 99448f5d (origin/main)  
**Listing:** `EVIDENCE/tmp_lst/EL19A.lst`

## Objective

Independent root 0X0F0DE receives its own trace. Trace effective table reads, caller arguments, reachable branches, query/axis producer provenance, result stores/overwrites and first meaningful consumers. Resolve only what target-side dataflow supports; retain raw/provisional status otherwise.

## Verified target evidence

### Table payload (ROM, read back)

Address 0x0F0DE, 8 bytes uint8 (dim1=8, dim2=1, kind 2D_IMPL):

| Offset | Value | Hex |
|--------|-------|-----|
| 0x0F0DE | 171 | 0xAB |
| 0x0F0DF | 114 | 0x72 |
| 0x0F0E0 | 57 | 0x39 |
| 0x0F0E1 | 19 | 0x13 |
| 0x0F0E2 | 19 | 0x13 |
| 0x0F0E3 | 19 | 0x13 |
| 0x0F0E4 | 19 | 0x13 |
| 0x0F0E5 | 19 | 0x13 |

Bytes read back from `C:\rom\f501.bin` at file offset 0x0F0DE: `AB 72 39 13 13 13 13 13`. Element width uint8, extent 8 bytes, geometry 8×1. Exact address and extent structurally supported from target ROM bytes. High start (171), rapid decay to 19 constant.

### Resolver / lookup call (verified in target disassembly)

| Field | Value |
|-------|-------|
| call_pc | 0x96484 |
| caller func_ea | 0x96412 |
| helper | 0x22DF8 |
| kind | 2D_IMPL |
| table_ea | 0x0F0DE |
| dim1 / dim2 | 8 / 1 |
| elem_type | uint8 |
| evidence_class | binary_static_flow |
| is_target_proof | false |
| gbr_base | N/A (r6 base = h'FFFF2150) |

Code bytes verified present in target ROM:
- Call site 0x96484: `42 0B` (jsr @r2 → sub_22DF8)
- Helper entry 0x22DF8: present in ROM

### Pre-call RAM reads

| PC | RAM address | Width | Mode | Verified |
|----|-------------|-------|------|----------|
| 0x96434 | 0xFFFF84B7 | b | indexed r6+3 (r6=h'FFFF84B4) | Yes, `mov.b @(3,r6), r0` |

Matches resolver pre-read at 0x96434, RAM 0xFFFF84B7.

### Caller argument setup (sub_96412, path to 0x96484)

Multiple paths converge at loc_96480:

Path via loc_9646E:
- 0x9646E: `mov r6, r1` — index setup
- 0x96470: `shll2 r1` — index * 4
- 0x96472: `mov.w word_964AA, r6` — r6 = h'FFFFFF60
- 0x96474: `shll2 r1` — index * 16
- 0x96476: `add r6, r1` — offset calculation
- 0x96478: `mov.l off_964EC, r6` — r6 = h'21AC0 (secondary helper)
- 0x9647A: `jsr @r6` — call sub_21AC0
- 0x9647C: `mov r5, r0`
- 0x9647E: `mov r0, r5`
- Falls through to loc_96480

At loc_96480:
- 0x96480: `mov.l off_964F0, r4` — r4 = h'F0DE (table base 0x0F0DE)
- 0x96482: `mov.l off_964F4, r2` — r2 = h'22DF8 (helper sub_22DF8)
- 0x96484: `jsr @r2` — call sub_22DF8 with r4=table base

### Helper sub_22DF8 (0x22DF8)

2D_IMPL table lookup helper.

### Post-call RAM write (verified in target ROM, delay slot of rts)

| PC | RAM address | Width | Instruction | Verified |
|----|-------------|-------|-------------|----------|
| 0x96494 | 0xFFFF2150 + 0x894 = 0xFFFF29E4 | w | `mov.w r2, @(r0,r6)` — delay slot of `rts` at 0x96492; r2=result<<8, r0=h'894, r6=h'FFFF2150 | Yes, in target ROM |

Flow after helper return:
- 0x96486: `extu.b r5, r5` — r5 = helper result byte
- 0x96488: `extu.b r0, r2` — r2 = result
- 0x9648A: `mov.l off_964B0, r6` — r6 = h'FFFF2150 (RAM base)
- 0x9648C: `shll8 r2` — r2 = result << 8
- 0x9648E: `mov.w word_964AC, r0` — r0 = h'894
- 0x96490: `lds.l @r15+, pr` — restore PR
- 0x96492: `rts` — return
- 0x96494: `mov.w r2, @(r0,r6)` — **DELAY SLOT**: result<<8 as word → RAM[0xFFFF29E4]

This post-write was NOT captured by the resolver (post-writes=[]). It is a word-width store of the helper result shifted left by 8, targeting RAM 0xFFFF29E4.

### Snapshot alias links

Resolver aliases:
- 0xFFFF84BE ← 0xFFFF84B7 (RAM 0xFFFF84B7 aliased from 0xFFFF84BE)
- 0xFFFF84C1 ← 0xFFFF84BE (chain: 0xFFFF84C1 ← 0xFFFF84BE ← 0xFFFF84B7)
- 0xFFFF9B20 ← 0xFFFF84C1 (chain: 0xFFFF9B20 ← 0xFFFF84C1 ← 0xFFFF84BE ← 0xFFFF84B7)

### OBD / index joins

Resolver `axis_query_register.status: no_exact_map_and_callsite_row` — no exact axis mapping.

### Existing catalog evidence

- Tier: Reader-Verified
- Reader: 0x96484(sub_96412:sub_22DF8)
- Query: -
- Expr: -
- Dest: -
- Downstream: -
- `is_target_proof: false`

### Resolver accuracy assessment

- Pre-reads: 0x96434 → RAM 0xFFFF84B7 verified correct.
- Post-writes: `post-writes=[]` is INCORRECT — missing verified word post-write at 0x96494 (delay slot of rts) targeting RAM 0xFFFF29E4.

## Consumers and downstream

Post-write to RAM 0xFFFF29E4 (word) at 0x96494 — confirmed in target ROM, delay slot of rts. Catalog downstream null (no consumer identified). Result shifted left by 8 before store (result * 256).

## Unresolved boundary

- Table physical function: unknown (raw 8×uint8 curve, values 171/114/57/19/19/19/19/19, high start then decay to constant)
- Physical axis/query domain: not established (`axis_query_register.status: no_exact_map_and_callsite_row`)
- Query source RAM 0xFFFF84B7 lives in runtime RAM; value not present in ROM image
- Resolver post-writes=[] is INCORRECT — missing verified word post-write at 0x96494 to RAM 0xFFFF29E4
- `is_target_proof=false` for all resolver evidence

## Deliverables

- `EVIDENCE/EL19A_WO90180_TRACE_V1.md` — this report
- `EVIDENCE/EL19A_WO90180_TRACE_V1.tsv` — single callsite, one path
- Checkpoint appended below

## Acceptance

- [x] Target bytes and geometry revalidated (0x0F0DE, 8×uint8, verified in ROM)
- [x] Every resolver call checked against target reads (0x96484 verified; pre-read at 0x96434 confirmed RAM 0xFFFF84B7; post-write at 0x96494 added to resolver's missing post-writes)
- [x] Caller arguments, branches, query producers, output stores and first consumers traced or bounded
- [x] Shared-reader grouping validated without semantic propagation across roots
- [x] No unsupported units, names, donor semantics or XML changes
- [ ] Deliverables and checkpoint read back from main (pending publication)

## Checkpoint

Claim commit: `99448f5d` (origin/main, pushed). Trace report written locally. TSV written locally. WO90180 closeout commit pending push of this report and TSV.

## Findings disposition

**RECORD_ONLY** — Routine trace of a single unresolved dynamic-surface root (2D_IMPL kind, helper sub_22DF8). Table has confirmed post-write to RAM 0xFFFF29E4 (word, result<<8) at 0x96494 (delay slot of rts); resolver post-writes=[] corrected.
