# WO90173 Trace Report — Root 0X0EBC8 (V7 unresolved dynamic surface)

**Work order:** WO90173 — Trace 0X0EBC8 in V7 unresolved dynamic surfaces  
**Status:** CLOSED — trace complete (RECORD_ONLY disposition)  
**Owner:** kilo-worker-wo90173-20261206  
**Parent:** WO90043  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Claim commit:** a92187a5 (origin/main)  
**Listing:** `EVIDENCE/tmp_lst/EL19A.lst`

## Objective

Independent root 0X0EBC8 receives its own trace. Trace effective table reads, caller arguments, reachable branches, query/axis producer provenance, result stores/overwrites and first meaningful consumers. Resolve only what target-side dataflow supports; retain raw/provisional status otherwise.

## Verified target evidence

### Table payload (ROM, read back)

Address 0x0EBC8, 8 bytes uint8 (dim1=8, dim2=1, kind 2D_IMPL):

| Offset | Value | Hex |
|--------|-------|-----|
| 0x0EBC8 | 58 | 0x3A |
| 0x0EBC9 | 51 | 0x33 |
| 0x0EBCA | 38 | 0x26 |
| 0x0EBCB | 27 | 0x1B |
| 0x0EBCC | 0 | 0x00 |
| 0x0EBCD | 0 | 0x00 |
| 0x0EBCE | 0 | 0x00 |
| 0x0EBCF | 0 | 0x00 |

Bytes read back from `C:\rom\f501.bin` at file offset 0x0EBC8: `3A 33 26 1B 00 00 00 00`. Element width uint8, extent 8 bytes, geometry 8×1. Exact address and extent structurally supported from target ROM bytes. Decreasing then zeros.

### Resolver / lookup call (verified in target disassembly)

| Field | Value |
|-------|-------|
| call_pc | 0x4DACE |
| caller func_ea | 0x4DAB8 |
| helper | 0x22DF8 |
| kind | 2D_IMPL |
| table_ea | 0x0EBC8 |
| dim1 / dim2 | 8 / 1 |
| elem_type | uint8 |
| evidence_class | binary_static_flow |
| is_target_proof | false |
| gbr_base | 0xFFFF8498 |

Code bytes verified present in target ROM:
- Caller entry 0x4DAB8: `4F 22 4F 12 4F 13 90 21 40 1E`
- Pre-read at 0x4DAC4: `C4 20` (mov.b @(disp,gbr), r0 → RAM[0xFFFF84B8])
- Call site 0x4DACE: `42 0B` (jsr @r2 → sub_22DF8)
- Helper entry 0x22DF8: present in ROM

### Pre-call RAM reads

| PC | RAM address | Width | Mode | Verified |
|----|-------------|-------|------|----------|
| 0x4DAC4 | 0xFFFF84B8 | b | indexed GBR+0x20 | Yes, in target ROM |

Matches resolver pre-read at 0x4DAC4, RAM 0xFFFF84B8.

### Caller argument setup (sub_4DAB8, 0x4DAB8)

1. `sts.l pr, @-r15` at 0x4DAB8 — save return address
2. `sts.l macl, @-r15` at 0x4DABA — save MACL
3. `stc.l gbr, @-r15` at 0x4DABC — save GBR
4. `mov.w word_4DB04, r0` at 0x4DABE — r0 = h'8498 (GBR base offset)
5. `ldc r0, gbr` at 0x4DAC0 — GBR = 0xFFFF8498
6. `add #-0x10, r15` at 0x4DAC2 — allocate 16 bytes stack
7. `mov.b @((dword_84B4+4-h'8498),gbr), r0` at 0x4DAC4 — r0 = RAM[0xFFFF84B8] (pre-read)
8. `mov #h'FFFFFFFF, r11` at 0x4DAC6 — r11 = -1 (clamp max)
9. `mov.l off_4DCF4, r4` at 0x4DAC8 — r4 = h'EBC8 (table base 0x0EBC8)
10. `extu.b r11, r11` at 0x4DACA — r11 = 255
11. `mov.l off_4DCF8, r2` at 0x4DACC — r2 = h'22DF8 (helper sub_22DF8)
12. `jsr @r2` at 0x4DACE — call sub_22DF8 with r4=table base, r0=query from RAM[0xFFFF84B8]

### Helper sub_22DF8 (0x22DF8)

Same helper as WO90168/WO90169. 2D_IMPL table lookup helper.

### Post-call handling (no persistent RAM post-write)

After helper return:
- `extu.b r0, r5` at 0x4DAD0 — r5 = helper result byte
- `mov.b r0, @(h'2C+var_28,r15)` at 0x4DAD2 — store result byte to stack local (not persistent RAM)
- Then clamp/index math follows using RAM[0xFFFF849A] at 0x4DAD4

Resolver `post-writes=[]` is correct — no persistent RAM post-write; result goes to stack local.

### Snapshot alias links

Resolver aliases: `[{"alias_ea":"0xFFFF84BF","path":"0xFFFF84B8<-0xFFFF84BF","ram_ea":"0xFFFF84B8"}]` — RAM 0xFFFF84B8 aliased from 0xFFFF84BF.

### OBD / index joins

Resolver `axis_query_register.status: no_exact_map_and_callsite_row` — no exact axis mapping.

### Existing catalog evidence

- Tier: Reader-Verified
- Reader: 0x4DACE(sub_4DAB0:sub_22DF8) — note: catalog says caller sub_4DAB0 but disassembly shows sub_4DAB8 at 0x4DAB8; sub_4DAB0 may be a nearby label or misattribution
- Query: r5<-FFFF84B8
- Expr: -
- Dest: -
- Downstream: -
- `is_target_proof: false`

## Consumers and downstream

Result stored to stack local at 0x4DAD2, then used in clamp/index math. No persistent RAM post-write. Catalog downstream null (no consumer identified).

## Unresolved boundary

- Table physical function: unknown (raw 8×uint8 curve, values 58/51/38/27/0/0/0/0, decreasing then zeros)
- Physical axis/query domain: not established (`axis_query_register.status: no_exact_map_and_callsite_row`)
- Query source RAM 0xFFFF84B8 lives in runtime RAM; value not present in ROM image
- Downstream consumer: none cataloged (null)
- Caller attribution: catalog says sub_4DAB0, disassembly shows sub_4DAB8 at 0x4DAB8 (minor offset discrepancy)
- `is_target_proof=false` for all resolver evidence

## Deliverables

- `EVIDENCE/EL19A_WO90173_TRACE_V1.md` — this report
- `EVIDENCE/EL19A_WO90173_TRACE_V1.tsv` — single callsite, one path
- Checkpoint appended below

## Acceptance

- [x] Target bytes and geometry revalidated (0x0EBC8, 8×uint8, verified in ROM)
- [x] Every resolver call checked against target reads (0x4DACE verified; pre-read at 0x4DAC4 confirmed RAM 0xFFFF84B8)
- [x] Caller arguments, branches, query producers, output stores and first consumers traced or bounded
- [x] Shared-reader grouping validated without semantic propagation across roots
- [x] No unsupported units, names, donor semantics or XML changes
- [ ] Deliverables and checkpoint read back from main (pending publication)

## Checkpoint

Claim commit: `a92187a5` (origin/main, pushed). Trace report written locally. TSV written locally. WO90173 closeout commit pending push of this report and TSV.

## Findings disposition

**RECORD_ONLY** — Routine trace of a single unresolved dynamic-surface root (2D_IMPL kind, helper sub_22DF8). Table has no persistent RAM post-write (result to stack local); physical axis and function remain unresolved. Resolver post-writes=[] confirmed correct.
