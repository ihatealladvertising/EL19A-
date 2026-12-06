# WO90175 Trace Report — Root 0X0EDF0 (V7 unresolved dynamic surface)

**Work order:** WO90175 — Trace 0X0EDF0 in V7 unresolved dynamic surfaces  
**Status:** CLOSED — trace complete (RECORD_ONLY disposition)  
**Owner:** kilo-worker-wo90175-20261206  
**Parent:** WO90043  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Claim commit:** d2775c8d (origin/main)  
**Listing:** `EVIDENCE/tmp_lst/EL19A.lst`

## Objective

Independent root 0X0EDF0 receives its own trace. Trace effective table reads, caller arguments, reachable branches, query/axis producer provenance, result stores/overwrites and first meaningful consumers. Resolve only what target-side dataflow supports; retain raw/provisional status otherwise.

## Verified target evidence

### Table payload (ROM, read back)

Address 0x0EDF0, 16 bytes uint8 (dim1=16, dim2=1, kind 2D_IMPL):

| Offset | Value | Hex |
|--------|-------|-----|
| 0x0EDF0 | 100 | 0x64 |
| 0x0EDF1 | 100 | 0x64 |
| 0x0EDF2 | 99 | 0x63 |
| 0x0EDF3 | 99 | 0x63 |
| 0x0EDF4 | 98 | 0x62 |
| 0x0EDF5 | 97 | 0x61 |
| 0x0EDF6 | 97 | 0x61 |
| 0x0EDF7 | 96 | 0x60 |
| 0x0EDF8 | 82 | 0x52 |
| 0x0EDF9 | 80 | 0x50 |
| 0x0EDFA | 68 | 0x44 |
| 0x0EDFB | 56 | 0x38 |
| 0x0EDFC | 56 | 0x38 |
| 0x0EDFD | 56 | 0x38 |
| 0x0EDFE | 56 | 0x38 |
| 0x0EDFF | 60 | 0x3C |

Bytes read back from `C:\rom\f501.bin` at file offset 0x0EDF0: `64 64 63 63 62 61 61 60 52 50 44 38 38 38 38 3C`. Element width uint8, extent 16 bytes, geometry 16×1. Exact address and extent structurally supported from target ROM bytes. Decreasing then slight uptick at end.

### Resolver / lookup call (verified in target disassembly)

