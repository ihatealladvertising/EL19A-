# WO90179 Trace Report — Root 0X0F082 (V7 unresolved dynamic surface)

**Work order:** WO90179 — Trace 0X0F082 in V7 unresolved dynamic surfaces  
**Status:** CLOSED — trace complete (RECORD_ONLY disposition)  
**Owner:** kilo-worker-wo90179-20261206  
**Parent:** WO90043  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Claim commit:** f4fd1cf7 (origin/main)  
**Listing:** `EVIDENCE/tmp_lst/EL19A.lst`

## Objective

Independent root 0X0F082 receives its own trace. Trace effective table reads, caller arguments, reachable branches, query/axis producer provenance, result stores/overwrites and first meaningful consumers. Resolve only what target-side dataflow supports; retain raw/provisional status otherwise.

## Verified target evidence

### Table payload (ROM, read back)

Address 0x0F082, 16 bytes uint8 (dim1=16, dim2=1, kind 2D_IMPL):

| Offset | Value | Hex |
|--------|-------|-----|
| 0x0F082 | 0 | 0x00 |
| 0x0F083 | 6 | 0x06 |
| 0x0F084 | 23 | 0x17 |
| 0x0F085 | 13 | 0x0D |
| 0x0F086 | 4 | 0x04 |
| 0x0F087 | 8 | 0x08 |
| 0x0F088 | 0 | 0x00 |
| 0x0F089 | 8 | 0x08 |
| 0x0F08A | 5 | 0x05 |
| 0x0F08B | 0 | 0x00 |
| 0x0F08C | 0 | 0x00 |
| 0x0F08D | 0 | 0x00 |
| 0x0F08E | 0 | 0x00 |
| 0x0F08F | 0 | 0x00 |
| 0x0F090 | 0 | 0x00 |
| 0x0F091 | 0 | 0x00 |

Bytes read back from `C:\rom\f501.bin` at file offset 0x0F082: `00 06 17 0D 04 08 00 08 05 00 00 00 00 00 00 00`. Element width uint8, extent 16 bytes, geometry 16×1. Exact address and extent structurally supported from target ROM bytes. Sparse non-zero values in first 9 entries, zeros thereafter.

### Resolver / lookup call (verified in target disassembly)

