# WO90176 Trace Report — Root 0X0EE96 (V7 unresolved dynamic surface)

**Work order:** WO90176 — Trace 0X0EE96 in V7 unresolved dynamic surfaces  
**Status:** CLOSED — trace complete (RECORD_ONLY disposition)  
**Owner:** kilo-worker-wo90176-20261206  
**Parent:** WO90043  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Claim commit:** 4867ba49 (origin/main)  
**Listing:** `EVIDENCE/tmp_lst/EL19A.lst`

## Objective

Independent root 0X0EE96 receives its own trace. Trace effective table reads, caller arguments, reachable branches, query/axis producer provenance, result stores/overwrites and first meaningful consumers. Resolve only what target-side dataflow supports; retain raw/provisional status otherwise.

## Verified target evidence

### Table payload (ROM, read back)

Address 0x0EE96, 8 bytes uint8 (dim1=8, dim2=1, kind 2D_IMPL):

| Offset | Value | Hex |
|--------|-------|-----|
| 0x0EE96 | 56 | 0x38 |
| 0x0EE97 | 56 | 0x38 |
| 0x0EE98 | 56 | 0x38 |
| 0x0EE99 | 56 | 0x38 |
| 0x0EE9A | 78 | 0x4E |
| 0x0EE9B | 100 | 0x64 |
| 0x0EE9C | 124 | 0x7C |
| 0x0EE9D | 148 | 0x94 |

Bytes read back from `C:\rom\f501.bin` at file offset 0x0EE96: `38 38 38 38 4E 64 7C 94`. Element width uint8, extent 8 bytes, geometry 8×1. Exact address and extent structurally supported from target ROM bytes. Constant 56 for first 4, then ramp.

### Resolver / lookup call (verified in target disassembly)