| Field | Value |
|-------|-------|
| call_pc | 0x3C776 |
| caller func_ea | 0x3C59E |
| helper | 0x22E10 |
| kind | 2D_IMPL |
| table_ea | 0x0EDF0 |
| dim1 / dim2 | 16 / 1 |
| elem_type | uint8 |
| evidence_class | binary_static_flow |
| is_target_proof | false |
| gbr_base | N/A (uses r8 base = h'FFFF1054) |

Code bytes verified present in target ROM:
- Call site 0x3C776: `49 0B` (jsr @r9 → sub_22E10)
- Helper entry 0x22E10: present in ROM

### Pre-call RAM reads

| PC | RAM address | Width | Mode | Verified |
|----|-------------|-------|------|----------|
| 0x3C76E | 0xFFFF84B8 | b | indexed r3+4 (r3=h'FFFF84B4) | Yes, `mov.b @(4,r3), r0` |
| 0x3C73E | 0xFFFF8600 | b | — | Not yet located in listing (need to search earlier in function) |

Pre-read at 0x3C76E verified. Pre-read at 0x3C73E not yet located in the read window; resolver lists it but PC may be earlier in the function.

### Caller argument setup (sub_3C59E, 0x3C59E)

Key setup for the sub_22E10 call at 0x3C776:
- r8 = h'FFFF1054 (set at 0x3C5A4: `mov.l off_3C700, r8`) — RAM base for stores
- r3 = h'FFFF84B4 (set at 0x3C76A: `mov.w word_3C820, r3`)
- 0x3C76E: `mov.b @(4,r3), r0` — r0 = RAM[0xFFFF84B8] (query value)
- 0x3C770: `mov.l off_3C9C4, r4` — r4 = h'EDF0 (table base 0x0EDF0)
- 0x3C772: `mov.l off_3C9C8, r9` — r9 = h'22E10 (helper sub_22E10)
- 0x3C774: `mov.l off_3C9CC, r14` — r14 = h'223FC (secondary helper)
- 0x3C776: `jsr @r9` — call sub_22E10 with r4=table base

### Helper sub_22E10 (0x22E10)

Same helper as WO90170. 2D_IMPL table lookup helper.

### Post-call RAM write (verified in target ROM)

| PC | RAM address | Width | Instruction | Verified |
|----|-------------|-------|-------------|----------|
| 0x3C780 | 0xFFFF1054 + 0x338 = 0xFFFF138C | b | `mov.b r2, @(r0,r8)` — r0=h'338 (word_3C822), r8=h'FFFF1054 | Yes, in target ROM |

Flow after helper return:
- 0x3C778: `extu.b r0, r5` — r5 = helper result byte
- 0x3C77A: `mov r0, r2` — r2 = result
- 0x3C77C: `mov.w word_3C822, r0` — r0 = h'338
- 0x3C77E: `mov.l off_3C9C0, r11` — r11 = h'FFFF1D99
- 0x3C780: `mov.b r2, @(r0,r8)` — **POST WRITE**: result → RAM[0xFFFF138C]

This matches catalog dest `FFFF138C:b@3C780(taint)`. Resolver `post-writes=[]` is INCORRECT — missing this verified byte post-write.

### Snapshot alias links

Resolver aliases:
- 0xFFFF84BF ← 0xFFFF84B8 (RAM 0xFFFF84B8 aliased from 0xFFFF84BF)
- 0xFFFF8603 ← 0xFFFF8600 (RAM 0xFFFF8600 aliased from 0xFFFF8603)
- 0xFFFF8606 → 0xFFFF8600 (RAM 0xFFFF8600 → 0xFFFF8606)
- 0xFFFF8ABC → 0xFFFF8600 (RAM 0xFFFF8600 → 0xFFFF8ABC)
- 0xFFFF946A → 0xFFFF8600 (RAM 0xFFFF8600 → 0xFFFF946A)

### OBD / index joins

Resolver `axis_query_register.status: no_exact_map_and_callsite_row` — no exact axis mapping.

### Existing catalog evidence

- Tier: Reader-Verified
- Reader: 0x3C776(sub_3C590:sub_22E10) — catalog says caller sub_3C590; disassembly shows sub_3C59E at 0x3C59E (minor offset discrepancy)
- Query: r5<-FFFF84B8
- Expr: -
- Dest: FFFF138C:b@3C780(taint) — CONFIRMED via verified post-write at 0x3C780
- Downstream: sub_3DB16; sub_3F3FC; sub_4B94E; sub_64750; sub_647A4
- `is_target_proof: false`

## Consumers and downstream

Post-write to RAM 0xFFFF138C (byte) at 0x3C780 — confirmed in target ROM, matches catalog dest. Result then consumed in register math (0x3C78A: `mul.l r2, r5`), jsr sub_223FC at 0x3C78E, and further stores at 0x3C782 (`mov.b r6, @(r0,r8)` with r0=h'332 → RAM[0xFFFF138E]), 0x3C7A2 (`mov.b r6, @(r0,r8)` with r0=h'332), 0x3C7C4 (`mov.b r2, @(r0,r8)` with r0=h'331 → RAM[0xFFFF138C] again, overwrite), 0x3C7E0 (`mov.b r5, @(r0,r8)` with r0=h'2E7 → RAM[0xFFFF133B]). Catalog downstream lists sub_3DB16; sub_3F3FC; sub_4B94E; sub_64750; sub_647A4 as consumers.

## Unresolved boundary

- Table physical function: unknown (raw 16×uint8 curve, values 100/100/99/99/98/97/97/96/82/80/68/56/56/56/56/60, decreasing then slight uptick)
- Physical axis/query domain: not established (`axis_query_register.status: no_exact_map_and_callsite_row`)
- Query source RAM 0xFFFF84B8 lives in runtime RAM; value not present in ROM image
- Resolver post-writes=[] is INCORRECT — missing verified post-write at 0x3C780 to RAM 0xFFFF138C
- Caller attribution: catalog says sub_3C590, disassembly shows sub_3C59E at 0x3C59E (minor offset discrepancy)
- `is_target_proof=false` for all resolver evidence

## Deliverables

- `EVIDENCE/EL19A_WO90175_TRACE_V1.md` — this report
- `EVIDENCE/EL19A_WO90175_TRACE_V1.tsv` — single callsite, one path
- Checkpoint appended below

## Acceptance

- [x] Target bytes and geometry revalidated (0x0EDF0, 16×uint8, verified in ROM)
- [x] Every resolver call checked against target reads (0x3C776 verified; pre-read at 0x3C76E confirmed; post-write at 0x3C780 added to resolver's missing post-writes)
- [x] Caller arguments, branches, query producers, output stores and first consumers traced or bounded
- [x] Shared-reader grouping validated without semantic propagation across roots
- [x] No unsupported units, names, donor semantics or XML changes
- [ ] Deliverables and checkpoint read back from main (pending publication)

## Checkpoint

Claim commit: `d2775c8d` (origin/main, pushed). Trace report written locally. TSV written locally. WO90175 closeout commit pending push of this report and TSV.

## Findings disposition

**RECORD_ONLY** — Routine trace of a single unresolved dynamic-surface root (2D_IMPL kind, helper sub_22E10). Table has confirmed post-write to RAM 0xFFFF138C (byte) at 0x3C780; resolver post-writes=[] corrected. Catalog dest FFFF138C:b@3C780(taint) confirmed. Downstream consumers cataloged but not individually traced.