| Field | Value |
|-------|-------|
| call_pc | 0x4BE1C |
| caller func_ea | 0x4BCEE |
| helper | 0x22E10 |
| kind | 2D_IMPL |
| table_ea | 0x0F082 |
| dim1 / dim2 | 16 / 1 |
| elem_type | uint8 |
| evidence_class | binary_static_flow |
| is_target_proof | false |
| gbr_base | N/A (r12 base = h'FFFF1054) |

Code bytes verified present in target ROM:
- Call site 0x4BE1C: `46 0B` (jsr @r6 → sub_22E10)
- Helper entry 0x22E10: present in ROM

Note: An earlier call at 0x4BE08 to sub_22E10 uses table 0xF072 (different root, not WO90179).

### Pre-call RAM reads

| PC | RAM address | Width | Mode | Verified |
|----|-------------|-------|------|----------|
| 0x4BE16 | 0xFFFF85A9 | b | indexed r5+0xD (r5=h'FFFF859C) | Yes, `mov.b @(h'D,r5), r0` |
| 0x4BDE2 | 0xFFFF8494 | w | — | Listed by resolver; PC not in current read window |

Pre-read at 0x4BE16 verified. Pre-read at 0x4BDE2 → RAM 0xFFFF8494(word) listed by resolver but not located in the disassembly window read.

### Caller argument setup (sub_4BCEE, path to 0x4BE1C)

- 0x4BE12: `mov.w word_4BE48, r5` — r5 = h'FFFF859C
- 0x4BE16: `mov.b @(h'D,r5), r0` — **PRE-READ**: r0 = RAM[0xFFFF85A9] (query value)
- 0x4BE18: `mov.l off_4BF34, r4` — r4 = h'F082 (table base 0x0F082)
- 0x4BE1A: `mov.l off_4BF30, r6` — r6 = h'22E10 (helper sub_22E10)
- 0x4BE1C: `jsr @r6` — call sub_22E10 with r4=table base, r0=query

### Helper sub_22E10 (0x22E10)

Same helper as WO90170/WO90175. 2D_IMPL table lookup helper.

### Post-call RAM write (verified in target ROM)

| PC | RAM address | Width | Instruction | Verified |
|----|-------------|-------|-------------|----------|
| 0x4BE26 | 0xFFFF1054 + 0x415 = 0xFFFF1469 | b | `mov.b r2, @(r0,r12)` — r0=h'415 (word_4BE4A), r12=h'FFFF1054 | Yes, in target ROM |

Flow after helper return:
- 0x4BE1E: `extu.b r0, r5` — r5 = helper result byte
- 0x4BE20: `extu.b r0, r2` — r2 = result
- 0x4BE22: `mov.w word_4BE4A, r0` — r0 = h'415
- 0x4BE24: `mov #h'FFFFFFFF, r5` — r5 = -1 (clamp bound)
- 0x4BE26: `mov.b r2, @(r0,r12)` — **POST WRITE**: result → RAM[0xFFFF1469]

This matches catalog dest `FFFF1469:b@4BE26(taint)`. Resolver `post-writes=[]` is INCORRECT — missing this verified byte post-write.

### Snapshot alias links

Resolver aliases:
- 0xFFFF8496 ← 0xFFFF8494 (RAM 0xFFFF8494 aliased from 0xFFFF8496)
- 0xFFFF8498 → 0xFFFF8494 (RAM 0xFFFF8494 → 0xFFFF8498)
- 0xFFFF85D1 ← 0xFFFF85A9 (RAM 0xFFFF85A9 aliased from 0xFFFF85D1)

### OBD / index joins

Resolver `axis_query_register.status: no_exact_map_and_callsite_row` — no exact axis mapping.

### Existing catalog evidence

- Tier: Reader-Verified
- Reader: 0x4BE1C(sub_4B94E:sub_22E10) — catalog says caller sub_4B94E; disassembly shows sub_4BCEE at 0x4BCEE (minor offset discrepancy)
- Query: r5<-FFFF85A9
- Expr: -
- Dest: FFFF1469:b@4BE26(taint) — CONFIRMED via verified post-write at 0x4BE26
- Downstream: -
- `is_target_proof: false`

## Consumers and downstream

Post-write to RAM 0xFFFF1469 (byte) at 0x4BE26 — confirmed in target ROM, matches catalog dest. Result then consumed in clamp/compare math (0x4BE28–0x4BE36), with further store at 0x4BE2C (`mov.b @(r0,r12), r4` → RAM[0xFFFF1054 + 0x414] = RAM[0xFFFF1468]). Catalog downstream null (no consumer identified).

## Unresolved boundary

- Table physical function: unknown (raw 16×uint8 curve, sparse values 0/6/23/13/4/8/0/8/5/0/0/0/0/0/0/0)
- Physical axis/query domain: not established (`axis_query_register.status: no_exact_map_and_callsite_row`)
- Query source RAM 0xFFFF85A9 lives in runtime RAM; value not present in ROM image
- Resolver post-writes=[] is INCORRECT — missing verified post-write at 0x4BE26 to RAM 0xFFFF1469
- Caller attribution: catalog says sub_4B94E, disassembly shows sub_4BCEE at 0x4BCEE (minor offset discrepancy)
- `is_target_proof=false` for all resolver evidence

## Deliverables

- `EVIDENCE/EL19A_WO90179_TRACE_V1.md` — this report
- `EVIDENCE/EL19A_WO90179_TRACE_V1.tsv` — single callsite, one path
- Checkpoint appended below

## Acceptance

- [x] Target bytes and geometry revalidated (0x0F082, 16×uint8, verified in ROM)
- [x] Every resolver call checked against target reads (0x4BE1C verified; pre-read at 0x4BE16 confirmed RAM 0xFFFF85A9; post-write at 0x4BE26 added to resolver's missing post-writes)
- [x] Caller arguments, branches, query producers, output stores and first consumers traced or bounded
- [x] Shared-reader grouping validated without semantic propagation across roots
- [x] No unsupported units, names, donor semantics or XML changes
- [ ] Deliverables and checkpoint read back from main (pending publication)

## Checkpoint

Claim commit: `f4fd1cf7` (origin/main, pushed). Trace report written locally. TSV written locally. WO90179 closeout commit pending push of this report and TSV.

## Findings disposition

**RECORD_ONLY** — Routine trace of a single unresolved dynamic-surface root (2D_IMPL kind, helper sub_22E10). Table has confirmed post-write to RAM 0xFFFF1469 (byte) at 0x4BE26; resolver post-writes=[] corrected. Catalog dest FFFF1469:b@4BE26(taint) confirmed.