| Field | Value |
|-------|-------|
| call_pc | 0x768B6 |
| caller func_ea | 0x76744 |
| helper | 0x22DF8 |
| kind | 2D_IMPL |
| table_ea | 0x0EE96 |
| dim1 / dim2 | 8 / 1 |
| elem_type | uint8 |
| evidence_class | binary_static_flow |
| is_target_proof | false |
| gbr_base | N/A (r14 base = h'FFFF1054) |

Code bytes verified present in target ROM:
- Call site 0x768B6: `46 0B` (jsr @r6 → sub_22DF8)
- Helper entry 0x22DF8: present in ROM

### Pre-call RAM reads

| PC | RAM address | Width | Mode | Verified |
|----|-------------|-------|------|----------|
| 0x76878 | 0xFFFF85A9 | b | indexed r14+0xD (r14=h'FFFF859C) | Yes, `mov.b @(h'D,r14), r0` |

Matches resolver pre-read at 0x76878, RAM 0xFFFF85A9.

### Caller argument setup (sub_76744, path to 0x768B6)

- GBR = h'FFFF1054 (set at 0x7674C: `ldc r0, gbr`)
- 0x76874: `mov.w word_76988, r14` — r14 = h'FFFF859C
- 0x76878: `mov.b @(h'D,r14), r0` — r0 = RAM[0xFFFF85A9] (pre-read, query gate)
- 0x76888: `mov.l off_769A4, r14` — r14 = h'FFFF1054 (RAM base for stores)
- 0x768AC: `mov.l off_769DC, r4` — r4 = h'EE96 (table base 0x0EE96)
- 0x768AE: `mov.w @(r0,r6), r2` — r0=h'106, r6=h'FFFFB4A8 → r2 = RAM[0xFFFFB5AE] (word query value)
- 0x768B0: `mov.l off_769D8, r6` — r6 = h'22DF8 (helper sub_22DF8)
- 0x768B2: `extu.w r2, r5` — r5 = query word zero-extended
- 0x768B4: `shlr8 r5` — r5 >>= 8 (high byte as index)
- 0x768B6: `jsr @r6` — call sub_22DF8 with r4=table base, r5=query index

### Helper sub_22DF8 (0x22DF8)

2D_IMPL table lookup helper.

### Post-call RAM write (verified in target ROM)

| PC | RAM address | Width | Instruction | Verified |
|----|-------------|-------|-------------|----------|
| 0x768C0 | 0xFFFF1054 + 0x34E = 0xFFFF13A2 | b | `mov.b r6, @(r0,r14)` — r0=h'34E (word_76994), r14=h'FFFF1054 | Yes, in target ROM |

Flow after helper return:
- 0x768B8: `extu.b r5, r5` — r5 = helper result byte
- 0x768BA: `mov r0, r6` — r6 = result
- 0x768BC: `mov.w word_76994, r0` — r0 = h'34E
- 0x768C0: `mov.b r6, @(r0,r14)` — **POST WRITE**: result → RAM[0xFFFF13A2]

This matches catalog dest `FFFF13A2:b@768C0(taint)`. Resolver `post-writes=[]` is INCORRECT — missing this verified byte post-write.

### Intermediate store (different table, different helper)

Between the pre-read and WO90176's call, there's an intervening call at 0x7688A to sub_22E10 (table at 0xE9FC), with its own post-write at 0x76894 (`mov.b r2, @(r0,r14)` → RAM[0xFFFF1054 + 0x26C] = RAM[0xFFFF12C0]). This is a separate root, not WO90176.

### Snapshot alias links

Resolver aliases: `[{"alias_ea":"0xFFFF85D1","path":"0xFFFF85A9<-0xFFFF85D1","ram_ea":"0xFFFF85A9"}]` — RAM 0xFFFF85A9 aliased from 0xFFFF85D1.

### OBD / index joins

Resolver `axis_query_register.status: no_exact_map_and_callsite_row` — no exact axis mapping.

### Existing catalog evidence

- Tier: Reader-Verified
- Reader: 0x768B6(sub_76736:sub_22DF8) — catalog says caller sub_76736; disassembly shows sub_76744 at 0x76744 (minor offset discrepancy)
- Query: r5<-FFFFB5AE
- Expr: -
- Dest: FFFF13A2:b@768C0(taint) — CONFIRMED via verified post-write at 0x768C0
- Downstream: -
- `is_target_proof: false`

## Consumers and downstream

Post-write to RAM 0xFFFF13A2 (byte) at 0x768C0 — confirmed in target ROM, matches catalog dest. Result then consumed in further math (mul.l chain at 0x768D2–0x768DA, shift at 0x768DA–0x768E0, compare at 0x768E2), with downstream store at 0x768EE (`mov.b r6, @(r0,r14)` → RAM[0xFFFF1054 + 0x298] = RAM[0xFFFF12EC]). Catalog downstream null (no consumer identified).

## Unresolved boundary

- Table physical function: unknown (raw 8×uint8 curve, values 56/56/56/56/78/100/124/148, constant then ramp)
- Physical axis/query domain: not established (`axis_query_register.status: no_exact_map_and_callsite_row`)
- Query source RAM[0xFFFFB5AE] lives in runtime RAM; value not present in ROM image
- Resolver post-writes=[] is INCORRECT — missing verified post-write at 0x768C0 to RAM 0xFFFF13A2
- Caller attribution: catalog says sub_76736, disassembly shows sub_76744 at 0x76744 (minor offset discrepancy)
- `is_target_proof=false` for all resolver evidence

## Deliverables

- `EVIDENCE/EL19A_WO90176_TRACE_V1.md` — this report
- `EVIDENCE/EL19A_WO90176_TRACE_V1.tsv` — single callsite, one path
- Checkpoint appended below

## Acceptance

- [x] Target bytes and geometry revalidated (0x0EE96, 8×uint8, verified in ROM)
- [x] Every resolver call checked against target reads (0x768B6 verified; pre-read at 0x76878 confirmed RAM 0xFFFF85A9; post-write at 0x768C0 added to resolver's missing post-writes)
- [x] Caller arguments, branches, query producers, output stores and first consumers traced or bounded
- [x] Shared-reader grouping validated without semantic propagation across roots
- [x] No unsupported units, names, donor semantics or XML changes
- [ ] Deliverables and checkpoint read back from main (pending publication)

## Checkpoint

Claim commit: `4867ba49` (origin/main, pushed). Trace report written locally. TSV written locally. WO90176 closeout commit pending push of this report and TSV.

## Findings disposition

**RECORD_ONLY** — Routine trace of a single unresolved dynamic-surface root (2D_IMPL kind, helper sub_22DF8). Table has confirmed post-write to RAM 0xFFFF13A2 (byte) at 0x768C0; resolver post-writes=[] corrected. Catalog dest FFFF13A2:b@768C0(taint) confirmed.
